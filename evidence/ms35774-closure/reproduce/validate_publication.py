#!/usr/bin/env python3
"""Validate local article/assets and checksums; no network or printer access."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'evidence/ms35774-closure'
ARTICLE = ROOT / 'MS35774-Closing-the-UART-Investigation.md'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--existing-wiki', type=Path, default=ROOT)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    existing = args.existing_wiki.resolve()
    markdown = MarkdownIt('commonmark', {'html': True}).enable('table')
    links, external = [], set()
    paths = ([ARTICLE] + sorted(BASE.rglob('*.md')))
    for path in paths:
        text = path.read_text()
        assert text.count('```') % 2 == 0, path
        assert all(not line.endswith((' ', '\t'))
                   for line in text.splitlines()), path
        assert text.endswith('\n'), path
        tokens = markdown.parse(text)
        for token in tokens:
            if token.type != 'inline':
                continue
            for child in token.children or []:
                target = (child.attrGet('href') if child.type == 'link_open'
                          else child.attrGet('src') if child.type == 'image'
                          else None)
                if target is None:
                    continue
                url = urlsplit(target)
                if url.scheme in ('https', 'http'):
                    external.add(target)
                    continue
                relative = unquote(url.path)
                resolved = (path.parent / relative).resolve() if relative else path
                assert resolved.is_relative_to(ROOT), target
                candidates = [resolved, resolved.with_suffix('.md')]
                candidates += [existing / p.relative_to(ROOT)
                               for p in candidates]
                found = next((p for p in candidates if p.is_file()), None)
                assert found, (path.name, target)
                if url.fragment and found.suffix == '.md':
                    headings = re.findall(r'^#{1,6}\s+(.+)$',
                                          found.read_text(), re.M)
                    slugs = []
                    for heading in headings:
                        heading = re.sub(r'[^\w\s-]', '', heading.lower())
                        slugs.append(heading.replace(' ', '-'))
                    assert unquote(url.fragment) in slugs, target
                links.append(dict(file=str(path.relative_to(ROOT)), target=target))

    sections = re.findall(r'^## (\d)\. (.+)$', ARTICLE.read_text(), re.M)
    assert [n for n, _ in sections] == list('12345678')
    diagram = (BASE / 'reproduce/conclusion.mmd').read_text().strip()
    assert '```mermaid\n'+diagram+'\n```' in ARTICLE.read_text()
    render = json.loads((BASE / 'mermaid-validation.json').read_text())
    assert render['result'] == 'PASS'
    assert render['source_sha256'] == digest(BASE / 'reproduce/conclusion.mmd')
    for path in sorted((ROOT / 'images/ms35774-closure').glob('*.svg')):
        svg = ET.parse(path).getroot()
        assert svg.tag.endswith('svg') and 'viewBox' in svg.attrib
        assert not any(e.tag.endswith('script') for e in svg.iter()), path
        assert any(e.tag.endswith('title') for e in svg.iter()), path

    home = (ROOT / 'Home.md').read_text()
    line = next(line for line in home.splitlines() if '[The UART Problem]' in line)
    new = '- [MS35774 — Closing the UART Investigation](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/MS35774-Closing-the-UART-Investigation)'
    assert line+'\n'+new+'\n' in home
    preserved = 0
    if args.baseline:
        baseline = json.loads(args.baseline.read_text())
        for name, sha in baseline.items():
            if name == 'Home.md':
                continue
            assert digest(existing / name) == sha, name
            preserved += 1
        assert hashlib.sha256((home.replace(new+'\n', '')).encode()).hexdigest() == baseline['Home.md']

    # Check only selected publication files, not unrelated wiki assets.
    entries = (BASE / 'SHA256SUMS').read_text().splitlines()
    for entry in entries:
        sha, name = entry.split('  ', 1)
        path = ROOT / name
        assert path.resolve().is_relative_to(ROOT)
        assert path.suffix not in ('.bin', '.elf', '.sr')
        assert digest(path) == sha, name
        text = path.read_text()
        assert not re.search(r'(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|'
                             r'github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]+|'
                             r'(?i:api[_-]?key)\s*[:=]\s*["\'][A-Za-z0-9]{20,})',
                             text), name
        if '/source/' in name:
            assert not re.search(r'\bReceived \d|/home/|10\.1\.0\.', text), name
    print(json.dumps(dict(result='PASS', markdown_files=len(paths),
                          local_links_checked=len(links),
                          external_links=sorted(external),
                          checksum_entries=len(entries),
                          prior_files_preserved=preserved,
                          navigation='One entry immediately after The UART Problem',
                          mermaid='Rendered with Mermaid 10.9.3 / Firefox',
                          hardware_access=False), indent=2))


if __name__ == '__main__':
    main()
