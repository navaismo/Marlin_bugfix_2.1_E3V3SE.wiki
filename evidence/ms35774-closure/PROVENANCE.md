# Evidence provenance — MS35774 closing addendum

This index accompanies the new article only. It does not amend earlier
articles, physical reports, source archives, photographs or diagrams.

## Available evidence

The four scans were recovered from the mounted Klipper DEV data log directory.
The six functional captures were supplied in `KlipperRemote/MS35774_Logs`.
They are host instrumentation records of UART transactions, not independently
captured oscilloscope/PulseView waveforms. Original input files were not edited.

| Original scan | Register queries | Zero / nonzero / invalid |
|---|---:|---|
| [004453.365974Z](source/C13_MS35774_SCAN_20261219T004453.365974Z.jsonl) | 1 | 0 / 1 / 0 |
| [004628.133637Z](source/C13_MS35774_SCAN_20261219T004628.133637Z.jsonl) | 16 | 10 / 6 / 0 |
| [004832.652985Z](source/C13_MS35774_SCAN_20261219T004832.652985Z.jsonl) | 128 | 114 / 14 / 0 |
| [005057.781372Z](source/C13_MS35774_SCAN_20261219T005057.781372Z.jsonl) | 384 | 342 / 42 / 0 |

All filenames begin `C13_MS35774_SCAN_20261219T`. These are byte-identical
copies of complete original JSONL files: session, reads and summary. Board/chip
identities are operator supplied. The session's `7336fc77-dirty` version is a
source-base identifier, not a unique identity for the instrumented checkout.
Source snapshots below fix the audited implementation independently of that
version string.

| Original capture / public copy | Evidence retained |
|---|---|
| [PHASE3A](source/C13_MS35774_PHASE3A_001.public.log) | Forward/reverse MSCNT, internal MSCURACT and IFCNT |
| [PHASE3B_MRES](source/C13_MS35774_PHASE3B_MRES_001.public.log) | CHOPCONF setting readbacks and post-setting MSCNT baselines |
| [PHASE3B_INTPOL](source/C13_MS35774_PHASE3B_INTPOL_001.public.log) | Immediate and settled sequencer reads |
| [PHASE3C_DEDGE](source/C13_MS35774_PHASE3C_DEDGE_001.public.log) | CHOPCONF, IOIN and single/double-edge response |
| [PHASE4A_SPREADCYCLE](source/C13_MS35774_PHASE4A_SPREADCYCLE_001.public.log) | Requested GCONF, actual readback, counter and status |
| [PHASE4A_THRESHOLD](source/C13_MS35774_PHASE4A_THRESHOLD_001.public.log) | TPWMTHRS requests and TSTEP/status responses |

Original names are `C13_MS35774_<phase>_001.log`. Public copies keep only lines
beginning `MSUART TX-`, `MSUART RX-`, `MSUART_DIAG ` or `MSUART_READ `, verbatim
and in their original order. RPC envelopes, request identifiers and unrelated
system details are omitted. These are explicitly filtered public copies,
not renamed originals or complete Klippy logs.

[provenance.json](provenance.json) records **both original and public SHA-256**,
byte counts, original line counts and the public-to-original line mapping.
The transformations are reproducible using `reproduce/export_evidence.py`.
No expected checksum was supplied for these ten files; the calculated digests
establish the audited copies, not an independent chain of custody before
they were supplied.

[Historical command payloads](source/historical-command-payloads.txt) retain
only decoded `params.script` text from the threshold capture's historical RPC
records, with original line references. The request envelopes and identifiers
are excluded. These are past experiments, not a recommended live test sequence.
No command in this package was executed against the printer.

The [tmc_uart.py](source/tmc_uart.py.txt) and
[msuart_scan.py](source/msuart_scan.py.txt) files are byte-identical DEV source
snapshots, not new firmware changes or a claim of upstream integration.
They preserve their original license headers. Normal TMC initialization and
configuration writes are distinct from the diagnostic read path.

The [Marlin excerpt](source/Marlin-M569-report.excerpt.txt) preserves the first
15 lines of the earlier archived M569 assessment's `REPORT.md`. It is a
structured physical report. Its admission that an original IFCNT delta/raw
frame was unavailable for that assessment remains intact. It supports the
cross-firmware comparison at that evidence level only.

## Unavailable originals

The following are **expected values supplied with the closing task**, not
checksums verified by reading the missing files:

| Original filename | Expected bytes | Expected SHA-256 | Audit status |
|---|---:|---|---|
| `C13_MS35774_UART_001.log` | Not supplied; reported 164 lines | `c363bd161aa8e996c64a2643752f4511a65034c54997d2a37ecc49b3a14e5b00` | Original unavailable; checksum and line count unverified |
| `C14_GD32_first256K.bin` | 262144 | `8c4c3d0240c5faccd70b64de61c78435ac9cf4d72743776d187cffeb46e373f5` | Original unavailable; acquisition/verification reported |
| `C14_GD32_FULL_A.bin` | 524288 | `cc5d36682c0422424e6ac09454b50df83411a28eb31ddfb5de6dbc4f59198139` | Original unavailable; acquisition/verification reported |
| `C14_GD32_FULL_B.bin` | 524288 | `cc5d36682c0422424e6ac09454b50df83411a28eb31ddfb5de6dbc4f59198139` | Original unavailable; acquisition/verification reported |

