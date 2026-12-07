import csv
import json
from pathlib import Path
from shutil import copytree

from demo import export


def test_offline_export_round_trip(tmp_path):
    copytree(Path(__file__).resolve().parents[1] / 'fixtures', tmp_path / 'fixtures')
    assert export(tmp_path) == {'home': 16, 'search': 10}
    for name in ('home', 'search'):
        folder = tmp_path / 'data' / 'processed' / 'demo' / name
        records = json.loads(next(folder.glob('*.json')).read_text(encoding='utf8'))
        with next(folder.glob('*.csv')).open(encoding='utf-8-sig', newline='') as f:
            assert list(csv.DictReader(f)) == records
        assert len({r['url'] for r in records}) == len(records)
        assert all((tmp_path / r['storage_location']).is_file() for r in records)
