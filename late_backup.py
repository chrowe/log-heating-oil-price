"""Should the backup scheduled run skip because GitHub started it late? (issue #87)

The Cloudflare Worker starts the daily scrape at 19:04 UTC, and run.yml's
`schedule` at 19:34 UTC is only a backup for it (issue #51). GitHub sometimes
starts that backup many hours late, even the next morning, when it no longer
backs anything up: it saved an early, unfinished price and notified at 4 AM.

Rule: skip when the run starts on a later Eastern date than the 19:34 UTC slot
it belongs to. GitHub never starts a scheduled run early, so that slot is the
most recent 19:34 UTC. Comparing Eastern dates keeps the cutoff at midnight
Eastern all year, whatever daylight saving does to the UTC offset.

run.yml runs this only for `schedule` runs; Worker and manual runs never skip.
Standard library only, so it runs with the runner's python3, before uv.

    python3 late_backup.py      # prints why, sets skip=true|false in $GITHUB_OUTPUT
"""
import os
import sys
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

SLOT = time(19, 34)  # keep in step with the cron in run.yml
EASTERN = ZoneInfo('America/New_York')


def slot_for(started):
    """The most recent 19:34 UTC at or before `started` (an aware datetime)."""
    started = started.astimezone(timezone.utc)
    slot = datetime.combine(started.date(), SLOT, tzinfo=timezone.utc)
    return slot if slot <= started else slot - timedelta(days=1)


def is_late(started):
    """True when `started` is on a later Eastern date than its slot."""
    slot = slot_for(started)
    return started.astimezone(EASTERN).date() > slot.astimezone(EASTERN).date()


def describe(started):
    slot = slot_for(started)
    late = started - slot
    hours, rest = divmod(int(late.total_seconds()) // 60, 60)
    fmt = '%a %b %-d %-I:%M %p %Z'
    when = (f"Backup for {slot.astimezone(EASTERN).strftime(fmt)} "
            f"started {started.astimezone(EASTERN).strftime(fmt)} ({hours} h {rest} min late)")
    if is_late(started):
        return f"{when}, on a later Eastern date, so it is skipped (issue #87)."
    return f"{when}, same Eastern date, so it scrapes as usual."


def main():
    started = datetime.now(timezone.utc)
    skip = is_late(started)
    print(f"::notice::{describe(started)}")
    output = os.environ.get('GITHUB_OUTPUT')
    if output:
        with open(output, 'a') as f:
            f.write(f"skip={'true' if skip else 'false'}\n")
    return 0


if __name__ == '__main__':
    sys.exit(main())
