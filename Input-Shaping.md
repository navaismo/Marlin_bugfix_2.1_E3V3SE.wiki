### Input Shaping with Marlin is posible using  OctoPrint

Input Shaping reduces the ringing left behind by fast direction changes. An accelerometer lets us measure those vibrations, choose a shaper and check the result instead of guessing a frequency from a print.

This guide uses [OctoPrint-Pinput_Shaping](https://github.com/navaismo/Octoprint-Pinput_Shaping) and my Marlin bugfix-2.1.x [`c13_octoprint` branch](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/tree/c13_octoprint). The preferred workflow is **Native Marlin M495**: Marlin generates the test movement, while the Raspberry Pi captures the accelerometer and analyzes the measurement. The software-generated test remains available for compatible builds without the native integration.

You do not need Klipper on the printer or on the sensor. Use the sensor firmware and Linux wrapper listed below.

![Current plugin test setup, with native Marlin positioning](https://raw.githubusercontent.com/navaismo/Octoprint-Pinput_Shaping/plugin_optimization/assets/ui-test-setup.png)

The UI screenshots use sample data. Their frequencies, shapers and acceleration limits are examples, not settings to copy to another printer.

## Contents

- [What Input Shaping does](#what-input-shaping-does)
- [Choose the firmware and test method](#choose-the-firmware-and-test-method)
- [Install the plugin and sensor tools](#install-the-plugin-and-sensor-tools)
- [Configure the plugin](#configure-the-plugin)
- [Run X and Y calibration](#run-x-and-y-calibration)
- [Read the results](#read-the-results)
- [Apply, verify and save](#apply-verify-and-save)
- [How native capture stays synchronized](#how-native-capture-stays-synchronized)
- [How the analysis works](#how-the-analysis-works)
- [Errors, cancellation and recovery](#errors-cancellation-and-recovery)
- [When to measure again](#when-to-measure-again)
- [Sources and further reading](#sources-and-further-reading)

## What Input Shaping does

### Ringing comes from the mechanics

Belts, the gantry, the bed and the frame flex when the motors accelerate them. After a sharp change in direction, that stored energy produces an oscillation. On a print, it appears as repeated ripples after a corner or raised feature.

<img width="240" alt="Ringing visible after a printed feature" src="https://github.com/user-attachments/assets/991a5174-02d3-41f1-b581-83b69ab2620a" />

A simple model is a mass on a spring with damping:

```text
m·x'' + c·x' + k·x = F(t)

Natural frequency: fn = sqrt(k/m) / (2π)
```

Changing the moving mass or stiffness can change the resonance. That is why a toolhead modification, a different bed assembly or a loose mount can change the measurement.

Fix loose parts, belt problems and an unstable printer stand before tuning. Input Shaping compensates for vibration; it cannot repair the mechanics. Marlin describes the same ringing problem in its [Input Shaping overview](https://marlinfw.org/docs/features/input_shaping.html).

### A timed command can cancel its own vibration

Instead of applying one abrupt command, a shaper combines delayed, weighted copies of it. Their timing makes the resulting oscillations oppose each other.

```text
Unshaped command:     one impulse
                      ↑
                      └──────────────── time

Simple ZV example:    two smaller impulses
                      ↑         ↑
                      └─────────┴────── time
                      0        T/2
```

For an ideal undamped 50 Hz resonance, one period is 20 ms. Two equal impulses separated by 10 ms illustrate the ZV principle. Real shapers account for damping, and firmware timing resolution affects the actual delays.

<img width="240" alt="Printed surface after applying Input Shaping" src="https://github.com/user-attachments/assets/63945a92-441c-49b4-af0f-fcfe592efb45" />

In normal printing, the configured shaper runs in Marlin. The accelerometer is used for calibration; it is not a continuous feedback controller that corrects each printed move.

### Where it fits

```mermaid
flowchart LR
    A[Slicer G-code] --> B[Marlin motion planning]
    B --> C[Configured input shaper]
    C --> D[Stepper commands]
    D --> E[Printer mechanics]
    E --> F[Printed surface]
```

Input Shaping and [Pressure Advance with AURA](Pressure-Advance-with-AURA) solve different problems. Shaping addresses mechanical vibration; Pressure Advance addresses extrusion pressure. On a supported AURA build, tune and validate both with the motion system you intend to use for printing.

## Choose the firmware and test method

There are two separate choices: **how the printer is excited during measurement**, and **which shaping implementation is available for printing**.

| Measurement method | Who generates the test? | Position | Requirement |
| --- | --- | --- | --- |
| Native Marlin M495 | Marlin's resonance generator | Marlin performs homing and selects XY/Z | Compatible shaping reports and explicitly detected PIS v2 host arming |
| Software-generated Sweep | Plugin queues bounded back-and-forth moves with varying acceleration | Numbered XY grid and Z height in the plugin | Compatible firmware reports and supported motion configuration |

| Printing implementation | Command | Plugin support |
| --- | --- | --- |
| Reviewed c13 Fixed-Time Motion, FTM v2 | `M493` | Eight fitted shapers, axis-specific application and readback |
| Legacy integrated Input Shaping | `M593` | ZV only, axis-specific application and readback |

Software mode is the default on a new installation. Detecting native v2 selects and saves the native backend automatically. A failed native test does not silently switch to software mode.

### Branch availability — technical note, 2026-12-11

The table below describes the accepted local firmware candidates, not a promise that every existing release BIN contains these features. Keep the guide's pinned plugin/sensor revisions and live capability detection; branch names alone are not capability proof.

| Firmware variant | Pinput host events selectable in its workflow |
| --- | --- |
| C13 combined OctoPrint, Pure OctoPrint and EVA01 | Yes, opt-in |
| C14 Pure OctoPrint | Yes, opt-in; not C14 AURA support |
| C13 standalone SD, C14 standalone SD and C14 combined OctoPrint | Not offered; native resonance testing is a separate selectable capability |

`DWIN_INPUT_SHAPING_MENU` is for conventional integrated shaping through `M593` and requires **FT Motion OFF**. With FT Motion, configure shaping through `M493`; hiding the legacy LCD menu does not disable FTM shaping. Pinput selection derives FT Motion, native resonance support and the emergency parser. Production, Diagnostic and Development do not turn calibration on merely because a preset was selected; explicit choices and required dependencies still apply.

Do not assume optional AURA is compatible with a particular plugin calibration because FT Motion is compiled. Preserve that plugin revision's live motion, trapezoid/static-shaping and smoothing checks; a refused configuration is not permission to bypass them. The measurement and recovery protocol below remains the relevant contract.

### Recommended Marlin setup

Use the [`c13_octoprint` sources](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/tree/c13_octoprint), with the configuration for your actual board and printer. For native host-armed calibration, the relevant options in `Configuration_adv.h` are:

```cpp
#define FT_MOTION
#define INPUT_SHAPING_X
#define INPUT_SHAPING_Y
#define RESONANCE_TEST
#define PINPUT_RESONANCE_EVENTS
#define EMERGENCY_PARSER
```

Enable the FTM shapers you want to use. The reviewed configuration includes:

```cpp
#define FTM_SHAPER_ZV
#define FTM_SHAPER_ZVD
#define FTM_SHAPER_ZVDD
#define FTM_SHAPER_ZVDDD
#define FTM_SHAPER_EI
#define FTM_SHAPER_2HEI
#define FTM_SHAPER_3HEI
#define FTM_SHAPER_MZV
```

The supported c13 plugin build includes both X/Y standard-motion shapers as well as FT Motion. `PINPUT_RESONANCE_PROGRESS` is optional; calibration does not depend on progress messages being available. The legacy `DWIN_INPUT_SHAPING_MENU` is optional for integrated shaping with FT Motion disabled; enabling it does not add the native host protocol.

When building through the c13 GitHub Actions workflow, select **RESONANCE_TEST + PINPUT_RESONANCE_EVENTS**. That option enables the required features and turns off the legacy LCD shaping menu. Host resonance support is an opt-in build feature; do not assume every downloaded c13 binary includes it.

For a local build of this Ender-3 V3 SE target, regenerate and check the profile after editing the configuration, then compile from the Marlin repository root:

```bash
python3 buildroot/share/e3v3se/config_profile.py --profile c13_octoprint derive
python3 buildroot/share/e3v3se/config_profile.py --profile c13_octoprint check
pio run -e STM32F103RET6_creality
```

These commands are specific to this fork and board. They build firmware; they do not install it on the printer. The [fork's host event setup](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/blob/c13_octoprint/docs/resonance-host-events.md#enabling-the-pinput_shaping-flow-on-c13_octoprint) documents the build options.

Follow this wiki's firmware build and installation instructions for your board. Once connected, use the plugin's detection buttons to verify the **running binary**. A branch name, a version string or the existence of `M495` alone does not prove compatibility.

The plugin checks live motion settings before a test. The reviewed FTM workflow requires static shaping and a trapezoidal trajectory without additional smoothing. Software calibration requires FTM active; native calibration also permits standard-motion mode, `M493 S0`. Unsupported or incomplete reports must be resolved before testing.

### Other Marlin forks

The plugin includes a [PIS v2 patch and porting instructions](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/docs/patches/README.md) for upstream bugfix-2.1.x at commit `de15c7b9d4e4485cd05ed857ef8b74bd2c4de7d0`. It adds the host event hooks without Ender-specific configuration or changes to the resonance equations.

Check that patch against your sources before applying it. Other revisions may need a port, and a release without the native generator needs more than these hooks. Do not apply it to a build that already includes the integration.

PIS v1 remains detectable, but native calibration requires v2. Starting capture only after a v1 `START` arrives would lose samples during serial delivery and process startup. Use a supported v2 build or explicitly select software mode.

## Install the plugin and sensor tools

You need OctoPrint with Python **3.9–3.12**, a compatible Marlin build and an accelerometer connected to the OctoPrint host. The plugin, Linux wrapper and USB sensor firmware are separate components.

### 1. Install Pinput Shaping

In **OctoPrint → Settings → Plugin Manager → Get More → From an uploaded archive**, install the plugin release ZIP from the [releases page](https://github.com/navaismo/Octoprint-Pinput_Shaping/releases), then restart OctoPrint.

For the development branch, use **From URL**:

```text
https://github.com/navaismo/Octoprint-Pinput_Shaping/archive/refs/heads/plugin_optimization.zip
```

The plugin appears as **Input Shaping** in the main tabs and **Pinput Shaping** in Settings. Installing it does not flash either the printer or the accelerometer.

### 2. Pick and mount the sensor

| Sensor connection | Linux program | Rate selector | Range |
| --- | --- | --- | --- |
| ADXL345 over Raspberry Pi SPI | `adxl345spi` | 800 / 1600 / 3200 Hz | Fixed ±16 g in the wrapper |
| ADXL345 on an RP2040 USB board | `adxl345usb` | 800 / 1600 / 3200 Hz | Fixed ±16 g in the wrapper |
| LIS2DW12 on an RP2040 USB board | `lis2dwusb` | 800 / 1600 Hz | Selectable ±2 / ±4 / ±8 / ±16 g |

For an Ender-style bed-slinger, mount the sensor firmly on the **toolhead for X** and move it to the **bed for Y**. Give the cable enough slack for homing and the complete test travel. The same mounting principle is covered in Klipper's [accelerometer measurement guide](https://www.klipper3d.org/Measuring_Resonances.html#bed-slinger-printers).

<img width="280" alt="LIS2DW sensor mounted on the toolhead" src="https://i.imgur.com/8meDWeg.jpeg" />
<img width="280" alt="LIS2DW sensor mounted on the bed" src="https://i.imgur.com/M2C4flF.jpeg" />

Mounts, SPI wiring and board examples are in the [plugin hardware guide](https://github.com/navaismo/Octoprint-Pinput_Shaping#hardware-setup). A connector shaped like USB-C does not necessarily mean a sensor speaks USB: some ADXL345 modules expose SPI signals through that connector.

### 3. Install the matching wrapper on the Raspberry Pi

Download a checkout of the plugin onto the Pi:

```bash
git clone --branch plugin_optimization https://github.com/navaismo/Octoprint-Pinput_Shaping.git
cd Octoprint-Pinput_Shaping
```

Read and run **only the installer matching your sensor**. Replace `pi` with the account running OctoPrint:

```bash
# ADXL345 connected over SPI
sudo OCTOPRINT_USER=pi bash bash/Octo-deps-install-ADXLSPI.sh

# ADXL345 USB board
sudo OCTOPRINT_USER=pi bash bash/Octo-deps-install-ADXLUSB.sh

# LIS2DW USB board
sudo OCTOPRINT_USER=pi bash bash/Octo-deps-install-LIS2DW.sh
```

The USB installers configure serial access. Restart OctoPrint afterward so the process picks up group changes. SPI also needs the correct wiring, enabled SPI and the installer's passwordless access for `adxl345spi`; a saved USB port is ignored for that backend.

**ADXL345 USB note:** the legacy sensor firmware at the installer's pinned revision, `e7c6f186`, configures a 100 Hz sensor output data rate while allowing faster polling. Selecting 3200 Hz in the plugin does not repair that hardware configuration. Verify the sensor firmware's actual ODR and bandwidth before relying on high-frequency measurements. Legacy ADXL captures also lack LIS2DW protocol-2 integrity metadata. See the [sensor compatibility notes](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/docs/firmware-contract.md#sensor-installation-and-remaining-limitations).

### 4. Update both parts of LIS2DWUSB

For LIS2DW, use my [`lis2dwusb` main branch](https://github.com/navaismo/lis2dwusb). The range-aware protocol-2 firmware and wrapper are already merged there. Updating only the UF2 or only the Pi wrapper leaves a mismatched setup.

Build the sensor firmware with PlatformIO:

```bash
git clone --branch main https://github.com/navaismo/lis2dwusb.git
cd lis2dwusb
git checkout --detach cc660288df4aed9c7106623c12f2587ed6314a65
pio run -e btt_lis2dw
```

That is the main-branch revision pinned by the plugin's current installer. The generated file is:

```text
.pio/build/btt_lis2dw/firmware.uf2
```

Hold **BOOT** while connecting the sensor, release it when the RP2040 storage device appears, and copy that newly built UF2 onto it. The board restarts after the copy. Use the new build rather than the older binary in the plugin's `FW_RPi2040` directory.

Run the LIS2DW installer above on the Pi to update the wrapper too. If the matching sensor sources are already on the Pi, build from their root instead:

```bash
make -C Linux_Wrapper
sudo make -C Linux_Wrapper install
/usr/local/bin/lis2dwusb -h
```

Keep the repository's `include/` directory present. Compile the wrapper on the Pi; a Linux executable built for an x86 PC will not run on an ARM Pi.

### 5. Check acquisition before moving the printer

For LIS2DW, **800 Hz and ±16 g** are a useful starting point. That combination has completed a physical 50-second native measurement without clipping on the tested setup. Your mounting and printer still need validation.

With the plugin idle, use the actual sensor port and a fresh output filename:

```bash
lis2dwusb -p /dev/ttyACM0 -f 800 -r 16 -d 10 -s /tmp/lis2dw-check.csv
echo "Exit code: $?"
cat /tmp/lis2dw-check.csv.meta.json
```

Expect exit code `0`, `valid: true`, `requested_range_g: 16`, `range_g: 16` and `counts_per_g: 2048`. A successful process launch alone is not enough. Close this manual capture before using the plugin; two processes must not share the sensor port.

## Configure the plugin

Open **Settings → Pinput Shaping**. Keep the test parameters here; the main tab is for running the test and reading the result.

<img width="760" alt="Plugin Settings showing native parameters, sensor rate and full-scale range" src="https://raw.githubusercontent.com/navaismo/Octoprint-Pinput_Shaping/plugin_optimization/assets/ui-settings.png" />

| Setting | Meaning |
| --- | --- |
| Printer Size | Read from the active OctoPrint printer profile. Correct that profile if the dimensions are wrong. |
| Resonance excitation | Select **Native Marlin (M495)** for the host-armed workflow, or explicitly select software mode. |
| Native Start / End Freq | Actual sweep endpoints, sent as `F` and `T`. Plugin defaults: 20–60 Hz. |
| Seconds per octave | `O`, the time to double frequency. Default: 20 s/octave. |
| Accel per Hz | Native excitation strength, sent as `A`. Plugin default: 40. It is not the software acceleration limit. |
| Smoothing ceiling | Caps the theoretical acceleration recommendation. It does not set the native test's acceleration. |
| Damping Ratio | Assumed damping for fitting, default 0.05. The plugin does not claim to measure damping automatically. |
| Native test time limits | Separate preparation, capture and cancellation budgets. Keep enough time for homing, sensor startup and the sweep. |
| Software Min / Max Accel | Acceleration ramp for software excitation, within the reported printer limits. |
| Software Start / End Freq | Analysis band; these values do not command an exact motor reversal frequency. |
| Software Duration | Target movement duration; completing whole cycles can take longer. |
| Accelerometer type | Select the driver that matches the connected board and installed wrapper. |
| Sample rate | ADXL offers 800/1600/3200 Hz; LIS2DW offers 800/1600 Hz. Verify actual acquisition quality. |
| Accelerometer Range | LIS2DW only: ±2, ±4, ±8 or ±16 g. Wider ranges provide more headroom against clipping. |
| Sensor channels | **Combined XYZ**, or one sensor channel. The sensor's X label need not align with the printer's X axis. |
| Sensor serial port | Use a distinct sensor port, preferably `/dev/serial/by-id/...`. Never select the printer's serial port. |

Blank USB ports use `/dev/ttyACM1` for ADXL345 or `/dev/ttyACM0` for LIS2DW. Explicit persistent paths avoid confusion when USB enumeration changes.

New LIS2DW configurations default to **±16 g**. Existing saved ranges are preserved; an older saved configuration without a range retains its former **±2 g** behavior. Check the selector after upgrading.

Both detection buttons save the displayed plugin settings before probing, then save the completed report. **Detect Native M495** also selects and saves Native Marlin when v2 is confirmed. Detection is manual and does not move the printer. There are no automatic firmware probes on startup or reconnect; reconnecting requires a fresh live detection.

### How long will a native test take?

The native sweep is logarithmic:

```text
f(t) = F × 2^(t/O)
Sweep duration = O × log2(T/F)
```

At 20 seconds per octave, 20–60 Hz takes about **31.7 seconds** of excitation; 20–100 Hz takes about **46.4 seconds**. Homing, positioning, sensor startup and analysis add to the total. The Settings screenshot uses the wider example band.

## Run X and Y calibration

1. Connect the printer and leave it idle. Secure the sensor on the component that moves for the selected axis, clear the travel area and check cable slack.
2. Press **Detect Firmware**, then **Detect Native M495**. Check the header's firmware, native support, sensor and backend values. Native calibration needs PIS v2.
3. Use **Sensor Values** for an optional short stationary check. The first samples and sample count appear below **Test Progress**. This checks acquisition; it does not measure resonance.
4. If using software mode, choose the numbered XY cell and a Z height with clearance. In native mode those controls are disabled: **Marlin controls the test position, including Z**.
5. Press **Calibrate X** and confirm the movement. No separate coordinate-preparation button is needed; the worker prepares the required modes.
6. Watch **Test Progress**. Native capture remains off during homing and positioning. Acquisition starts when Marlin is prepared and waiting for the host.
7. Wait for validation and analysis. Review the quality report before applying a shaper. Repeat the measurement if needed to check consistency.
8. Move the sensor to the bed for Y on a bed-slinger, check its cable again, and repeat with **Calibrate Y**. Apply each axis's chosen result before starting another calibration if you want to retain it in the printer; the UI invalidates the preceding result when a new calibration starts.

**Test X Axis / Test Y Axis** are separate, short movement checks. They can home and move the printer; they are not the resonance calibration buttons. Their status appears below Progress.

![Native calibration progress and current stage](https://raw.githubusercontent.com/navaismo/Octoprint-Pinput_Shaping/plugin_optimization/assets/ui-test-progress.png)

| Stage | What to expect |
| --- | --- |
| Preparing / homing / positioning | Settings and motion preparation. Native acquisition is off. |
| ARMED_WAIT / starting capture | Marlin is stationary in the prepared state; the plugin launches the sensor. |
| Sensor ready / arming | New samples and increasing timestamps have been verified; the host authorizes excitation. |
| Measuring | The sweep is running. Progress percentages do not prove that motion has finished. |
| Stopping / validating | Marlin reported COMPLETE; the sensor records a short vibration tail and is stopped and checked. |
| Analyzing | The capture is complete; analysis is running on the host. |
| Complete | Results are available. Nothing has been applied automatically. |

**Cancel Test** requests a controlled cancellation and waits for stop confirmation. **Emergency Stop** sends `M112`. Normal cancellation can be delayed by synchronous preparation and serial flow control; it is not an immediate hardware stop.

## Read the results

![Current results view with quality checks, fitted shapers, command preview and graphs](https://raw.githubusercontent.com/navaismo/Octoprint-Pinput_Shaping/plugin_optimization/assets/ui-results.png)

Start with **Measurement Quality**, then compare shapers:

- **Axis Results** identifies the measured axis, detected resonance, recommendation, backend, sample rate and reported sensor range.
- **Measurement Quality** reports whether the capture supports a useful result. Native measurements include sweep coverage, alignment uncertainty and detected peaks. A completed analysis can still be diagnostic-only, with no applicable recommendation.
- **The shaper table** compares fitted frequency, predicted residual vibration, impulse duration and theoretical acceleration limit. The recommended row remains marked when you select another candidate.
- **Apply Measured Settings** previews the axis-specific command. Select a fitted candidate in the table or dropdown; **Use Recommendation** restores the suggested choice.
- **Signal & Frequency Analysis** offers Overview, Time Signal, Frequency Response and Diagnostics. Interactive graphs support zooming; PNG output and CSV downloads remain available.
- **Protocol Events & Diagnostics** shows the native lifecycle. Its times are relative host receipt times, not a shared printer/sensor clock.

Use **Test setup** to return to the controls and **View results** to reopen the current measurement. Reconnecting or starting another calibration invalidates the previous application context.

### Choosing a shaper

The reviewed FTM implementation supports:

| Shaper | `M493 C` | Impulses | What the name means |
| --- | --- | --- | --- |
| ZV | 1 | 2 | Zero Vibration |
| ZVD | 2 | 3 | ZV with first derivative cancellation |
| ZVDD | 3 | 4 | ZV with second derivative cancellation |
| ZVDDD | 4 | 5 | ZV with third derivative cancellation |
| EI | 5 | 3 | Extra Insensitive |
| 2HUMP_EI | 6 | 4 | Two-hump EI |
| 3HUMP_EI | 7 | 5 | Three-hump EI |
| MZV | 8 | 3 | Modified ZV |

More robust shapers can tolerate a wider spread of resonance frequencies, but their longer impulse sequences can smooth small details. A lower predicted residual is useful only alongside acceptable smoothing and a trustworthy measurement. This tradeoff is also explained in Klipper's [shaper selection discussion](https://www.klipper3d.org/Resonance_Compensation.html#input-shapers).

Do not select the longest shaper simply because it has the smallest percentage. Compare printed corners and detail at the same acceleration. A recommended shaper frequency can differ from the strongest measured peak because the fit considers the whole trusted band and the smoothing penalty.

**Predicted residual** is a modeled power-weighted fraction within the analyzed band. It is not a measured percentage improvement of the whole printer, nor the percentage of ringing height left on a part. Likewise, **Theoretical accel limit** estimates smoothing; it does not measure motor torque, missed-step limits or safe maximum machine acceleration.

## Apply, verify and save

Use **Apply and verify selected shaper** in the results view. The plugin retrieves that candidate's saved fit, checks fresh firmware reports, sends an axis-specific command and reads the setting back. It does not accept arbitrary command or parameter overrides from the UI and does not send `M500` automatically.

For reference, these are **illustrative commands for the reviewed FTM v2 implementation**:

```gcode
; Read current settings and the FTM protocol
M503
M493 V
M493
M494

; Example X configuration: ZVD, 50 Hz, damping 0.05
M493 X C2 A50.000 I0.0500

; Example Y configuration: 3HUMP_EI, 67 Hz, tolerance 0.05
M493 Y C7 A67.000 I0.0500 Q0.0500

; Read back after application
M493
```

For this protocol, **`C` is the shaper, `A` the frequency, `I` the damping ratio and `Q` the EI vibration tolerance**. Keep X or Y on each application command. Another Marlin revision may use a different interface; use its reports and documentation rather than assuming these examples fit every build.

If the firmware reports `M493 S0`, applying axis parameters does not activate FTM. `M493 S1` enables FTM on the reviewed build; make that separate choice deliberately and verify the mode you will print with.

Legacy integrated shaping uses ZV through `M593`. The damping parameter is **`D`**, not `Z`:

```gcode
; Legacy ZV examples only
M593 X F50.000 D0.0500
M593 Y F42.000 D0.0500
M593
```

Legacy `M593` cannot apply the other seven FTM candidates. See the official [M593 parameter reference](https://marlinfw.org/docs/gcode/M593.html#parameters).

Print a ringing test with the chosen settings, compare it with an unshaped baseline at the same speed and acceleration, and check fine details as well as ringing. Confirm the slicer's start G-code does not overwrite your shaper or motion mode. Once satisfied, save manually if EEPROM support is enabled:

```gcode
M500
```

That saves the printer's current EEPROM-backed settings, not only the last shaper change. Keep the generated commands and measurement downloads with your printer notes.

## How native capture stays synchronized

Marlin and the Pi need a preparation barrier. Capturing before homing can clip the sensor during preparation; starting the sensor only after receiving `START` can miss the first excitation samples. PIS v2 solves both by preparing the printer first, then waiting for verified sensor readiness.

### Capability queries

The first command is literally **`M495 Q`**, not `Q1`:

```text
Host:    M495 Q
Marlin:  echo:PIS:RT:READY:1

Host:    M495 Q2
Marlin:  echo:PIS:RT:READY:2
```

These are read-only queries. `READY:1` means the legacy event interface exists; only `READY:2` confirms the host-arming extension. The plugin brackets each query with unique `M118` markers so a stale reply cannot enable a new connection.

### Calibration sequence

The commands below document what the worker owns. Use the calibration buttons rather than sending a second test from Terminal while a session is active.

| Command or parameter | Purpose |
| --- | --- |
| `M495 Q` / `M495 Q2` | Query v1 event support / v2 host-arming support, without movement. |
| `M495 X ... S W` | Prepare an X test, then wait for the host. Use Y for a Y test. |
| `F`, `T` | Sweep start and end in Hz. The plugin permits 5 Hz ≤ F < T ≤ 200 Hz. |
| `O` | Seconds per octave, from 20 to 60. |
| `A` | Acceleration-per-frequency excitation parameter; not a constant machine acceleration ceiling. |
| `I<id>` | Session identifier, a decimal integer from 1 through 4294967295. |
| `S` / `W` | Start preparation / request the v2 arming barrier. |
| `M495 I<id> R` | Authorize that prepared session after acquisition is ready. |
| `M496` | Request cancellation; wait for matching termination and queue drain. |

The `W` handshake is opt-in. Existing firmware behavior for ordinary M495 and instrumented v1 sessions without `W` remains available, but the plugin uses the v2 barrier for native calibration.

```mermaid
sequenceDiagram
    actor U as User
    participant P as OctoPrint Pinput_Shaping
    participant M as Marlin
    participant S as Sensor wrapper
    U->>P: Detect Native M495
    P->>M: M495 Q, then M495 Q2 (separate fenced queries)
    M-->>P: READY:1, then READY:2
    P->>P: Save support and select native backend
    U->>P: Calibrate X
    P->>M: M495 X F20 T60 O20 A40 I12345678 S W
    M->>M: Home
    M-->>P: HOMED:12345678:firmware_millis
    M->>M: Position and prepare generator
    M-->>P: ARMED_WAIT:12345678
    Note over M: No excitation, 30-second ARM deadline starts
    P->>S: Start acquisition
    S-->>P: Fresh samples with increasing timestamps
    P->>P: Recheck acquisition health
    P->>M: M495 I12345678 R
    M->>M: Validate ID, source port, deadline and prepared state
    M-->>P: ARM_ACK:12345678
    M-->>P: START:12345678:X:20.00:60.00
    M->>M: Run native sweep
    alt Successful completion
        M-->>P: COMPLETE:12345678
        P->>S: Record 0.5-second tail, then stop
        S-->>P: Complete capture and available metadata
        P->>P: Validate, verify settings and analyze
    else Cancellation or sensor failure
        P->>M: M496, followed by queue fence
        M-->>P: ABORTED or ERROR, or preceding COMPLETE, then fence
        P->>S: Stop acquisition
        P->>P: Verify cleanup or require recovery
    end
```

The numeric firmware ID is separate from the plugin's UUID. Real event lines use the full `echo:PIS:RT:` prefix. `HOMED` marks homing completion; **`ARMED_WAIT` means positioning and preparation are finished**.

| Event | Meaning |
| --- | --- |
| `HOMED:<id>:<millis>` | Homing returned successfully; the number is firmware uptime, not host time. |
| `ARMED_WAIT:<id>` | Preparation is complete, with the excitation generator inactive. |
| `ARM_ACK:<id>` | The host's authorization was accepted after validation. |
| `START:<id>:<axis>:<F>:<T>` | The authorized native excitation is starting. |
| `PROGRESS:<id>:<frequency>` | Optional best-effort update; absence does not invalidate a complete test. |
| `COMPLETE:<id>` | Native movement has finished, including pending steps. Analysis still follows. |
| `ABORTED:<id>` | Cancellation completed for that session. |
| `ERROR:<id>:<reason>` | A protocol failure; stop and cleanup handling still need verification. |
| `ARM_REJECTED:<id>:<reason>` | ARM was not accepted. It is not proof that another active session stopped. |

Before ARM, the plugin requires the process to be alive, new samples between consecutive observations and increasing timestamps. Marlin validates the session ID, source port, timeout, cancellation state, operational state, trusted axes and prepared state **before** `ARM_ACK`. The acknowledgment means authorization was accepted.

While waiting, command handling remains available for ARM and `M496`; conflicting commands cannot move the printer out of the prepared state. The 30-second timeout starts on entry to WaitingArm, not on receipt of the original `M495`. Missing or late ARM does not start excitation.

If the sensor fails after ARM was sent, the host cancels even if `START` has not arrived yet. Serial delivery can lag actual motion. `COMPLETE` means the native movement and pending FT steps have drained; an ordinary `ok` does not mean the sweep finished. Cancellation requires a corresponding terminal event and a drained queue fence, including a possible race where COMPLETE arrived first.

Host, firmware and sensor clocks are independent. The logs retain the observations in their own clock domains; subtracting a sensor timestamp from a host receive time would not establish physical latency. The full [native contract](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/docs/native-m495.md) describes validation and recovery.

## How the analysis works

### First, check that the data can be used

The pipeline checks timestamps, gaps, sample rate, clipping, signal quality and completion before recommending a shaper. Native analysis also checks that the requested sweep is actually present. A flat, incomplete or ambiguous measurement is not turned into a guessed resonance.

The effective sampling rate is calculated from the captured timestamps:

```text
Fs_effective = (sample_count - 1) / (last_time - first_time)
```

Nyquist requires a sampling rate greater than twice the highest frequency of interest. The plugin uses a stricter **2.5 × analysis end frequency** gate, alongside its other quality checks. Passing that gate does not prove the sensor's physical bandwidth or output data rate. Duplicate timestamps, missing samples or repeated readings from an incorrectly configured sensor still matter.

Changing full-scale range and changing sample rate solve different problems:

- **Range** determines how large an acceleration can be recorded before saturation. A wider range adds headroom at the cost of finer acceleration resolution.
- **Sample rate** affects time resolution and bandwidth, and increases USB and host load. Lowering it can help an overflow problem, but does not fix clipping.

For range-aware LIS2DW captures, the requested range, reported range and scale must agree:

| Full-scale range | `counts_per_g` |
| --- | --- |
| ±2 g | 16384 |
| ±4 g | 8192 |
| ±8 g | 4096 |
| ±16 g | 2048 |

The wrapper writes CSV time in **seconds** and acceleration in **g already**. Analysis trusts verified metadata and does not divide those values by `counts_per_g` again. Missing or contradictory negotiated scale metadata is rejected. Older fixed-range wrappers may use the explicit ±2 g compatibility path; they cannot silently satisfy a ±16 g request. Native LIS2DW analysis still requires valid protocol-2 acquisition metadata.

### Software mode: power spectral density

The software backend queues a continuous bounded acceleration ramp with complete cycles. It avoids the former two-cycle blocks separated by host completion waits. There is one final completion barrier for the stream; the worker keeps checking the sensor while motion runs.

Welch's method estimates the acceleration PSD over the selected analysis band. Combined XYZ adds the three channel power spectra, reducing dependence on sensor orientation. It does not mean the printer is testing three motion axes at once. The reversal movement provides broadband excitation; its frequency fields are analysis limits, not a precisely timed chirp.

### Native mode: follow and normalize the sweep

M495 produces a known logarithmic sweep. Native analysis uses a short-time Fourier transform to follow its fundamental frequency in the **sensor's own timebase**. It searches a bounded alignment interval, checks endpoint support and coverage, and reports boundary uncertainty. The arming barrier preserves the start of acquisition; it does not synchronize the clocks.

The native excitation does not put equal power into every frequency. In the reviewed generator, displacement is proportional to `1/f`, so fundamental acceleration is approximately proportional to `f` during a slowly varying sweep. Its input power therefore grows approximately with `f²`. A raw acceleration spectrum alone can make the upper frequencies look stronger simply because they received stronger excitation.

The native adapter normalizes tracked fundamental power against a matching frequency-proportional reference chirp processed through the same spectral windows. The result is **relative fundamental sensitivity power**, not raw PSD and not an absolute calibrated transfer function. Harmonics are not folded into that fundamental response.

This correction explains the different plot labels in native and software results. Do not compare their vertical values as though they were the same measurement. The native model assumes locally linear mechanics and the reviewed waveform; clipping, missed steps or an unsuitable response can invalidate it. See the [native analysis contract](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/docs/native-m495.md#signal-alignment-and-native-response).

### Fit the firmware's shapers

The optimizer uses the reviewed Marlin shaper coefficients and timing quantization. It evaluates candidate frequencies across the trusted measured band, at or above the supported 20 Hz shaping minimum, and balances modeled residual vibration against displacement smoothing. It also evaluates damping variation rather than fitting one isolated peak only.

<details>
<summary>Damping and firmware timing</summary>

For damping ratio ζ, the model uses `sqrt(1 - ζ²)` to relate damped and natural frequency, and `K = exp(-ζπ / sqrt(1 - ζ²))` in the impulse weights. The c13 MZV implementation uses `K^0.75` with a spacing of `0.375 / (f × sqrt(1 - ζ²))`; the other listed families use half-period spacing with their own weights.

At the reviewed `FTM_FS = 1000`, Marlin rounds the tap spacing to a 1 ms index before multiplying it for subsequent taps. The analyzer follows that same rule instead of assuming ideal continuous-time delays. Its coefficient contract is checked against the firmware's C++ functions. This agreement matters: optimizing a different formula or rounding rule can recommend a filter the printer does not actually execute.

</details>

Conceptually, the predicted remaining power is:

```text
remaining = integral[W(f) × |H(f)|²] / integral[W(f)]

W(f): measured PSD in software mode, or validated native relative sensitivity
H(f): candidate shaper's modeled vibration response
```

The smoothing estimate depends on the weighted spread of the shaper's impulse times and the requested acceleration. Longer-spread impulses tend to smooth more. The reported acceleration recommendation is bounded by that model and the configured ceiling; the plugin does not discover the printer's mechanical acceleration limit.

Spectral window length and sweep alignment limit frequency precision. A longer capture or more decimal places in a command does not remove that uncertainty. Broad or multiple peaks can justify a more robust fit, while a dominant peak at the measurement boundary calls for a wider useful band before choosing a shaper.

These calculations predict candidates for a print test. The overlaid shaper curves are modeled responses; they are not additional physical measurements taken with each shaper enabled. Details and numerical firmware comparisons are documented in the [firmware contract](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/docs/firmware-contract.md).

## Errors, cancellation and recovery

![Red error popup and the failed progress stage](https://raw.githubusercontent.com/navaismo/Octoprint-Pinput_Shaping/plugin_optimization/assets/ui-error.png)

An error opens a red popup and marks the failed progress stage in red. Dismiss it to read the rest of the page; **View details** below Test Progress opens it again. Axis-check messages and the current error stay near Progress, where the test is being followed.

| Message or symptom | What to check |
| --- | --- |
| `CLIPPING` | The sensor exceeded its range. Check mounting and excitation strength; for LIS2DW, choose a wider supported range and verify both firmware and wrapper. An invalidated capture cannot be repaired by cropping it. |
| `BUFFER_OVERFLOW`, dropped or invalid samples | Inspect the sensor log, USB connection and host load. For LIS2DW, investigate at an explicit 800 Hz before trying 1600 Hz again. |
| No fresh samples / invalid timestamps | Check the selected driver, serial port, permissions, wrapper and actual sensor timing. A process can stay alive without producing valid new data. |
| Unsupported range or inconsistent scale | Update the LIS2DW wrapper and RP2040 firmware as a matched pair. Do not change metadata to force a pass. |
| Native unsupported / PIS v1 | Install the v2 integration or choose software mode. Neither `ok` nor `READY:1` authorizes the native workflow. |
| `ARM_TIMEOUT` | The prepared printer did not receive acceptable ARM before its deadline. Excitation must remain off; inspect sensor startup and host diagnostics. |
| Weak, ambiguous or boundary response | Check mounting, sample quality and the useful frequency band. Repeat a suitable test rather than lowering validation thresholds. |
| Recovery required | Verify that the same printer is physically stopped or reset, then follow **Restore saved settings**. Do not start another test while recovery remains unresolved. |

Disconnecting the Pi does not prove the printer stopped. Failed or uncertain cancellation preserves recovery state and blocks another calibration. The plugin does not automatically retry a movement, resume a print or restart a sweep.

### Logs and measurement files

The dedicated log is normally:

```text
~/.octoprint/logs/Pinput_Shaping.log
```

It records queued and actually transmitted native commands separately, numeric session IDs, received events, sensor errors, analysis outcomes, recommended shaper and fitted candidates. A queued command is not proof of transmission or execution. Analysis no longer ends its diagnostic trail at “analyzing native resonance”.

Each run keeps its available artifacts under:

```text
~/.octoprint/data/Pinput_Shaping/runs/<plugin-session-uuid>/
```

Useful files include `configuration.json`, `capture.csv`, `capture.csv.log`, LIS2DW `capture.csv.meta.json`, `protocol_events.json`, `excitation.json`, `analysis.json` and `result.json`, plus generated plots. Files depend on how far the test got; legacy ADXL does not produce the LIS2DW metadata sidecar. Failed runs retain available diagnostics too.

For a report, include the session ID, plugin and firmware revisions, sensor type/rate/range, the dedicated log and the available sensor/protocol/analysis files. These distinguish a sensor failure from a synchronization, motion or analysis problem.

## When to measure again

Repeat X and Y after changes to the toolhead, bed, moving mass, belts, frame or sensor mounting. Use comparable conditions and check whether peaks and recommendations repeat. Large unexplained differences deserve investigation before applying a new value.

Keep a print-based check in the process: the same test model, material, speed and acceleration make before/after comparisons useful. Check ringing, sharp corners, small features and missed steps. Raise acceleration separately and gradually within the printer's known limits; a clean graph is not permission to copy someone else's acceleration setting.

The [OctoPrint LCD companion plugin](https://github.com/navaismo/OctoPrint-LCD_E3V3SE) is optional for supported printer displays and its own printing integrations. Pinput Shaping performs measurement and analysis independently of it. The screenshots in this guide show the OctoPrint web UI.

## Sources and further reading

- [Marlin Input Shaping](https://marlinfw.org/docs/features/input_shaping.html) and [M593 reference](https://marlinfw.org/docs/gcode/M593.html): integrated shaping and its parameters.
- [c13 OctoPrint Marlin branch](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/tree/c13_octoprint) and its [host event contract](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/blob/c13_octoprint/docs/resonance-host-events.md): the native implementation used here.
- [Pinput Shaping README](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/README.md), [firmware contract](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/docs/firmware-contract.md) and [native backend](https://github.com/navaismo/Octoprint-Pinput_Shaping/blob/plugin_optimization/docs/native-m495.md): installation, numerical assumptions and recovery behavior.
- [LIS2DWUSB](https://github.com/navaismo/lis2dwusb): matched sensor firmware and wrapper, device timing and full-scale negotiation.
- [Klipper resonance compensation](https://www.klipper3d.org/Resonance_Compensation.html) and [measuring resonances](https://www.klipper3d.org/Measuring_Resonances.html): background on measurement, shaper tradeoffs and print validation. Use Marlin's commands for this setup.
- [Marlin and Klipper discussion](https://github.com/navaismo/Octoprint-Pinput_Shaping/discussions/27): additional context from the plugin project.

Thanks to the Marlin and Klipper contributors, @nagimov for the SPI acquisition base, @thosoo for ADXL345 USB firmware and wrapper work, and everyone testing and improving the plugin. Source repositories retain their respective licenses and copyright notices.
