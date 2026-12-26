"""Handler поиска по форуму."""

import html
import re

from general.logger import log

from forum.adapters.repositories.search import (
    MARK_START,
    MARK_STOP,
)
from forum.domain import commands
from forum.domain.schemas.categories import TopicSummaryResponse
from forum.domain.schemas.search import (
    FoundPostResponse,
    SearchResponse,
)
from forum.domain.schemas.topics import CategoryBriefResponse
from forum.service_layer import unit_of_work
from forum.service_layer.handlers.notifications import locate_post
from forum.service_layer.handlers.topic_summaries import (
    build_topic_summaries,
)
from forum.service_layer.message_body import strip_message_tags


# shortcut: без страниц, только первые N; добавить offset, когда не хватит
CATEGORIES_LIMIT = 10
RESULTS_LIMIT = 20
_WORD_RE = re.compile(r'\w+')
# Самый внутренний спойлер: вложенные убираются повторными проходами
_SPOILER_RE = re.compile(
    r'<span class="spoiler">(?:(?!<span\b).)*?</span>',
    re.DOTALL,
)


def searchable_text(body: str) -> str:
    """Текст сообщения без тегов; спойлеры закрыты."""
    count = 1
    while count:
        body, count = _SPOILER_RE.subn('[спойлер]', body)
    return html.unescape(strip_message_tags(body))


def mark_matches(text: str, query: str, words: set[str]) -> str:
    """Ставит метки вокруг слов words и вокруг самой строки запроса."""
    phrase = re.escape(query)
    forms = [rf'\b{re.escape(word)}\b' for word in sorted(words)]
    return re.sub(
        # Сначала фраза целиком, потом формы слов, потом часть слова
        '|'.join([rf'{phrase}(?!\w)', *forms, phrase]),
        lambda match: f'{MARK_START}{match[0]}{MARK_STOP}',
        text,
        flags=re.IGNORECASE,
    )


async def _mark_titles(
    uow: unit_of_work.AbstractUnitOfWork,
    query: str,
    categories: list[CategoryBriefResponse],
    topics: list[TopicSummaryResponse],
) -> None:
    """Подсвечивает названия категорий, названия и описания тем."""
    texts = [item.title for item in [*categories, *topics]]
    texts += [topic.description or '' for topic in topics]
    compared = await uow.search_repository.compare_words(
        {word for text in texts for word in _WORD_RE.findall(text)},
        query,
    )
    same = {word for word, (is_same, _) in compared.items() if is_same}
    for category in categories:
        category.title = mark_matches(category.title, query, same)
    for topic in topics:
        title = mark_matches(topic.title, query, same)
        description = topic.description and mark_matches(
            topic.description,
            query,
            same,
        )
        title_words = _WORD_RE.findall(topic.title)
        if (
            title_words
            and (title, description) == (topic.title, topic.description)
        ):
            # Точных совпадений нет: тема найдена по опечатке в названии
            closest = max(title_words, key=lambda word: compared[word][1])
            title = mark_matches(topic.title, query, {closest})
        topic.title, topic.description = title, description


@log
async def handle_search_forum_command(
    command: commands.SearchForumCommand,
    uow: unit_of_work.AbstractUnitOfWork,
) -> SearchResponse:
    """
    Ищет по всему форуму или внутри одной категории.

    Args:
        command: Запрос, категория и текущий пользователь.
        uow: Unit of Work текущего запроса.

    Returns:
        SearchResponse только с доступными темами.
    """
    repository = uow.search_repository
    scope = {
        'category_id': command.category_id,
        'user_uid': command.current_user_uid,
        'is_admin': command.is_admin,
        'limit': RESULTS_LIMIT,
    }
    categories = []
    if command.category_id is None:
        categories = await repository.find_categories(
            command.query,
            limit=CATEGORIES_LIMIT,
        )
    topics = await repository.find_topics(command.query, **scope)
    posts = await repository.find_posts(command.query, **scope)
    snippets = await repository.highlight(
        [searchable_text(post.body) for post in posts],
        command.query,
    )
    found_posts = []
    for post, snippet in zip(posts, snippets, strict=True):
        parent_id, roots_page, replies_page = await locate_post(
            uow,
            post,
        )
        found_posts.append(
            FoundPostResponse(
                id=post.id,
                topic_id=post.topic_id,
                topic_title=post.topic.title,
                author=post.author.display_name,
                created_at=post.created_at,
                snippet=snippet,
                parent_post_id=parent_id,
                roots_page=roots_page,
                replies_page=replies_page,
            ),
        )
    found_categories = [
        CategoryBriefResponse.model_validate(category)
        for category in categories
    ]
    found_topics = await build_topic_summaries(uow, topics)
    await _mark_titles(
        uow,
        command.query,
        found_categories,
        found_topics,
    )
    return SearchResponse(
        categories=found_categories,
        topics=found_topics,
        posts=found_posts,
    )
