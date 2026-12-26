"""HTTP-клиент Keycloak: OIDC-токены и ссылки входа."""

import logging
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException

from forum.config import configuration


logger = logging.getLogger(__name__)

# Совпадает с ADMIN_OAUTH_STATE в interfaces.admin.auth
_ADMIN_STATE = 'admin'


class KeycloakClient:
    """
    Обёртка над OIDC-эндпоинтами Keycloak.

    Использует переданный httpx.AsyncClient (обычно общий
    на lifespan приложения). Запросы токенов идут на
    internal_base_url; auth/logout URL — на public_base_url.
    """

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
    ):
        """
        Инициализирует клиент Keycloak.

        Args:
            client: async HTTP-клиент; если None — создаётся
                новый (для тестов). В проде передавайте
                shared-клиент из lifespan.
        """
        self.client = client or httpx.AsyncClient()

    async def get_tokens(
        self,
        code: str,
        *,
        redirect_uri: str | None = None,
    ) -> dict:
        """
        Обменивает authorization code на набор токенов.

        POST на token endpoint с grant_type=authorization_code.
        redirect_uri должен совпадать с тем, что ушёл в /auth;
        иначе Keycloak вернёт invalid_grant. Code одноразовый.

        Args:
            code: одноразовый code из query callback.
            redirect_uri: URI callback; по умолчанию forum
                redirect_uri из конфига.

        Returns:
            JSON Keycloak: access_token, refresh_token,
            id_token, expires_in и др.

        Raises:
            HTTPException: 500 при сетевой ошибке, 401 при
                отказе Keycloak.
        """
        uri = (
            redirect_uri
            or configuration.keycloak.redirect_uri
        )
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': uri,
            'client_id': configuration.keycloak.CLIENT_ID,
            'client_secret': (
                configuration.keycloak.CLIENT_SECRET
            ),
        }
        headers = {
            'Content-Type': (
                'application/x-www-form-urlencoded'
            ),
        }
        token_url = configuration.keycloak.token_url

        try:
            response = await self.client.post(
                token_url,
                data=data,
                headers=headers,
            )
        except httpx.RequestError as e:
            logger.error(
                'Token exchange connection failed url=%s: %s',
                token_url,
                e,
            )
            raise HTTPException(
                status_code=500,
                detail=f'Token exchange failed: {str(e)}',
            ) from e

        if response.status_code != 200:
            logger.error(
                'Token exchange rejected url=%s '
                'redirect_uri=%s status=%s body=%s',
                token_url,
                uri,
                response.status_code,
                response.text,
            )
            raise HTTPException(
                status_code=401,
                detail=(
                    f'Token request failed: {response.text}'
                ),
            )

        return response.json()

    async def refresh_tokens(self, refresh_token: str) -> dict:
        """
        Обменивает refresh_token на новый набор токенов.

        POST на token endpoint с grant_type=refresh_token.

        Args:
            refresh_token: refresh JWT из cookie.

        Returns:
            JSON Keycloak: access_token, refresh_token,
            id_token (может отсутствовать), expires_in.

        Raises:
            HTTPException: 500 при сетевой ошибке, 401 при
                отказе Keycloak.
        """
        data = {
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token,
            'client_id': configuration.keycloak.CLIENT_ID,
            'client_secret': (
                configuration.keycloak.CLIENT_SECRET
            ),
        }
        headers = {
            'Content-Type': (
                'application/x-www-form-urlencoded'
            ),
        }
        token_url = configuration.keycloak.token_url

        try:
            response = await self.client.post(
                token_url,
                data=data,
                headers=headers,
            )
        except httpx.RequestError as e:
            logger.error(
                'Token refresh connection failed url=%s: %s',
                token_url,
                e,
            )
            raise HTTPException(
                status_code=500,
                detail=f'Token refresh failed: {str(e)}',
            ) from e

        if response.status_code != 200:
            logger.error(
                'Token refresh rejected url=%s '
                'status=%s body=%s',
                token_url,
                response.status_code,
                response.text,
            )
            raise HTTPException(
                status_code=401,
                detail=(
                    f'Token refresh failed: {response.text}'
                ),
            )

        return response.json()

    @staticmethod
    def resolve_redirect_uri(
        state: str | None = None,
    ) -> str:
        """
        Выбирает redirect_uri по OAuth state.

        state=admin → callback на порту API (SQLAdmin);
        иначе → callback через frontend nginx (SPA cookies).

        Args:
            state: значение state из /auth или callback.

        Returns:
            Абсолютный URL callback.
        """
        if state == _ADMIN_STATE:
            return configuration.keycloak.admin_redirect_uri
        return configuration.keycloak.redirect_uri

    @staticmethod
    def build_auth_url(
        *,
        state: str | None = None,
        redirect_uri: str | None = None,
        kc_action: str | None = None,
    ) -> str:
        """
        Собирает URL authorization endpoint Keycloak.

        Args:
            state: произвольный state (для admin — 'admin').
            redirect_uri: явный callback; если None —
                resolve_redirect_uri(state).
            kc_action: опционально, напр. UPDATE_PASSWORD.

        Returns:
            Полный URL с query (client_id, code, scope…).
        """
        uri = redirect_uri or (
            KeycloakClient.resolve_redirect_uri(state)
        )
        params = {
            'client_id': configuration.keycloak.CLIENT_ID,
            'response_type': 'code',
            'scope': 'openid profile email',
            'redirect_uri': uri,
            'ui_locales': 'ru',
        }
        if state:
            params['state'] = state
        if kc_action:
            params['kc_action'] = kc_action
        return (
            f'{configuration.keycloak.auth_url}'
            f'?{urlencode(params)}'
        )

    @staticmethod
    def build_logout_url(
        *,
        post_logout_redirect_uri: str,
        id_token: str | None = None,
    ) -> str:
        """
        Собирает URL end-session (logout) Keycloak.

        Args:
            post_logout_redirect_uri: куда вернуть браузер
                после выхода (должен быть в Valid post
                logout redirect URIs клиента).
            id_token: опциональный id_token_hint.

        Returns:
            Полный URL logout с query.
        """
        params = {
            'client_id': configuration.keycloak.CLIENT_ID,
            'post_logout_redirect_uri': (
                post_logout_redirect_uri
            ),
            'ui_locales': 'ru',
        }
        if id_token:
            params['id_token_hint'] = id_token
        return (
            f'{configuration.keycloak.logout_url}'
            f'?{urlencode(params)}'
        )

    @staticmethod
    def has_role(claims: dict, role: str) -> bool:
        """
        Есть ли роль в проверенных claims access_token.

        Args:
            claims: результат verify_token.
            role: имя роли (realm или client).

        Returns:
            True при наличии роли.
        """
        client = claims.get('resource_access', {}).get(
            configuration.keycloak.CLIENT_ID,
            {},
        )
        return (
            role in claims.get('realm_access', {}).get('roles', [])
            or role in client.get('roles', [])
            or role in claims.get('roles', [])
        )
