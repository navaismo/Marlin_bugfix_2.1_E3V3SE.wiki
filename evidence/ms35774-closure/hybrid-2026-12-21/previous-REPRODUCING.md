# Reproducing the closing addendum

Run from the wiki root. All default checks below operate on published files
only. They never connect to a printer, run G-code, build or flash firmware.

```sh
sha256sum -c evidence/ms35774-closure/SHA256SUMS
python3 -B evidence/ms35774-closure/reproduce/audit_evidence.py
python3 -B evidence/ms35774-closure/reproduce/figures.py
```

Python 3 and its standard library suffice for the independent audit and four
SVG figures. CRC checking uses polynomial long division on LSB-first payload
bits, independently of Klipper's rolling CRC implementation. Packed 10-bit
serial words, start/stop bits, header, address, register and decoded values are
checked against the printed frames. The audit also recomputes scan summaries,
counter deltas, setting bits, numerical sequences and the SpreadCycle window.
It does not import or execute the published driver source snapshots.

The figure script uses audited data and writes only the four new SVG figures.
It labels measured results and conceptual paths explicitly. It does not
regenerate any earlier wiki diagram or edit a historical photograph.

The Mermaid source is `reproduce/conclusion.mmd`; the article contains the
same diagram. `images/ms35774-closure/conclusion.svg` is its rendered fallback.
To rerender it, the optional script requires Firefox and network access to
download pinned Mermaid 10.9.3 from jsDelivr:

```sh
python3 -B evidence/ms35774-closure/reproduce/render_mermaid.py
```

That script uses a temporary isolated Firefox profile and local Marionette
socket, records the library digest in `mermaid-validation.json`, and closes
the browser. The recorded render used library SHA-256
`5a8ec91820bd55afef049068489369910e5d6ce70c8103952f27e29d3e76e8bc`.
Browser-generated SVG markup may vary between browser/library versions.
Recheck publication checksums before regenerating any derived artifact.

To repeat the original-to-public export, supply read-only paths to the
original serial captures, four original scan files, DEV checkout and historical
Marlin report:

```sh
python3 -B evidence/ms35774-closure/reproduce/export_evidence.py \
  --logs /path/to/MS35774_Logs \
  --scans /path/to/klipper-dev-data/logs \
  --klipper /path/to/klipper-dev \
  --marlin-report /path/to/archived/M569-Assessment/REPORT.md
```

The exporter writes public copies and provenance metadata; it never changes
those inputs. Preserve original checksums separately from transformed-copy
checksums. `public_line_to_original_line` in `provenance.json` maps each
filtered log line to its source. Historical command payloads are decoded
from existing RPC records, never executed. Missing originals cannot be
reconstructed from this package.
