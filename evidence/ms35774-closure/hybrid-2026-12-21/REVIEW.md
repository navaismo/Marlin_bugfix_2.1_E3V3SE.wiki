# Loaded-Z follow-up and R89 editorial correction — review

## Findings

I independently audited the original acquisition: both supplied SHA-256 values
match. There are twelve complete M122 Z V reports: 5+1 per trial. Moving
DRV_STATUS changes from 0x00110000 to 0x40110000, XOR 0x40000000; all ten
moving reports have CS_ACTUAL=17 and standstill=0. GCONF and CHOPCONF remain
unchanged. Automatic velocity-dependent selection is demonstrated on loaded
Z at the serial-register/observed-motor-behavior level. The electrical
algorithm and complete TMC2208 compatibility remain uncharacterized.

TSTEP A: 319,316,316,316,320; B: 1582,312,312,315,314. The B transient remains
in the dataset and graph. A's post-M400 reading is 1086, stealth=1,
standstill=0. TPWMTHRS 658/131 is reported from software shadows; it is not an
independent hardware threshold readback. No packed UART CRCs are present.
My noise observations are separate, non-instrumented experimental evidence.
The approximately 120% speed override is inferred, not established by M220.
Replacement-board and firmware identity/settings are my experimental account,
not independently established by this serial acquisition.

## Editorial decisions

AURA achieved the practical engineering goal. The R89 root-cause research
remains open, with further experiments deferred. The matrix, two-path diagram
and conclusion agree. E-specific behavior, R89's rationale and the original
LA failure remain unresolved. Three unranked hypotheses and phases R89-1 to
R89-6 describe future work, not completed tests or hardware authorization.
Much of the characterized functionality was already exposed by TMCStepper;
no new protocol, proprietary map or need for MSStepper is claimed.

## Validation and preservation

- Independent compressed/decompressed hash verification and all 12 parsed blocks pass.
- Existing offline audit passes: 1082 scan frames and 1677 capture frames.
- Historical source logs, JSONL acquisitions, numeric audit, measured SVGs,
  original Mermaid source/render and historical reports are preserved.
- Existing report files receive dated appendices; complete prior copies and
  the original article/checksum manifest are retained in this directory.
- Four new SVGs: moving status bits, TSTEP/threshold comparison, conceptual
  automatic-selection interpretation and two-path research decision diagram.
- Mermaid 10.9.3 renders the revised decision source successfully in Firefox.
- Markdown/local links, SVG XML/accessibility metadata and the expanded
  binary-safe SHA256 manifest are checked by `validate_hybrid.py`.
- Source excerpts confirm the available TMCStepper 0.8.10 getters; no installed
  firmware binary identity or electrical waveform equivalence is claimed.

Only the MS35774 article, its evidence/figures and a short dated UART follow-up
are in scope. Home, navigation, AURA, other articles, firmware, configurations,
releases and binaries remain unchanged. No compile, hardware access, commit,
push or publication occurs. The final tracked/untracked change inventory and
preservation comparison are recorded in `change-inventory.json`.

## Reproduction

See [REPRODUCING](../REPRODUCING.md). `audit_hybrid.py` and
`hybrid_figures.py` require Python's standard library; Markdown validation
uses markdown-it-py 4.4.0 (mdurl 0.1.2) in an isolated documentation environment.
The decision renderer uses the existing pinned Mermaid library. Regenerated
historical figures must remain byte-identical before acceptance.

## Commit proposal — not executed

`docs: distinguish AURA completion from unresolved R89 root-cause investigation`

This change also documents automatic switching under load. Await maintainer
review before committing or publishing.
