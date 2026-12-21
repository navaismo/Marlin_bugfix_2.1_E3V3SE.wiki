#!/usr/bin/env python3
"""Reproducible SVG figures from audited evidence; standard library only."""
from html import escape
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
IMAGES = BASE.parents[1] / 'images' / 'ms35774-closure'
BLUE, ORANGE, GREEN, GRAY = '#0072B2', '#D55E00', '#009E73', '#555555'


class Figure:
    def __init__(self, title, height, description):
        self.height = height
        self.parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="1100" '
            'height="%d" viewBox="0 0 1100 %d" role="img">' % (height, height),
            '<title>%s</title><desc>%s</desc>' % (escape(title), escape(description)),
            '<rect width="1100" height="%d" fill="white"/>' % height,
            '<g font-family="DejaVu Sans, sans-serif" fill="#222222">']
        self.text(30, 35, title, 23, weight='bold')
        self.text(30, height-18, description, 12, fill=GRAY)

    def text(self, x, y, text, size=16, fill='#222222', weight='normal',
             anchor='start'):
        self.parts.append('<text x="%s" y="%s" font-size="%s" '
            'fill="%s" font-weight="%s" text-anchor="%s">%s</text>'
            % (x, y, size, fill, weight, anchor, escape(str(text))))

    def rect(self, x, y, width, height, fill, stroke='none'):
        self.parts.append('<rect x="%s" y="%s" width="%s" height="%s" '
                          'fill="%s" stroke="%s"/>'
                          % (x, y, width, height, fill, stroke))

    def line(self, x1, y1, x2, y2, color=BLUE, dashed=False):
        self.parts.append('<path d="M %s %s L %s %s" stroke="%s" '
                          'stroke-width="3" fill="none"%s/>' % (
                              x1, y1, x2, y2, color,
                              ' stroke-dasharray="7 5"' if dashed else ''))

    def box(self, x, y, width, lines, color=BLUE):
        self.rect(x, y, width, 68, '#f5f8fa', color)
        for n, text in enumerate(lines):
            self.text(x+width/2, y+26+n*22, text, 16, anchor='middle')

    def arrow(self, x1, y1, x2, y2, color=BLUE, dashed=False):
        self.line(x1, y1, x2, y2, color, dashed)
        self.line(x2-8, y2-5, x2, y2, color)
        self.line(x2-8, y2+5, x2, y2, color)

    def save(self, name):
        IMAGES.mkdir(parents=True, exist_ok=True)
        (IMAGES / name).write_text('\n'.join(self.parts + ['</g></svg>'])+'\n')


