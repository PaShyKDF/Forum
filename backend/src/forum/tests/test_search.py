"""Тесты поиска: спойлеры в фрагментах и спецсимволы ILIKE."""

from forum.adapters.repositories.search import _like_pattern
from forum.service_layer.handlers.search import (
    mark_matches,
    searchable_text,
)


def test_snippet_hides_spoilers_even_nested():
    body = (
        'Финал: <span class="spoiler">он <span class="spoiler">'
        'жив</span> и здоров</span> &amp; <b>всё</b>'
    )
    text = searchable_text(body)
    assert 'жив' not in text
    assert 'здоров' not in text
    assert text == 'Финал: [спойлер] & всё'


def test_marks_word_forms_and_parts_once():
    assert mark_matches('Дружба и друзья', 'друж', set()) == (
        '\x02Друж\x03ба и друзья'
    )
    assert mark_matches('Дружба дома', 'дружбы', {'Дружба'}) == (
        '\x02Дружба\x03 дома'
    )
    assert mark_matches('Скидка 50% (да)', '50%', {'50'}) == (
        'Скидка \x0250%\x03 (да)'
    )


def test_like_pattern_escapes_wildcards():
    assert _like_pattern('50%_') == '%50\\%\\_%'
