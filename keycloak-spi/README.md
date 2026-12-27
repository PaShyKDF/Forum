# Keycloak SPI: проверки при регистрации

**Согласие с правилами.** Без поля `termsAccepted` Keycloak отклоняет создание аккаунта,
даже если в HTML убрать `required`.

**Логин.** 3–20 символов: латиница, цифры, `_` и `-`, первой
идёт буква. Служебные (`admin`, `moderator`, `author`…) и обидные
слова запрещены, в том числе с искажениями (`adm1n`, `a_d_m_i_n`).
Список слов общий с форумом:
`backend/src/forum/service_layer/forbidden_names.txt`. Форум
проверяет по нему отображаемое имя.

## Состав

- `forum-registration-terms/` — исходники FormAction SPI
  (`registration-terms-and-conditions`,
  `registration-username-rules`)
- `providers/forum-registration-terms.jar` — собранный провайдер
  (монтируется в контейнер Keycloak)
- `scripts/enable-registration.py` — включает шаги в
  Authentication flow realm `Forum`
- `scripts/build.sh` — собирает jar

## Как работает согласие

1. SPI регистрирует FormAction `registration-terms-and-conditions`.
2. В registration form flow шаг должен быть **REQUIRED**.
3. `buildPage` передаёт в шаблон `termsAcceptanceRequired=true`.
4. Тема `themes/forum/login/register.ftl` показывает чекбокс
   `name="termsAccepted"`.
5. `validate` отклоняет POST без `termsAccepted`.

## Подключение

JAR уже монтируется через `docker-compose.yaml`:

```yaml
./keycloak-spi/providers -> /opt/keycloak/providers
```

После изменения JAR перезапустите Keycloak:

```bash
docker compose up -d --force-recreate keycloak
```

Включите проверки (нужен admin Keycloak, его данные берутся из
`.env`; повторный запуск безопасен):

```bash
./keycloak-spi/scripts/enable-registration.py usernames
./keycloak-spi/scripts/enable-registration.py terms
```

Встроенный flow Keycloak менять не даёт, поэтому скрипт делает
копию `forum registration` и назначает её для регистрации.
`usernames` также отключает «Email as username» и смену логина;
вход по почте остаётся.

## Новые запрещённые слова

1. Добавьте строку в `forbidden_names.txt`, пример — в
   `backend/src/forum/tests/forbidden_logins.txt`.
2. Соберите jar: `./keycloak-spi/scripts/build.sh`
   (нужен только Docker, примеры проверяются при сборке).
3. Перезапустите Keycloak.

Если забыть про jar, упадёт тест `test_keycloak_jar_has_same_list`.

## Тема

- Чекбокс: `themes/forum/login/register.ftl`
- Сообщение об ошибке: `termsAcceptanceRequired` в
  `themes/forum/login/messages/messages_ru.properties`
