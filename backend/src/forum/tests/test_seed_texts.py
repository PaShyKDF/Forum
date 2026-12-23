"""Тестовые первые сообщения: рассказы от 500 слов, род по автору."""

import pytest

from forum.infrastructure.scripts.seed_test_data import (
    DATA,
    SPECIAL_DATA,
    STORY_MIN_WORDS,
)
from forum.infrastructure.scripts.seed_texts import (
    TOPIC_TEXTS,
    story_body,
    topic_description,
)


TITLES = [
    title
    for data in (DATA, SPECIAL_DATA)
    for categories in data.values()
    for topics in categories.values()
    for title in topics
]


@pytest.mark.parametrize('female', [False, True])
def test_every_seed_topic_gets_long_story(female):
    for index, title in enumerate(TITLES):
        body = story_body(title, index, female=female)
        assert len(body.split()) >= STORY_MIN_WORDS, title
        assert not set('{|}') & set(body), title


def test_gender_markup_follows_author():
    assert 'Я сидела' in story_body('Бессонница', 0, female=True)
    assert 'Я сидел ' in story_body('Бессонница', 0, female=False)


def test_every_seed_topic_has_own_description():
    for title in TITLES:
        assert title in TOPIC_TEXTS, title
        assert topic_description(title) == TOPIC_TEXTS[title][0]
