"""Токены из cookie: подпись, срок, тип, клиент, смена ключей."""

import base64
import hashlib
import hmac
import json
import time
from unittest.mock import AsyncMock, MagicMock

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)
from fastapi import HTTPException
from jwt.algorithms import RSAAlgorithm

from forum.config import configuration
from forum.service_layer import token_verifier
from forum.service_layer.auth_cookies import refresh_session_if_needed
from forum.service_layer.auth_dep import read_session_tokens
from forum.service_layer.token_verifier import verify_token


REALM_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _jwk(key, kid):
    data = RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    return {**data, 'kid': kid, 'use': 'sig', 'alg': 'RS256'}


def _claims(**changes):
    return {
        'sub': 'user-1',
        'azp': configuration.keycloak.CLIENT_ID,
        'typ': 'Bearer',
        'exp': int(time.time()) + 300,
        'realm_access': {'roles': [configuration.admin.required_role]},
        **changes,
    }


def _token(key=REALM_KEY, kid='k1', algorithm='RS256', **changes):
    return jwt.encode(
        _claims(**changes), key, algorithm=algorithm, headers={'kid': kid},
    )


def _tampered():
    """Настоящий токен, в котором подменили пользователя."""
    header, _, signature = _token().split('.')
    payload = base64.urlsafe_b64encode(
        json.dumps(_claims(sub='victim')).encode(),
    ).decode().rstrip('=')
    return f'{header}.{payload}.{signature}'


def _public_key_as_hmac_secret():
    """Подпись HS256, где секрет — открытый ключ (подмена алгоритма)."""
    def part(data):
        return base64.urlsafe_b64encode(
            json.dumps(data).encode(),
        ).rstrip(b'=')

    pem = REALM_KEY.public_key().public_bytes(
        Encoding.PEM, PublicFormat.SubjectPublicKeyInfo,
    )
    body = part({'alg': 'HS256', 'kid': 'k1'}) + b'.' + part(_claims())
    sign = hmac.new(pem, body, hashlib.sha256).digest()
    return (
        body + b'.' + base64.urlsafe_b64encode(sign).rstrip(b'=')
    ).decode()


@pytest.fixture(autouse=True)
def keycloak(monkeypatch):
    """Keycloak с одним ключом; .keys меняет набор, None — недоступен."""
    state = MagicMock(keys=[_jwk(REALM_KEY, 'k1')], requests=0)

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            assert url == configuration.keycloak.certs_url
            state.requests += 1
            if state.keys is None:
                raise token_verifier.httpx.ConnectError('down')
            response = MagicMock()
            response.json.return_value = {'keys': state.keys}
            return response

    monkeypatch.setattr(token_verifier.httpx, 'AsyncClient', Client)
    monkeypatch.setattr(
        token_verifier, '_key_cache', token_verifier._KeyCache(),
    )
    return state


async def _status(token, **kwargs):
    with pytest.raises(HTTPException) as error:
        await verify_token(token, **kwargs)
    return error.value.status_code


@pytest.mark.asyncio
async def test_real_token_is_accepted():
    assert (await verify_token(_token()))['sub'] == 'user-1'


@pytest.mark.asyncio
@pytest.mark.parametrize('token', [
    pytest.param('', id='empty'),
    pytest.param('a.b', id='garbage'),
    pytest.param(_token(key=None, algorithm='none'), id='alg-none'),
    pytest.param(_token(key=OTHER_KEY), id='foreign-key'),
    pytest.param(_token(kid='unknown'), id='unknown-kid'),
    pytest.param(_tampered(), id='tampered-payload'),
    pytest.param(_public_key_as_hmac_secret(), id='hs256-confusion'),
    pytest.param(_token(exp=int(time.time()) - 60), id='expired'),
    pytest.param(_token(exp=None), id='no-exp'),
    pytest.param(_token(azp='other-client'), id='other-client'),
    pytest.param(_token(typ='ID'), id='id-token-as-access'),
])
async def test_bad_token_is_rejected(token):
    assert await _status(token) == 401


@pytest.mark.asyncio
async def test_profile_only_from_valid_id_token_of_same_user():
    access = _token(name='access')
    good = _token(typ='ID', name='id')
    assert (await read_session_tokens(access, good))[0]['name'] == 'id'
    for bad in (
        _token(typ='ID', name='id', key=OTHER_KEY),
        _token(typ='ID', name='id', sub='victim'),
        None,
    ):
        profile, is_admin = await read_session_tokens(access, bad)
        assert (profile['sub'], profile['name']) == ('user-1', 'access')
        assert is_admin is True
    profile, is_admin = await read_session_tokens(
        _token(realm_access={'roles': ['user']}), good,
    )
    assert is_admin is False


@pytest.mark.asyncio
async def test_new_key_is_loaded_but_fake_kids_do_not_flood(keycloak):
    await verify_token(_token())
    keycloak.keys = [_jwk(OTHER_KEY, 'k2')]
    for _ in range(5):
        await _status(_token(kid='fake'))
    assert keycloak.requests == 1
    token_verifier._key_cache.requested_at -= 60
    assert await verify_token(_token(key=OTHER_KEY, kid='k2'))
    assert keycloak.requests == 2
    # старого ключа в Keycloak больше нет
    assert await _status(_token()) == 401


@pytest.mark.asyncio
async def test_keycloak_outage(keycloak):
    keycloak.keys = None
    assert await _status(_token()) == 503
    # Недоступный Keycloak не разлогинивает: cookies остаются
    request = MagicMock(cookies={
        'access_token': _token(), 'refresh_token': 'r',
    })
    response, client = MagicMock(), AsyncMock()
    assert await refresh_session_if_needed(request, response, client) is None
    response.delete_cookie.assert_not_called()
    client.refresh_tokens.assert_not_called()

    keycloak.keys = [_jwk(REALM_KEY, 'k1')]
    token_verifier._key_cache.requested_at -= 60
    await verify_token(_token())
    # Уже загруженные ключи переживают перебой
    keycloak.keys = None
    token_verifier._key_cache.loaded_at -= 7200
    token_verifier._key_cache.requested_at -= 7200
    assert await verify_token(_token())
