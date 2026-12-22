> We recovered communication. The next question was what the driver actually did with it.

This addendum records the MS35774 UART investigation and its follow-up.
AURA achieved the practical objective; Project R89's root-cause investigation
remains open, with further experiments deferred.
[The UART Problem](The-UART-problem) preserves the original investigation,
including its historical ending. [AURA](AURA-Rethinking-Extrusion-on-the-Ender-3-V3-SE)
has since achieved our practical goal: reliable pressure compensation without
installing R89.

Here, **measured** means register responses preserved in the available traces;
**reported** means an experimental record whose original acquisition files
were unavailable for this audit; **inferred** identifies an interpretation of
configuration or reference documentation. No motors were attached during the
original Klipper-dev register experiments. XYZ UART was accessible; functional
tests principally used X. The December 21 Marlin follow-up below used connected
motors under normal mechanical load and characterized automatic selection on Z.
Equivalent behavior on the extruder remains an inference.

---

## 1. Establishing an independent research environment

We separated MCU access from driver communication. Klipper-dev provided a
second firmware environment for numeric UART diagnostics, while Raspberry Pi
GPIO and OpenOCD provided SWD access to the GD32 MCU.

![Two independent research paths](images/ms35774-closure/research-architecture.svg)

*Figure 1 — Conceptual architecture. SWD acquisition is reported; the UART
path is supported by the preserved frames and JSONL files.*

The SWD experiment reported successful connect-under-reset access:

```text
Info : SWD DPIDR 0x2ba01477 DPv1
Info : [gd32.cpu] Cortex-M4 r0p1 processor detected
Info : [gd32.cpu] Examination succeed

MEMORY DENSITY: 0x00400200
FLASH: 512 KiB
SRAM: 64 KiB
```

