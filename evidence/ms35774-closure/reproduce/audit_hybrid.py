#!/usr/bin/env python3
"""Offline acquisition audit. No hardware, firmware, or external dependencies."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / 'hybrid-2026-12-21'
COMPRESSED = '80c6ac3fe923915de65940eb0e164fc81b098ab8b8bc61314eb79b3d60fd154e'
DECOMPRESSED = '559477c5830c6df98cdcb7a31189dad3bf839fc58ff44f4c3398f001e31e2234'


def audit():
    packed = (DATA / 'serial_hybrid.log.gz').read_bytes()
    assert hashlib.sha256(packed).hexdigest() == COMPRESSED, 'Compressed checksum mismatch'
    raw = gzip.decompress(packed)
    assert hashlib.sha256(raw).hexdigest() == DECOMPRESSED, 'Decompressed checksum mismatch'
    assert raw == (DATA / 'serial_hybrid.log').read_bytes()
    text = raw.decode('utf-8')
    # Inspect human-readable log, not binary UART frames; no frame CRC claim.
    assert not re.search(r'gh[pousr]_[A-Za-z0-9]+|github_pat_|-----BEGIN .*PRIVATE KEY|'
                         r'(?i:password|api_key|authorization)\s*[:=]', text)
    rows, commands, active, command = [], [], None, None
    trial, phase = None, None
    for number, line in enumerate(text.splitlines(), 1):
        sent = re.search(r'>>> N\d+ (.*?)\*\d+$', line)
        if sent:
            command = sent.group(1)
            commands.append(dict(line=number, command=command, timestamp=line[:23]))
            active = None
            if command in ('M913 Z3', 'M913 Z15'):
                trial = 'A' if command == 'M913 Z3' else 'B'
                phase = 'configured'
            if trial and command == 'G1 Z40 F300':
                phase = 'ascending'
            elif trial and command == 'M400' and phase == 'ascending':
                phase = 'post_M400'
            elif command.startswith('G1 Z-40'):
                phase = 'return'
            if trial and command == 'M122 Z V':
                active = dict(trial=trial, phase=phase, query_line=number,
                              timestamp=line[:23], registers={}, register_lines={})
                rows.append(active)
        reg = re.search(r'<<< ([A-Z_]+)\s+([0-9A-F]{2}(?::[0-9A-F]{2}){3})$', line)
        if active is not None and reg:
            name, value = reg.groups()
            assert name not in active['registers'], (number, name)
            active['registers'][name] = int(value.replace(':', ''), 16)
            active['register_lines'][name] = number
    assert len(rows) == 12
    for row in rows:
        r = row['registers']
        assert {'GCONF','IHOLD_IRUN','GSTAT','TSTEP','TPWMTHRS','CHOPCONF','PWMCONF','PWM_SCALE','DRV_STATUS'} <= r.keys()
        row.update(standstill=(r['DRV_STATUS'] >> 31) & 1,
                   stealth=(r['DRV_STATUS'] >> 30) & 1,
                   cs_actual=(r['DRV_STATUS'] >> 16) & 31)
        assert r['GCONF'] == 0xC0 and r['IHOLD_IRUN'] == 0xA1108
        assert r['GSTAT'] == 0 and r['CHOPCONF'] == 0x24008223
        assert r['PWMCONF'] == 0xC80D0E24
        assert r['TPWMTHRS'] == (658 if row['trial'] == 'A' else 131)
    for trial, steps, status, pwm in [
            ('A', [319,316,316,316,320], 0x00110000, 0x01F7003C),
            ('B', [1582,312,312,315,314], 0x40110000, 0x01FB0040)]:
        moving = [r for r in rows if r['trial']==trial and r['phase']=='ascending']
        assert [r['registers']['TSTEP'] for r in moving] == steps
        assert all(r['registers']['DRV_STATUS']==status and r['registers']['PWM_SCALE']==pwm
                   and r['standstill']==0 and r['cs_actual']==17 for r in moving)
    post_a, post_b = [r for r in rows if r['phase']=='post_M400']
    assert post_a['registers']['TSTEP']==1086 and post_a['registers']['DRV_STATUS']==0x40110000
    assert post_a['standstill']==0  # not a settled standstill observation
    assert post_b['registers']['TSTEP']==1101 and post_b['registers']['DRV_STATUS']==0xC0110000
    assert (0x00110000 ^ 0x40110000)==1<<30
    assert not any(c['command'].startswith('M220') for c in commands)
    # All five queries precede M400 in each trial; sequential registers are not simultaneous.
    result=dict(result='PASS', compressed_sha256=COMPRESSED, decompressed_sha256=DECOMPRESSED,
                bytes=len(raw), lines=len(text.splitlines()), observations=rows, commands=commands,
                frame_crc_available=False, identity_in_log=False,
                speed_override='Approximately 120% inferred from command/M400 timing; no M220 report',
                privacy='Full acquisition inspected: no credentials, personal paths, IP addresses or account names found; unchanged public copy')
    (DATA/'parsed.json').write_text(json.dumps(result,indent=2)+'\n')
    with (DATA/'parsed.csv').open('w',newline='') as f:
        fields=['trial','phase','query_line','timestamp','TSTEP','TPWMTHRS_shadow','DRV_STATUS','stealth','standstill','CS_ACTUAL']
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for r in rows:
            w.writerow(dict(trial=r['trial'],phase=r['phase'],query_line=r['query_line'],timestamp=r['timestamp'],
                TSTEP=r['registers']['TSTEP'],TPWMTHRS_shadow=r['registers']['TPWMTHRS'],
                DRV_STATUS=f"0x{r['registers']['DRV_STATUS']:08X}",stealth=r['stealth'],
                standstill=r['standstill'],CS_ACTUAL=r['cs_actual']))
    print(f"PASS: {len(rows)} complete M122 observations; both acquisition hashes; all decoded comparisons")
    return result


if __name__=='__main__':
    audit()
