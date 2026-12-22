#!/usr/bin/env python3
"""Render one local conceptual Mermaid diagram with headless Firefox."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'evidence/ms35774-closure/reproduce/hybrid-decision.mmd'
DEST = ROOT / 'images/ms35774-closure/hybrid-decision.svg'
URL = 'https://cdn.jsdelivr.net/npm/mermaid@10.9.3/dist/mermaid.min.js'
LIBRARY_SHA256 = '5a8ec91820bd55afef049068489369910e5d6ce70c8103952f27e29d3e76e8bc'


def main():
    with tempfile.TemporaryDirectory(prefix='r89-mermaid-') as directory:
        directory = Path(directory)
        cache = Path(tempfile.gettempdir()) / 'r89-mermaid-10.9.3.js'
        library = (cache.read_bytes() if cache.exists()
                   else urllib.request.urlopen(URL, timeout=40).read())
        assert hashlib.sha256(library).hexdigest() == LIBRARY_SHA256
        cache.write_bytes(library)
        (directory / 'mermaid.js').write_bytes(library)
        (directory / 'index.html').write_text(
            '<!doctype html><meta charset="utf-8"><body>'
            '<script src="mermaid.js"></script></body>')
        profile = directory / 'profile'
        profile.mkdir()
        port = 28289
        (profile / 'user.js').write_text(
            'user_pref("marionette.port", %d);\n'
            'user_pref("browser.shell.checkDefaultBrowser", false);\n'
            'user_pref("datareporting.policy.dataSubmissionEnabled", false);\n'
            'user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);\n'
            % port)
        env = dict(os.environ, MOZ_HEADLESS='1')
        with (directory / 'firefox.log').open('w') as log:
            process = subprocess.Popen(
                ['/usr/bin/firefox', '--headless', '--no-remote',
                 '--profile', str(profile), '--marionette'],
                env=env, stdout=log, stderr=log)
            connection = None
            try:
                for attempt in range(80):
                    try:
                        connection = socket.create_connection(
                            ('127.0.0.1', port), timeout=1)
                        break
                    except OSError:
                        if process.poll() is not None:
                            raise RuntimeError((directory / 'firefox.log').read_text())
                        time.sleep(.25)
                if connection is None:
                    raise RuntimeError('Marionette did not start')
                connection.settimeout(40)
                reader = connection.makefile('rb')

                def receive():
                    length = b''
                    while True:
                        char = reader.read(1)
                        if char == b':':
                            break
                        if not char:
                            raise RuntimeError('Marionette disconnected')
                        length += char
                    return json.loads(reader.read(int(length)))

                receive()  # protocol greeting
                request_id = 0

                def command(name, parameters):
                    nonlocal request_id
                    request_id += 1
                    payload = json.dumps([0, request_id, name, parameters]).encode()
                    connection.sendall(str(len(payload)).encode()+b':'+payload)
                    result = receive()
                    assert result[:2] == [1, request_id], result
                    if result[2] is not None:
                        raise RuntimeError(result[2])
                    value = result[3]
                    return value.get('value', value) if isinstance(value, dict) else value

                command('WebDriver:NewSession', {'capabilities': {}})
                command('WebDriver:SetTimeouts', {'script': 30000})
                command('WebDriver:Navigate', {'url': (directory / 'index.html').as_uri()})
                rendered = command('WebDriver:ExecuteAsyncScript', {
                    'script': '''
                        const done = arguments[arguments.length - 1];
                        window.mermaid.initialize({startOnLoad: false,
                            securityLevel: "strict", theme: "base",
                            flowchart: {htmlLabels: false},
                            themeVariables: {fontFamily: "DejaVu Sans",
                                primaryColor: "#eaf3f9", primaryTextColor: "#222222",
                                primaryBorderColor: "#0072B2", lineColor: "#555555"}});
                        window.mermaid.render("r89Conclusion", arguments[0])
                            .then(result => done({svg: result.svg}))
                            .catch(error => done({error: error.message}));
                    ''', 'args': [SOURCE.read_text()], 'newSandbox': True})
                if 'error' in rendered:
                    raise RuntimeError(rendered['error'])
                svg = rendered['svg']
                root = ET.fromstring(svg)
                assert root.tag.endswith('svg')
                # Keep plain SVG text and a white background for SVG viewers.
                x, y, width, height = root.attrib['viewBox'].split()
                background = ('<rect x="%s" y="%s" width="%s" height="%s" '
                              'fill="white"/>' % (x, y, width, height))
                opening = svg.index('>') + 1
                svg = (svg[:opening] + '<title>Project R89 concluded</title>'
                       '<desc>Conceptual research and decision flow; '
                       'not a causal proof of extrusion failure.</desc>'
                       + background + svg[opening:])
                DEST.write_text(svg + '\n')
                report = dict(renderer='Mermaid 10.9.3 in headless Firefox',
                              library_url=URL,
                              library_sha256=hashlib.sha256(library).hexdigest(),
                              source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                              result='PASS')
                (ROOT / 'evidence/ms35774-closure/hybrid-2026-12-21/mermaid-validation.json').write_text(
                    json.dumps(report, indent=2)+'\n')
                print(json.dumps(report, indent=2))
                command('WebDriver:DeleteSession', {})
            finally:
                if connection is not None:
                    connection.close()
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == '__main__':
    main()
