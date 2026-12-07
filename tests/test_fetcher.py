from unittest.mock import Mock, patch
import pytest
import requests
from crawler.fetcher import PageFetcher, FetchError, has_verification


def response(html=b'<html><title>OK</title></html>', url='https://news.baidu.com/'):
    obj=Mock()
    obj.content=html;obj.url=url;obj.headers={'Content-Type':'text/html;charset=utf-8'}
    obj.status_code=200;obj.raise_for_status.return_value=None
    return obj


def test_homepage_download_and_charset():
    fetcher=PageFetcher()
    with patch('crawler.fetcher.requests.Session') as ctor:
        ctor.return_value.get.return_value=response('<html>中文新闻</html>'.encode())
        assert '中文新闻' in fetcher.fetch_checked('https://news.baidu.com/')
        ctor.return_value.close.assert_called_once()


def test_non_html_and_redirect_rejected():
    fetcher=PageFetcher()
    with patch('crawler.fetcher.requests.Session') as ctor:
        ctor.return_value.get.return_value=response(url='https://passport.example/')
        with pytest.raises(FetchError,match='域名'):fetcher.fetch_checked('https://news.baidu.com/')
        ctor.return_value.get.return_value=response()
        ctor.return_value.get.return_value.headers={'Content-Type':'application/json'}
        with pytest.raises(FetchError,match='HTML'):fetcher.fetch_checked('https://news.baidu.com/')


def test_verification_rejected_even_when_http200():
    with patch('crawler.fetcher.requests.Session') as ctor:
        ctor.return_value.get.return_value=response('<title>百度安全验证</title>'.encode())
        with pytest.raises(FetchError,match='安全验证'):PageFetcher().fetch_checked('https://news.baidu.com/')


def test_network_error_returns_none():
    with patch('crawler.fetcher.requests.Session') as ctor:
        ctor.return_value.get.side_effect=requests.Timeout('timeout')
        assert PageFetcher().fetch('https://news.baidu.com/') is None


def test_unrelated_word_not_verification():
    assert not has_verification('<html><title>今日新闻</title><p>普通资讯页面</p></html>')
