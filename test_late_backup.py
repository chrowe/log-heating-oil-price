from datetime import datetime, timezone

from late_backup import describe, is_late, slot_for


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


def test_on_time_backup_runs():
    assert not is_late(utc(2026, 12, 7, 19, 40))


def test_a_few_hours_late_same_evening_runs():
    # 03:59 UTC Dec 8 is 10:59 PM EST Dec 7.
    assert not is_late(utc(2026, 12, 8, 3, 59))


def test_just_past_midnight_eastern_is_skipped():
    # 05:00 UTC Dec 8 is 12:00 AM EST Dec 8.
    assert is_late(utc(2026, 12, 8, 5, 0))


def test_dec_1_run_at_4am_is_skipped():
    # https://github.com/chrowe/log-heating-oil-price/actions/runs/46612577871
    started = utc(2026, 12, 1, 9, 2)
    assert slot_for(started) == utc(2026, 11, 30, 19, 34)
    assert is_late(started)


def test_dec_2_run_at_1044am_is_skipped():
    # https://github.com/chrowe/log-heating-oil-price/actions/runs/46918178419
    started = utc(2026, 12, 2, 15, 44)
    assert slot_for(started) == utc(2026, 12, 1, 19, 34)
    assert is_late(started)


def test_summer_cutoff_is_midnight_eastern_too():
    # EDT is UTC-4: 03:59 UTC is 11:59 PM, 04:00 UTC is midnight.
    assert not is_late(utc(2026, 7, 2, 3, 59))
    assert is_late(utc(2026, 7, 2, 4, 0))


def test_slot_is_the_same_day_after_1934_utc():
    assert slot_for(utc(2026, 12, 7, 19, 34)) == utc(2026, 12, 7, 19, 34)
    assert slot_for(utc(2026, 12, 7, 23, 0)) == utc(2026, 12, 7, 19, 34)


def test_describe_says_why():
    assert describe(utc(2026, 12, 2, 15, 44)) == (
        'Backup for Tue Dec 1 2:34 PM EST started Wed Dec 2 10:44 AM EST '
        '(20 h 10 min late), on a later Eastern date, so it is skipped (issue #87).')
    assert describe(utc(2026, 12, 7, 19, 40)).endswith('same Eastern date, so it scrapes as usual.')
