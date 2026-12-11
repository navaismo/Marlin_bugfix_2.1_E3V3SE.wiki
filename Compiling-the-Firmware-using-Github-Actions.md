Here is a video that explains how to use GitHub Actions to produce the firmware with your selected capabilities:



https://github.com/user-attachments/assets/af54f3fd-d023-4f43-be43-b164aa6ee9cc




<br>

After the Artifact is created, Download it and flash your printer following the [Wiki Article to Flash the Firmware](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Flashing-your-Printer).

## Current branch and build choices — technical note, 2026-12-11

The following instructions describe the accepted local firmware/profile candidates. They are not a new release announcement. Confirm that the selected source branch contains this workflow before applying the option list to an existing public BIN.

1. Identify the board and choose its matching source variant from [Flashing your Printer](Flashing-your-Printer): standalone SD, combined SD/OctoPrint, or host-only Pure; EVA01 is the C13 Pure cosmetic variant.
2. In your fork, open **Actions → Build E3V3SE Firmware → Run workflow**. Select the intended branch and retain its matching environment/profile. C13 uses `STM32F103RET6_creality`; C14 uses `STM32F401RE_creality`. A different profile name does not port another branch's display or SD/host implementation.
3. Select a preset and then explicit optional features. Check the effective configuration and build summary; explicit choices are not silently discarded to make the build fit.
4. Download only an eligible artifact. Keep its BIN, ELF, MAP, compiler-derived manifest and SHA256 checksums together. Check source commit, original firmware identity, effective features and linked memory before using the [board-specific flashing procedure](Flashing-your-Printer).

| Preset | Purpose and default policy |
| --- | --- |
| Production | Everyday starting point; AURA is opt-in; extended diagnostics and calibration are not automatically enabled |
| Diagnostic | Applicable AURA/driver diagnostics; additional size can make a combination ineligible |
| Development | Explicit development/calibration choices; does not mean every optional feature is enabled |

### Selectable features and dependencies

- **AURA:** OFF by default; supported only on C13 standalone SD, Pure OctoPrint and EVA01 candidates. C13 combined is memory-constrained; C14 AURA remains unavailable. `aura_diagnostics` is separate and requires AURA. Ordinary lightweight runtime status does not require all diagnostic counters.
- **Optional LCD features:** preheat alerts, completion sound, filled Bed Level Map, skew, extrusion, dimmer, Z-home and additional presets remain selectable where the branch offers them. In standalone C13 SD only, `dwin_custom_extrude`, `dwin_dimm_menu`, `dwin_zhome_menu` and `extra_preheat_labels` default OFF to retain the validated Production budget; explicitly selecting them is still allowed and gated.
- **Shaping:** the legacy LCD Input Shaping menu requires FT Motion OFF; FT uses M493. Pinput, where offered, derives FT Motion, resonance support and the emergency parser. Calibration remains opt-in rather than implied by Diagnostic or Development.
- **Skew:** the optional skew menu derives core Skew Correction.
- **PLR:** OFF by default; its workflow selection enables both recovery and the advanced LCD menu for SD jobs. Pure/EVA host-only variants have neither printer-side SD jobs nor PLR. Streamed host jobs are outside SD recovery.
- **Leveling Debug:** no workflow input and OFF in all presets. The upstream implementation remains for manual source development; Bed Level Visualizer/serial mesh output, probing and Auto Z Offset remain separate capabilities.
- **Thermal protection:** `e3v3se_ignore_bed_mintemp` remains OFF by default. It is not a memory-saving recommendation or a repair for a faulty sensor.

Use that branch's README and `docs/workflow-options.md` for the exact input names/defaults. Some options are booleans; Auto/On/Off diagnostics follow the preset only when left at Auto. Incompatible explicit choices fail rather than being silently changed.

### Memory gate and measured costs

Supported C13 product builds enforce **241,172 bytes linked Flash** and **26,214 bytes static RAM**. Flash is `.text + .rodata + .data`; static RAM is `.data + .bss` and excludes peak stack and interrupt nesting. These are operational budgets below physical/linker capacity. C14 retains its own existing board/linker policy; this is not a C14 gate.

**GitHub Actions and direct `pio run` product builds use the same C13 post-build memory gate.** An over-budget selection fails and produces no eligible packaged BIN. Editing source configuration or building locally does not bypass that gate, and there is no workflow override. Reports from a rejected run are not flashable release artifacts.

The accepted branch README includes the measured feature table and canonical light/dark/mobile Flash/RAM charts. Those costs are measured against specific configurations, not universal prices that can be added freely. For orientation, the matched C13 Pure AURA increment is +8,896 Flash/+1,196 static RAM bytes. The recorded C13 SD Diagnostic+AURA case is 242,048/24,024 bytes: 876 Flash bytes over budget. Select fewer explicit features or an appropriate preset; do not assume successful linking establishes stability or waive the gate.

### Source builds and configuration profiles

For a C13 SD source checkout, for example:

```sh
python3 buildroot/share/e3v3se/build_firmware.py --profile Production AURA=true
```

This command resolves features and builds only on a supported source variant; it does not select a display theme or change the board. On another branch use its own available features/environment. To preserve deliberate source edits in that branch's active profile:

```sh
python3 buildroot/share/e3v3se/config_profile.py derive
python3 buildroot/share/e3v3se/config_profile.py check
```

The final manifest distinguishes compilation date/time from Marlin distribution metadata. Preserve the original branch-specific firmware name and source commit. The planned Krasnaya 7 / Belaya 9 / Zelyonaya 2 bump is a separate release step, not a version already published by this guide; EVA01 keeps its separate identity. Do not relabel old binaries or reset measured E/Z/mesh calibration as a build step.
