#!/usr/bin/env python3
"""Independent, offline decoding of preserved UART and JSONL evidence."""
import collections
import hashlib
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'source'
PINS = {'stepper_x': 'PB12', 'stepper_y': 'PB13', 'stepper_z': 'PB14'}
PATTERN = re.compile(
    r'MSUART (TX-R|RX-R|TX-W) oid=(\d+) pin=(\w+) addr=([0-9A-F]{2}) '
    r'reg=([0-9A-F]{2}) frame=\[([^]]*)\] raw=\[([^]]*)\] '
    r'framing=(True|False) crc=(True|False)')


def crc(payload):
    # Polynomial long division, independent of Klipper's rolling CRC loop.
    bits = [(byte >> bit) & 1 for byte in payload for bit in range(8)]
    bits += [0] * 8
    polynomial = (1, 0, 0, 0, 0, 0, 1, 1, 1)  # x^8 + x^2 + x + 1
    for start in range(len(payload) * 8):
        if bits[start]:
            for offset, coefficient in enumerate(polynomial):
                bits[start + offset] ^= coefficient
    return sum(bit << (7 - n) for n, bit in enumerate(bits[-8:]))


def validate_frame(frame, raw, direction, reg, addr=0):
    assert len(frame) == (4 if direction == 'TX-R' else 8)
    packed = int.from_bytes(bytes.fromhex(raw), 'little')
    decoded = []
    for n in range(len(frame)):
        word = (packed >> (10 * n)) & 0x3ff
        assert word & 1 == 0 and word & 0x200, 'Invalid start/stop bit'
        decoded.append((word >> 1) & 0xff)
    assert packed >> (10 * len(frame)) == 0, 'Nonzero serial padding'
    assert decoded == frame, 'Packed bytes do not match printed frame'
    assert crc(frame[:-1]) == frame[-1], 'CRC mismatch'
    header = [5, 255, reg] if direction == 'RX-R' else [245, addr, reg]
    if direction == 'TX-W':
        header[2] |= 0x80
    assert frame[:3] == header, 'Wrong header/address/register'
    if direction != 'TX-R':
        return int.from_bytes(bytes(frame[3:7]), 'big')


def log_frames(path):
    frames = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.startswith(('MSUART TX-', 'MSUART RX-')):
            continue
        m = PATTERN.fullmatch(line)
        assert m, (path.name, n, 'Malformed trace')
        direction, oid, pin, addr, reg, frame, raw, framing, valid_crc = m.groups()
        frame = list(bytes.fromhex(frame))
        reg, addr = int(reg, 16), int(addr, 16)
        value = validate_frame(frame, raw, direction, reg, addr)
        assert framing == valid_crc == 'True'
        frames.append(dict(line=n, direction=direction, pin=pin, reg=reg,
                           addr=addr, value=value, frame=frame))
    return frames


def diagnostic_values(name, reg):
    text = (SOURCE / name).read_text()
    return [int(v, 16) for v in re.findall(
        r'^MSUART_DIAG MSUART_READ stepper_x REG=0x%02X '
        r'VALUE=0x([0-9A-F]+)' % reg, text, re.M)]


