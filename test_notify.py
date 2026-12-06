from datetime import date

from notify import (build_failure_message, build_message, dealer_changes, find_alerts,
                    new_low, read_dealers, read_prices, read_target, under_target,
                    is_quiet, last_notified, since_line, with_alerts)


def test_read_prices_keeps_last_row_per_date(tmp_path):
    # Same-day rows used to sort by price, so 4.402 could lose to 4.3965 (#15).
    csv = tmp_path / 'irving.csv'
    csv.write_text('date,price\n2026-11-25,4.6481\n2026-11-27,4.402\n2026-11-27,4.3965\n')
    assert read_prices(csv) == [(date(2026, 11, 25), 4.6481), (date(2026, 11, 27), 4.3965)]


def test_one_day_change_is_not_within_a_day(tmp_path):
    csv = tmp_path / 'irving.csv'
    csv.write_text('date,price\n2026-11-25,4.6481\n2026-11-27,4.3965\n2026-11-27,4.402\n')
    _, body, _ = build_message(read_prices(csv))
    assert body.splitlines()[0] == '1 day: ▼ $0.246 (-5.3%)'


def test_failure_message_links_to_the_run(monkeypatch):
    monkeypatch.setenv('GITHUB_SERVER_URL', 'https://github.com')
    monkeypatch.setenv('GITHUB_REPOSITORY', 'chrowe/log-heating-oil-price')
    monkeypatch.setenv('GITHUB_RUN_ID', '123')
    title, _, tag, click = build_failure_message()
    assert title == 'Heating oil scrape failed'
    assert tag == 'warning'
    assert click == 'https://github.com/chrowe/log-heating-oil-price/actions/runs/123'


def test_failure_message_outside_actions(monkeypatch):
    for name in ('GITHUB_SERVER_URL', 'GITHUB_REPOSITORY', 'GITHUB_RUN_ID'):
        monkeypatch.delenv(name, raising=False)
    _, body, _, click = build_failure_message()
    assert click is None
    assert 'Run script' in body


# Alerts (issue #5)

def prices(*pairs):
    return [(date.fromisoformat(d), p) for d, p in pairs]


def test_new_30_day_low_alerts_once():
    rows = prices(('2026-10-20', 4.20), ('2026-11-01', 4.60), ('2026-11-15', 4.50), ('2026-11-29', 4.40))
    alert = new_low(rows)
    # 4.20 on Oct 20 is outside the 30 days, so this is a 30-day low, and the
    # headline names the real span.
    assert alert['title'] == 'Lowest since Oct 20'
    assert alert['high']
    assert alert['line'] == 'Lowest since Oct 20, 2026 (5 weeks; alerts on a new 30-day low)'
    # The next day at the same price isn't a new low.
    assert new_low(rows + prices(('2026-11-30', 4.40))) is None


def test_new_low_ignores_prices_older_than_30_days():
    # 4.20 is 31 days before, so 4.40 is still the lowest in the window.
    rows = prices(('2026-10-30', 4.20), ('2026-11-15', 4.50), ('2026-11-30', 4.40))
    assert new_low(rows) is not None
    assert new_low(prices(('2026-11-30', 4.40))) is None


def test_target_crossing_is_high_priority_then_a_reminder():
    crossing = prices(('2026-11-28', 4.60), ('2026-11-29', 4.40))
    alert = under_target(crossing, 4.50)
    assert alert == {'title': 'Under your $4.50 target', 'line': 'Under your $4.50 target', 'high': True}
    staying = crossing + prices(('2026-11-30', 4.40))
    assert under_target(staying, 4.50)['high'] is False
    assert under_target(crossing, None) is None
    assert under_target(prices(('2026-11-29', 4.60)), 4.50) is None


def test_read_target():
    assert read_target('4.25') == 4.25
    assert read_target(None) is None
    assert read_target('') is None
    assert read_target('cheap') is None


def write_dealers(tmp_path, text):
    path = tmp_path / 'dealers.csv'
    path.write_text('date,zip,dealer,gallons,price\n' + text)
    return read_dealers(path)


