"""HTML темы для поисковиков: заголовок, текст, экранирование, 404."""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from xml.etree import ElementTree

import pytest

from forum.domain.exceptions import EntityNotFoundError
from forum.interfaces.api.routers import pages


SHELL = (
    '<title>Сайт</title><meta name="description" content="Общее" />'
    '<main id="app" aria-live="polite"></main>'
)


def _topic(*, body='Привет', title='Тема', description=None, page=1):
    return SimpleNamespace(
        id=7, title=title, description=description,
        category=SimpleNamespace(id=3, title='К'),
        posts=SimpleNamespace(
            page=page, total_pages=3,
            items=[SimpleNamespace(
                body=body, author=SimpleNamespace(display_name='Анна'),
            )],
        ),
    )


def test_page_has_title_description_text_and_links():
    page = pages.render_topic_page(
        SHELL, _topic(body='Раз<br>два &amp; <b>три</b>', page=2),
    )
    assert f'<title>Тема — страница 2 — {pages.SITE_TITLE}</title>' in page
    assert 'content="Раз два &amp; три"' in page
    assert 'Раз<br>два &amp; три' in page
    assert 'aria-live="polite"><div data-prerendered>' in page
    assert '/topic/7?page=2" />' in page
    assert 'href="/topic/7"' in page
    assert 'href="/topic/7?page=3"' in page


def test_category_page_lists_topics_escaped():
    page = pages.render_category_page(SHELL, SimpleNamespace(
        id=3, title='Быт & "дом"',
        topics=[
            SimpleNamespace(id=7, title='<b>Йога</b>', description='<i>'),
            SimpleNamespace(id=8, title='Сон', description=None),
        ],
    ))
    assert (
        f'<title>Быт &amp; &quot;дом&quot; — {pages.SITE_TITLE}</title>'
        in page
    )
    assert '/category/3" />' in page
    assert '<a href="/topic/7">&lt;b&gt;Йога&lt;/b&gt;</a>' in page
    assert '<a href="/topic/8">Сон</a>' in page
    assert '<b>' not in page and '<i>' not in page


def test_page_escapes_html_and_hides_spoilers():
    page = pages.render_topic_page(
        SHELL,
        _topic(
            title=r'</title><script>x</script> \1',
            description='"><script>y</script>',
            body='&lt;script&gt;z <span class="spoiler">убийца<br>он</span>',
        ),
    )
    assert '<script>' not in page
    assert r'\1' in page
    assert 'убийца' not in page
    assert '[спойлер]' in page


@pytest.mark.asyncio
async def test_unavailable_topic_is_404_with_plain_shell(
    tmp_path, monkeypatch,
):
    index = tmp_path / 'index.html'
    index.write_text(SHELL, encoding='utf-8')
    monkeypatch.setattr(pages, 'INDEX_HTML', index)
    bus = AsyncMock()
    bus.handle.side_effect = EntityNotFoundError('Topic', 7)
    response = await pages.get_topic_page(7, '1', bus)
    assert response.status_code == 404
    assert response.body.decode() == SHELL
    # тема всегда запрашивается от имени гостя
    command = bus.handle.await_args.args[0]
    assert command.current_user_uid is None
    assert command.is_admin is False


@pytest.mark.asyncio
async def test_sitemap_lists_topics_and_their_categories():
    bus = AsyncMock()
    bus.handle.return_value = [
        (7, 3, datetime(2026, 12, 26, 9, 5, 1)),
        (8, 3, datetime(2026, 12, 25)),
    ]
    response = await pages.get_sitemap(bus)
    root = ElementTree.fromstring(response.body)
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    urls = {
        url.findtext(f'{ns}loc').removeprefix(pages._site_url()):
            url.findtext(f'{ns}lastmod')
        for url in root
    }
    assert urls['/topic/7'] == '2026-12-26T09:05:01Z'
    assert urls['/category/3'] is None
    assert len(root) == len(urls) == len(pages.PUBLIC_PATHS) + 3


@pytest.mark.asyncio
async def test_robots_keeps_api_open_for_rendering():
    text = (await pages.get_robots()).body.decode()
    assert 'Disallow: /api/auth/\n' in text
    assert 'Disallow: /api/\n' not in text
    assert text.endswith('/sitemap.xml\n')
