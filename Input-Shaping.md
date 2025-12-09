
Input Shaping is a motion-control technique that reduces vibrations in a 3D printer so you can run higher accelerations and speeds with less ringing / ghosting on your parts. Marlin implements Input Shaping via `M593` (and, optionally, Fixed-Time Motion via `M493`), and the **[OctoPrint-Pinput_Shaping](https://github.com/navaismo/Octoprint-Pinput_Shaping)** plugin helps you measure your printer’s resonances and generate `M593` values automatically.

---

## 1. Why Input Shaping?

### The ringing problem

When the toolhead changes direction quickly (for example on sharp corners), the belts, gantry and frame flex and then “ring” at their natural frequency. This shows up as periodic ripples on vertical walls:

```text
Without Input Shaping (ringing / ghosting)

Layer view (top-down):

███████████████▌▌▌▌▌▌███████████████
               ^^^^^
      repeated ripples at the frame’s
      natural frequency (10–50 Hz)
```

Look at the ripples in this image:

<img width="20%" height="20%" alt="Screenshot_20251209_095211" src="https://github.com/user-attachments/assets/991a5174-02d3-41f1-b581-83b69ab2620a" />



Marlin’s official docs describe this as the frame flexing and springing back, causing the nozzle to overshoot and oscillate around the ideal path. 
<sup>[Marlin Firmware](https://marlinfw.org/docs/features/input_shaping.html)</sup>

You can hide ringing by lowering acceleration and speed, but that defeats the purpose of a fast printer.

### The basic idea of Input Shaping

Instead of sending a single, hard step/acceleration command to the axis, Input Shaping replaces it with a carefully timed sequence of smaller “pre-shaped” commands. These extra pulses are chosen so that the vibrations cancel each other out.

Very simplified, conceptually:

```text
Raw command:
   ^                 (one sharp impulse)
---|----------------- time -->

Shaped command (ZV example):
   ^   ^             (two smaller impulses, delayed)
---|---|------------- time -->
   t0  t0 + Δt

Result at the toolhead:
- Less residual vibration after the move
- Cleaner corners at higher accelerations
```

Applied Input Shaping:

<img width="20%" height="20%" alt="Screenshot_20251209_095652" src="https://github.com/user-attachments/assets/63945a92-441c-49b4-af0f-fcfe592efb45" />


In Marlin, this is implemented at the stepper level: the firmware splits and delays step pulses according to a shaper formula tuned to your printer’s resonance frequency.


## 2. Where Input Shaping lives in the motion pipeline

<img width="30%" height="30%" alt="IS_flow" src="https://github.com/user-attachments/assets/1b505c46-3fed-4d7b-8cb2-9770fe0fb0d7" />


* G-code defines target positions and nominal speeds.
* Motion planner schedules accelerations & jerk.
* Input Shaper modifies the step timing to cancel resonances.
* Mechanics still vibrate, but much less at the print surface.

## 3. Input Shaping in Marlin

Marlin currently exposes Input Shaping in two ways: a built-in ZV Input Shaper (via M593) and an extended set of shapers inside Fixed-Time Motion (via M493).

### ZV Input Shaper (M593)

The original implementation in Marlin is the ZV (Zero Vibration) shaper:

* Available since Marlin 2.1.2+.
* Lightweight enough to run on AVR boards.
* Works per axis (X/Y, and optionally Z).
* Configured with M593 and parameters:
* Frequency F (Hz)
* Damping / zeta factor (implementation-specific)
* Axis selection (e.g. X, Y)

Enable the Input Shaping Menu in configuration_adv.h

```c++
#define DWIN_INPUT_SHAPING_MENU        // Enable LCD Menu to Configure Input Shaping parameters
```

https://github.com/user-attachments/assets/1eb86500-ec65-4779-803f-26fa2d5691d0

### Fixed-Time Motion (M493) and advanced shapers

Newer Marlin builds can enable Fixed-Time Motion (FT Motion) with M493. FT Motion ships with a richer set of shapers, including:

* ZV
* ZVD
* EI
* 2HEI / 2HUMP_EI
* 3HEI / 3HUMP_EI
* MZV 

These shapers can handle more complex resonance patterns (multiple peaks, frequency drift, etc.) at the cost of some additional smoothing (loss of very sharp details).

## 4. The OctoPrint-Pinput_Shaping plugin

[OctoPrint-Pinput_Shaping](https://github.com/navaismo/Octoprint-Pinput_Shaping)
 is an OctoPrint plugin focused on automatic Input Shaping tuning for Marlin. 


At a high level it:

* Uses an ADXL345(SPI or USB) or LIS2DW accelerometers connected to the OctoPrint host (often via an RP2040 USB board).

<img src="https://i.imgur.com/8meDWeg.jpeg" align="center" height="20%" width="20%" />

<br><br>

* Runs automated motion tests on the printer.

<img src="https://i.imgur.com/L0X4jNU.png" align="center" height="60%" width="60%" />

<br><br>

* Captures raw acceleration data.
* Computes PSD (Power Spectral Density) using Welch’s method.

<img src="https://i.imgur.com/IOc6M17.png" align="center" height="60%" width="60%" />

<br><br>


* Simulates different input shapers over that data.
* Ranks shapers and generates ready-to-send M593 commands for Marlin. 

<img src="https://i.imgur.com/RO1ANKL.png" align="center" height="60%" width="60%" />

<br><br>

The Marlin team itself has highlighted the plugin as a key UI tool for evolving Marlin’s motion control. 
<sup> [Bluesky Social](https://bsky.app/profile/marlinfw.org/post/3lnt7ekqkf22i)</sup>


Check the [comparison between Marlin & Klipper Input Shaping](https://github.com/navaismo/Octoprint-Pinput_Shaping/discussions/27).

## 5 Choosing a shaper

Using the plugin’s “Results” section:

* Inspect the main peak (and any secondary peaks) in the PSD.
* Look at the plugin’s ranked list of shapers and their numeric scores.
* Decide how much smoothing you can tolerate:
* If you want maximum detail, try ZV or MZV.
* If your printer is very flexible or has multiple peaks, consider EI, 2HUMP_EI or 3HUMP_EI.
* Confirm visually in the shaper-overlaid PSD graph that your chosen shaper strongly attenuates the main peaks.

### Applying the settings in Marlin

Take the plugin’s recommended commands and add them to your printer:

```c++
; Example output from Pinput_Shaping (values are illustrative)
; X Axis
M593 X F39.8 Z0.12  ; Shaper tuned to 39.8 Hz, zeta 0.12

; Y Axis
M593 Y F32.1 Z0.10  ; Shaper tuned to 32.1 Hz, zeta 0.10

M500                 ; Persist in EEPROM
``` 


You can also experiment with M493 and the matching shaper presets, using the frequencies and damping factors found by the plugin as a starting point. 

### Validate with a ringing tower

Finally, verify the result with a printed test:

1. Print a ringing tower or your favorite test model.
2. Compare:
    * Before vs after Input Shaping.
    * Different shaper choices at the same acceleration.

3. Keep screenshots (plugin graphs + printed parts) in your wiki for future reference.

