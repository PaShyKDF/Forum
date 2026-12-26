"""Репозиторий поиска: FTS, ILIKE и pg_trgm."""

import uuid

from sqlalchemy import (
    ARRAY,
    ColumnElement,
    Text,
    bindparam,
    func,
    literal_column,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import array
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager, selectinload

from forum.domain.models import Category, Post, Topic
from forum.domain.models.content_acl import TopicUserAccess


# Литерал, а не параметр: иначе Postgres не узнает выражение из индекса
RUSSIAN = literal_column("'russian'")
# Порог для опечаток: по умолчанию 0.6, «машына» даёт около 0.43
TYPO_THRESHOLD = '0.4'
# Непечатаемые метки вместо HTML: <mark> ставит фронт после экранирования
MARK_START, MARK_STOP = '\x02', '\x03'
HEADLINE_OPTIONS = (
    f'StartSel="{MARK_START}", StopSel="{MARK_STOP}", '
    'MaxWords=30, MinWords=15'
)


def _like_pattern(query: str) -> str:
    """Подстрока для ILIKE: % и _ из запроса ищутся буквально."""
    escaped = (
        query.replace('\\', '\\\\')
        .replace('%', '\\%')
        .replace('_', '\\_')
    )
    return f'%{escaped}%'


def _readable_topic(
    user_uid: uuid.UUID | None,
    is_admin: bool,
) -> list[ColumnElement[bool]]:
    """SQL-версия can_read_topic: правила должны совпадать."""
    conditions = [Topic.is_active.is_(True)]
    if is_admin:
        return conditions
    allowed = Topic.is_restricted.is_(False)
    if user_uid is not None:
        allowed = or_(
            allowed,
            Topic.id.in_(
                select(TopicUserAccess.topic_id).where(
                    TopicUserAccess.user_uid == user_uid,
                ),
            ),
        )
    return [*conditions, Category.is_active.is_(True), allowed]


class SearchRepository:
    """Поиск по категориям, темам и сообщениям."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_categories(
        self,
        query: str,
        *,
        limit: int,
    ) -> list[Category]:
        """Активные категории с подстрокой в названии."""
        stmt = (
            select(Category)
            .where(
                Category.is_active.is_(True),
                Category.title.ilike(_like_pattern(query)),
            )
            .order_by(Category.position)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def find_topics(
        self,
        query: str,
        *,
        category_id: int | None,
        user_uid: uuid.UUID | None,
        is_admin: bool,
        limit: int,
    ) -> list[Topic]:
        """Темы по формам слов и части слова, а если их нет — с опечаткой."""
        pattern = _like_pattern(query)
        # Выражение должно совпадать с индексом ix_topic_fts
        vector = func.to_tsvector(
            RUSSIAN,
            Topic.title
            + literal_column("' '")
            + func.coalesce(Topic.description, literal_column("''")),
        )
        tsquery = func.websearch_to_tsquery(RUSSIAN, query)
        stmt = (
            select(Topic)
            .join(Topic.category)
            .where(*_readable_topic(user_uid, is_admin))
            .order_by(
                Topic.title.ilike(pattern).desc(),
                func.ts_rank(vector, tsquery).desc(),
                func.word_similarity(query, Topic.title).desc(),
                Topic.id.desc(),
            )
            .limit(limit)
        )
        if category_id is not None:
            stmt = stmt.where(Topic.category_id == category_id)
        exact = stmt.where(
            or_(
                vector.op('@@')(tsquery),
                Topic.title.ilike(pattern),
                Topic.description.ilike(pattern),
            ),
        )
        topics = list((await self.session.scalars(exact)).all())
        if topics:
            return topics
        await self.session.execute(
            select(
                func.set_config(
                    'pg_trgm.word_similarity_threshold',
                    TYPO_THRESHOLD,
                    True,
                ),
            ),
        )
        typo = stmt.where(Topic.title.op('%>')(query))
        return list((await self.session.scalars(typo)).all())

    async def find_posts(
        self,
        query: str,
        *,
        category_id: int | None,
        user_uid: uuid.UUID | None,
        is_admin: bool,
        limit: int,
    ) -> list[Post]:
        """Сообщения по формам слов, самые подходящие первыми."""
        # Выражение должно совпадать с индексом ix_post_body_fts
        vector = func.to_tsvector(RUSSIAN, Post.body)
        tsquery = func.websearch_to_tsquery(RUSSIAN, query)
        stmt = (
            select(Post)
            .join(Post.topic)
            .join(Topic.category)
            .where(
                Post.is_active.is_(True),
                *_readable_topic(user_uid, is_admin),
                vector.op('@@')(tsquery),
            )
            .options(
                contains_eager(Post.topic),
                selectinload(Post.author),
            )
            .order_by(
                func.ts_rank(vector, tsquery).desc(),
                Post.id.desc(),
            )
            .limit(limit)
        )
        if category_id is not None:
            stmt = stmt.where(Topic.category_id == category_id)
        return list((await self.session.scalars(stmt)).all())

    async def highlight(
        self,
        texts: list[str],
        query: str,
    ) -> list[str]:
        """Фрагменты текстов с метками вокруг найденных слов."""
        if not texts:
            return []
        tsquery = func.websearch_to_tsquery(RUSSIAN, query)
        stmt = select(
            array(
                [
                    func.ts_headline(
                        RUSSIAN,
                        text,
                        tsquery,
                        HEADLINE_OPTIONS,
                    )
                    for text in texts
                ],
                type_=Text,
            ),
        )
        return list((await self.session.scalar(stmt)) or [])

    async def compare_words(
        self,
        words: set[str],
        query: str,
    ) -> dict[str, tuple[bool, float]]:
        """Слово → (это форма слова из запроса, похожесть на запрос)."""
        word = func.unnest(
            bindparam('words', sorted(words), ARRAY(Text)),
        ).column_valued('word')
        stmt = select(
            word,
            func.tsvector_to_array(
                func.to_tsvector(RUSSIAN, word),
            ).op('&&')(
                func.tsvector_to_array(func.to_tsvector(RUSSIAN, query)),
            ),
            func.similarity(word, query),
        )
        rows = (await self.session.execute(stmt)).all()
        return {text: (same, score) for text, same, score in rows}