The **C14 prefix is a historical naming discrepancy**: the operator identifies
the acquisition board as the original C13. The filenames must remain unchanged.
The dumps were taken with **Klipper installed**, not original Creality firmware
or Marlin AURA. No binary is included in this publication package.

The SWD DPIDR, Cortex-M4 identification, memory-density output and repeated
matching flash acquisitions are operator-reported. Original OpenOCD sessions
were not recovered. The excerpt in the article is explicitly attributed at
that level; it was not fabricated as a replacement session file.

The accessible archive reviewed was the mounted DEV checkout/data logs,
the supplied serial captures, the previous Phase 2B cache, the local wiki,
`Artifacts/TMC_Research/The_UART_Problem`, and the existing UART/wiki and
native-support archives. Targeted original-filename searches also covered
local Marlin research directories, Documents and Downloads, excluding build,
dependency and copied-source trees. The Pi's `~/AURA_HW_Research/` was not
mounted; the available SSH authentication could not access it. This is a
local audit limit, not a claim that the files no longer exist on the Pi.

No new physical PulseView capture was found. Older native CSV/VCD simulations
and calculated diagrams are not substituted for electrical measurements.
Historical hardware photographs remain in `images/uart/`; they are linked
without copying or alteration. Their package photograph alone does not
establish an axis assignment.

## Manufacturer and reference sources

Checked on **2026-12-21**:

- [MS35774 product page](https://www.relmon.com/en/products/driver/stepper-motor-driver-universal/7683): accessible; no documented TMC2208 SpreadCycle selection interface.
- [MS35779 announcement/comparison](https://relmon.com/en/news/8217): accessible; UART listed across the compared family, Silent/Fast specifically listed for MS35778/MS35779.
- [TMC2208 reference, Rev. 1.14](https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2202_tmc2208_tmc2224_datasheet_rev1.14.pdf): accessible; GCONF p.23, IFCNT/IOIN pp.24–25, TPWMTHRS p.28, sequencer registers p.29, CHOPCONF pp.31–32, DRV_STATUS p.35. Reference assignments, not a native MS35774 register specification.
- [Marlin issue #11825](https://github.com/MarlinFirmware/Marlin/issues/11825): accessible; historical TMC2208/Linear Advance symptom report, not direct evidence about this MS35774 board.

The pre-existing local manufacturer archive also contains
`MS35774-official-V1.6.pdf`: 616691 bytes,
SHA-256 `061760b5ae6304f7e23389e0a90170dc906737e222de1847a4bd2ef8a3018b1b`.
Its original file remains unchanged and is not republished here.

The manufacturer comparison is supporting context, not proof of absent
silicon features. “Fast Mode” is not equated with Trinamic SpreadCycle.

## Publication integrity

[SHA256SUMS](SHA256SUMS) covers the new article, new figures, scripts and
supplementary evidence/reports, using paths relative to the wiki root.
It excludes itself and the navigation-only `Home.md`. The manifest does not
convert unavailable expected hashes into verified evidence. No credentials,
unique device identifiers, flash binaries or unrelated system logs are included.


## Loaded-Z follow-up — December 21, 2026

I supplied `serial_hybrid.log.gz` from my loaded-motor Marlin experiment.
Both supplied acquisition hashes were independently verified; the original
compressed and decompressed files are retained byte-for-byte in
[hybrid-2026-12-21](hybrid-2026-12-21/serial_hybrid.log.gz).
Compressed SHA-256: `80c6ac3fe923915de65940eb0e164fc81b098ab8b8bc61314eb79b3d60fd154e`.
Decompressed SHA-256: `559477c5830c6df98cdcb7a31189dad3bf839fc58ff44f4c3398f001e31e2234`.

I inspected all 448 lines for publication: they contain printer commands,
register reports, temperatures, a test filename and LCD protocol traffic.
No credentials, private filesystem paths, account names or network addresses
were found. No sanitization was applied; original and public copies match.
The LCD transaction identifier is a protocol session identifier, not a credential.
These are decoded host serial records, not raw driver UART frames or an
independently captured electrical waveform. No frame CRC inference is made.

Firmware identity, replacement-board identification, troubleshooting settings,
motor loading and noise observations are my experimental account. No M115,
M503 or synchronized acoustic trace in this log independently proves them.
The earlier photograph does not identify every driver on the replacement
board. The first B sample is retained, not discarded. The speed override is
inferred from timing, not read from M220. TPWMTHRS and IHOLD_IRUN are software
shadows in the audited TMCStepper 0.8.10 implementation; PWMCONF is read from
the driver, despite its accompanying write-side shadow.

The parsed JSON/CSV retain line references and timestamps. Source excerpts
retain full-file hashes for the available resolved sources, not a purported
identity of the installed firmware. Original article text, prior reports and
checksum manifest are retained in the dated directory. The earlier acquisitions,
measured figures and decision diagram/source remain unchanged. The new diagram
separates the completed AURA engineering goal from deferred, unresolved R89
root-cause research. No proposed hardware experiment was performed.
