from pathlib import Path
import json
import unittest
ROOT = Path(__file__).resolve().parents[1]

class OnboardingThemeTests(unittest.TestCase):
    def test_action_labels_are_packaged_and_readable(self):
        login = ROOT / 'keycloak/themes/arena-login/login'
        pairs = [line.split('=', 1) for line in (login / 'messages/messages_en.properties').read_text().splitlines() if line and not line.startswith('#')]
        bundle = dict(pairs)
        self.assertEqual(len(bundle), len(pairs), 'Duplicate translation keys')
        for action in ('ARENA_STAFF_SETUP', 'VERIFY_EMAIL', 'UPDATE_PASSWORD'):
            label = bundle['requiredAction.' + action]
            self.assertNotIn(action, label)
            self.assertTrue(label.strip())
        manifest = (ROOT / 'keycloak/theme-assets.txt').read_text().splitlines()
        for filename in ('info.ftl', 'messages/messages_en.properties'):
            self.assertIn('arena-login/login/' + filename, manifest)
        for name in ('expiredActionTokenNoSessionMessage', 'expiredActionTokenSessionExistsMessage', 'invalidTokenRequiredActions', 'staleEmailVerificationLink', 'accountDisabledMessage'):
            self.assertTrue(bundle[name])

    def test_info_page_keeps_server_controlled_continuation_without_auto_redirect(self):
        template = (ROOT / 'keycloak/themes/arena-login/login/info.ftl').read_text()
        self.assertIn('href="${actionUri}"', template)
        self.assertIn('!skipLink??', template)
        self.assertIn('pageRedirectUri?has_content', template)
        self.assertNotIn('<script', template)
        self.assertNotIn('window.location', template)
        self.assertNotIn('http-equiv', template)

    def test_dev_login_destinations_are_explicit(self):
        realm = json.loads((ROOT / 'keycloak/realm/arena-realm.dev.template.json').read_text())
        client = next(c for c in realm['clients'] if c['clientId'] == 'arena-ui')
        self.assertIn('http://localhost:4200/login', client['redirectUris'])
        self.assertFalse(any('*' in uri for uri in client['redirectUris']))
        self.assertEqual(realm['loginTheme'], 'arena-login')
