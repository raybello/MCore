"""Probe public Markdown destinations twice, grouped by owning unit or docs area."""
import collections
import http.client
import ipaddress
import json
import os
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


BOT_BLOCKERS = ('homedepot.ca', 'rs-online.com', 'edmundoptics.com')
DEFINITIVE = {'HTTP 404', 'HTTP 410', 'NXDOMAIN'}


def nxdomain(host):
    # getaddrinfo also reports EAI_NONAME for a valid name with no A/AAAA records.
    if not re.fullmatch(r'[a-z0-9][a-z0-9.-]*', host):
        return False
    try:
        answer = subprocess.run(['dig', '+tries=1', '+time=3', '+noall', '+comments',
                                 host.rstrip('.') + '.', 'A'], capture_output=True,
                                text=True, timeout=5)
        return answer.returncode == 0 and 'status: NXDOMAIN,' in answer.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def probe(url):
    host = urllib.parse.urlsplit(url).hostname
    try:
        if any(not ipaddress.ip_address(addr[4][0]).is_global
               for addr in socket.getaddrinfo(host, 443)):
            return 'non-public address'
        # Use GET on both passes. Some sites reject HEAD or content negotiation
        # without a browser-compatible Accept header. Never download the body.
        req = urllib.request.Request(url, method='GET', headers={
            'User-Agent': 'DocumentationLinkCheck/1',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        })
        with urllib.request.build_opener(NoRedirect).open(req, timeout=8):
            return 'ok'
    except urllib.error.HTTPError as error:
        error.close()
        return f'HTTP {error.code}'
    except socket.gaierror:
        return 'NXDOMAIN' if nxdomain(host) else 'DNS error'
    except (OSError, ValueError, http.client.HTTPException) as error:
        return type(getattr(error, 'reason', error)).__name__


def audit(links):
    history = {}
    pending = []
    for url in links:
        host = urllib.parse.urlsplit(url).hostname.rstrip('.')
        if any(host == site or host.endswith('.' + site) for site in BOT_BLOCKERS):
            history[url] = ['bot-blocking retailer']
        else:
            pending.append(url)
            history[url] = []
    for attempt in range(2):
        if attempt and pending:
            time.sleep(60)
        for url in pending.copy():
            time.sleep(2)
            result = probe(url)
            history[url].append(result)
            if result == 'ok':
                pending.remove(url)
        print(f'Pass {attempt + 1}: {len(pending)} unresolved probes', flush=True)
    dead = {url for url, results in history.items()
            if len(results) == 2 and all(result in DEFINITIVE for result in results)}
    uncertain = {url for url, results in history.items() if results[-1] != 'ok'} - dead
    summary = ['## External link audit', '',
               f'{len(links)} destinations, {len(dead)} dead, {len(uncertain)} unverifiable.']
    for label, urls in [('Dead', dead), ('Unverifiable', uncertain)]:
        summary.extend(['', f'### {label}', ''])
        for url in sorted(urls):
            locations = ', '.join(sorted({f'`{p}:{n}`' for _, p, n in links[url]}))
            summary.append(f"- `{urllib.parse.urlsplit(url).hostname}` ({' → '.join(history[url])}) {locations}")
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as output:
            print('\n'.join(summary), file=output)
    print(summary[2], flush=True)
    return {url: history[url] for url in sorted(dead)}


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
    for url, results in audit(links).items():
        for owner, path, line in links[url]:
            reports[owner].add(f"- `{path}:{line}` · `{urllib.parse.urlsplit(url).hostname}` · {' → '.join(results)}")
    for owner, lines in reports.items():
        title = f'[docs] External link failures · {owner}'
        issues = json.loads(gh('issue', 'list', '--search', title + ' in:title',
                               '--json', 'title,number'))
        issue = next((i['number'] for i in issues if i['title'] == title), None)
        action = ['edit', str(issue)] if issue else ['create', '--title', title]
        print(owner, len(lines), action[0], flush=True)
        gh('issue', *action, '--body', 'Both passes returned HTTP 404, HTTP 410 or DNS NXDOMAIN. Check these source lines.\n\n'
           + '\n'.join(sorted(lines)))


if __name__ == '__main__':
    main()
