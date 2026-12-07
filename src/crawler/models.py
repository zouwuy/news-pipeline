from dataclasses import asdict, dataclass


@dataclass
class NewsItem:
    """新闻数据模型。

    storage_location 保存本条记录对应的原始网页快照相对项目根目录的路径。
    """

    title: str
    url: str
    source: str
    crawl_time: str
    keyword: str = ""
    storage_location: str = ""
    source_page_url: str = ""

    def to_dict(self):
        """将新闻对象转换为可序列化字典。"""
        return asdict(self)
