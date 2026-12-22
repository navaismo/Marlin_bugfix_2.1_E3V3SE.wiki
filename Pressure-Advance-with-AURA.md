Pressure Advance with AURA — Adaptive Unified Rate Advance

AURA is this fork's optional extrusion architecture for Marlin Fixed-Time Motion. It combines Pressure Advance, centered triangular smoothing and dedicated extruder STEP/DIR execution. This guide covers enabling it and calibrating it for a filament. The [AURA engineering article](AURA-Rethinking-Extrusion-on-the-Ender-3-V3-SE) explains the implementation and validation history.

## What Pressure Advance actually does

Pressure inside the hotend takes time to build and relax. When printing speed changes, that delay can leave extra material at corners or thinner sections after acceleration.

Pressure Advance adjusts the extrusion trajectory around changes in extrusion rate. A well-calibrated K can give:

- More consistent line width through speed changes.
- Less material buildup at deceleration points and corners.
- Cleaner transitions between slow and fast sections.

<img width="40%" height="40%" alt="Conceptual comparison of extrusion pressure with and without advance" src="https://github.com/user-attachments/assets/afee50e1-2555-4820-a01d-05ad585b5da6" />

This is a general illustration of pressure compensation, not an AURA measurement.

AURA smooths the compensated trajectory over a **centered triangular window**, aligns it with the other axes and executes the extruder through its dedicated path. It retains Marlin's trajectory generation and FT Input Shaping infrastructure.

**K** sets the pressure-compensation strength; its units in this model are seconds. **Smooth Time** sets the full smoothing window, also in seconds. These are separate parameters. Neither replaces correct extrusion calibration, temperature, flow ratio or a realistic volumetric-flow limit.

## How to enable AURA

There are two levels: selecting the firmware feature and configuring its runtime behavior.

### Firmware configuration

| Firmware variant | AURA availability |
| --- | --- |
| C13 standalone SD (`c13_sd`) | Optional |
| C13 Pure OctoPrint (`c13_pure_octoprint`) | Optional |
| C13 EVA01 (`c13_octorpint_cleanu_eva01`) | Optional |
| C13 combined SD + OctoPrint (`c13_octoprint`) | Unavailable in the supported configuration |
| All C14 variants | Unavailable |

AURA is **OFF by default**. Use an explicitly labeled **AURA ON** release for a supported variant, or enable **AURA** in that variant's GitHub Actions workflow. For a source build, uncomment the selector in `Marlin/Configuration_adv.h`:

```cpp
#define AURA
//#define AURA_DIAGNOSTICS  // Optional extended counters; not required for printing
```

Use the matching branch/profile and its normal configuration derivation and build procedure. AURA's policy derives its dependencies, including FT Motion and the supported extruder execution configuration. Leave conventional `LIN_ADVANCE` and `SMOOTH_LIN_ADVANCE` disabled; they are not the activation path for AURA. The normal memory gate still applies. See [Compiling the Firmware using GitHub Actions](Compiling-the-Firmware-using-Github-Actions).

AURA operates on the printer; OctoPrint is not required for the standalone SD variant. Installing R89 or modifying the motherboard is not required. Preserve and verify the printer's measured extrusion calibration when changing firmware; do not copy another printer's E-steps or reset EEPROM merely to follow this guide.

### Runtime configuration

With an AURA-enabled build installed, use the printer's serial console:

```gcode
M9002          ; Report whether AURA is included and its current FT/PA/K/window state
M493           ; Report Fixed-Time Motion configuration
M900           ; Report the current K
```

A runtime command cannot add AURA to a build compiled without it. An unknown `M9002` command means the firmware must be checked before continuing.

A simple baseline before generating a calibration test is:

```gcode
M493 S1             ; Enable FT Motion; retain the configured shaper selections
M9002 S1 T0.040      ; Centered AURA mode, full smoothing window = 40 ms
M900 K0             ; Begin with pressure compensation bypassed
M9002               ; Check the resulting state
```

`T0.040` is a reproducible starting window, not a calibrated material setting. `M9002` should report `enabled=1`, `FT=1`, `Mode=1` and `Smooth_s=0.040`. With K=0, `PA=0` is expected. During a positive-K test, `PA=1` indicates that the FT/AURA compensation path is selected; it is not a print-quality measurement.

| Command | Effect |
| --- | --- |
| `M900 K0.040` | Set K to 0.040; illustrative value only |
| `M900 K0` | Bypass AURA's pressure lead and triangular compensation; its E executor remains |
| `M9002 T0.040` | Set the full smoothing window to 40 ms |
| `M9002 S1` | Select the normal centered mode; not a compile-time AURA switch |
| `M493 S0` | Disable FT at runtime; the AURA FT pressure-compensation path is no longer active |

