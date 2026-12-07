"""不产生联网请求的解析性能重复测试，数据作为另一个明确指标。"""
import csv
import statistics
from pathlib import Path
from time import perf_counter
from datetime import datetime
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'src'))
from crawler.parser import NewsParser
from crawler.search_parser import SearchParser


def main():
    snapshots=[
        (ROOT/'fixtures'/'home.html',NewsParser('https://news.baidu.com/'),'home'),
        (ROOT/'fixtures'/'search.html',SearchParser(),'search'),
    ]
    out=ROOT/'evidence'/'offline_benchmark.csv';out.parent.mkdir(parents=True,exist_ok=True)
    rows=[]
    for path,parser,kind in snapshots:
        if not path.exists():
            print('缺少快照',path);return 1
        html=path.read_text('utf8')
        timings=[];count=None
        for _ in range(20):
            s=perf_counter()
            if kind=='home': items=parser.parse(html)
            else:items=parser.parse(html,keyword='无人机')
            timings.append((perf_counter()-s)*1000);count=len(items)
        rows.append({'type':kind,'snapshot':path.relative_to(ROOT).as_posix(),
           'iterations':20,'item_count':count,'mean_ms':round(statistics.mean(timings),3),
           'median_ms':round(statistics.median(timings),3),'min_ms':round(min(timings),3),
           'max_ms':round(max(timings),3),'measured_at':datetime.now().astimezone().isoformat(timespec='seconds')})
    with out.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print('离线解析基准（不含网络请求）：')
    for row in rows: print(row)
    print('保存到',out)
    return 0

if __name__=='__main__':
    raise SystemExit(main())
