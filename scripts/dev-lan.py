#!/usr/bin/env python3
"""Allow an explicit private IPv4 DEV UI origin without wildcard redirects."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import tempfile
import urllib.parse
import urllib.request

from config import REQUIRED, load_config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('address')
    parser.add_argument('--port', type=int, default=4200)
    args = parser.parse_args()
    address = ipaddress.IPv4Address(args.address)
    if not any(address in ipaddress.IPv4Network(network) for network in
               ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')):
        parser.error('Use an RFC1918 private LAN address')
    if not 1024 <= args.port <= 65535:
        parser.error('Use a port between 1024 and 65535')
    root = Path(__file__).resolve().parent.parent
    allowed = set(REQUIRED) | {'ARENA_ENV', 'CADDY_BIND_IP'}
    source = Path(os.environ.get('ARENAOPS_INFRA_ENV_FILE', root / '.env'))
    fd, filename = tempfile.mkstemp(prefix='arena-dev-lan-')
    try:
        with os.fdopen(fd, 'w') as output:
            output.write('\n'.join(line for line in source.read_text().splitlines()
                                   if line.partition('=')[0].strip() in allowed) + '\n')
        config = load_config(filename)
    finally:
        os.unlink(filename)
    if config['ARENA_ENV'] != 'dev':
        parser.error('This command only accepts DEV configuration')
    origin = f'http://{address}:{args.port}'
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    base = config['KC_BASE_URL']
    token_body = urllib.parse.urlencode(dict(client_id='admin-cli', grant_type='password',
        username=config['KC_ADMIN_USERNAME'], password=config['KC_ADMIN_PASSWORD'])).encode()
    with opener.open(base + '/realms/master/protocol/openid-connect/token', token_body, timeout=10) as response:
        token = json.load(response)['access_token']
    headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}

    def request(path, method='GET', data=None):
        req = urllib.request.Request(base + '/admin/realms/arena-dev' + path,
            data=json.dumps(data).encode() if data is not None else None,
            headers=headers, method=method)
        with opener.open(req, timeout=10) as response:
            body = response.read()
            return json.loads(body) if body else None

    clients = request('/clients?clientId=arena-ui')
    if len(clients) != 1:
        raise RuntimeError('Expected exactly one DEV arena-ui client')
    client = clients[0]
    for key, value in [('redirectUris', origin + '/login/callback'), ('webOrigins', origin)]:
        if value not in client.setdefault(key, []):
            client[key].append(value)
    attributes = client.setdefault('attributes', {})
    logout = attributes.get('post.logout.redirect.uris', '').split('##')
    if origin + '/' not in logout:
        logout.append(origin + '/')
    attributes['post.logout.redirect.uris'] = '##'.join(filter(None, logout))
    request('/clients/' + client['id'], 'PUT', client)
    print('Allowed DEV UI origin: ' + origin)


if __name__ == '__main__':
    main()
