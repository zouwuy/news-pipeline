"""可重复的广度优先二级抓取功能演示，不请求任何外部网页。"""
import json
from pathlib import Path
from crawler.depth_crawler import DepthCrawler


def main():
    root=Path(__file__).resolve().parent.parent
    raw=root/'fixtures'/'depth'
    docs={
        'https://demo.example/start': raw/'page_1.html',
        'https://demo.example/article': raw/'page_2.html',
        'https://demo.example/detail': raw/'page_3.html',
    }
    def fetch(url):
        return docs[url].read_text(encoding='utf-8')
    crawler=DepthCrawler('https://demo.example/start', fetch,
                         max_depth=2,max_urls=3,
                         link_selector='main a[href], article a[href]')
    pages=crawler.crawl()
    records=[]
    for page in pages:
        path=docs[page.url]
        records.append({
            'url':page.url,'parent_url':page.parent_url,'depth':page.depth,
            'title':page.title,'keyword':'无人机','crawl_time':page.crawl_time,
            'storage_location':path.relative_to(root).as_posix(),
            'source_page_url':page.parent_url or page.url,
            'data_type':'offline_mock',
        })
    output=root/'data'/'processed'/'depth2_demo'/'generic_depth2_records.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    print('处理页面：',len(pages),'深度序列：',[p.depth for p in pages])
    print('结构化输出：', output)
    return 0 if any(p.depth == 2 for p in pages) else 1

if __name__=='__main__':
    raise SystemExit(main())
