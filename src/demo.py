"""Parse local fixtures and export the same schema used by the network client."""
from pathlib import Path

from crawler.parser import NewsParser
from crawler.search_parser import SearchParser
from crawler.storage import NewsStorage


def export(root: Path) -> dict[str, int]:
    counts = {}
    for name, parser in [('home', NewsParser('https://news.baidu.com/')),
                         ('search', SearchParser())]:
        source = Path('fixtures') / f'{name}.html'
        html = (root / source).read_text(encoding='utf-8')
        rows = parser.parse(html, keyword='无人机' if name == 'search' else '',
                            storage_location=source.as_posix(),
                            source_page_url=f'https://example.org/{name}')
        NewsStorage(root / 'data' / 'processed' / 'demo' / name).save(rows)
        counts[name] = len(rows)
    return counts


if __name__ == '__main__':
    counts = export(Path(__file__).resolve().parents[1])
    print(f"合成样例 | 首页 {counts['home']} 条 | 搜索 {counts['search']} 条")
    print('JSON / CSV → data/processed/demo/')
