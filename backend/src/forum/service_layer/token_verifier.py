"""Проверка подписи токенов Keycloak.

Токены приходят из cookie, то есть от браузера: содержимому можно
верить только после проверки подписи ключом нашего realm.
"""

import asyncio
import logging
import time

import httpx
import jwt
from fastapi import HTTPException

from forum.config import configuration


logger = logging.getLogger(__name__)

# Только асимметричная подпись: none и HS* принимать нельзя
ALGORITHMS = ['RS256']
CLOCK_SKEW_SECONDS = 10
# Отозванный в Keycloak ключ перестаёт действовать не позже чем через час
KEYS_MAX_AGE_SECONDS = 3600
# Токены с выдуманным kid не должны заваливать Keycloak запросами
KEYS_REFRESH_SECONDS = 30
KEYS_RETRY_SECONDS = 5


class _KeyCache:
    """Открытые ключи realm: kid → ключ."""

    def __init__(self) -> None:
        self.keys: dict[str, jwt.PyJWK] = {}
        self.loaded_at = float('-inf')
        self.requested_at = float('-inf')
        self.lock = asyncio.Lock()

    def _is_fresh(self, kid: str | None) -> bool:
        age = time.monotonic() - self.loaded_at
        return kid in self.keys and age < KEYS_MAX_AGE_SECONDS

    async def get(self, kid: str | None) -> jwt.PyJWK | None:
        """
        Ключ по kid; незнакомый kid — повод обновить список.

        Args:
            kid: ID ключа из заголовка токена.

        Returns:
            Ключ или None, если в Keycloak такого нет.

        Raises:
            HTTPException: 503, если ключи ни разу не загрузились.
        """
        if not self._is_fresh(kid):
            async with self.lock:
                pause = (
                    KEYS_REFRESH_SECONDS if self.keys else KEYS_RETRY_SECONDS
                )
                waited = time.monotonic() - self.requested_at
                if not self._is_fresh(kid) and waited >= pause:
                    await self._load()
        if not self.keys:
            raise HTTPException(
                status_code=503,
                detail='Сервис входа недоступен',
            )
        return self.keys.get(kid)

    async def _load(self) -> None:
        """Загружает ключи; при ошибке остаются прежние."""
        self.requested_at = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(configuration.keycloak.certs_url)
            response.raise_for_status()
            self.keys = {
                key['kid']: jwt.PyJWK(key)
                for key in response.json()['keys']
                if key.get('use') == 'sig' and key.get('kty') == 'RSA'
            }
            self.loaded_at = time.monotonic()
        except (httpx.HTTPError, ValueError, KeyError, jwt.PyJWTError):
            logger.exception('Не удалось получить ключи Keycloak')


_key_cache = _KeyCache()


async def verify_token(token: str, *, token_type: str = 'Bearer') -> dict:
    """
    Проверяет подпись, срок, тип токена и что он выдан форуму.

    Отдельно iss не сверяется: ключи у каждого realm свои, а адрес
    в iss зависит от того, по какому адресу обратились к Keycloak.

    Args:
        token: JWT из cookie или ответа Keycloak.
        token_type: claim typ: Bearer (access) или ID.

    Returns:
        Claims токена, которым можно верить.

    Raises:
        HTTPException: 401 — токен не прошёл проверку,
            503 — ключи Keycloak недоступны.
    """
    try:
        key = await _key_cache.get(jwt.get_unverified_header(token).get('kid'))
        if key is None:
            raise jwt.InvalidTokenError('неизвестный ключ')
        claims = jwt.decode(
            token,
            key.key,
            algorithms=ALGORITHMS,
            leeway=CLOCK_SKEW_SECONDS,
            # Для кого выдан токен, говорит azp: в aud access_token
            # Keycloak пишет не клиента, а сервисы
            options={'require': ['exp', 'sub'], 'verify_aud': False},
        )
        if claims.get('azp') != configuration.keycloak.CLIENT_ID:
            raise jwt.InvalidTokenError('выдан другому клиенту')
        if claims.get('typ') != token_type:
            raise jwt.InvalidTokenError('другой тип токена')
    except jwt.PyJWTError as error:
        logger.warning('Токен отклонён: %s', error)
        raise HTTPException(
            status_code=401,
            detail='Недействительный токен',
        ) from error
    return claims
