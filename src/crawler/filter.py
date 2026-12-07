
from dataclasses import replace


class NewsFilter:
    """根据新闻标题进行关键词筛选。"""

    def __init__(self, keywords):
        # 清理空关键词并去重
        self.keywords = list(dict.fromkeys(
            keyword.strip()
            for keyword in keywords
            if keyword and keyword.strip()
        ))

        if not self.keywords:
            raise ValueError("关键词不能为空。")

    def filter(self, news_items):
        """筛选标题包含任意指定关键词的新闻。"""

        results = []

        for item in news_items:
            matched_keywords = [
                keyword
                for keyword in self.keywords
                if keyword.casefold() in item.title.casefold()
            ]

            if matched_keywords:
                # 创建副本，保留原始新闻对象
                filtered_item = replace(
                    item,
                    keyword="、".join(matched_keywords)
                )

                results.append(filtered_item)

        return results
