#!/usr/bin/env bash
# Собирает и проверяет jar. Нужен только Docker.
#
# Usage: ./keycloak-spi/scripts/build.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="$(mktemp -d)"
CONTAINER="$(docker create quay.io/keycloak/keycloak:20.0.2)"
trap 'docker rm "${CONTAINER}" >/dev/null; rm -rf "${WORK}"' EXIT

docker cp -q "${CONTAINER}:/opt/keycloak/lib/lib/main" "${WORK}/lib"

docker run --rm --user "$(id -u):$(id -g)" \
  -v "${ROOT}:/repo:ro" -v "${WORK}:/work" \
  eclipse-temurin:11-jdk bash -euc '
    src=/repo/keycloak-spi/forum-registration-terms/src
    forms=java/forum/keycloak/authentication/forms
    mkdir /work/classes /work/test
    javac -encoding UTF-8 -cp "/work/lib/*" -d /work/classes \
      "$src/main/$forms/"*.java
    cp -r "$src/main/resources/." /work/classes/
    cp /repo/backend/src/forum/service_layer/forbidden_names.txt \
      /work/classes/
    javac -encoding UTF-8 -cp /work/classes -d /work/test \
      "$src/test/$forms/UsernameRulesCheck.java"
    java -cp /work/classes:/work/test \
      forum.keycloak.authentication.forms.UsernameRulesCheck \
      /repo/backend/src/forum/tests/forbidden_logins.txt
    jar --create --file /work/forum.jar -C /work/classes .
  '

# mv, не cp: работающий Keycloak держит старый файл открытым
mv -f "${WORK}/forum.jar" \
  "${ROOT}/keycloak-spi/providers/forum-registration-terms.jar"
echo "Собран keycloak-spi/providers/forum-registration-terms.jar"
