import io
import json
import zipfile
from datetime import date

import pytest

from eia import check, parse_series, read_bulk, write_csv


def line(series_id, data):
    return json.dumps({'series_id': series_id, 'name': 'x', 'data': data}) + '\n'


BULK = (
    line('PET.RWTC.D', [['20261123', 60.1]])
    + line('PET.W_EPD2F_PRS_SVT_DPG.W', [['20261123', 5.62], ['20261116', 'NA'], ['20261109', 5.701]])
    + line('PET.W_EPD2F_PRS_R1X_DPG.W', [['20261123', 5.41]])
)


def test_parse_series_keeps_the_two_series_and_skips_missing_weeks():
    rows = parse_series(BULK.splitlines(keepends=True))
    assert rows == [
        (date(2026, 11, 9), 'Vermont', 5.701),
        (date(2026, 11, 23), 'New England', 5.41),
        (date(2026, 11, 23), 'Vermont', 5.62),
    ]


def test_parse_series_reads_bytes_from_the_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('PET.txt', BULK)
    buf.seek(0)
    assert len(parse_series(read_bulk(buf))) == 3


def test_parse_series_fails_if_a_series_is_missing():
    with pytest.raises(ValueError, match='R1X'):
        parse_series(line('PET.W_EPD2F_PRS_SVT_DPG.W', [['20261123', 5.62]]).splitlines())


def test_check_refuses_too_few_or_odd_prices():
    with pytest.raises(ValueError, match='Only'):
        check([(date(2026, 11, 23), 'Vermont', 5.62)])
    rows = [(date(2026, 1, 1), 'Vermont', 5.0)] * 100
    check(rows)
    with pytest.raises(ValueError, match='outside'):
        check(rows + [(date(2026, 1, 1), 'Vermont', 56.2)])
    # 1990s prices under $1 are fine.
    check(rows + [(date(1991, 10, 7), 'Vermont', 0.933)])


def test_write_csv(tmp_path):
    path = tmp_path / 'eia.csv'
    write_csv([(date(2026, 11, 23), 'Vermont', 5.62)], path)
    assert path.read_text() == 'date,area,price\n2026-11-23,Vermont,5.620\n'
