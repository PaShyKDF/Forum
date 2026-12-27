"""Проверка имён на служебные и обидные слова."""

from pathlib import Path
import re
import unicodedata


FORBIDDEN_PATTERNS = [
    re.compile(line)
    for line in Path(__file__)
    .with_suffix('.txt')
    .read_text(encoding='utf-8')
    .splitlines()
    if line and not line.startswith('#')
]

_LEET = str.maketrans('013457@$', 'oieastas')
# Одинаковые на вид буквы: «аdmin» с русской «а»
_CYRILLIC = 'авекмнорстухі'
_LATIN = 'abekmhopctyxi'
_TO_LATIN = str.maketrans(_CYRILLIC, _LATIN)
_TO_CYRILLIC = str.maketrans(_LATIN, _CYRILLIC[:-1] + 'и')


def _simplify(name: str) -> str:
    """Строчные буквы без ударений и невидимых знаков."""
    decomposed = unicodedata.normalize('NFKD', name.lower())
    visible = ''.join(
        char
        for char in decomposed
        if unicodedata.category(char) not in {'Mn', 'Me', 'Cf', 'Cc'}
    )
    # «a d m i n» и «a_d_m_i_n» → «admin»
    return re.sub(
        r'\b(\w)\W+(?=\w\b)',
        r'\1',
        visible.replace('_', ' '),
    )


def _readings(name: str) -> set[str]:
    """Варианты прочтения имени: цифры как буквы и как мусор."""
    text = _simplify(name)
    readings = set()
    for variant in (
        text.translate(_LEET),
        re.sub(r'\d', '', text),
        re.sub(r'\d+\b', '', text).translate(_LEET),
    ):
        words = re.findall(r'[^\W\d_]+', re.sub(r'\d', '', variant))
        phrase = re.sub(r'(.)\1{2,}', r'\1', ' '.join(words))
        readings.add(phrase)
        if re.search('[a-z]', phrase) and re.search('[а-я]', phrase):
            readings.add(phrase.translate(_TO_LATIN))
            readings.add(phrase.translate(_TO_CYRILLIC))
    return readings


def is_forbidden_name(name: str) -> bool:
    """
    Есть ли в имени служебное или обидное слово.

    shortcut: ловит слова из forbidden_names.txt и простые искажения,
    новые обходы добавлять в список.

    Args:
        name: логин или отображаемое имя.

    Returns:
        True, если имя использовать нельзя.
    """
    return any(
        pattern.search(phrase)
        # «mod-er-ator»: слитно только целиком, иначе «boss hit» — мат
        or pattern.fullmatch(phrase.replace(' ', ''))
        for phrase in _readings(name)
        for pattern in FORBIDDEN_PATTERNS
    )
