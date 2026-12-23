#!/usr/bin/env python3
"""Build and recreate local Keycloak; startup registers the academy action.
Reads the existing mixed dev .env as data. Never prints secrets or emails users.
"""
import os
import json
from pathlib import Path
import subprocess
import tempfile
from config import REQUIRED, DEV_MAIL_KEYS, load_config

root = Path(__file__).resolve().parents[1]
source = Path(os.environ.get('ARENAOPS_INFRA_ENV_FILE', root / '.env'))
allowed = set(REQUIRED) | DEV_MAIL_KEYS | {'ARENA_ENV', 'CADDY_BIND_IP'}
# Like dev-lan.py, exclude application-only settings from the infrastructure parser.
with tempfile.TemporaryDirectory(prefix='arena-keycloak-start-') as directory:
    filtered = Path(directory) / 'runtime.env'
    filtered.touch(mode=0o600)
    filtered.write_text('\n'.join(line for line in source.read_text().splitlines()
                                  if line.partition('=')[0].strip() in allowed) + '\n')
    config = load_config(filtered)
    if config['ARENA_ENV'] != 'dev':
        raise SystemExit('This command only starts development Keycloak.')
    for key in ('BREVO_SMTP_USERNAME', 'BREVO_SMTP_PASSWORD', 'ARENAOPS_MAIL_FROM'):
        if not config.get(key):
            raise SystemExit(key + ' is required for staff setup email.')
    application = Path(os.environ.get('ARENAOPS_APPLICATION_ROOT', root.parent / 'arenops')).resolve()
    subprocess.run(['mvn', '--batch-mode', '-f', str(application / 'keycloak/academy-provider/pom.xml'), 'package'], check=True)
    subprocess.run(['bash', str(root / 'scripts/normalize-theme-permissions.sh')], check=True)
    environment = {**os.environ, **config, 'ARENAOPS_APPLICATION_ROOT': str(application), 'ARENAOPS_INFRA_ENV_FILE': str(filtered)}
    # Preserve the existing local Postgres project/network, including older manual Compose launches.
    labels = subprocess.run(['docker', 'inspect', 'dev-postgres', '--format', '{{json .Config.Labels}}'], capture_output=True, text=True)
    networks = subprocess.run(['docker', 'inspect', 'dev-postgres', '--format', '{{json .NetworkSettings.Networks}}'], capture_output=True, text=True)
    if labels.returncode or networks.returncode:
        raise SystemExit('Start local dev-postgres first; this command recreates only Keycloak.')
    database_labels = json.loads(labels.stdout) or {}
    database_networks = json.loads(networks.stdout)
    if len(database_networks) != 1:
        raise SystemExit('Expected one local Postgres network; refusing to choose an ambiguous network.')
    project = database_labels.get('com.docker.compose.project', config['COMPOSE_PROJECT_NAME'])
    environment['ARENAOPS_NETWORK'] = next(iter(database_networks))
    environment['COMPOSE_PROJECT_NAME'] = project
    command = ['docker', 'compose', '--env-file', '/dev/null', '--project-name', project,
               '-f', str(root / 'docker/docker-compose.infra.yaml'), '-f', str(root / 'docker/docker-compose.dev.yaml')]
    subprocess.run(command + ['config', '--quiet'], env=environment, check=True)
    subprocess.run(command + ['up', '-d', '--no-deps', '--force-recreate', '--wait', '--wait-timeout', '360', 'keycloak'], env=environment, check=True)
    print('Development Keycloak recreated with automatic academy action and SMTP configuration.')
