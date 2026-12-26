"""Зависимости FastAPI для авторизации."""

from fastapi import Depends, HTTPException, Request, Response

from forum.config import configuration
from forum.domain.schemas.users import UserResponse
from forum.service_layer.auth_cookies import (
    refresh_session_if_needed,
)
from forum.service_layer.client_ip import resolve_client_ip
from forum.service_layer.handlers.auth import (
    ensure_user_command_from_keycloak,
)
from forum.service_layer.handlers.visitors import (
    finalize_guest_cookie_after_login,
)
from forum.service_layer.keycloak_client import KeycloakClient
from forum.service_layer.messagebus import (
    MessageBus,
    get_message_bus,
)
from forum.service_layer.token_verifier import verify_token
from forum.service_layer.visitor_cookies import read_anon_id


async def read_session_tokens(
    access_token: str,
    id_token: str | None,
) -> tuple[dict, bool]:
    """
    Проверяет токены и достаёт профиль и признак админа.

    Args:
        access_token: JWT доступа Keycloak.
        id_token: OIDC id_token или None.

    Returns:
        (claims профиля, есть ли роль админа форума).

    Raises:
        HTTPException: 401, если access_token недействителен,
            503, если ключи Keycloak недоступны.
    """
    claims = await verify_token(access_token)
    is_admin = KeycloakClient.has_role(
        claims,
        configuration.admin.required_role,
    )
    if id_token:
        try:
            profile = await verify_token(id_token, token_type='ID')
        except HTTPException:
            # Обычное дело: после refresh в запросе ещё старый id_token
            return claims, is_admin
        if profile['sub'] == claims['sub']:
            return profile, is_admin
    return claims, is_admin


def get_keycloak_client(request: Request) -> KeycloakClient:
    """
    Достаёт KeycloakClient из состояния FastAPI-приложения.

    Клиент создаётся в lifespan и живёт на общем
    httpx.AsyncClient.

    Args:
        request: текущий HTTP-запрос FastAPI.

    Returns:
        Экземпляр KeycloakClient из app.state.
    """
    return request.app.state.keycloak_client


async def get_token_from_cookie(
    request: Request,
    response: Response,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
) -> str | None:
    """
    Читает access_token из cookie, при истечении — refresh.

    Args:
        request: текущий HTTP-запрос.
        response: ответ для обновления auth-cookies.
        keycloak: клиент Keycloak.

    Returns:
        Валидный JWT или None.
    """
    return await refresh_session_if_needed(
        request,
        response,
        keycloak,
    )


async def get_current_user(
    request: Request,
    response: Response,
    token: str | None = Depends(get_token_from_cookie),
    message_bus: MessageBus = Depends(get_message_bus),
) -> UserResponse:
    """
    Текущий пользователь форума (обязательная авторизация).

    Читает cookie, upsert'ит пользователя в БД и возвращает
    UserResponse. При наличии anon_id делает merge/удаление
    stale-гостя и чистит guest cookie.

    Args:
        request: текущий HTTP-запрос.
        response: ответ для очистки guest cookie.
        token: валидный access JWT или None.
        message_bus: шина команд/событий.

    Returns:
        UserResponse с флагом is_admin.

    Raises:
        HTTPException: 401, если токена нет или он невалиден.
    """
    if not token:
        raise HTTPException(
            status_code=401,
            detail='Не авторизован',
        )

    user_info, is_admin = await read_session_tokens(
        token,
        request.cookies.get('id_token'),
    )
    try:
        command = ensure_user_command_from_keycloak(
            user_info,
            anon_id=read_anon_id(request),
            client_ip=await resolve_client_ip(request),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
        ) from exc
    user = await message_bus.handle(command)
    finalize_guest_cookie_after_login(response)
    user.is_admin = is_admin
    return user


async def get_optional_current_user(
    request: Request,
    response: Response,
    token: str | None = Depends(get_token_from_cookie),
    message_bus: MessageBus = Depends(get_message_bus),
) -> UserResponse | None:
    """
    Текущий пользователь форума или None для гостя.

    При ошибке авторизации не бросает 401, а возвращает None.

    Args:
        request: текущий HTTP-запрос.
        response: ответ для обновления cookies.
        token: валидный access JWT или None.
        message_bus: шина команд/событий.

    Returns:
        UserResponse или None.
    """
    if not token:
        return None
    try:
        return await get_current_user(
            request=request,
            response=response,
            token=token,
            message_bus=message_bus,
        )
    except HTTPException:
        return None


async def get_forum_admin(
    current_user: UserResponse = Depends(get_current_user),
) -> UserResponse:
    """
    Требует, чтобы текущий пользователь был админом форума.

    Args:
        current_user: авторизованный пользователь.

    Returns:
        Тот же UserResponse, если is_admin=True.

    Raises:
        HTTPException: 403 при недостаточных правах.
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=403,
            detail='Недостаточно прав',
        )
    return current_user
