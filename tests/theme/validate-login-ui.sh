#!/usr/bin/env bash
# Render actual templates and exercise them offline. Never starts a service.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
: "${KEYCLOAK_THEME_JAR:?Point to official keycloak-themes-26.5.3.jar}"
: "${KEYCLOAK_THEME_VENDOR_JAR:?Point to official keycloak-themes-vendor-26.5.3.jar}"
: "${FREEMARKER_JAR:?Point to freemarker-2.3.34.jar}"
: "${PLAYWRIGHT_MODULE:?Point to installed @playwright/test module}"
output="${1:?Supply a temporary output directory}"
mkdir -p "$output/upstream" "$output/classes" "$output/rendered" "$output/screenshots"
unzip -qo "$KEYCLOAK_THEME_JAR" -d "$output/upstream"
unzip -qo "$KEYCLOAK_THEME_VENDOR_JAR" -d "$output/upstream"
javac -cp "$FREEMARKER_JAR" -d "$output/classes" "$root/tests/theme/RenderLogin.java"
java -cp "$output/classes:$FREEMARKER_JAR" RenderLogin "$root/keycloak/themes/arena-login/login" "$output/upstream" "$output/rendered"
node "$root/tests/theme/login-ui.cjs" "$root/keycloak/themes/arena-login/login" "$output/upstream" "$output/rendered" "$output/screenshots"