def main():
    results = json.loads((BASE / 'audit-results.json').read_text())
    assert results['scans'][-1]['queried'] == 384
    fig = Figure('1. Two independent research paths', 390,
                 'Conceptual architecture. Dashed SWD path: reported acquisition; original session unavailable.')
    fig.text(30, 78, 'SWD: MCU access and flash acquisition', 17, GRAY, 'bold')
    fig.box(30, 98, 220, ['Raspberry Pi GPIO', 'OpenOCD'], GRAY)
    fig.box(355, 98, 260, ['SWD / reset', 'connect under reset'], GRAY)
    fig.box(730, 98, 320, ['GD32 MCU', 'identification and flash'], GRAY)
    fig.arrow(250, 132, 355, 132, GRAY, True)
    fig.arrow(615, 132, 730, 132, GRAY, True)
    fig.text(30, 214, 'UART: register observations preserved in traces and JSONL',
             17, BLUE, 'bold')
    fig.box(30, 235, 220, ['Klipper-dev', 'numeric diagnostics'])
    fig.box(300, 235, 225, ['MCU software UART', 'XYZ: PB12 / 13 / 14'])
    fig.box(575, 235, 205, ['MS35774', 'register responses'])
    fig.box(830, 235, 220, ['CRC / frame checks', 'traces and JSONL'])
    for start, end in ((250, 300), (525, 575), (780, 830)):
        fig.arrow(start, 269, end, 269)
    fig.text(30, 336, 'SWD is not the driver UART. Neither path depends on an R89 modification.', 16)
    fig.save('research-architecture.svg')

    scan = results['scans'][-1]
    rows = [json.loads(line) for line in
            (BASE / 'source' / scan['file']).read_text().splitlines()]
    fig = Figure('2. Complete XYZ register-response map', 395,
                 'Measured UART responses. Color classifies returned values, not implemented registers or capabilities.')
    fig.text(30, 77, '384 queries  |  342 valid zero  |  42 valid nonzero  |  0 invalid', 19)
    fig.rect(80, 98, 940*342/384, 26, '#e5e7eb')
    fig.rect(80+940*342/384, 98, 940*42/384, 26, BLUE)
    values = {(r['stepper'], r['register']): r['value_decimal']
              for r in rows if r['type'] == 'read' and r['role'] == 'register'}
    for axis_index, axis in enumerate(scan['axes']):
        y = 174+axis_index*48
        fig.text(30, y+23, axis[-1].upper(), 19, weight='bold')
        for reg in range(128):
            fig.rect(80+reg*7.5, y, 7.5, 33,
                     BLUE if values[axis, reg] else '#e5e7eb', 'white')
    for reg in range(0, 128, 16):
        fig.text(80+reg*7.5, 163, '0x%02X' % reg, 12)
    fig.text(80, 334, 'Address 0x00 → 0x7F on each axis; 128 queries each. IFCNT: 30 → 30 on X, Y and Z.', 15)
    fig.text(80, 357, 'Gray: valid zero     Blue: valid nonzero     No invalid response cells', 14, GRAY)
    fig.save('register-response-map.svg')

    fig = Figure('3. Functional sequencer response', 390,
                 'Measured register readback; ordering only, not elapsed time. Logical STEP count is inferred from configuration.')
    sequence = results['forward_reverse']['mscnt']
    x = [170, 550, 930]
    y = [185, 110, 185]
    for n in range(2):
        fig.line(x[n], y[n], x[n+1], y[n+1])
    for n, (px, py, value) in enumerate(zip(x, y, sequence)):
        fig.rect(px-5, py-5, 10, 10, BLUE)
        fig.text(px, py-18, str(value), 27, BLUE, 'bold', 'middle')
        fig.text(px, 225, ['Initial', 'Forward', 'Reverse'][n], 17, anchor='middle')
        fig.text(px, 251, 'IFCNT = 26', 16, GREEN, anchor='middle')
    fig.text(30, 295, 'Calculated MSCNT change: +16, then −16 (reverse modulo 1024 = 1008).', 17)
    fig.text(30, 328, 'MRES 3 / 4 / 5: measured increments 8 / 16 / 32; baselines taken after each setting.', 16)
    fig.save('functional-sequencer.svg')

    fig = Figure('4. SpreadCycle request: counted, but bit 2 stays clear', 430,
                 'Measured UART request and readback; TMC2208 bit interpretation. No intervening TX-W in the captured window.')
    fig.text(35, 84, 'Low byte', 16, GRAY)
    for col, bit in enumerate(range(7, -1, -1)):
        fig.text(375+col*65, 84, str(bit), 19, anchor='middle')
    for row, (label, value, color) in enumerate((
            ('Original  0x000001C0', 0x1c0, BLUE),
            ('Requested 0x000001C4', 0x1c4, ORANGE),
            ('Observed  0x000001C0', 0x1c0, BLUE))):
        y = 110+row*63
        fig.text(35, y+30, label, 19, color, 'bold')
        for col, bit in enumerate(range(7, -1, -1)):
            fig.rect(348+col*65, y, 54, 44,
                     '#fff0e5' if bit == 2 else '#f0f3f5',
                     ORANGE if bit == 2 else '#d5d9dd')
            fig.text(375+col*65, y+30, str((value >> bit) & 1),
                     23, ORANGE if bit == 2 else '#222222', anchor='middle')
    fig.text(35, 335, 'IFCNT: 83 → 84     DRV_STATUS: 0xC0120080 → 0xC0120080', 20)
    fig.text(35, 373, 'Valid request CRC: EF. The reported stealth bit is not a coil-current waveform measurement.', 16, GRAY)
    fig.save('spreadcycle-bit-comparison.svg')
    print('Generated four deterministic SVG figures from audited data.')


if __name__ == '__main__':
    main()
