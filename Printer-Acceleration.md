This firmware has increased **Max Acceleration** which makes printer work louder than stock firmware with most slicers' default settings.

## Speeds vs Acceleration

Any movement starts at 0 speed and then accelerates to reach target speed. Although that speedup may seem instantaneous, it's in fact not. Changing the acceleration of your printer movements affects how quick the printer can reach the target speed and how soon it has to decelerate in order to go from full speed to 0.

![Graphs showing connection between Distance vs Velocity vs Acceleration](https://github.com/user-attachments/assets/66aab7ab-d65a-4dd9-9cfe-0b6a36f10485)


Low acceleration makes movements more smooth and less abrupt, but it also means that printer will only reach the maximum speeds on long straight moves (e.g. travel moves or while printing decent sized boxes). Higher acceleration allows reaching the target max speed on shorter paths, but will inevitably introduce printing artifacts, such as ringing and uneven extrusion (especially on sharp turns). Some of these issues can be mitigated with Input Shaping and Linear advance.

## Max Acceleration

Stock firmware limits the maximum acceleration to safe and tested settings, but as community demand grew, the limits were raised and now you can run your printer much faster. Since max acceleration is not capped to safe and tested stock values, your printer now will reach max requested speed more often even on shorter paths, which can change noise and print quality. Genuine compatible TMC drivers can use [speed-dependent chopper-mode switching](Stepper-motors-and-drivers), but the expected switch has not been established for every driver fitted to these boards; sound alone does not identify its mode.

## Machine limits versus requested acceleration — technical note, 2026-12-11

In the accepted candidates, `M201` sets axis acceleration limits and `M204` sets the requested print/retract/travel accelerations. The planner also applies feedrate and other constraints. `M503` helps check the loaded configuration, while slicer start G-code may change requests again. A source default and a saved EEPROM value need not match.

Input Shaping trades residual vibration against smoothing; its modeled acceleration recommendation is not a motor-torque or missed-step test. Pressure compensation can add instantaneous E demand beyond nominal extrusion. Calibrate acceleration, flow and pressure compensation for the actual printer/material rather than assuming a feature permits higher acceleration. See [Input Shaping](Input-Shaping), [Pressure Advance with AURA](Pressure-Advance-with-AURA) and [the build/profile guide](Compiling-the-Firmware-using-Github-Actions).

## Acceleration settings in slicer

By default, some slicing software does not control the actual movement acceleration and *assumes some default values* (which may or may not match the actual firmware acceleration settings). This may also affect the slicer's print time estimation.

In case your slicer does not control the acceleration explicitly, upgrading from stock to this firmware will probably affect print quality. In this case you can do either of the following solutions.

<a id="set-safe-and-tested-max-acceleration-values"></a>

### Example of lower Max acceleration values

The original lower-value example is (`2500`/`2500`/`100`/`2000`) in `Control` → `Motion` → `Max Acceleration`. Treat it as a starting example from that setup, not a validated limit for every printer/profile. Record the loaded settings, verify appropriate values and use `Control` → `Store Configuration` to save an intentional change.

### Calibrate for higher speeds

Re-calibrate your printer presets: run max flowrate, Acceleration, Pressure Advance and other calibration tests until you're satisfied with the print quality and speed.

### Set acceleration in slicer

Acceleration control in OrcaSlicer:

![Acceleration settings in OrcaSlicer](https://github.com/user-attachments/assets/656958c8-3705-482d-b8bd-745fb8984789)

Acceleration control in UltiMaker Cura:

![image](https://github.com/user-attachments/assets/f4f709f0-8749-4947-8e3d-cfa15b24632d)


by @eduard-sukharev
