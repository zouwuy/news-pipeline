from pathlib import Path
import pytest

from crawler.weibo_official_parser import OfficialWeiboHotParser

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "fixtures/ranking.html"


def test_official_snapshot_counts():
    result = OfficialWeiboHotParser().parse(SNAPSHOT.read_text(encoding="utf-8"))
    assert result["summary"]["html_rows"] == 53
    assert result["summary"]["ranked_items"] == 50
    assert result["summary"]["pinned_items"] == 1
    assert result["summary"]["unranked_items"] == 2
    assert result["summary"]["missing_ranks"] == []
    assert result["summary"]["missing_hot_counts"] == 0
    assert [x["rank"] for x in result["ranked"]] == list(range(1, 51))


def test_official_snapshot_known_values():
    result = OfficialWeiboHotParser().parse(SNAPSHOT.read_text(encoding="utf-8"))
    first = result["ranked"][0]
    assert first["title"] == "示例话题一"
    assert first["hot_count"] == 1035569
    assert first["label"] == "沸"
    assert result["ranked"][7]["category"] == "剧集"
    assert result["summary"]["page_server_time"] == "2026-11-18T15:40:39+08:00"
    assert len(result["special"]) == 3
    assert all(x["rank"] is None for x in result["special"])
    assert any(x["title"] == "示例推广位" for x in result["special"])


def test_missing_real_data_rejected():
    with pytest.raises(ValueError, match="没有找到"):
        OfficialWeiboHotParser().parse("<html><body>空页面</body></html>")


def test_title_and_category_extraction():
    html = '''<div id="pl_top_realtimehot"><table><tbody><tr>
    <td class="td-01">1</td><td class="td-02"><a href="/weibo?q=test">剧集话题</a><span>剧集 12345</span></td>
    <td class="td-03"><i>新</i></td></tr></tbody></table></div>'''
    r = OfficialWeiboHotParser().parse(html)["ranked"][0]
    assert r["hot_count"] == 12345
    assert r["category"] == "剧集"
    assert r["label"] == "新"
    assert r["url"] == "https://s.weibo.com/weibo?q=test"
