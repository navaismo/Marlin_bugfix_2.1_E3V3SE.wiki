#!/usr/bin/env python3
"""Validate the follow-up Markdown, diagram, SVGs and binary-safe manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote,urlsplit
import xml.etree.ElementTree as ET
from markdown_it import MarkdownIt

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'evidence/ms35774-closure'
H=BASE/'hybrid-2026-12-21'
RAW='https://raw.githubusercontent.com/wiki/navaismo/Marlin_bugfix_2.1_E3V3SE/'

def document(path):
    return path if path.is_file() else Path(str(path)+'.download')


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--fallback-wiki',type=Path)
    args=parser.parse_args()
    md=MarkdownIt('commonmark',{'html':True}).enable('table')
    paths=[ROOT/'MS35774-Closing-the-UART-Investigation.md',ROOT/'The-UART-problem.md',
           document(BASE/'PROVENANCE.md'),document(BASE/'VALIDATION.md'),document(BASE/'REPRODUCING.md'),document(H/'REVIEW.md')]
    links=0
    for p in paths:
        s=p.read_text(); assert s.endswith('\n') and s.count('```')%2==0,p
        assert not any(l.endswith((' ','\t')) for l in s.splitlines()),p
        for token in md.parse(s):
            for c in token.children or []:
                target=c.attrGet('href') if c.type=='link_open' else c.attrGet('src') if c.type=='image' else None
                if not target: continue
                u=urlsplit(target)
                if target.startswith(RAW):
                    q=(ROOT/unquote(target[len(RAW):].split('#',1)[0])).resolve()
                elif u.scheme or target.startswith('//'):
                    continue
                else:
                    q=(p.parent/unquote(u.path)).resolve() if u.path else p
                choices=[q,q.with_suffix('.md'),document(q)]
                if args.fallback_wiki:
                    choices += [args.fallback_wiki/v.relative_to(ROOT) for v in choices if v.is_relative_to(ROOT)]
                found=next((v for v in choices if v.is_file()),None)
                assert found,(p,target)
                if u.fragment and (found.suffix=='.md' or found.name.endswith('.md.download')):
                    heads=re.findall(r'^#+\s+(.+)$',found.read_text(),re.M)
                    slugs=[re.sub(r'[^\w\s-]','',h.lower()).replace(' ','-') for h in heads]
                    slugs += re.findall(r'<a\s+id="([^"]+)"',found.read_text())
                    assert unquote(u.fragment) in slugs,(p,target)
                links+=1
    article=paths[0].read_text()
    assert re.findall(r'^## (\d)\. ',article,re.M)==list('12345678')
    source=BASE/'reproduce/hybrid-decision.mmd'
    assert '```mermaid\n'+source.read_text()+'```' in article
    render=json.loads((H/'mermaid-validation.json').read_text())
    assert render['result']=='PASS' and render['source_sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
    for p in (ROOT/'images/ms35774-closure').glob('*.svg'):
        svg=ET.parse(p).getroot()
        assert svg.tag.endswith('svg') and 'viewBox' in svg.attrib
        assert any(e.tag.endswith('title') for e in svg.iter())
        assert not any(e.tag.endswith('script') for e in svg.iter())
    assert 'Project R89 is now concluded' not in article
    assert 'investigation remains open' in article
    assert 'R89-6' in article and 'Hypothesis' not in article  # headings use A/B/C prose labels
    count=0
    for line in (BASE/'SHA256SUMS').read_text().splitlines():
        sha,name=line.split('  ',1); p=ROOT/name
        assert p.resolve().is_relative_to(ROOT)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==sha,name
        count+=1
    print(json.dumps(dict(result='PASS',markdown_files=len(paths),local_links=links,
                         checksum_entries=count,mermaid='Mermaid 10.9.3 / Firefox',
                         hardware_access=False),indent=2))


if __name__=='__main__':main()
