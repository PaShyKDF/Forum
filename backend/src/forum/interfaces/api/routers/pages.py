"""Для поисковиков: готовые страницы тем и категорий, sitemap.xml и robots.txt."""

from html import escape
from pathlib import Path
import re
from textwrap import shorten

from fastapi import APIRouter, Depends, Response
from fastapi.responses import HTMLResponse, PlainTextResponse

from forum.config import configuration
from forum.domain import commands
from forum.domain.exceptions import DomainError
from forum.domain.schemas import PostItemResponse, TopicDetailResponse
from forum.domain.schemas.categories import CategoryTopicsResponse
from forum.service_layer.handlers.search import searchable_text
from forum.service_layer.messagebus import MessageBus, get_message_bus


router = APIRouter(prefix='/pages', tags=['pages'])

# Папка frontend примонтирована в контейнер API (docker-compose)
INDEX_HTML = Path('/src/frontend/index.html')
# Тот же текст — SITE_TITLE в frontend/src/main.js
SITE_TITLE = 'Диагностика кармы. Взгляд изнутри'
DESCRIPTION_LENGTH = 160
PUBLIC_PATHS = ('/', '/categories', '/active', '/rules', '/contact')
# /api целиком не закрываем: без него поисковик не покажет страницы.
# /api/auth/ — ссылка «Войти», она уводит в Keycloak.
PRIVATE_PATHS = (
    '/api/auth/',
    '/search',
    '/login',
    '/profile',
    '/participated',
    '/chats',
)
_BREAK_RE = re.compile(r'<br\s*/?>|\n', re.IGNORECASE)


def _site_url() -> str:
    return configuration.keycloak.frontend_url.rstrip('/')


def _post_lines(body: str) -> list[str]:
    """Строки сообщения без тегов; спойлеры закрыты."""
    # Переносы прячем в \x00: очистка тегов сжимает пробелы и \n
    text = searchable_text(_BREAK_RE.sub('\x00', body))
    return [line.strip() for line in text.split('\x00') if line.strip()]


def _post_html(post: PostItemResponse) -> str:
    text = '<br>'.join(escape(line) for line in _post_lines(post.body))
    return (
        '<article class="post"><div class="post__body">'
        f'<div><b>{escape(post.author.display_name)}</b></div>'
        f'<div class="post__text">{text}</div></div></article>'
    )


def _page_path(topic_id: int, page: int) -> str:
    return f'/topic/{topic_id}' + (f'?page={page}' if page > 1 else '')


def _fill_shell(
    shell: str,
    *,
    title: str,
    description: str,
    path: str,
    content: str,
) -> str:
    """Подставляет в index.html заголовок, описание, адрес и текст."""
    short = shorten(description, DESCRIPTION_LENGTH, placeholder='…')
    replacements = (
        (
            r'<title>[^<]*</title>',
            f'<title>{escape(title)} — {SITE_TITLE}</title>',
        ),
        (
            r'<meta name="description" content="[^"]*" />',
            f'<meta name="description" content="{escape(short)}" />'
            f'<link rel="canonical" href="{escape(_site_url() + path)}" />',
        ),
        (
            r'(?<=aria-live="polite">)',
            f'<div data-prerendered>{content}</div>',
        ),
    )
    for pattern, value in replacements:
        # Функция, а не строка: в тексте тем бывают \1 и \g
        shell, count = re.subn(pattern, lambda _: value, shell, count=1)
        if not count:
            raise ValueError(f'В index.html не найдено: {pattern}')
    return shell


def render_topic_page(shell: str, topic: TopicDetailResponse) -> str:
    """
    Вставляет в index.html заголовок, описание и сообщения темы.

    Текст видят поисковики и браузеры без скриптов: остальным его
    прячет main.css, а скрипты заменяют обычной страницей.

    Args:
        shell: содержимое frontend/index.html.
        topic: тема со страницей сообщений, видимая гостю.

    Returns:
        Готовый HTML.
    """
    posts = topic.posts
    page = posts.page
    description = topic.description or (
        ' '.join(_post_lines(posts.items[0].body)) if posts.items else ''
    )
    page_note = f' — страница {page}' if page > 1 else ''
    links = ''.join(
        f'<a href="{_page_path(topic.id, number)}">{label}</a> '
        for number, label, exists in (
            (page - 1, 'Предыдущая страница', page > 1),
            (page + 1, 'Следующая страница', page < posts.total_pages),
        )
        if exists
    )
    content = (
        '<div class="breadcrumbs"><a href="/">Форум</a><span>›</span>'
        f'<a href="/category/{topic.category.id}">'
        f'{escape(topic.category.title)}</a></div>'
        '<section class="topic-page">'
        '<div class="topic-page__head"><div>'
        f'<h1>{escape(topic.title)}</h1>'
        f'<p class="topic-page__description">'
        f'{escape(topic.description or "")}</p></div></div>'
        f'<div class="posts">{"".join(map(_post_html, posts.items))}</div>'
        f'{links}</section>'
    )
    return _fill_shell(
        shell,
        title=topic.title + page_note,
        description=description,
        path=_page_path(topic.id, page),
        content=content,
    )


