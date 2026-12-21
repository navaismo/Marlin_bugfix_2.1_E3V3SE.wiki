# MS35774 — Closing the UART Investigation

> We recovered communication. The next question was what the driver actually did with it.

This addendum closes Project R89 and the MS35774 UART investigation.
[The UART Problem](The-UART-problem) preserves the original investigation,
including its historical ending. [AURA](AURA-Rethinking-Extrusion-on-the-Ender-3-V3-SE)
has since achieved our practical goal: reliable pressure compensation without
installing R89.

Here, **measured** means register responses preserved in the available traces;
**reported** means an experimental record whose original acquisition files
were unavailable for this audit; **inferred** identifies an interpretation of
configuration or reference documentation. No motors were attached during the
new register experiments. XYZ UART was accessible; functional tests principally
used X. Equivalent behavior on the extruder remains an inference.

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
[evidence index](evidence/ms35774-closure/PROVENANCE.md#unavailable-originals).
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

All [four original scans](evidence/ms35774-closure/PROVENANCE.md#available-evidence)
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

## 4. The missing SpreadCycle transition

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

> **The TMC-compatible SpreadCycle selection mechanism is not functional on
> the tested MS35774 hardware.**

This is a conclusion about the tested selection interface. It does not prove
that every MS35774 lacks an internal fast-decay or alternative chopper function.
The interpreted `stealth` flag does not independently establish the physical
current-regulation mode. Those electrical and silicon questions remain open.

## 5. Manufacturer documentation

The official [MS35774 product page](https://www.relmon.com/en/products/driver/stepper-motor-driver-universal/7683)
does not specify the TMC2208 SpreadCycle selection interface. Ruimeng's
[MS35779 announcement and family comparison](https://relmon.com/en/news/8217)
lists UART across the compared MS3577x devices, but advertises Silent/Fast
chopper modes specifically for MS35778/MS35779; the MS35774 entry is `/`.

That comparison supports caution about assuming complete compatibility.
It does not prove absent silicon functionality, and we cannot equate the
manufacturer's “Fast Mode” with Trinamic SpreadCycle without documentation.

## 6. Final research decisions

- XYZ UART communication was recovered, and the tested MS35774 shows
  substantial but incomplete TMC2208 register compatibility.
- Installing R89 is **not required for AURA**. Installing it solely to obtain
  SpreadCycle is not justified by the current evidence. The extruder retains
  its standalone configuration; its channel was not directly characterized
  through UART in these experiments.
- **MSStepper is deferred.** No demonstrated requirement currently justifies
  maintaining a separate driver library.
- AURA achieves the original pressure-compensation objective through an
  alternative extrusion execution architecture. The precise root cause of
  the historical extrusion failures remains unproven. The historical
  [Linear Advance/TMC2208 issue](https://github.com/MarlinFirmware/Marlin/issues/11825)
  provides context, not a diagnosis of this board.

```mermaid
flowchart TD
    A["Original extrusion problem"] --> B["XYZ UART recovered"]
    B --> C["MS35774 characterization"]
    C --> D["Tested SpreadCycle selection does not function"]
    D --> E["R89: not required for AURA"]
    D --> F["MSStepper: deferred"]
    D --> G["AURA: operational Pressure Advance architecture"]
    E --> H["Project R89 concluded"]
    F --> H
    G --> H
    classDef observation fill:#eaf3f9,stroke:#0072B2,color:#222222
    classDef decision fill:#fff0e5,stroke:#D55E00,color:#222222
    classDef outcome fill:#e8f5ef,stroke:#009E73,color:#222222
    class A,B,C,D observation
    class E,F decision
    class G,H outcome
```

*Figure 5 — Conceptual research and decision flow, not a causal proof of
extrusion failure. A [rendered SVG](images/ms35774-closure/conclusion.svg)
is provided alongside the reproducible Mermaid source.*

## 7. Conclusion

Project R89 began with a missing resistor and a malfunctioning UART interface.
It led us to a better understanding of the MS35774, the limits of its TMC
compatibility, and an alternative approach to extrusion control.

We recovered UART communication. We demonstrated functional register
compatibility. We identified a reproducible limitation in chopper-mode
selection. And we achieved pressure compensation without modifying the
motherboard.

**Project R89 is now concluded.**

The research tools and collected evidence remain available should new
manufacturer documentation justify further investigation.

## 8. Research evidence and references

- [Evidence provenance, original/public checksums and unavailable originals](evidence/ms35774-closure/PROVENANCE.md).
- [Independent audit results](evidence/ms35774-closure/audit-results.json),
  [validation report](evidence/ms35774-closure/VALIDATION.md), and
  [SHA256SUMS](evidence/ms35774-closure/SHA256SUMS).
- [Offline audit](evidence/ms35774-closure/reproduce/audit_evidence.py),
  [figure generator](evidence/ms35774-closure/reproduce/figures.py), and
  [reproduction instructions](evidence/ms35774-closure/REPRODUCING.md).
- Historical [board photograph](images/uart/c13-overview.jpg) and
  [MS35774 package photograph](images/uart/ms35774-marking.jpg), preserved
  unchanged. The package photograph alone does not establish its axis.
- [The UART Problem](The-UART-problem) and
  [AURA](AURA-Rethinking-Extrusion-on-the-Ender-3-V3-SE) remain the historical
  and practical companion articles.