Smooth Time accepts **0.002–0.080 s**, rounded to 2 ms increments. `M900 U…` does not configure AURA's window. Production builds do not support the diagnostic `M9002 S0` comparison mode or `R` reset option.

## Are slicer configurations still compatible?

Use a **Marlin** printer/G-code profile that emits `M900 K…`. A calibration generator may call this “Linear Advance” because that is Marlin's command name; the installed firmware determines which implementation processes K.

Klipper's `SET_PRESSURE_ADVANCE` command is not the command for this firmware. Do not assume that a K calibrated with Klipper, conventional Linear Advance or another extrusion path transfers unchanged to AURA.

Check the exported G-code for the intended `M900 K…` changes and ensure that later start/filament commands do not overwrite them. Keep FT Motion active throughout the test.

## Recommended calibration: PA Lines

I recommend the **line method** as the first practical test. It makes slow/fast transitions easy to compare without a long print. Its accuracy depends on a good first layer, so first verify Z-offset, bed leveling and adhesion.

In OrcaSlicer, open **Calibration → Pressure Advance** and choose the **Line** method with the appropriate direct-drive profile. Keep the same filament, temperature, flow ratio, nozzle, speed and acceleration settings you intend to use. The [official OrcaSlicer Pressure Advance guide](https://github.com/OrcaSlicer/OrcaSlicer_WIKI/blob/main/calibration/pressure_advance_calib.md#line-method) describes the available patterns and how to read the lines.

1. Verify normal extrusion and retraction with K=0. Resolve an existing extrusion problem before interpreting a PA test.
2. Set FT ON and a fixed smoothing window, for example `M9002 S1 T0.040`. Keep that window unchanged throughout the K sweep.
3. Generate a coarse sweep. An illustrative first pass is **K=0.000–0.100 in 0.005 increments**; it is not a universal material preset. Confirm the generated file contains the intended `M900 K…` sequence.
4. Print and compare the slow/fast transition regions. Select the line with the most consistent width, without pronounced bulges or thin gaps around those transitions. Do not select solely by how the printed number looks.
5. Repeat around the best region with smaller increments, such as 0.001. If the best line is at a range boundary, the sweep has not bracketed the optimum; adjust the range rather than declaring that boundary the result.
6. Validate the chosen K on a small print with corners and retractions at the intended speed and acceleration. Record the filament, temperature, K and Smooth Time together.

A poor first layer can dominate the line result. Correct it or use the **PA Pattern** method as a cross-check. A tower is another option when a first-layer comparison remains unreliable. Recalibrate for a different material or a meaningful change in the extrusion setup.

## How to tune Smooth Time

Tune K first while keeping Smooth Time fixed. A longer window spreads the compensation over more time; a shorter one follows extrusion-rate changes more sharply. More smoothing is not automatically better.

If you compare windows, change only Smooth Time, keep the other test conditions fixed, and repeat the line test and a small real print. Recheck K after selecting a different window. Extruder clicking, filament deformation or interrupted extrusion needs investigation; increasing K or smoothing blindly is not a calibration method.

## Keep the calibrated settings

For material-specific settings, store K in the slicer's filament profile and set the chosen window in start G-code. For example, **only if these are your measured settings**:

```gcode
M493 S1
M9002 S1 T0.040
M900 K0.040
M9002
```

Place the settings after any startup command that loads or changes them. Avoid duplicate K settings in printer and filament start G-code.

K can also be stored with `M500` in a compatible build, but that saves the printer's other current settings too. **AURA Smooth Time and mode are volatile and are not saved by M500**; reapply them after a restart. Query `M900`, `M9002` and `M503` to check the actual loaded state rather than assuming source defaults are active.

## Quick checks

| Observation | Check |
| --- | --- |
| `M9002` is unknown | Confirm a supported C13 AURA ON firmware is installed |
| `FT=0` | Enable FT with `M493 S1` before testing AURA compensation |
| `PA=0` with K=0 | Expected bypass state; check again after a positive K is selected |
| Every line looks alike | Verify the exported K changes, active FT/AURA state and suitable speed transitions |
| Bulges or gaps dominate every line | Check first layer, extrusion, temperature, flow limits and the tested K range |
| Results change after power cycling | Recheck stored K and reapply the volatile Smooth Time/mode |

Input Shaping addresses mechanical vibration; AURA Pressure Advance addresses extrusion pressure. Calibrate and validate both for the motion configuration used in printing. See [Input Shaping](Input-Shaping), [Printer Acceleration](Printer-Acceleration) and the [AURA engineering article](AURA-Rethinking-Extrusion-on-the-Ender-3-V3-SE).