def test_cheapest_dealer_change_names_both_dealers(tmp_path):
    by_zip = write_dealers(tmp_path, (
        '2026-11-28,05602,Irving Oil,300 gallons,4.402\n'
        '2026-11-28,05602,Energy Co-op of Vermont,125 gallons,4.7\n'
        '2026-11-30,05602,Irving Oil,300 gallons,4.50\n'
        '2026-11-30,05602,Energy Co-op of Vermont,125 gallons,4.45\n'
        '2026-11-30,05048,Irving Oil,300 gallons,4.50\n'))
    alert = dealer_changes(by_zip, date(2026, 11, 30))
    assert alert['title'] == 'Cheapest dealer changed'
    assert alert['line'] == ('05602: Energy Co-op of Vermont $4.450 for 125 gal is now cheapest '
                             '(was Irving Oil $4.402)')


def test_no_dealer_alert_when_cheapest_is_unchanged_or_tied(tmp_path):
    by_zip = write_dealers(tmp_path, (
        '2026-11-29,05602,Irving Oil,300 gallons,4.40\n'
        '2026-11-29,05602,Trono Fuels,300 gallons,4.90\n'
        '2026-11-30,05602,Irving Oil,300 gallons,4.40\n'
        '2026-11-30,05602,Trono Fuels,300 gallons,4.40\n'))
    assert dealer_changes(by_zip, date(2026, 11, 30)) is None
    # A dealer file without today's prices doesn't alert.
    assert dealer_changes(by_zip, date(2026, 12, 1)) is None


def test_normal_day_message_is_unchanged():
    rows = prices(('2026-11-01', 4.30), ('2026-11-29', 4.40), ('2026-11-30', 4.40))
    title, body, _ = build_message(rows)
    assert find_alerts(rows, {}, None) == []
    assert with_alerts(title, body, []) == (title, body, False)


def test_alert_leads_the_title_and_body():
    rows = prices(('2026-11-28', 4.60), ('2026-11-29', 4.40))
    title, body, _ = build_message(rows)
    alerts = find_alerts(rows, {}, 4.50)
    new_title, new_body, high = with_alerts(title, body, alerts)
    assert new_title.startswith('Lowest price on record: $4.400/gal')
    assert new_body.splitlines()[:2] == ['Lowest price on record (since Nov 28, 2026)', 'Under your $4.50 target']
    assert high


# Quiet days (issue #5)

def test_no_change_is_quiet():
    rows = prices(('2026-11-27', 4.40), ('2026-11-28', 4.40), ('2026-11-29', 4.40))
    assert is_quiet(rows)


def test_a_move_under_1_percent_is_quiet_and_1_percent_is_not():
    assert is_quiet(prices(('2026-11-28', 4.00), ('2026-11-29', 4.039)))
    assert not is_quiet(prices(('2026-11-28', 4.00), ('2026-11-29', 4.04)))
    assert not is_quiet(prices(('2026-11-28', 4.00), ('2026-11-29', 3.96)))


def test_small_moves_add_up_from_the_last_notified_day():
    # Each day moves 0.5%, so 11-29 is quiet but 11-30 is 1% below 11-28.
    rows = prices(('2026-11-28', 4.00), ('2026-11-29', 3.98), ('2026-11-30', 3.96))
    assert is_quiet(rows[:2])
    assert not is_quiet(rows)
    assert last_notified(rows) == (date(2026, 11, 28), 4.00)
    assert since_line(rows) == 'Since 2026-11-28: ▼ $0.040 (-1.0%)'


def test_no_since_line_when_the_day_before_was_notified():
    rows = prices(('2026-11-28', 4.00), ('2026-11-29', 4.10), ('2026-11-30', 4.20))
    assert since_line(rows) is None


def test_first_day_is_not_quiet():
    assert not is_quiet(prices(('2026-11-30', 4.40)))


def test_new_low_headline_names_months_and_years():
    rows = prices(('2026-07-15', 4.38), ('2026-11-20', 4.60), ('2026-12-02', 4.383))
    assert new_low(rows)['title'] == 'Lowest since Jul 15'
    assert '(5 months;' in new_low(rows)['line']
    rows = prices(('2024-03-01', 4.0), ('2026-11-20', 4.60), ('2026-12-02', 4.1))
    assert new_low(rows)['title'] == 'Lowest since Mar 1, 2024'
    assert '(2 years;' in new_low(rows)['line']


# Playwright fallback (issue #91)

from notify import build_failure_message, fallback_lines, fallback_note, with_fallback

FALLBACK_HEADER = 'date,zip,attempt,result,search_wait_s,total_s\n'


