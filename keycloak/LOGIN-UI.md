# ArenaOps Keycloak hero login theme

The `arena-login` theme extends `keycloak.v2` on the infrastructure-pinned Keycloak **26.5.3**. It renders a light #F8FAFC multi-sport SaaS landing page with the existing right-side white login/action panel on desktop. At widths up to 900px, a shorter hero stacks above the panel. Both system color schemes retain the established white panel and now use the same light hero with readable charcoal text. Small mint/grey symbols represent Snooker, Badminton, Cricket, Football, Basketball and Tennis; mobile uses a quiet six-icon row beneath the copy.

## Replace branding

- `login/brand.ftl`: reusable hero and panel-brand markup, shared by login and account-action pages.
- `login/messages/messages_en.properties`: `arenaBrandName`, `arenaHeroHeading`, `arenaHeroSubtitle`, eyebrow, feature and tagline labels. `arenaWelcomeTitle` is the login panel title. Keep other locale bundles in sync if adding translations.
- `login/theme.properties`: `arenaLogo` is the theme-local path to the logo (currently `img/arena-mark.svg`).
- `login/resources/css/arena-login-v4.css`: the `.arena-sport` rules control decorative symbol size and placement. The page uses the marketing palette: `--arena-page: #101D27` (dark stadium) with soft radial glows, orange `--arena-primary: #FF9140` actions with navy text, and Barlow Condensed for the hero heading. No full-page image is used. Rename this file (bump the version) when changing it, because Keycloak serves theme resources with a 30-day cache. Brand, surfaces, text, radius and shadow use `--arena-*` variables.
- `login/resources/img/arena-hero.svg`: lightweight, reusable SVG symbols named `snooker`, `badminton`, `cricket`, `football`, `basketball` and `tennis`. `brand.ftl` references these IDs with external SVG `use` elements inside an `aria-hidden` decoration layer. Replace individual symbol paths to swap illustrations. It contains no text, scripts, raster data or external requests.
- `login/resources/fonts/`: self-hosted Inter and its existing OFL license.

Paths above are relative to `keycloak/themes/arena-login`. Add any new public resources to `keycloak/theme-assets.txt` so the deployment permission normalizer recognizes them. Do not add credentials or environment-specific content to static theme files.

## Shared pages and authentication scope

`login/template.ftl` is a presentation-only override of the Keycloak 26.5.3 parent layout. It replaces the realm masthead with the shared hero and inserts the shared panel brand. All parent scripts, nested sections, validation display, locale controls, alternate-authentication forms and action URLs remain intact. Review this override against the official parent whenever upgrading Keycloak; the offline renderer checks authentication script equivalence.

Login retains the existing field/button/password/passkey/social macros and form POST to `url.loginAction`. Forgot password and password update remain inherited. Verification, action/info, setup completion and error screens inherit the same new shared layout. The existing custom `info.ftl` and its server-controlled continuation links are unchanged.

The existing invitation-only presentation remains: public registration is hidden. This does not change the realm's existing `registrationAllowed` setting. No Angular, OAuth2, redirect, token, BFF, role, scope, claim or tenant authorization behavior is changed.

## Deployment

Deploy the updated infrastructure theme directory through its existing read-only mount at `/opt/keycloak/themes`. An Angular/BFF image deployment alone will not update this page. Keep the existing `arena-login` theme selection; no realm import, provider rebuild or database migration is needed.

Ensure directories are 755 and public files 644 using the existing asset-manifest permission normalizer. Refresh Keycloak theme/template/static caches through the controlled restart/recreation process, then hard-refresh the browser or use an incognito window. No service startup or deployment is performed by this implementation.

Before SIT acceptance, test dedicated Owner and Staff accounts through ArenaOps's normal sign-in entry point and confirm return via the existing callback/BFF to their authorized workspace. Also test actual reset-email delivery, verification, invitation setup and expired links. Offline rendering/browser checks cannot prove live identity or email behavior.

## Offline validation without services

Prerequisites: Java 17+, unzip, Node, Chromium for an existing `@playwright/test` installation, plus official Maven Central artifacts `org.keycloak:keycloak-themes:26.5.3`, `org.keycloak:keycloak-themes-vendor:26.5.3` and `org.freemarker:freemarker:2.3.34`.

```sh
KEYCLOAK_THEME_JAR=/path/keycloak-themes-26.5.3.jar \
KEYCLOAK_THEME_VENDOR_JAR=/path/keycloak-themes-vendor-26.5.3.jar \
FREEMARKER_JAR=/path/freemarker-2.3.34.jar \
PLAYWRIGHT_MODULE=/path/to/arena-ui/node_modules/@playwright/test \
bash tests/theme/validate-login-ui.sh /tmp/arena-login-hero-validation
```

The harness renders 15 real template states, including password reset/update, email verification/resend, setup completion, info and error. Playwright checks seven viewports (360×800, 390×844, 430×932, 768×1024, 1024×768, 1440×900, 844×390) in both light and dark system modes. It checks desktop split placement/mobile stacking, artwork/font/logo loading, horizontal overflow, field bindings, keyboard focus, password toggle, reset navigation and synthetic form POST. Requests are intercepted locally. Results and screenshots are written under the supplied output directory.
