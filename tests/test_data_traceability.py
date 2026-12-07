from pathlib import Path
import sys
from crawler.weibo_official_parser import OfficialWeiboHotParser
from crawler.weibo_official_storage import save_official_result

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from audit_data import audit


def test_all_saved_json_paths_exist(tmp_path):
    source = tmp_path / 'ranking.html'
    source.write_bytes((ROOT / 'fixtures/ranking.html').read_bytes())
    parsed = OfficialWeiboHotParser().parse(source.read_text('utf8'), storage_location=source.name)
    save_official_result(tmp_path, parsed, 'sample')
    result = audit(tmp_path)
    assert not result['issues'], result['issues']
    assert result['records'] == 53
    source.unlink()
    assert audit(tmp_path)['issues']
