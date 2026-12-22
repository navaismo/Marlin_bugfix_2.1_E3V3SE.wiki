#!/usr/bin/env python3
"""Measured serial comparisons and explicitly conceptual diagrams; offline."""
from audit_hybrid import audit
from figures import Figure, BLUE, ORANGE, GREEN, GRAY


def main():
    data=audit(); rows=data['observations']
    moving={t:[r for r in rows if r['trial']==t and r['phase']=='ascending'] for t in 'AB'}
    f=Figure('Loaded Z: DRV_STATUS differs only at bit 30',350,
             'Measured serial values. TMC2208 reference decoding; not electrical current-regulation characterization.')
    for y,t in [(115,'A'),(205,'B')]:
        r=moving[t][0]; value=r['registers']['DRV_STATUS']
        f.text(30,y,f'Trial {t}: 0x{value:08X}',18,weight='bold')
        for bit in range(31,-1,-1):
            x=305+(31-bit)*23
            f.rect(x,y-25,22,36, '#fff0e5' if bit==30 else '#eaf3f9',ORANGE if bit==30 else BLUE)
            f.text(x+11,y,str((value>>bit)&1),14,anchor='middle')
            f.text(x+11,y-37,str(bit),10,anchor='middle')
    f.text(30,270,'XOR = 0x40000000 | bit 31 = 0 | CS_ACTUAL (20:16) = 17 in both trials',19)
    f.save('hybrid-status-bits.svg')
    f=Figure('Loaded Z: measured TSTEP versus configured TPWMTHRS',550,
             'Serial-register observations, sample order only. Thresholds are software shadows. Dashed lines: configured values.')
    left,top,bottom=95,95,400
    def sy(v): return bottom-v/1800*(bottom-top)
    for value in (0,400,800,1200,1600):
        f.line(left,sy(value),1040,sy(value),'#dddddd')
        f.text(75,sy(value)+5,value,14,anchor='end')
    for t,color,shift in [('A',BLUE,-8),('B',ORANGE,8)]:
        threshold=moving[t][0]['registers']['TPWMTHRS']
        f.line(left,sy(threshold),1040,sy(threshold),color,True)
        f.text(1030,sy(threshold)-7,f'{t} threshold {threshold}',14,color,anchor='end')
        for i,r in enumerate(moving[t]):
            x=160+i*165+shift; v=r['registers']['TSTEP']
            f.rect(x-4,sy(v)-4,8,8,color)
            f.text(x,sy(v)+(24 if t=='A' else -13),v,14,color,anchor='middle')
            if t=='A': f.text(x,bottom+25,f'{i+1}',15,anchor='middle')
    f.text(190,sy(1582)-10,'B1: likely startup transient',15,ORANGE)
    f.text(100,460,'Separate A post-M400 observation: TSTEP 1086 > 658; stealth=1; standstill=0.',17,BLUE)
    f.text(100,490,'A moving: stealth=0 (5/5). B moving: stealth=1 (5/5). Sequential reads.',17)
    f.save('hybrid-thresholds.svg')
    f=Figure('Automatic selection: interpretation of the loaded-Z observations',430,
             'Conceptual mechanism consistent with serial evidence; not a measured electrical waveform or recovered silicon architecture.')
    f.box(25,90,240,['STEP/DIR activity','TSTEP measurement'])
    f.box(390,90,280,['Compare TSTEP with','configured TPWMTHRS'])
    f.arrow(265,124,390,124)
    f.box(760,50,300,['TSTEP above threshold','stealth indicator = 1'],GREEN)
    f.box(760,185,300,['TSTEP below threshold','stealth indicator = 0'],ORANGE)
    f.arrow(670,124,760,84,GREEN); f.arrow(670,124,760,219,ORANGE)
    f.text(40,320,'Alternate chopper mode is indicated; its precise electrical regulation remains unknown.',19)
    f.text(40,355,'Manual GCONF selection remains a separate, unsuccessful bench result.',18)
    f.save('hybrid-mechanism.svg')


if __name__=='__main__': main()
