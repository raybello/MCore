"""Probe public Markdown destinations twice, grouped by owning unit or docs area."""
import collections
import ipaddress
import json
import re
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def destination(raw):
    # Never send source context, contact data, credentials or query strings.
    try:
        url = urllib.parse.urlsplit(raw)
        if (url.scheme != 'https' or not url.hostname or url.port or url.username
                or url.query or '@' in urllib.parse.unquote(raw)
                or url.hostname.endswith(('.local', '.internal', 'raybello.com'))
                or url.hostname in {'github.com', 'raw.githubusercontent.com', 'raybello.github.io'}):
            return
        return url._replace(fragment='').geturl()
    except ValueError:
        return


def failed(url):
    try:
        host = urllib.parse.urlsplit(url).hostname
        if any(not ipaddress.ip_address(addr[4][0]).is_global
               for addr in socket.getaddrinfo(host, 443)):
            return False
        req = urllib.request.Request(url, headers={'User-Agent': 'DocumentationLinkCheck/1'})
        with urllib.request.build_opener(NoRedirect).open(req, timeout=8):
            return False
    except urllib.error.HTTPError as error:
        return error.code in (404, 410) or error.code >= 500
    except (OSError, ValueError):
        return True


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True)


def main():
    units = yaml.safe_load(Path('00-program/units.yaml').read_text())['units']
    owners = {u['path'] + '/': u['id'] for u in units}
    links = collections.defaultdict(list)
    for path in subprocess.check_output(['git', 'ls-files', '*.md'], text=True).splitlines():
        if not path.startswith(('docs/', 'platform/', 'stations/', '00-program/', 'gtm/')):
            continue
        owner = next((uid for prefix, uid in owners.items() if path.startswith(prefix)),
                     'PGM-REQ' if path.startswith('00-program/') else 'GTM-DOC')
        for number, line in enumerate(Path(path).read_text(errors='replace').splitlines(), 1):
            for raw in re.findall(r'\]\((https://[^\s)]+)\)', line):
                url = destination(raw)
                if url:
                    links[url].append((owner, path, number))
    reports = collections.defaultdict(set)
    pending = list(links)
    for attempt in range(2):
        if attempt and pending:
            time.sleep(60)
        for url in pending.copy():
            time.sleep(2)
            if not failed(url):
                pending.remove(url)
        print(f"Pass {attempt + 1}: {len(pending)} failures across {len(links)} destinations", flush=True)
    for url in pending:
        for owner, path, line in links[url]:
            reports[owner].add(f'- `{path}:{line}`')
    for owner, lines in reports.items():
        title = f'[docs] External link failures · {owner}'
        issues = json.loads(gh('issue', 'list', '--search', title + ' in:title',
                               '--json', 'title,number'))
        issue = next((i['number'] for i in issues if i['title'] == title), None)
        action = ['edit', str(issue)] if issue else ['create', '--title', title]
        print(owner, len(lines), action[0], flush=True)
        gh('issue', *action, '--body', 'Failed on two passes. Check the destinations at these source lines.\n\n'
           + '\n'.join(sorted(lines)))


if __name__ == '__main__':
    main()
