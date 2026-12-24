"""Путь возврата после входа: только страницы сайта."""

import pytest

from forum.service_layer.auth_cookies import sanitize_post_login_next


@pytest.mark.parametrize(
    ('raw', 'expected'),
    [
        ('/', '/'),
        ('/topic/1?page=2', '/topic/1?page=2'),
        ('#/topic/1', '/topic/1'),
        ('/#/topic/1', '/topic/1'),
        ('/login?next=1', '/'),
        ('', None),
        (None, None),
        ('//evil.com', None),
        ('/#//evil.com', None),
        ('/\\evil.com', None),
        ('https://evil.com', None),
        ('/api/logout', None),
        ('/x\r\nSet-Cookie: a=b', None),
    ],
)
def test_sanitize_post_login_next(raw, expected):
    assert sanitize_post_login_next(raw) == expected
