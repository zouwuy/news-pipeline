from crawler.url_manager import URLManager


def test_url_queue_order():
    """测试先进先出顺序。"""

    manager = URLManager(
        "https://example.com/start"
    )

    manager.add("/news1", depth=1)
    manager.add("/news2", depth=1)

    assert manager.next_task().depth == 0

    assert manager.next_task().url == (
        "https://example.com/news1"
    )

    assert manager.next_task().url == (
        "https://example.com/news2"
    )


def test_url_duplicate_removal():
    """测试相同URL及锚点去重。"""

    manager = URLManager(
        "https://example.com/start"
    )

    assert manager.add("/article#part1", 1)

    assert not manager.add("/article#part2", 1)

    assert len(manager.seen) == 2


def test_max_depth():
    """测试最大抓取深度。"""

    manager = URLManager(
        "https://example.com/start",
        max_depth=2
    )

    assert manager.add("/article", 1)

    assert manager.add("/detail", 2)

    assert not manager.add("/deeper", 3)


def test_invalid_and_external_urls():
    """测试无效协议与外部域名过滤。"""

    manager = URLManager(
        "https://example.com/start"
    )

    assert not manager.add(
        "javascript:void(0)", 1
    )

    assert not manager.add(
        "mailto:test@example.com", 1
    )

    assert not manager.add(
        "https://other.example/news", 1
    )


def test_max_urls():
    """测试最大URL数量限制。"""

    manager = URLManager(
        "https://example.com/start",
        max_urls=2
    )

    assert manager.add("/article", 1)

    assert not manager.add("/another", 1)

    assert len(manager.seen) == 2