def main():
    assert crc([245, 0, 0]) == 0x0f
    assert crc([245, 0, 128, 0, 0, 1, 196]) == 0xef
    provenance = json.loads((BASE / 'provenance.json').read_text())
    for entry in provenance['files']:
        data = (BASE / entry['public_path']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry['public_sha256']
        if entry['transformation'].startswith('None:'):
            assert entry['original_sha256'] == entry['public_sha256']

    scans = []
    frame_count = 0
    for path in sorted(SOURCE.glob('*.jsonl')):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        session, summary = rows[0], rows[-1]
        assert session['type'] == 'session' and summary['type'] == 'summary'
        assert session['schema_version'] == 1
        assert session['board'] == 'CR4NS200320C13'
        assert session['chip'] == 'MS35774'
        assert session['identity_source'] == 'operator_supplied'
        assert session['timestamp_utc'] in path.name
        assert session['attempts_per_register'] == 1
        assert session['delay_seconds'] == 0.05
        assert session['klipper_version'] == '7336fc77-dirty'
        assert 0 <= session['start'] <= session['end'] <= 127
        if session['start'] != 6 or session['end'] != 6:
            assert session['experimental'] is True
        reads = rows[1:-1]
        expected_order, counters = [], {}
        for axis in session['steppers']:
            driver = session['drivers'][axis]
            assert driver == dict(pin=PINS[axis], uart_address=0,
                                  stepper_enable_name='manual_stepper '+axis)
            expected_order += [(axis, 'ifcnt_before', 2)]
            expected_order += [(axis, 'register', n) for n in range(
                session['start'], session['end'] + 1)]
            expected_order += [(axis, 'ifcnt_after', 2)]
            counters[axis] = {}
        assert [(r['stepper'], r['role'], r['register']) for r in reads
                ] == expected_order
        for row in reads:
            assert row['type'] == 'read' and row['error'] is None
            assert row['pin'] == PINS[row['stepper']]
            assert row['uart_address'] == 0
            reg = row['register']
            assert row['register_hex'] == '0x%02X' % reg
            for key, direction in (('tx', 'TX-R'), ('rx', 'RX-R')):
                trace = row[key]
                value = validate_frame(trace['frame'], trace['raw_hex'],
                                       direction, reg)
                frame_count += 1
                assert trace['crc_ok'] is trace['framing_ok'] is True
                if key == 'rx':
                    assert value == row['value_decimal']
            assert row['crc_ok'] is row['framing_ok'] is True
            assert row['value_hex'] == '0x%08X' % row['value_decimal']
            assert row['status'] == ('OK_NONZERO' if row['value_decimal']
                                      else 'OK_ZERO')
            if row['role'] != 'register':
                counters[row['stepper']][row['role']] = row['value_decimal']
        registers = [r for r in reads if r['role'] == 'register']
        counts = dict(queried=len(registers), valid=len(registers), invalid=0,
                      zero=sum(r['value_decimal'] == 0 for r in registers),
                      nonzero=sum(r['value_decimal'] != 0 for r in registers))
        for key, value in counts.items():
            assert summary[key] == value
        assert summary['requested'] == len(registers)
        for axis, values in counters.items():
            before, after = values['ifcnt_before'], values['ifcnt_after']
            assert summary['ifcnt'][axis] == dict(before=before, after=after,
                delta_mod256=(after-before) % 256, status='UNCHANGED')
        assert summary['completion'] == 'COMPLETED'
        assert summary['write_check'] == 'NO_CHANGE_OBSERVED'
        assert summary['no_concurrent_writes_observed'] is True
        assert summary['counter_wraparound_possible'] is True
        scans.append(dict(file=path.name, **counts,
                          axes=session['steppers'], ifcnt=summary['ifcnt']))
    assert [s['queried'] for s in scans] == [1, 16, 128, 384]
    assert (scans[-1]['zero'], scans[-1]['nonzero']) == (342, 42)

    captures = {}
    for path in sorted(SOURCE.glob('*.public.log')):
        frames = log_frames(path)
        assert frames and all(f['pin'] == 'PB12' for f in frames)
        captures[path.name] = dict(frames=len(frames), directions=dict(
            collections.Counter(f['direction'] for f in frames)))
        # Each diagnostic result must agree with its preceding raw RX frame.
        last = None
        for line in path.read_text().splitlines():
            m = PATTERN.fullmatch(line)
            if m and m[1] == 'RX-R':
                last = (int(m[5], 16), int.from_bytes(
                    bytes.fromhex(m[6])[3:7], 'big'))
            m = re.fullmatch(r'MSUART_DIAG MSUART_READ stepper_x '
                r'REG=0x([0-9A-F]+) VALUE=0x([0-9A-F]+) DEC=(\d+) CRC=OK',
                line)
            if m:
                assert last == (int(m[1], 16), int(m[2], 16))
                assert int(m[2], 16) == int(m[3])

    spread = log_frames(SOURCE / 'C13_MS35774_PHASE4A_SPREADCYCLE_001.public.log')
    request = [f for f in spread if f['direction'] == 'TX-W'
               and f['reg'] == 0 and f['value'] == 0x1c4]
    assert len(request) == 1
    request = request[0]
    after = next(f for f in spread if f['line'] > request['line']
                 and f['direction'] == 'RX-R' and f['reg'] == 0)
    between = [f for f in spread
               if request['line'] < f['line'] < after['line']]
    assert after['value'] == 0x1c0
    assert not any(f['direction'] == 'TX-W' for f in between)
    def nearest(reg, before):
        candidates = [f for f in spread if f['direction'] == 'RX-R'
                      and f['reg'] == reg
                      and (f['line'] < request['line'] if before
                           else f['line'] > request['line'])]
        return (candidates[-1] if before else candidates[0])['value']
    assert [nearest(2, True), nearest(2, False)] == [83, 84]
    assert nearest(0, True) == 0x1c0
    assert nearest(0x6f, True) == nearest(0x6f, False) == 0xc0120080

    seq_name = 'C13_MS35774_PHASE3A_001.public.log'
    seq = diagnostic_values(seq_name, 0x6a)
    assert seq[2:5] == [88, 104, 88]
    assert diagnostic_values(seq_name, 0x6b)[2:5] == [0xd3007f, 0xc60093, 0xd3007f]
    assert diagnostic_values(seq_name, 2)[2:5] == [26, 26, 26]
    seq_frames = log_frames(SOURCE / seq_name)
    enabled_baseline = next(f for f in seq_frames
                           if f['direction'] == 'RX-R'
                           and f['reg'] == 2 and f['value'] == 26)
    first = next(f for f in seq_frames
                 if f['line'] > enabled_baseline['line']
                 and f['direction'] == 'RX-R' and f['reg'] == 0x6a)
    assert first['value'] == 88
    stop = next(f for f in seq_frames if f['line'] > first['line']
                and f['direction'] == 'RX-R' and f['reg'] == 2)
    # The first following IFCNT is the forward result; include reverse too.
    stop = next(f for f in seq_frames if f['line'] > stop['line']
                and f['direction'] == 'RX-R' and f['reg'] == 2)
    assert not any(f['direction'] == 'TX-W' for f in seq_frames
                   if first['line'] < f['line'] < stop['line'])

    mres = diagnostic_values('C13_MS35774_PHASE3B_MRES_001.public.log', 0x6a)
    assert mres == [100, 108, 112, 144]
    chop = diagnostic_values('C13_MS35774_PHASE3B_MRES_001.public.log', 0x6c)
    assert [(v >> 24) & 15 for v in chop] == [4, 3, 4, 4, 5, 4]
    assert [(mres[1]-mres[0]) % 1024, (104-88) % 1024,
            (mres[3]-mres[2]) % 1024] == [8, 16, 32]
    intpol = diagnostic_values('C13_MS35774_PHASE3B_INTPOL_001.public.log', 0x6a)
    assert intpol == [88, 104, 104, 88, 98, 104]
    chop = diagnostic_values('C13_MS35774_PHASE3B_INTPOL_001.public.log', 0x6c)
    assert [(v >> 28) & 1 for v in chop] == [1, 0, 1, 1]
    dedge = diagnostic_values('C13_MS35774_PHASE3C_DEDGE_001.public.log', 0x6a)
    assert dedge == [136, 152, 152, 152, 184]
    chop = diagnostic_values('C13_MS35774_PHASE3C_DEDGE_001.public.log', 0x6c)
    assert [(v >> 29) & 1 for v in chop] == [1, 0, 1]
    ioin = diagnostic_values('C13_MS35774_PHASE3C_DEDGE_001.public.log', 6)
    assert ioin == [0x2000014c, 0x200001cc, 0x2000014c]
    threshold = log_frames(SOURCE / 'C13_MS35774_PHASE4A_THRESHOLD_001.public.log')
    threshold_samples = []
    for f in threshold:
        if f['direction'] == 'TX-W' and f['reg'] == 0x13:
            following = [r for r in threshold if r['line'] > f['line']]
            tstep = next((r for r in following if r['direction'] == 'RX-R'
                          and r['reg'] == 0x12), None)
            if tstep is None:
                continue
            status = next(r for r in following if r['line'] > tstep['line']
                          and r['direction'] == 'RX-R' and r['reg'] == 0x6f)
            threshold_samples.append([f['value'], tstep['value'], status['value']])
    # The startup maximum-threshold write precedes the actual zero request.
    assert threshold_samples[-2:] == [[0, 9417, 0x40120080],
                                      [1048575, 9414, 0x401200c0]]
    result = dict(scans=scans, scan_frames_validated=frame_count,
                  captures=captures,
                  capture_frames_validated=sum(c['frames']
                                               for c in captures.values()),
                  spreadcycle=dict(request_frame=request['frame'],
                      request_public_line=request['line'],
                      readback_public_line=after['line'],
                      requested=0x1c4, observed=after['value'],
                      ifcnt_before=83, ifcnt_after=84,
                      intervening_tx_w=0),
                  forward_reverse=dict(mscnt=[88, 104, 88], ifcnt=[26]*3),
                  mres=dict(settings=[3, 4, 5], increments=[8, 16, 32]),
                  intpol=dict(off=[88, 104, 104], on=[88, 98, 104]),
                  dedge=dict(single_edge=[136, 152, 152],
                             double_edge=[152, 184]),
                  threshold=threshold_samples[-2:])
    (BASE / 'audit-results.json').write_text(json.dumps(result, indent=2)+'\n')
    print('PASS: four scans, six captures, numeric results and SpreadCycle '
          'trace window. No hardware access.')
    print('Validated %d scan frames and %d capture frames.' % (
        frame_count, result['capture_frames_validated']))


if __name__ == '__main__':
    main()
