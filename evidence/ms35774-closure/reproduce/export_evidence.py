#!/usr/bin/env python3
"""Export existing evidence; never connect to hardware or run its commands."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parents[1]
SCAN_NAMES = (
    'C13_MS35774_SCAN_20261219T004453.365974Z.jsonl',
    'C13_MS35774_SCAN_20261219T004628.133637Z.jsonl',
    'C13_MS35774_SCAN_20261219T004832.652985Z.jsonl',
    'C13_MS35774_SCAN_20261219T005057.781372Z.jsonl')
LOG_NAMES = (
    'C13_MS35774_PHASE3A_001.log',
    'C13_MS35774_PHASE3B_MRES_001.log',
    'C13_MS35774_PHASE3B_INTPOL_001.log',
    'C13_MS35774_PHASE3C_DEDGE_001.log',
    'C13_MS35774_PHASE4A_SPREADCYCLE_001.log',
    'C13_MS35774_PHASE4A_THRESHOLD_001.log')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--logs', type=Path, required=True)
    parser.add_argument('--scans', type=Path, required=True)
    parser.add_argument('--klipper', type=Path, required=True)
    parser.add_argument('--marlin-report', type=Path, required=True)
    args = parser.parse_args()
    output = BASE / 'source'
    output.mkdir(exist_ok=True)
    entries = []

    def save(path, name, public, transformation, mapping=None):
        original = path.read_bytes()
        (output / name).write_bytes(public)
        entry = dict(original_name=path.name,
                     original_sha256=digest(original),
                     original_bytes=len(original),
                     original_lines=len(original.splitlines()),
                     public_path='source/' + name,
                     public_sha256=digest(public), public_bytes=len(public),
                     transformation=transformation)
        if mapping is not None:
            entry['public_line_to_original_line'] = mapping
        entries.append(entry)

    for name in SCAN_NAMES:
        path = args.scans / name
        save(path, name, path.read_bytes(), 'None: byte-identical original.')
    for name in LOG_NAMES:
        path = args.logs / name
        lines = path.read_bytes().splitlines(keepends=True)
        selected = [(n, line) for n, line in enumerate(lines, 1)
                    if line.startswith((b'MSUART TX-', b'MSUART RX-',
                                        b'MSUART_DIAG ', b'MSUART_READ '))]
        save(path, name.replace('.log', '.public.log'),
             b''.join(line for _, line in selected),
             'Keep only MSUART frame/diagnostic/result lines, verbatim and '
             'in order. Omit RPC envelopes, request IDs and unrelated lines.',
             [n for n, _ in selected])

    # Decode only the historical G-code payload; discard every RPC identifier.
    path = args.logs / LOG_NAMES[-1]
    commands, source_lines = [], []
    allowed = ('MANUAL_STEPPER', 'MSUART_READ', 'SET_TMC_FIELD',
               'DUMP_TMC', 'G4', 'M400')
    for n, line in enumerate(path.read_text().splitlines(), 1):
        match = re.fullmatch(r"Received [^:]+: (b'.*')", line)
        if match is None:
            continue
        obj = json.loads(ast.literal_eval(match[1]))
        script = obj.get('params', {}).get('script', '')
        if not script:
            continue
        assert all(not line.strip() or line.split()[0] in allowed
                   for line in script.splitlines())
        commands.append('# Original capture line %d\n%s\n' % (n, script))
        source_lines.append(n)
    header = ('# HISTORICAL COMMAND PAYLOADS ONLY. Not executed by this package.\n'
              '# These experiments used no attached motors.\n\n')
    save(path, 'historical-command-payloads.txt',
         (header + '\n'.join(commands)).encode(),
         'Decode JSON params.script from Received bytes literals; keep only '
         'G-code text. Add historical-use header and source-line comments. '
         'Drop timestamps, RPC IDs and transport envelopes. Original lines: '
         + ', '.join(map(str, source_lines)))

    for name in ('tmc_uart.py', 'msuart_scan.py'):
        path = args.klipper / 'klippy' / 'extras' / name
        save(path, name + '.txt', path.read_bytes(),
             'Byte-identical source snapshot, .txt suffix for publication. '
             'Includes pre-existing uncommitted research changes; not a '
             'claim that an upstream commit contains these diagnostics.')
    path = args.marlin_report
    lines = path.read_bytes().splitlines(keepends=True)
    save(path, 'Marlin-M569-report.excerpt.txt', b''.join(lines[:15]),
         'Verbatim first 15 lines of historical structured research report; '
         'not an original UART capture.', list(range(1, 16)))

    (BASE / 'provenance.json').write_text(
        json.dumps({'schema_version': 1, 'files': entries}, indent=2) + '\n')
    print('Exported %d evidence files; original inputs unchanged.' % len(entries))


if __name__ == '__main__':
    main()
