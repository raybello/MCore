"""Offline regression tests for the external documentation link workflow."""
import socket
import subprocess
import urllib.error
from unittest.mock import patch

from tools import audit_links as audit


def test_only_two_definitive_results_open_issues(tmp_path, monkeypatch):
    summary = tmp_path / 'summary'
    monkeypatch.setenv('GITHUB_STEP_SUMMARY', str(summary))
    outcomes = {
        'gone': ['HTTP 410', 'HTTP 404'],
        'missing': ['NXDOMAIN', 'NXDOMAIN'],
        'recovered': ['HTTP 404', 'ok'],
        'denied': ['HTTP 403', 'HTTP 404'],
        'busy': ['HTTP 429', 'HTTP 503'],
        'unstable': ['TimeoutError', 'ConnectionResetError'],
        'unknown': ['DNS error', 'DNS error'],
    }
    links = {f'https://example.org/{key}': [('UNIT', 'guide.md', i)]
             for i, key in enumerate(outcomes)}
    links['https://www.homedepot.ca/product'] = [('UNIT', 'guide.md', 8)]

    def probe(url):
        return outcomes[url.split('/')[-1]].pop(0)

    with patch.object(audit, 'probe', probe), patch.object(audit.time, 'sleep'):
        dead = audit.audit(links)
    assert set(dead) == {'https://example.org/gone', 'https://example.org/missing'}
    report = summary.read_text()
    assert '8 destinations, 2 dead, 5 unverifiable' in report
    assert 'bot-blocking retailer' in report
    assert 'guide.md:2' not in report
    assert 'HTTP 429 → HTTP 503' in report


def test_probe_uses_get_and_does_not_promote_server_errors():
    url = 'https://example.org/doc'
    with patch.object(socket, 'getaddrinfo', return_value=[]), \
            patch.object(audit.urllib.request, 'build_opener') as opener:
        request = opener.return_value.open
        request.side_effect = urllib.error.HTTPError(url, 502, 'Bad gateway', {}, None)
        assert audit.probe(url) == 'HTTP 502'
        sent = request.call_args.args[0]
        assert sent.get_method() == 'GET'
        assert 'text/html' in sent.get_header('Accept')


def test_dns_requires_explicit_nxdomain():
    with patch.object(socket, 'getaddrinfo', side_effect=socket.gaierror()), \
            patch.object(subprocess, 'run') as dig:
        dig.return_value.returncode = 0
        for status in ('NOERROR', 'SERVFAIL', 'NXDOMAIN'):
            dig.return_value.stdout = f'status: {status},'
            assert audit.probe('https://example.org/') == (
                'NXDOMAIN' if status == 'NXDOMAIN' else 'DNS error')
