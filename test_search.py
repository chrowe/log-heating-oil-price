from datetime import date, datetime, timezone

from search import local_today


def test_local_today_after_midnight_utc():
    # A late run on the evening of Nov 26 in Vermont (#14)
    now = datetime(2026, 11, 27, 1, 7, tzinfo=timezone.utc)
    assert local_today(now) == date(2026, 11, 26)


def test_local_today_after_midnight_utc_in_summer():
    # EDT is UTC-4
    now = datetime(2026, 7, 2, 3, 30, tzinfo=timezone.utc)
    assert local_today(now) == date(2026, 7, 1)


def test_local_today_same_day():
    now = datetime(2026, 11, 27, 19, 4, tzinfo=timezone.utc)
    assert local_today(now) == date(2026, 11, 27)


# One set of rows per day (#15)

from search import save_dealer_rows, save_irving_price


def write(path, lines):
    path.write_bytes(''.join(l + '\r\n' for l in lines).encode())


def lines(path):
    return path.read_bytes().decode().split('\r\n')[:-1]


def test_second_run_same_day_replaces_irving_price(tmp_path):
    csv = tmp_path / 'irving.csv'
    write(csv, ['date,price', '2026-11-25,4.6481', '2026-11-27,4.3965'])
    save_irving_price('2026-11-27', 4.402, path=csv)
    assert lines(csv) == ['date,price', '2026-11-25,4.6481', '2026-11-27,4.402']


def test_second_run_same_day_replaces_dealer_rows(tmp_path):
    csv = tmp_path / 'dealers.csv'
    write(csv, [
        'date,zip,dealer,gallons,price',
        '2026-11-27,05048,Irving Oil,300 gallons,4.3965',
        '2026-11-27,05602,Irving Oil,300 gallons,4.3965',
        '2026-11-27,05602,Gone Fuels,300 gallons,4.9',
    ])
    save_dealer_rows([['2026-11-27', '05602', 'Irving Oil', '300 gallons', 4.402]],
                     '2026-11-27', '05602', path=csv)
    assert lines(csv) == [
        'date,zip,dealer,gallons,price',
        '2026-11-27,05048,Irving Oil,300 gallons,4.3965',  # other zip untouched
        '2026-11-27,05602,Irving Oil,300 gallons,4.402',
    ]


def test_old_duplicates_cleaned_up_last_written_wins(tmp_path):
    # The data on main on 2026-11-28: a duplicate Nov 27 and a Nov 28 row that
    # the old UTC code wrote on the evening of Nov 27 (#14).
    csv = tmp_path / 'irving.csv'
    write(csv, ['date,price', '2022-08-29,4.0040', '2022-08-29,4.4693', '2026-11-25,4.6481',
                '2026-11-27,4.3965', '2026-11-28,4.402', '2026-11-27,4.402'])
    save_irving_price('2026-11-28', 4.41, path=csv)
    assert lines(csv) == ['date,price', '2022-08-29,4.4693', '2026-11-25,4.6481',
                          '2026-11-27,4.402', '2026-11-28,4.41']


# Prices with stray characters (#6)

from search import parse_price, parse_pricing_row, rows_for_zip


def test_parse_price_with_nbsp():
    assert parse_price('3.3746&nbsp;') == 3.3746


def test_parse_price_with_dollar_sign():
    assert parse_price('$3.37') == 3.37


def test_parse_price_with_spaces_and_real_nbsp():
    assert parse_price(' 3.37 ') == 3.37


def test_parse_price_plain_number_from_json():
    assert parse_price(4.3965) == 4.3965


def test_parse_price_no_number():
    assert parse_price('Contact Bournes') is None
    assert parse_price(None) is None


def dealer(price):
    return {'name': 'Irving Oil ', 'fuel_data': [{
        'zip_codes_serviced': ['05048'],
        'prices': [{'fuel_type_label': 'Oil', 'gallons': '150-299 ', 'vheat_price': price}],
    }]}


def test_rows_for_zip_keeps_price_with_nbsp():
    assert rows_for_zip([dealer('3.3746&nbsp;')], '05048') == [
        ['05048', 'Irving Oil', '150-299', 3.3746]]


def test_rows_for_zip_skips_contact_dealer():
    assert rows_for_zip([dealer('Contact Bournes')], '05048') == []


# Playwright pricing rows (#16)

def test_pricing_row_skips_merged_cell_keeps_normal_row():
    rows = [['Call for price'], ['Oil', '150-299', '3.37']]
    assert [r for r in map(parse_pricing_row, rows) if r] == [('150-299', 3.37)]


def test_pricing_row_reads_price_with_stray_characters():
    assert parse_pricing_row(['Oil ', ' 300+ ', '$3.3746&nbsp;']) == ('300+', 3.3746)


def test_pricing_row_skips_other_fuels_and_no_price():
    assert parse_pricing_row(['Kerosene', '150-299', '4.10']) is None
    assert parse_pricing_row(['Oil', '150-299', 'Contact Bournes']) is None


# Playwright attempt log (#91)

from search import attempt_result, log_fallback, next_attempt


def test_attempt_result():
    assert attempt_result(None, {'loaded': 1, 'search_wait': 3}) == 'ok'
    # Page loaded but the Search button never got ready: the #48 timeout.
    assert attempt_result(AssertionError('Locator expected...\nmore'), {'loaded': 1}) == 'search timeout'
    # Failed before the page loaded, or after the Search button: the error's first line.
    assert attempt_result(TimeoutError('net::ERR_TIMED_OUT\nCall log'), {}) == 'net::ERR_TIMED_OUT'
    assert attempt_result(AssertionError('Irving Oil not listed'),
                          {'loaded': 1, 'search_wait': 3}) == 'Irving Oil not listed'


def test_rerun_is_logged_as_the_next_attempt(tmp_path):
    log = tmp_path / 'fallback_log.csv'
    first, second = next_attempt('99999'), next_attempt('99999')
    assert (first, second) == (1, 2)
    log_fallback('2026-12-05', '99999', first, 'search timeout', None, 31.234, path=log)
    log_fallback('2026-12-05', '99999', second, 'ok', 6.04, 12.0, path=log)
    assert log.read_text().splitlines() == [
        'date,zip,attempt,result,search_wait_s,total_s',
        '2026-12-05,99999,1,search timeout,,31.2',
        '2026-12-05,99999,2,ok,6.0,12.0',
    ]