This is an **operator-supplied excerpt**, not a recovered original OpenOCD
session. Repeated flash acquisition and matching backups were reported.
Their expected sizes and SHA-256 values are retained in the
[evidence index](https://raw.githubusercontent.com/wiki/navaismo/Marlin_bugfix_2.1_E3V3SE/evidence/ms35774-closure/PROVENANCE.md.download).
The binaries were unavailable for rechecking and are not published.
Despite their `C14_` filenames, they came from the original **C13** board
with **Klipper installed**, not stock Creality or Marlin AURA firmware.
The earlier unsuccessful ST-LINK attempts do not establish defective hardware
or chip protection.

For UART, we instrumented Klipper's existing MCU software-UART transport with
raw TX/RX tracing, `MSUART_READ`, and `MSUART_SCAN`. Numeric addressing avoids
depending on symbolic TMC register names for diagnostic reads. The transport,
UART mutex, CRC/framing validation and existing write path were reused;
we did not implement a complete independent MS35774 transport or library.
The scanner adds before/after IFCNT observations and JSONL evidence.
`MSUART_STEP` remains unimplemented.

## 2. Exploring the register space

The complete XYZ scan used:

```gcode
MSUART_SCAN STEPPER=ALL START=0x00 END=0x7F EXPERIMENTAL=1
```

| Recomputed result | Count |
|---|---:|
| Register queries | 384 — 128 per driver |
| Valid responses | 384 |
| Valid zero-valued responses | 342 |
| Valid nonzero responses | 42 |
| Invalid responses | 0 |

IFCNT remained **30 → 30** on X/PB12, Y/PB13 and Z/PB14, all at UART
address 0. The summary reports `NO_CHANGE_OBSERVED`. Six additional IFCNT
reads bracketed the 384 register queries.

![Complete XYZ register-response map](images/ms35774-closure/register-response-map.svg)

*Figure 2 — Measured responses from the complete original JSONL. Colors
distinguish zero from nonzero values; they do not identify implemented registers.*

A valid CRC establishes a valid response, not an implemented function.
A zero may belong to a reserved, unimplemented, write-only or currently
zero-valued register. Unchanged IFCNT is consistent with no observed counted
writes; it cannot exclude counter wraparound or uncounted activity.

All [four original scans](https://raw.githubusercontent.com/wiki/navaismo/Marlin_bugfix_2.1_E3V3SE/evidence/ms35774-closure/PROVENANCE.md.download)
were checked independently, including packed serial framing, CRCs, driver
assignments, address coverage, values and summaries. Their public copies are
byte-identical to the originals.

## 3. Functional register compatibility

The following names and bit assignments use the
[TMC2208 reference map](https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2202_tmc2208_tmc2224_datasheet_rev1.14.pdf#page=22).
They describe tested compatibility, not a recovered MS35774 register manual.

| Function | Reference register | Result on the tested hardware |
|---|---|---|
| IFCNT | `0x02` | Counted writes verified |
| IOIN | `0x06` | Dynamic input state observed |
| MSCNT | `0x6A` | Reversible sequencer response verified |
| MSCURACT | `0x6B` | Dynamic internal reported values observed |
| MRES | `0x6C`, bits 27:24 | Functional effect verified |
| INTPOL | `0x6C`, bit 28 | Functional effect observed |
| DEDGE | `0x6C`, bit 29 | Functional effect observed |

The representative forward/reverse sequence was:

| Reading | MSCNT | MSCURACT | IFCNT |
|---|---|---|---:|
| Initial | `0x00000058` (88) | `0x00D3007F` | 26 |
| Forward | `0x00000068` (104) | `0x00C60093` | 26 |
| Reverse | `0x00000058` (88) | `0x00D3007F` | 26 |

No TX-W appears within that captured observation window. Initialization,
configuration and disable operations elsewhere in the captures do contain
writes. These were existing `manual_stepper` experiments, not a new
disabled-output, write-free STEP command.

![Functional sequencer response](images/ms35774-closure/functional-sequencer.svg)

*Figure 3 — Measured register readback. Forward change: +16; reverse: −16,
or 1008 modulo 1024. Reading order does not represent elapsed time.*

| MRES | Reference microsteps | Post-setting baseline → result | Increment per tested logical step |
|---:|---:|---|---:|
| 3 | 32 | 100 → 108 | 8 |
| 4 | 16 | 88 → 104 | 16 |
| 5 | 8 | 112 → 144 | 32 |

Changing MRES can realign the sequencer. These comparisons use baselines
captured **after** the setting change; the MRES 4 row uses the earlier
forward/reverse trial.

With **INTPOL enabled**, the first post-step MSCNT read was 98 after a
baseline of 88, followed by the expected 104. With **INTPOL disabled**, both
post-step readings were already 104. This demonstrates the observed readback
sequence, without measuring an interpolation time constant.

With **DEDGE cleared**, the sequence was 136 → 152 → 152: the second tested
transition added nothing. With **DEDGE set**, two subsequent logical events
gave 152 → 184, a cumulative increment of 32. Logical event counts follow the
configured Klipper STEP generation and historical command payloads; they were
not independently captured electrical edges. IOIN also changed between
`0x2000014C` and `0x200001CC` in the single-edge trial.

These are register observations, not oscilloscope measurements. With no motors
attached, MSCURACT does not constitute a measurement of coil current.

<a id="4-the-missing-spreadcycle-transition"></a>

## 4. Manual and automatic chopper-mode selection

The decisive test requested the TMC-compatible GCONF mode bit directly:

```gcode
SET_TMC_FIELD STEPPER=stepper_x FIELD=en_spreadcycle VALUE=1
```

| Observation | Before request | After request |
|---|---|---|
| Physical GCONF readback | `0x000001C0` | `0x000001C0` |
| Requested GCONF | — | `0x000001C4` |
| IFCNT | 83 | 84 |
| DRV_STATUS | `0xC0120080` | `0xC0120080` |
| Reference `stealth` interpretation, bit 30 | 1 | 1 |

The original trace contains these representative frame excerpts, in order:

```text
TX-W reg=00 frame=[F5 00 80 00 00 01 C4 EF]
RX-R reg=02 frame=[05 FF 02 00 00 00 54 9A]
RX-R reg=00 frame=[05 FF 00 00 00 01 C0 3B]
```

The [public capture](evidence/ms35774-closure/source/C13_MS35774_PHASE4A_SPREADCYCLE_001.public.log)
preserves the complete frame lines, including packed bytes. Independent
decoding confirms that the transmitted value was `0x000001C4`, with valid
CRC `EF`. **No intervening TX-W** occurs before the following GCONF readback.
The write transaction was counted, but the requested bit was not reflected
in the physical register response.

![SpreadCycle bit comparison](images/ms35774-closure/spreadcycle-bit-comparison.svg)

*Figure 4 — Measured request and readback, interpreted using GCONF bit 2
from the TMC2208 reference. Only the low byte is expanded into bits.*

The earlier Marlin investigation reported the equivalent `0xC0 → requested
0xC4 → observed 0xC0` discrepancy. Its preserved
[structured report excerpt](evidence/ms35774-closure/source/Marlin-M569-report.excerpt.txt)
is cross-firmware supporting evidence, not an additional recovered raw capture.

We also tested the hybrid threshold during STEP activity:

| Requested TPWMTHRS | TSTEP readback | DRV_STATUS readback | Reference stealth bit |
|---:|---:|---|---:|
| 0 | 9417 | `0x40120080` | 1 |
| 1048575 | 9414 | `0x401200C0` | 1 |

In the [TMC2208 reference](https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2202_tmc2208_tmc2224_datasheet_rev1.14.pdf#page=28),
TPWMTHRS (`0x13`) is write-only. Zero disables speed-dependent switching;
the maximum setting provides the contrasting case with TSTEP below threshold.
The capture verifies both transmitted requests and the subsequent TSTEP/status
responses. Software shadow values and IFCNT do not independently read back
TPWMTHRS.

The **direct GCONF mode-selection request was unsuccessful in this unloaded
bench experiment**. The unloaded threshold observations were inconclusive
about operation under motor load. They do not support a universal statement
that automatic selection is absent. The earlier manual bit-comparison figure
and complete captures remain valid historical evidence.

### Automatic chopper-mode switching under real motor load

**Follow-up — December 21, 2026.** My loaded-motor experiment demonstrates
an automatic selection mechanism that the earlier unloaded bench experiment
did not reveal. Direct selection through `GCONF.en_spreadcycle` remains
unsuccessful in the previous experiments; automatic selection through
`TPWMTHRS` must now be considered separately.

I installed a replacement motherboard sold as C14, which I identified as
another C13-type board. The MS35774 identification follows the earlier
hardware investigation; this log does not independently identify the
replacement board's Z silicon, all four installed drivers, or a production lot.
Unlike the Klipper-dev bench, the printer had its motors connected under
normal mechanical load. Stock Creality V1.0.7 operated quietly. With Marlin,
a high-pitched noise appeared mainly on Z and, less prominently, on Y.

My recorded setup was `c13_pure_octoprint`, Marlin v2.1.x Zelyonaya 2,
built December 21, 2026 at 17:01:05, using the existing TMC-compatible UART
transport. Fixed-Time Motion and Pressure Advance were disabled. X/Y current
was 550 mA, Z current 800 mA; X/Y interpolation was enabled, Z interpolation
disabled. These identity/settings details are my experimental record, not an
M115/M503 capture contained in this acquisition.

Reducing XY current from 600 to 550 mA, enabling XY interpolation, disabling
Fixed-Time Motion and using Pure OctoPrint did not remove the principal noise.
I heard no abnormal noise at commanded Z speeds of 1 and 2 mm/s, but did at
5 mm/s. A preliminary video analysis suggested a component near 2 kHz; this
is supporting context, not a calibrated acoustic measurement or an electrical
switching-frequency measurement. `M913 X200 Y200 Z15` eliminated the abnormal
movement noise in my troubleshooting test; the controlled register comparison
below concerns Z only.

#### Acquisition and reproduction

I streamed the experiment through OctoPrint and queried registers while Z
was moving. Both ascending trials used relative `G1 Z40 F300`; only the Z
hybrid threshold was deliberately changed between them. Each had five
consecutive `M122 Z V` reports, then `M400` and a sixth report. The axis
returned to its starting position between trials.

```gcode
; Historical procedure, not a blind-run script: first ensure a homed axis,
; sufficient Z clearance for +40 mm, and the recorded starting position.
G91
M400
M913 Z3
G1 Z40 F300
; M122 Z V repeated five times during movement
M400
M122 Z V
G1 Z-40 F60
M400
M913 Z15
G1 Z40 F300
; M122 Z V repeated five times during movement
M400
M122 Z V
G1 Z-40 F60
M400
G90
; Original acquisition subsequently set M913 X200 Y200 Z15.
; Preserve/restore the intended configuration separately; no M500 is implied.
```

The [original compressed acquisition](evidence/ms35774-closure/hybrid-2026-12-21/serial_hybrid.log.gz)
and [unchanged decompressed log](evidence/ms35774-closure/hybrid-2026-12-21/serial_hybrid.log)
passed both supplied SHA-256 checks:

```text
compressed:   80c6ac3fe923915de65940eb0e164fc81b098ab8b8bc61314eb79b3d60fd154e
decompressed: 559477c5830c6df98cdcb7a31189dad3bf839fc58ff44f4c3398f001e31e2234
```

The independent [offline audit](evidence/ms35774-closure/reproduce/audit_hybrid.py)
extracts commands, all twelve complete register reports, original line numbers
and timestamps into [JSON](evidence/ms35774-closure/hybrid-2026-12-21/parsed.json)
and [CSV](evidence/ms35774-closure/hybrid-2026-12-21/parsed.csv).
The log contains decoded Marlin output, **no packed UART frames or frame CRCs**.

#### Complete A/B comparison

| Moving report | A: TSTEP | A: DRV_STATUS | B: TSTEP | B: DRV_STATUS |
|---|---:|---|---:|---|
| 1 | 319 | `0x00110000` | 1582 | `0x40110000` |
| 2 | 316 | `0x00110000` | 312 | `0x40110000` |
| 3 | 316 | `0x00110000` | 312 | `0x40110000` |
| 4 | 316 | `0x00110000` | 315 | `0x40110000` |
| 5 | 320 | `0x00110000` | 314 | `0x40110000` |

| Register | Trial A: M913 Z3 | Trial B: M913 Z15 | Evidence type |
|---|---|---|---|
| GCONF | `0x000000C0` | `0x000000C0` | Register read response |
| IHOLD_IRUN | `0x000A1108` | `0x000A1108` | Software shadow |
| GSTAT | `0x00000000` | `0x00000000` | Register read response |
| CHOPCONF | `0x24008223` | `0x24008223` | Register read response |
| PWMCONF | `0xC80D0E24` | `0xC80D0E24` | Register read response |
| TPWMTHRS | `0x00000292` (658) | `0x00000083` (131) | Software shadow |
| PWM_SCALE, moving | `0x01F7003C` | `0x01FB0040` | Register read response |
| DRV_STATUS, moving | `0x00110000` | `0x40110000` | Register read response |

The resolved Marlin/TMCStepper 0.8.10 path calls `st.TPWMTHRS()` for M122;
its getter returns `TPWMTHRS_register.sr`, while its setter updates that shadow
and calls `write()`. It is **not an independent physical threshold readback**.
IHOLD_IRUN likewise uses a software shadow. GCONF, TSTEP, CHOPCONF,
PWMCONF, PWM_SCALE and DRV_STATUS use register reads. The
[source audit](evidence/ms35774-closure/hybrid-2026-12-21/source-audit.txt)
records exact implementation excerpts and full-file hashes; it verifies the
available source, not a hash identity for the installed binary.

Using the [TMC2208 register reference](https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2202_tmc2208_tmc2224_datasheet_rev1.14.pdf#page=32),
`standstill = (DRV_STATUS >> 31) & 1`, `stealth = (DRV_STATUS >> 30) & 1`,
and `CS_ACTUAL = (DRV_STATUS >> 16) & 31`. All ten moving reports have
standstill=0 and CS_ACTUAL=17. Trial A has stealth=0 in 5/5 reports; B has
stealth=1 in 5/5. Their XOR is exactly `0x40000000`: only bit 30 changes.
These are sequential register reads, not simultaneous electrical samples.

![Moving status-bit comparison](images/ms35774-closure/hybrid-status-bits.svg)

*Measured serial-register evidence, interpreted using the TMC2208 map.
The other 31 bits are identical.*

![TSTEP and configured thresholds](images/ms35774-closure/hybrid-thresholds.svg)

*Measured TSTEP against configured TPWMTHRS shadows; sample order is not an
elapsed-time axis. The first B reading (1582) is retained as a likely startup
transient; TSTEP and status were read at different instants. It cannot establish
an instantaneous comparator violation. Steady B values are 312–315.*

For A, steady TSTEP=316–320 is below configured TPWMTHRS=658 and bit 30 is
clear. For B, steady TSTEP=312–315 is above configured TPWMTHRS=131 and bit
30 is set. The A report immediately after `M400` contains these original lines:

```text
2026-12-21 18:18:55,194 - <<< TSTEP         00:00:04:3E
2026-12-21 18:18:55,197 - <<< TPWMTHRS      00:00:02:92
2026-12-21 18:18:55,233 - <<< DRV_STATUS    40:11:00:00
```

Whitespace is expanded here for readability; original lines 166–174 remain
unchanged in the acquisition. TSTEP=1086 now exceeds 658 and stealth=1,
consistent with automatic return. Bit 31 is **still clear**; this is not a fully
settled standstill measurement. B's final report gives TSTEP=1101 and
DRV_STATUS=`0xC0110000` (standstill=1, stealth=1).

The ascending command-to-post-M400-report intervals are approximately
6.7 seconds for a nominal 40 mm at 5 mm/s, suggesting about 120% speed
override. No M220 report establishes it. Measured TSTEP, rather than nominal
feedrate, is the basis for the comparison.

I confirmed that the high-pitched noise was present in A and disappeared
completely in B. That is my acoustic observation, separate from the serial
register measurements; no synchronized acoustic/electrical acquisition exists.

![Automatic selection interpretation](images/ms35774-closure/hybrid-mechanism.svg)

*Conceptual interpretation of the observed threshold-dependent indicator;
not a measured current waveform or a silicon block diagram.*

The tested setup exhibits automatic, velocity-dependent chopper-mode switching
consistent with the TMC2208 register interface. Its dynamic status transition
and my loaded-motor acoustic observation supersede a blanket conclusion that
selection is entirely nonfunctional. They do **not** establish authentic
Trinamic SpreadCycle current regulation, complete TMC2208 compatibility,
successful manual GCONF selection, equivalent behavior on every axis/revision,
or the cause of historical Linear Advance extrusion failures. The precise
electrical implementation remains uncharacterized.


## 5. Manufacturer documentation

The official [MS35774 product page](https://www.relmon.com/en/products/driver/stepper-motor-driver-universal/7683)
does not specify the TMC2208 SpreadCycle selection interface. Ruimeng's
[MS35779 announcement and family comparison](https://relmon.com/en/news/8217)
lists UART across the compared MS3577x devices, but advertises Silent/Fast
chopper modes specifically for MS35778/MS35779; the MS35774 entry is `/`.

That comparison supports caution about assuming complete compatibility.
It does not prove absent silicon functionality, and we cannot equate the
manufacturer's “Fast Mode” with Trinamic SpreadCycle without documentation.
The new loaded-motor evidence demonstrates automatic register-level selection;
it does not fill the gaps in the manufacturer register documentation or identify
the alternate current-regulation algorithm.

## 6. Final research decisions

**AURA: practical engineering objective achieved. Project R89: root-cause
investigation remains open, with further experiments deferred.**

Much of this investigation empirically validated functionality already exposed
by TMCStepper. Our contribution is experimental characterization of MS35774
compatibility with the TMC2208 reference interface, including observed limits.
We did not discover a new UART protocol, recover a complete proprietary
register map, or demonstrate a need for an independent driver library.

| Research objective | Current status |
|---|---|
| XYZ UART communication | Recovered |
| TMC2208 register compatibility | Partially validated experimentally |
| Manual chopper-mode selection through GCONF | Unsuccessful in tested conditions |
| Automatic chopper-mode switching through TPWMTHRS | Demonstrated on loaded Z |
| Electrical equivalence to authentic SpreadCycle | Uncharacterized |
| Extruder UART communication | Unresolved |
| Reason for the absence of R89 | Unknown |
| Extruder automatic chopper-mode switching | Untested |
| Original Linear Advance failure mechanism | Unresolved |
| Independent MSStepper library | Deferred |
| Pressure compensation through AURA | Successfully implemented and tested |

Installing R89 remains unnecessary for the demonstrated operation of AURA.
MSStepper remains deferred: the current demonstrated requirements do not
justify maintaining a separate library. The photographed package identifies
one MS35774; neither every installed driver nor all C13/C14 production lots
are independently identified. Loaded Z results must not be extrapolated to E.

AURA emerged from Project R89 and constitutes an independent engineering
achievement: Pressure Advance, centered triangular smoothing, Fixed-Time
Motion integration and dedicated extrusion execution, without motherboard
modifications. Its success does not diagnose the original conventional Linear
Advance failure. A future hardware-level solution for conventional Linear
Advance would not invalidate AURA or its architectural contributions.

```mermaid
flowchart TD
    A["Original extrusion problem"] --> B["AURA development"]
    B --> C["Successful pressure compensation"]
    C --> D["Engineering objective achieved"]
    A --> E["XYZ UART recovery"]
    E --> F["MS35774 compatibility characterization"]
    F --> G["Manual selection unsuccessful in tested conditions"]
    F --> H["Automatic selection demonstrated on loaded Z"]
    G --> I["Outstanding E and R89 questions"]
    H --> I
    I --> J["Root-cause investigation open; experiments deferred"]
    classDef observation fill:#eaf3f9,stroke:#0072B2,color:#222222
    classDef decision fill:#fff0e5,stroke:#D55E00,color:#222222
    classDef outcome fill:#e8f5ef,stroke:#009E73,color:#222222
    class A,E,F,G,H observation
    class I,J decision
    class B,C,D outcome
```

*Figure 5 — Conceptual engineering and research outcomes. Neither path proves
the cause of the original failure. [Rendered SVG](images/ms35774-closure/hybrid-decision.svg).
The earlier decision source and rendering remain preserved as historical evidence.*

### Outstanding Questions — Project R89

#### The missing R89

The physical absence of R89 on the tested configuration is distinct from its
undocumented design rationale. Why was it omitted: intentional design,
manufacturing variant, cost, compatibility, or another reason? None is
established. Does installing the correct component restore reliable
bidirectional extruder UART? What is the exact electrical relationship between
R89, the MCU signal and the driver's PDN_UART interface? Electrical mapping
and component identification must precede any modification.

#### Extruder chopper-mode behavior

Automatic selection was demonstrated on loaded Z, not on E. If extruder UART
is restored, can its driver accept TPWMTHRS configuration, enter the alternate
mode during extrusion and report the same DRV_STATUS transition? Does the
factory standalone configuration prevent access to a useful operating mode?
These questions remain open; describing the candidate E driver as MS35774
is a hypothesis pending E-specific physical identification and diagnostics.

#### Relationship with the original Linear Advance failure

The historical [Marlin issue #11825](https://github.com/MarlinFirmware/Marlin/issues/11825)
provides context for Linear Advance problems involving TMC2208 in StealthChop.
It does not independently establish the cause of our Ender-3 V3 SE MS35774
extrusion failures.

### Remaining research hypotheses

**A — Chopper-mode limitation.** Inaccessible E UART prevents configuring an
alternate mode. Conventional Linear Advance's motion pattern might expose a
limitation of the default mode. Restoring UART and configuring an appropriate
automatic transition might permit reliable conventional LA. This is untested.

**B — Extrusion execution and STEP/DIR timing.** Pulse patterns, timing,
direction changes or execution characteristics might cause the original
failure; changing chopper mode alone might not eliminate it.

**C — Combined interaction.** Internal driver regulation and conventional LA's
extrusion pulse pattern might interact. AURA's success is consistent with
multiple explanations; it establishes none of these hypotheses or a ranking
between them.

### Deferred experimental roadmap

These are proposed future experiments, not completed work or authorization
to modify hardware. Prioritize E-specific evidence over repeating XYZ work.

| Phase | Proposed experiment | Objective |
|---|---|---|
| R89-1 | Unpowered electrical mapping of R89 and related signals | Establish the missing connection |
| R89-2 | Install the verified component on the experimental board | Attempt E UART restoration |
| R89-3 | Read extruder UART registers | Establish E-specific compatibility |
| R89-4 | Compare TPWMTHRS and DRV_STATUS during loaded extrusion | Verify E automatic switching |
| R89-5 | Controlled conventional LA comparison between reported modes | Investigate causal dependence |
| R89-6 | Logic analyzer comparison of conventional LA and AURA STEP/DIR | Investigate execution and timing |

Before R89-2, establish the correct component value and electrical connections.
R89-5 should keep equivalent extrusion conditions and change only the relevant
mode configuration wherever practical. Reported modes remain distinct from
measured electrical regulation. Preserve E calibration and document actual
settings; no presumed E-steps conversion or undocumented writes are implied.

## 7. Conclusion

Project R89 began with an absent resistor, inaccessible extruder UART and an
unresolved Linear Advance failure. We recovered XYZ UART, characterized
significant but incomplete TMC2208 register compatibility, identified limits
in direct mode selection and demonstrated automatic switching on a loaded
MS35774-associated Z axis.

The earlier unloaded bench results remain valid for their tested conditions;
the loaded experiment expanded our knowledge. These findings do not explain
why R89 was omitted, whether E supports the same transition, or whether the
original failure arises from chopper behavior, execution timing or both.

AURA achieved reliable practical pressure compensation without motherboard
modification. **The engineering objective is complete. The original root-cause
investigation remains open, with further experiments deferred.** Future R89
work will focus on the extruder, its missing UART connection and the relation
between chopper behavior and conventional Linear Advance.

## 8. Research evidence and references

Supporting research documents are downloadable Markdown sources rather than
Wiki pages. The [original Markdown bundle](https://raw.githubusercontent.com/wiki/navaismo/Marlin_bugfix_2.1_E3V3SE/evidence/ms35774-closure/research-documents.zip)
retains their original paths and contents for offline use; extract it outside
the published Wiki to keep these documents out of the page list.

- December 21 acquisition, [parsed reports](evidence/ms35774-closure/hybrid-2026-12-21/parsed.json),
  [source assessment](evidence/ms35774-closure/hybrid-2026-12-21/source-audit.txt),
  [audit script](evidence/ms35774-closure/reproduce/audit_hybrid.py), and
  [figure sources](evidence/ms35774-closure/reproduce/hybrid_figures.py).

- [Evidence provenance, original/public checksums and unavailable originals](https://raw.githubusercontent.com/wiki/navaismo/Marlin_bugfix_2.1_E3V3SE/evidence/ms35774-closure/PROVENANCE.md.download).
- [Independent audit results](evidence/ms35774-closure/audit-results.json),
  [validation report](https://raw.githubusercontent.com/wiki/navaismo/Marlin_bugfix_2.1_E3V3SE/evidence/ms35774-closure/VALIDATION.md.download), and
  [SHA256SUMS](evidence/ms35774-closure/SHA256SUMS).
- [Offline audit](evidence/ms35774-closure/reproduce/audit_evidence.py),
  [figure generator](evidence/ms35774-closure/reproduce/figures.py), and
  [reproduction instructions](https://raw.githubusercontent.com/wiki/navaismo/Marlin_bugfix_2.1_E3V3SE/evidence/ms35774-closure/REPRODUCING.md.download).
- Historical [board photograph](images/uart/c13-overview.jpg) and
  [MS35774 package photograph](images/uart/ms35774-marking.jpg), preserved
  unchanged. The package photograph alone does not establish its axis.
- [The UART Problem](The-UART-problem) and
  [AURA](AURA-Rethinking-Extrusion-on-the-Ender-3-V3-SE) remain the historical
  and practical companion articles.


