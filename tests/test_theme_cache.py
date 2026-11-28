"""Presentation changes must use a new URL instead of stale cached theme CSS."""
from pathlib import Path
import hashlib
import unittest

ROOT=Path(__file__).resolve().parents[1]

class ThemeCacheTests(unittest.TestCase):
    def test_brand_stylesheet_filename_matches_content_hash(self):
        login=ROOT/'keycloak/themes/arena-login/login'
        properties=dict(line.split('=',1) for line in (login/'theme.properties').read_text().splitlines() if '=' in line and not line.startswith('#'))
        asset=properties['styles'].split()[-1]
        css=login/'resources'/asset
        digest=hashlib.sha256(css.read_bytes()).hexdigest()[:12]
        self.assertEqual(css.name,f'arena-login-{digest}.css')
        self.assertIn('arena-login/login/resources/'+asset,(ROOT/'keycloak/theme-assets.txt').read_text().splitlines())
        self.assertIn(css.name,(ROOT/'scripts/validate-theme.sh').read_text())