def fallback_files(tmp_path, attempts, source='playwright'):
    log = tmp_path / 'scrape_log.csv'
    log.write_text(f'date,source,detail\n2026-12-04,json,\n2026-12-05,{source},JSON: no prices for 05602\n')
    fb = tmp_path / 'fallback_log.csv'
    fb.write_text(FALLBACK_HEADER + attempts)
    return log, fb


def test_fallback_lines_show_times_and_the_old_limit(tmp_path):
    _, fb = fallback_files(tmp_path, '2026-12-05,05048,1,ok,6.2,14.4\n2026-12-05,05602,1,ok,2.0,8.0\n')
    assert fallback_lines(date(2026, 12, 5), fb) == [
        '05048: ok in 14 s (Search button 6 s, over the old 5 s limit)',
        '05602: ok in 8 s (Search button 2 s)',
    ]


def test_fallback_lines_show_retries(tmp_path):
    _, fb = fallback_files(tmp_path, '2026-12-05,05602,1,search timeout,,31.0\n'
                                     '2026-12-05,05602,2,ok,3.1,9.8\n')
    assert fallback_lines(date(2026, 12, 5), fb) == [
        '05602: try 1 search timeout after 31 s; try 2 ok in 10 s (Search button 3 s)',
    ]


def test_fallback_lines_only_count_the_last_run_of_the_day(tmp_path):
    _, fb = fallback_files(tmp_path, '2026-12-04,05048,1,ok,2.0,5.0\n'
                                     '2026-12-05,05048,1,search timeout,,31.0\n'
                                     '2026-12-05,05048,2,ok,3.0,9.0\n'
                                     '2026-12-05,05048,1,ok,4.0,7.0\n')
    assert fallback_lines(date(2026, 12, 5), fb) == ['05048: ok in 7 s (Search button 4 s)']


def test_fallback_day_stands_out(tmp_path):
    log, fb = fallback_files(tmp_path, '2026-12-05,05048,1,ok,6.2,14.4\n')
    day = date(2026, 12, 5)
    note = fallback_note(day, log)
    title, body, tags = with_fallback('Heating oil: $4.505/gal', '1 day: – $0.000 (+0.0%)',
                                      ['heavy_minus_sign'], note, fallback_lines(day, fb), False)
    assert title == 'Fallback scrape: $4.505/gal'
    assert tags == ['warning', 'heavy_minus_sign']
    assert body.splitlines() == [
        'Prices came from the Playwright fallback (JSON: no prices for 05602)',
        '05048: ok in 14 s (Search button 6 s, over the old 5 s limit)',
        '1 day: – $0.000 (+0.0%)',
    ]


def test_price_alert_keeps_the_title_on_a_fallback_day(tmp_path):
    log, fb = fallback_files(tmp_path, '2026-12-05,05048,1,ok,2.0,8.0\n')
    day = date(2026, 12, 5)
    title, _, tags = with_fallback('Lowest since Jul 15: $4.1/gal', 'x', ['chart_with_downwards_trend'],
                                   fallback_note(day, log), fallback_lines(day, fb), True)
    assert title == 'Lowest since Jul 15: $4.1/gal'
    assert tags[0] == 'warning'


def test_json_day_is_unchanged(tmp_path):
    log, fb = fallback_files(tmp_path, '', source='json')
    day = date(2026, 12, 5)
    assert with_fallback('Heating oil: $4.5/gal', 'x', ['t'], fallback_note(day, log),
                         fallback_lines(day, fb), False) == ('Heating oil: $4.5/gal', 'x', ['t'])


def test_failure_after_fallback_includes_the_attempts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    fallback_files(tmp_path, '2026-12-05,05602,1,search timeout,,31.0\n'
                             '2026-12-05,05602,2,search timeout,,30.9\n'
                             '2026-12-05,05602,3,search timeout,,31.2\n')
    _, body, _, _ = build_failure_message(date(2026, 12, 5))
    lines = body.splitlines()
    assert lines[1] == 'Prices came from the Playwright fallback (JSON: no prices for 05602)'
    assert lines[2].startswith('05602: try 1 search timeout after 31 s; try 2')
    # A failure on a later day doesn't repeat an old fallback.
    _, body, _, _ = build_failure_message(date(2026, 12, 6))
    assert len(body.splitlines()) == 1
