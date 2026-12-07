# News Pipeline · 多源新闻采集与数据校验

[![Offline tests](https://github.com/zouwuy/news-pipeline/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/zouwuy/news-pipeline/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-66-success)
![Core coverage](https://img.shields.io/badge/Core%20coverage-94%25-brightgreen)

网页改版、返回验证页面和真正的空结果，都可能表现为“没有新闻”。这个项目把获取、解析、去重和导出拆开，保留每条结果对应的 HTML 路径，方便在断网时复现问题。

**66 项测试通过 · 核心包行覆盖率 94%**　｜　[首页样例](fixtures/home.html) · [导出一致性测试](tests/test_demo.py) · [数据溯源检查](tools/audit_data.py)

## 先试离线演示

使用 Python 3.11 或 3.12，在仓库根目录执行。安装依赖后，以下演示无需联网、登录或安装浏览器。

```bash
python -m pip install -r requirements-dev.txt
python src/demo.py
python src/app.py depth-offline
python src/app.py hot-offline
python tools/audit_data.py
python -m pytest -q --cov=crawler
```

| 单次演示 | 预期结果 |
|---|---|
| 首页与搜索页 | 首页 17 个候选链接去重后剩 16 条，搜索页 10 条，输出 JSON 和 CSV |
| 同域广度优先遍历 | 访问 3 页，深度依次为 0、1、2 |
| 榜单解析 | 50 条排名记录、1 条置顶、2 条其他记录 |
| 数据溯源 | 全新目录依次运行上述演示后共 82 条记录，问题列表为空。重复运行会保留历史输出 |

打开 `data/processed/demo/home/`，对照 JSON、CSV 和 [原始样例](fixtures/home.html)。第一条链接含跟踪参数，最后一条指向同一地址。解析器清理参数后只保留第一次出现的记录。所有示例为合成数据，不代表真实新闻、排名或热度。

## 值得看的三个测试

- [浏览器流程](tests/test_official_browser_pipeline.py) 用模拟浏览器检查缺失排名、异常页面和错误来源，避免把不完整的榜单当成成功结果。
- [遍历边界](tests/test_live_depth_bfs.py) 通过替换下载函数验证同域限制、访问上限和失败处理。
- [数据追溯](tests/test_data_traceability.py) 先验证导出结果都能回到源文件，再删除临时样例，检查审计程序能否发现断开的路径。

运行 `python tools/offline_benchmark.py` 分别解析首页和搜索页各 20 次，结果在 `evidence/offline_benchmark.csv`。计时不含网络请求。覆盖率仅统计 [src/crawler](src/crawler/)，本地 Python 3.12 复测覆盖 403 / 430 条可执行语句。

## 可选的在线入口

`python src/app.py --help` 查看百度新闻首页、关键词搜索、分页及筛选选项。微博榜单在线模式需另装 `python -m pip install playwright` 和 Google Chrome。仅在站点允许的范围内低频使用，遇到访问限制请停止。页面结构和网络环境会影响在线结果，离线测试不保证在线服务可用。

由个人课程实践整理。真实网页、浏览器会话和采集结果不随仓库分发。运行产生的 data、evidence 目录默认由 Git 忽略。
