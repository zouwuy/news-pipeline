from unittest.mock import Mock, patch

import pytest
import requests

from crawler.search_fetcher import (
    SearchFetcher,
    SearchFetchError
)


def test_search_request():
    """验证关键词参数、直连配置与HTML返回。"""

    response = Mock()
    response.url = "https://www.baidu.com/s?tn=news"
    response.status_code = 200
    response.headers = {
        "Content-Type": "text/html;charset=utf-8"
    }
    response.encoding = "utf-8"
    response.text = "<html><title>测试</title></html>"

    with patch(
        "crawler.search_fetcher.requests.Session"
    ) as session_factory:

        session = session_factory.return_value
        session.get.return_value = response

        fetcher = SearchFetcher()

        html, url = fetcher.fetch("无人机")

        assert fetcher.session.trust_env is False
        assert "测试" in html
        assert "www.baidu.com" in url

        params = session.get.call_args.kwargs["params"]

        assert params["wd"] == "无人机"
        assert params["tn"] == "news"

        fetcher.close()


def test_empty_keyword():
    """验证空关键词不能发起搜索。"""

    fetcher = SearchFetcher()

    try:
        with pytest.raises(ValueError):
            fetcher.fetch("   ")
    finally:
        fetcher.close()


def test_http_failure():
    """验证HTTP请求异常能被正确处理。"""

    fetcher = SearchFetcher()

    response = Mock()
    response.raise_for_status.side_effect = (
        requests.HTTPError("500 Server Error")
    )

    with patch.object(
        fetcher.session,
        "get",
        return_value=response
    ):
        with pytest.raises(SearchFetchError):
            fetcher.fetch("无人机")

    fetcher.close()

def test_search_pagination():
    """测试分页偏移参数。"""

    fetcher = SearchFetcher()

    response = Mock()
    response.url = "https://www.baidu.com/s"
    response.headers = {
        "Content-Type": "text/html;charset=utf-8"
    }
    response.encoding = "utf-8"
    response.text = "<html>测试页面</html>"

    try:
        with patch.object(
            fetcher.session,
            "get",
            return_value=response
        ) as mocked_get:

            fetcher.fetch("无人机", page=1)
            params1 = mocked_get.call_args.kwargs["params"]
            assert params1["pn"] == 0

            fetcher.fetch("无人机", page=2)
            params2 = mocked_get.call_args.kwargs["params"]
            assert params2["pn"] == 10

    finally:
        fetcher.close()


def test_invalid_page():
    """测试非法页码保护。"""

    fetcher = SearchFetcher()

    try:
        with pytest.raises(ValueError):
            fetcher.fetch("无人机", page=0)

        with pytest.raises(ValueError):
            fetcher.fetch("无人机", page=4)

    finally:
        fetcher.close()

def test_security_verification_page():
    """验证安全验证页面不能被当作正常搜索结果。"""

    fetcher = SearchFetcher()

    response = Mock()
    response.status_code = 200
    response.url = "https://www.baidu.com/s?tn=news"
    response.headers = {
        "Content-Type": "text/html; charset=utf-8"
    }
    response.encoding = "utf-8"

    # 模拟百度安全验证页面
    response.content = """
    <html>
        <head>
            <title>百度安全验证</title>
        </head>
        <body>
            网络异常，请完成验证
        </body>
    </html>
    """.encode("utf-8")

    try:
        with patch.object(
            fetcher.session,
            "get",
            return_value=response
        ):
            with pytest.raises(
                SearchFetchError,
                match="安全验证"
            ):
                fetcher.fetch("无人机")
    finally:
        fetcher.close()


def test_search_redirect_and_bad_mime():
    fetcher=SearchFetcher()
    response=Mock()
    response.url='https://passport.weibo.com/visitor'
    response.headers={'Content-Type':'text/html'}
    response.content=b'<html>Login</html>'
    response.raise_for_status.return_value=None
    try:
        with patch.object(fetcher.session,'get',return_value=response):
            with pytest.raises(SearchFetchError,match='跳转'):
                fetcher.fetch('无人机')
        response.headers={'Content-Type':'application/json'}
        with patch.object(fetcher.session,'get',return_value=response):
            with pytest.raises(SearchFetchError,match='HTML'):
                fetcher.fetch('无人机')
    finally:
        fetcher.close()
