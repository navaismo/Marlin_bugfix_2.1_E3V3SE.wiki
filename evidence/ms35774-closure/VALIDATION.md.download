# Validation report — MS35774 closing addendum

Audit date: **2026-12-21**. All analysis was offline. No hardware experiment,
G-code execution, firmware/configuration change, restart, commit or push was
performed for this addendum.

## Verified original evidence

- Four original JSONL scan files recovered and hashed without modification.
  Session schema, declared identity, driver pin/address mapping, register/role
  order, coverage, numerical values, CRC/framing flags, counters and summary
  totals were checked against independently decoded packed frames.
- **1,082 scan frames** validated. Query counts: 1, 16, 128 and 384. The final
  XYZ scan has 342 zero, 42 nonzero and zero invalid register responses.
  IFCNT is 30 before/after on every axis; counter wraparound remains possible.
- **1,677 frames** from six original functional captures validated, including
  all retained TX-W requests. Public copies exclude RPC envelopes/identifiers
  and unrelated records, with separate original/public digests and line maps.
- Forward/reverse: MSCNT 88 → 104 → 88; IFCNT 26 → 26 → 26; no captured TX-W
  within that observation window. Initialization and teardown writes outside
  it are preserved and are not described as a write-free full experiment.
- MRES/INTPOL/DEDGE setting readbacks and numerical results agree with the
  article. Post-setting MRES baselines were used. Logical event counts remain
  inferred from configuration/command history, not electrical capture.
- GCONF request frame `F5 00 80 00 00 01 C4 EF` independently passes CRC.
  IFCNT 83 → 84; physical GCONF stays 0x1C0. No intervening TX-W appears
  between that request and the following GCONF readback in the captured log.
- TPWMTHRS request datagrams and TSTEP/status responses agree with the article.
  TPWMTHRS itself is not claimed as independently readable.

## Publication checks

- English article uses the eight requested sections and preserves the
  distinction between measured, reported and inferred evidence.
- Four new SVG diagrams are generated from audited data/conceptual architecture
  using a standard-library script. Their raster previews were visually reviewed.
- Mermaid source rendered successfully with **Mermaid 10.9.3 in headless
  Firefox**, with a plain-SVG-text fallback. The article and standalone Mermaid
  source match. Library/source digests are in `mermaid-validation.json`.
- Markdown parsing, table/fence structure, local links/fragments, image paths,
  SVG XML, Python syntax and navigation placement were checked. Only the new
  entry immediately below The UART Problem is added to Home.md.
- The four requested external references were accessible and reviewed; PDF
  register/bit definitions and the manufacturer's comparison were checked.
  Existing companion-article/photo targets were checked locally. New wiki URLs
  cannot be checked on the live site before the explicitly unapproved push.
- Public artifacts were checked for credentials, unique device identifiers,
  private filesystem/network details, firmware binaries and unrelated logs.
- SHA256SUMS records the selected article, new assets, scripts, evidence and
  reports. It excludes itself and Home.md. Original/public hashes remain
  distinct where an export changed content.
- Git whitespace checks cover the navigation diff and every new text file;
  the complete addition/navigation patch is retained locally for review.
- A pre-change SHA-256 inventory covers all **102** existing wiki files.
  **All 101 files other than Home.md remain byte-identical**, including The
  UART Problem, AURA, other technical articles, images and historical diagrams.
  Home.md differs by exactly one navigation entry. Existing local research
  inputs and Klipper source snapshots remain unchanged.

## Explicit limitations

The original UART_001 file, OpenOCD sessions and three flash binaries were
unavailable in the accessible archive. Their supplied hashes/sizes are
**expected, not revalidated**. The Pi research directory was not mounted and
available SSH authentication failed. These files may still exist there.
Repeated flash acquisition/verification and SWD identification remain reported
observations. No flash binary is published. No physical PulseView capture was
recovered; no synthetic waveform replaces one. The older Marlin discrepancy is
supported by a structured physical report, not a newly recovered raw session.

No current-regulation waveform, measured coil current, extruder UART result or
universal claim about every MS35774 is established. No complete MSStepper
library or MSUART_STEP command was implemented. The root cause of historical
extrusion failures remains unproven.

## Reproduction and changed files

See [REPRODUCING.md](REPRODUCING.md), [PROVENANCE.md](PROVENANCE.md),
[audit-results.json](audit-results.json) and [CHANGED_FILES.txt](CHANGED_FILES.txt).
The final local deployment is limited to those listed wiki paths.


## Follow-up validation — December 21, 2026

The prior report above is preserved as the record of its publication. The
new acceptance report is [hybrid-2026-12-21/REVIEW.md](hybrid-2026-12-21/REVIEW.md).
Both supplied acquisition hashes match. The independent parser validates
12 complete reports: five moving reports and one post-M400 report per trial.
The ten moving reports have standstill=0 and CS_ACTUAL=17; only bit 30
separates A/B DRV_STATUS. The A post-M400 report has stealth=1 but
standstill=0. TPWMTHRS is treated as a software shadow. The B transient is
retained; asynchronous register reads cannot establish an instantaneous
comparator violation. Historical packed-frame audits remain separate.

The revised research status is consistent across the introduction, decision
matrix, flowchart and conclusion: AURA's practical engineering goal is
achieved; the R89 root cause remains open and further experiments are
deferred. No future E/UART/modification hypothesis is presented as a result.
The AURA article, Home, navigation, firmware, configurations and binaries
are outside this documentation-only change. No commit or push is performed.
