from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ThemeInstallTests(unittest.TestCase):
    def fixture(self, directory):
        base=Path(directory);source=base/'source';target=base/'target'
        (source/'scripts').mkdir(parents=True)
        for name in ['normalize-theme-permissions.sh','install-static-themes.sh']:
            shutil.copy2(ROOT/'scripts'/name,source/'scripts'/name)
        shutil.copytree(ROOT/'keycloak/themes',source/'keycloak/themes')
        shutil.copy2(ROOT/'keycloak/theme-assets.txt',source/'keycloak/theme-assets.txt')
        (target/'keycloak/themes').mkdir(parents=True)
        (target/'keycloak/themes/old-unlisted.css').write_text('old public asset')
        secret=target/'keycloak/runtime.env';secret.write_text('private fixture');secret.chmod(0o600)
        return source,target,secret

    def install(self, source,target):
        return subprocess.run(['bash',str(source/'scripts/install-static-themes.sh'),str(source),str(target)],capture_output=True,text=True)

    def test_stale_files_backed_up_and_repeat_install_succeeds(self):
        with tempfile.TemporaryDirectory() as directory:
            source,target,secret=self.fixture(directory)
            for _ in range(2):
                result=self.install(source,target);self.assertEqual(result.returncode,0,result.stderr)
                self.assertFalse((target/'keycloak/themes/old-unlisted.css').exists())
                listed=set((source/'keycloak/theme-assets.txt').read_text().splitlines())
                actual={str(p.relative_to(target/'keycloak/themes')) for p in (target/'keycloak/themes').rglob('*') if p.is_file()}
                self.assertEqual(listed,actual)
                self.assertEqual(secret.read_text(),'private fixture');self.assertEqual(secret.stat().st_mode&0o777,0o600)
            backups=list((target/'.theme-backups').glob('*/old-unlisted.css'))
            self.assertEqual(len(backups),1);self.assertEqual(backups[0].read_text(),'old public asset')
            self.assertEqual((target/'.theme-backups').stat().st_mode&0o777,0o700)

    def test_invalid_source_does_not_replace_target(self):
        for fault in ['unlisted','missing','symlink']:
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as directory:
                source,target,secret=self.fixture(directory)
                if fault=='unlisted':(source/'keycloak/themes/unlisted.env').write_text('private fixture')
                elif fault=='missing':(source/'keycloak/themes/arena-login/login/login.ftl').unlink()
                else:(source/'keycloak/themes/link').symlink_to(secret)
                result=self.install(source,target);self.assertNotEqual(result.returncode,0)
                self.assertEqual((target/'keycloak/themes/old-unlisted.css').read_text(),'old public asset')
                self.assertFalse((target/'.theme-backups').exists())

    def test_deployment_replaces_themes_before_merge(self):
        text=(ROOT/'scripts/deploy-from-actions.sh').read_text()
        self.assertLess(text.index("bash '$staging/scripts/install-static-themes.sh'"),text.index("cp -a '$staging/docker'"))
