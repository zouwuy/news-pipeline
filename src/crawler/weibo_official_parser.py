"""对用户通过浏览器正常保存的微博官方热搜HTML进行离线解析。

不发送网络请求，不处理登录、Cookie或访问限制。
"""
from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup


OFFICIAL_HOT_URL = "https://s.weibo.com/top/summary"
BEIJING_TZ = timezone(timedelta(hours=8))


class OfficialWeiboHotParser:
    """解析微博热搜普通榜单、置顶及非排名插入项。"""

    def parse(self, html: str, storage_location: str = "", acquisition_method: str = "manual_browser_save_offline_parse", crawl_time: str | None = None) -> dict:
        soup = BeautifulSoup(html or "", "lxml")
        section = soup.select_one("#pl_top_realtimehot")
        if section is None:
            raise ValueError("没有找到微博官方热搜榜容器 #pl_top_realtimehot")

        rows = section.select("table tbody tr")
        if not rows:
            raise ValueError("榜单HTML没有找到行数据，可能只保存了页面框架")

        server_time = None
        server_time_match = re.search(
            r"\$CONFIG\s*\[\s*['\"]servertime['\"]\s*\]\s*=\s*(\d{10})",
            html or ""
        )
        if server_time_match:
            server_time = datetime.fromtimestamp(
                int(server_time_match.group(1)), BEIJING_TZ
            ).isoformat(timespec="seconds")
        parsed_at = datetime.now().astimezone().isoformat(timespec="seconds")

        ranked, special = [], []
        for position, row in enumerate(rows, 1):
            rank_cell = row.select_one("td.td-01")
            title_cell = row.select_one("td.td-02")
            anchor = title_cell.select_one("a") if title_cell else None
            if rank_cell is None or anchor is None:
                raise ValueError(f"第{position}行缺少必需的排名或标题节点")

            rank_text = rank_cell.get_text(" ", strip=True)
            title = anchor.get_text(" ", strip=True)
            if not title:
                raise ValueError(f"第{position}行热搜标题为空")

            hot_text_node = title_cell.select_one("span")
            hot_text = hot_text_node.get_text(" ", strip=True) if hot_text_node else ""
            label_cell = row.select_one("td.td-03")
            label = label_cell.get_text(" ", strip=True) if label_cell else ""

            # 热度格式包括纯数字，也可能是“剧集 583105”等类别+数字。
            count_match = re.fullmatch(r"\s*(.*?)\s*(\d+)\s*", hot_text)
            hot_count = int(count_match.group(2)) if count_match else None
            category = count_match.group(1).strip() if count_match else ""

            is_ranked = rank_text.isdecimal() and int(rank_text) > 0
            is_pinned = bool(rank_cell.select_one(".icon-top"))
            if is_ranked:
                record_type = "ranked"
            elif is_pinned:
                record_type = "pinned"
            else:
                record_type = "promoted_or_unranked"

            # 部分推荐项 href="javascript:void(0)"，有效目标在 href_to。
            href = anchor.get("href_to") or anchor.get("href", "")
            if not href or href.startswith(("javascript:", "data:")):
                url = ""
            else:
                url = urljoin(OFFICIAL_HOT_URL, href)
                parsed = urlsplit(url)
                if parsed.scheme not in ("http", "https") or parsed.hostname != "s.weibo.com":
                    url = ""

            record = {
                "rank": int(rank_text) if is_ranked else None,
                "record_type": record_type,
                "title": title,
                "keyword": title,
                "hot_count": hot_count,
                "hot_raw": hot_text,
                "category": category,
                "label": label,
                "url": url,
                "source_platform": "weibo",
                "data_provider": "s.weibo.com",
                "source_page_url": OFFICIAL_HOT_URL,
                "acquisition_method": acquisition_method,
                "crawl_time": crawl_time or parsed_at,
                "page_server_time": server_time,
                "parsed_at": parsed_at,
                "storage_location": storage_location,
                "html_row_index": position,
            }
            (ranked if is_ranked else special).append(record)

        ranks = [x["rank"] for x in ranked]
        if len(ranks) != len(set(ranks)):
            raise ValueError("普通榜单中出现重复排名，不能可靠地保存")
        ranked.sort(key=lambda x: x["rank"])
        missing_ranks = sorted(set(range(1, max(ranks, default=0) + 1)) - set(ranks))
        return {
            "summary": {
                "html_rows": len(rows),
                "ranked_items": len(ranked),
                "pinned_items": sum(x["record_type"] == "pinned" for x in special),
                "unranked_items": sum(x["record_type"] == "promoted_or_unranked" for x in special),
                "missing_ranks": missing_ranks,
                "missing_hot_counts": sum(x["hot_count"] is None for x in ranked),
                "page_server_time": server_time,
                "source_page_url": OFFICIAL_HOT_URL,
                "acquisition_method": acquisition_method,
                "crawl_time": crawl_time or parsed_at,
            },
            "ranked": ranked,
            "special": special,
        }