def render_category_page(
    shell: str,
    category: CategoryTopicsResponse,
) -> str:
    """
    Вставляет в index.html название категории и ссылки на её темы.

    Args:
        shell: содержимое frontend/index.html.
        category: категория с темами, видимыми гостю.

    Returns:
        Готовый HTML.
    """
    description = f'Обсуждения в категории «{category.title}»'
    if category.topics:
        titles = ', '.join(topic.title for topic in category.topics)
        description += f': {titles}'
    topics = ''.join(
        '<article class="post"><div class="post__body">'
        f'<h2><a href="{_page_path(topic.id, 1)}">'
        f'{escape(topic.title)}</a></h2>'
        f'<div class="post__text">{escape(topic.description or "")}</div>'
        '</div></article>'
        for topic in category.topics
    )
    return _fill_shell(
        shell,
        title=category.title,
        description=description,
        path=f'/category/{category.id}',
        content=(
            '<div class="breadcrumbs"><a href="/">Форум</a><span>›</span>'
            '<a href="/categories">Категории</a></div>'
            '<section class="topic-page">'
            '<div class="topic-page__head">'
            f'<h1>{escape(category.title)}</h1></div>'
            f'<div class="posts">{topics}</div></section>'
        ),
    )


@router.api_route(
    '/topic/{topic_id}',
    methods=['GET', 'HEAD'],
    response_class=HTMLResponse,
    include_in_schema=False,
)
async def get_topic_page(
    topic_id: int,
    page: str = '1',
    message_bus: MessageBus = Depends(get_message_bus),
) -> HTMLResponse:
    """
    Страница темы такой, какой её видит гость.

    Скрытая и несуществующая тема дают одинаковый 404 с обычной
    оболочкой сайта: допущенным тему покажут скрипты.

    Args:
        topic_id: ID темы.
        page: номер страницы; мусор считается первой.
        message_bus: Depends MessageBus.

    Returns:
        HTMLResponse с кодом 200 или 404.
    """
    shell = INDEX_HTML.read_text(encoding='utf-8')
    headers = {'Cache-Control': 'no-store'}
    number = int(page) if re.fullmatch('[1-9][0-9]{0,8}', page) else 1
    try:
        topic = await message_bus.handle(
            commands.GetTopicByIdCommand(topic_id=topic_id, page=number),
        )
    except DomainError:
        return HTMLResponse(shell, status_code=404, headers=headers)
    if number > 1 and not topic.posts.items:
        return HTMLResponse(shell, status_code=404, headers=headers)
    return HTMLResponse(render_topic_page(shell, topic), headers=headers)


@router.api_route(
    '/category/{category_id}',
    methods=['GET', 'HEAD'],
    response_class=HTMLResponse,
    include_in_schema=False,
)
async def get_category_page(
    category_id: int,
    message_bus: MessageBus = Depends(get_message_bus),
) -> HTMLResponse:
    """
    Страница категории такой, какой её видит гость.

    Args:
        category_id: ID категории.
        message_bus: Depends MessageBus.

    Returns:
        HTMLResponse с кодом 200 или 404.
    """
    shell = INDEX_HTML.read_text(encoding='utf-8')
    headers = {'Cache-Control': 'no-store'}
    try:
        category = await message_bus.handle(
            commands.GetCategoryByIdCommand(category_id=category_id),
        )
    except DomainError:
        return HTMLResponse(shell, status_code=404, headers=headers)
    return HTMLResponse(render_category_page(shell, category), headers=headers)


@router.api_route(
    '/sitemap.xml',
    methods=['GET', 'HEAD'],
    include_in_schema=False,
)
async def get_sitemap(
    message_bus: MessageBus = Depends(get_message_bus),
) -> Response:
    """
    Карта сайта: общие страницы, категории и темы, видимые гостю.

    Args:
        message_bus: Depends MessageBus.

    Returns:
        XML по протоколу sitemaps.org.
    """
    topics = await message_bus.handle(commands.GetSitemapTopicsCommand())
    categories = sorted({category_id for _, category_id, _ in topics})
    entries = [
        *((path, None) for path in PUBLIC_PATHS),
        *((f'/category/{category_id}', None) for category_id in categories),
        *(
            (_page_path(topic_id, 1), changed_at)
            for topic_id, _, changed_at in topics
        ),
    ]
    urls = ''.join(
        f'<url><loc>{escape(_site_url() + path)}</loc>'
        + (f'<lastmod>{changed_at:%Y-%m-%dT%H:%M:%SZ}</lastmod>'
           if changed_at else '')
        + '</url>\n'
        for path, changed_at in entries
    )
    return Response(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{urls}</urlset>\n',
        media_type='application/xml',
    )


@router.api_route(
    '/robots.txt',
    methods=['GET', 'HEAD'],
    include_in_schema=False,
)
async def get_robots() -> PlainTextResponse:
    """Что поисковикам не обходить и где карта сайта."""
    rules = ''.join(f'Disallow: {path}\n' for path in PRIVATE_PATHS)
    return PlainTextResponse(
        f'User-agent: *\n{rules}\nSitemap: {_site_url()}/sitemap.xml\n',
    )
