import json
from pathlib import Path
import unittest
ROOT=Path(__file__).parents[1]
class AndroidRedirectTemplateTest(unittest.TestCase):
 def client(self,env,name='arena-ui'):
  realm=json.loads((ROOT/f'keycloak/realm/arena-realm.{env}.template.json').read_text())
  return next(c for c in realm['clients'] if c['clientId']==name)
 def test_sit_allows_only_exact_native_login_and_logout(self):
  c=self.client('sit');self.assertIn('in.arenaops.app://auth/login/callback',c['redirectUris'])
  self.assertIn('in.arenaops.app://auth/logout',c['attributes']['post.logout.redirect.uris'].split('##'))
  self.assertFalse(any('*' in uri for uri in c['redirectUris']))
 def test_sit_web_and_pkce_are_preserved(self):
  c=self.client('sit');self.assertIn('https://sit.arenaops.in/login/callback',c['redirectUris'])
  self.assertIn('https://sit.arenaops.in/',c['attributes']['post.logout.redirect.uris'].split('##'))
  self.assertTrue(c['standardFlowEnabled']);self.assertFalse(c['directAccessGrantsEnabled'])
  self.assertEqual('S256',c['attributes']['pkce.code.challenge.method'])
  self.assertEqual(['https://sit.arenaops.in'],c['webOrigins'])
 def test_production_has_no_sit_android_scheme(self):
  c=self.client('prod');self.assertFalse(any(uri.startswith('in.arenaops.app:') for uri in c['redirectUris']))
  self.assertNotIn('in.arenaops.app:',c['attributes']['post.logout.redirect.uris'])
 def test_bff_does_not_receive_native_redirect(self):
  c=self.client('sit','arena-bff');self.assertNotIn('in.arenaops.app://auth/login/callback',c.get('redirectUris',[]))
if __name__=='__main__':unittest.main()
