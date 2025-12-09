New pressure model & Smooth Linear Advance

Enable by default in Configuration_adv.h
```c++
#define LIN_ADVANCE
``` 

## What Linear Advance actually does

Linear Advance (LA) is Marlin’s “pressure advance” implementation.
It tries to keep nozzle pressure constant when print speed changes, so you get:

* Less blobbing at corners
* Less thinning on fast infill lines
More consistent line width

Conceptually, Marlin predicts how much the filament compresses in the system (gears, Bowden tube, molten plastic) and modulates the E-axis speed slightly ahead of time.

<img width="40%" height="40%" alt="LA_NOLA" src="https://github.com/user-attachments/assets/afee50e1-2555-4820-a01d-05ad585b5da6" />

Above shows Pressure with and without Linear Advance.
Modern Marlin uses what the docs often call “Linear Advance 1.5”. 
In this model:

`ADVANCE_K` and `M900 K` are treated as a compression length in millimeters per 1 mm/s of extruder speed.

The recommended starting value is roughly:

`K ≈ 0.22` mm for 3 mm PLA direct drive, ~65 mm between drive gear and heatbreak. 
<sup>[GitHub](https://raw.githubusercontent.com/MarlinFirmware/Configurations/bugfix-2.1.x/config/examples/Opulo/Lumen_REV3/Configuration_adv.h)</sup>

`K` values are now small: usually around `.02 to 0.3` for typical 1.75 mm setups (direct and short Bowden). 

From the configuration comments in recent Marlin 2.1.x (bugfix), you’ll see:
```c++
#define LIN_ADVANCE

#if ANY(LIN_ADVANCE, FT_MOTION)
  #if ENABLED(DISTINCT_E_FACTORS)
    #define ADVANCE_K { 0.22 }    // (mm) Compression length per 1mm/s extruder speed, per extruder. Override with 'M900 T<tool> K<mm>'.
  #else
    #define ADVANCE_K 0.0        // (mm) Compression length for all extruders. Override with 'M900 K<mm>'.        // (mm) Compression length applying to all extruders
  #endif
  //#define ADVANCE_K_EXTRA       // Add a second linear advance constant, configurable with 'M900 L'.
#endif

#if ENABLED(LIN_ADVANCE)
  //#define LA_DEBUG              // Print debug information to serial during operation. Disable for production use.
  //#define EXPERIMENTAL_I2S_LA   // Allow I2S_STEPPER_STREAM to be used with LA. Performance degrades as the LA step rate reaches ~20kHz.

  // #define SMOOTH_LIN_ADVANCE    // Remove limits on acceleration by gradual increase of nozzle pressure
  #if ENABLED(SMOOTH_LIN_ADVANCE)
    /**
     * ADVANCE_TAU is also the time ahead that the smoother needs to look
     * into the planner, so the planner needs to have enough blocks loaded.
     * For k=0.04 at 10k acceleration and an "Orbiter 2" extruder it can be as low as 0.0075.
     * Adjust by lowering the value until you observe the extruder skipping, then raise slightly.
     * Higher k and higher XY acceleration may require larger ADVANCE_TAU to avoid skipping steps.
     */
    #if ENABLED(DISTINCT_E_FACTORS)
      #define ADVANCE_TAU { 0.02 }   // (s) Smoothing time to reduce extruder acceleration, per extruder
    #else
      #define ADVANCE_TAU 0.02       // (s) Smoothing time to reduce extruder acceleration
    #endif
    #define SMOOTH_LIN_ADV_HZ 1000   // (Hz) How often to update extruder speed
    #define INPUT_SHAPING_E_SYNC     // Synchronize the extruder-shaped XY axes (to increase precision)
  #endif
#endif
```

### How Linear Advance is configured in Marlin 2.1.x

There are two levels: firmware configuration and runtime configuration.

* In Configuration_adv.h like showed before where the Key points are:

- `#define LIN_ADVANCE` enables the feature.  
- `ADVANCE_K` is the **default** K used at boot.  
- With `EXTRA_LIN_ADVANCE_K`, Marlin can store two K values per extruder (slots `K` and `L`, switched with `M900 S0/S1`). 

* At runtime: `M900`. From the official G-code docs:  

```gcode
M900           ; Report current K
M900 K0.18     ; Set K for the active extruder
M900 K0        ; Disable Linear Advance
```
`M900 K<value>` sets the current K factor.

If `EXTRA_LIN_ADVANCE_K` is enabled, you can use `K` and `L` with `S0/S1` to swap slots.

Since Marlin 2.1.3, `M900` also applies to the new FT_MOTION system, but from the slicer’s perspective it’s still “set K and go.” 
<sup>[Marlin Firmware](https://marlinfw.org/docs/gcode/M900.html)</sup>

### Are slicer configurations still compatible?
es, slicers are still compatible, but your old `K` numbers are not.
You must recalculate its values.

### Do I need external calculations now?
Nothing fundamentally changed here either:

* Before: You printed a test pattern, looked which K looks best, and used that value.
* Now: You still do the same thing – you just have a different numeric range.

Marlin’s docs still recommend using a calibration print (tower or segmented line) and visually picking the best `K`. 


### Smooth Linear Advance in Marlin 2.1.x
`Smooth Linear Advance` is an optional upgrade on top of LA 1.5, It gradually ramps extruder pressure instead of commanding instantaneous jumps in E acceleration. This can:

* Reduce extruder stepper noise / skipping.
* Allow higher XY acceleration without overstressing the extruder.
* Play nicer with Input Shaping and FT Motion, since all of them manipulate motion timing.

Key parameters:
* `SMOOTH_LIN_ADVANCE`, enables this mode.
* `ADVANCE_TAU`, smoothing time constant (seconds). Lower = more aggressive, higher = gentler.
* `SMOOTH_LIN_ADV_HZ`, update rate for the extruder smoothing.
* `INPUT_SHAPING_E_SYNC`, optional, syncs E-axis shaping with XY Input Shaping to improve precision.

Some builds also allow setting `ADVANCE_TAU` at runtime via `M900` using a `U` parameter like `M900 K0.035 U0.020` as seen in upstream bug reports.


### Calibration workflow with the new model + Smooth LA

Enable LA 1.5 only In firmware: #define LIN_ADVANCE, leave SMOOTH_LIN_ADVANCE disabled for now.
* Set `ADVANCE_K 0.0` in config, and control `K` via `M900 K…` for testing. 
* Tune `K` with a standard LA test
* Use a K-tower or a stepped line pattern that changes `K` every few layers/segments.
* Keep speeds/accels realistic for your printer.
* Pick the `K` that gives:
   * No under extrusion on fast segments
   * No bulging / ringing at deceleration zones
* Store the chosen `K`
   * Store in firmware (`M900 K<best>` + `M500`), or

* Add `M900 K<best>` to your slicer’s start G-code.

Enable Smooth Linear Advance and pick a starting `ADVANCE_TAU`
* Start with the example: `ADVANCE_TAU 0.02` and `SMOOTH_LIN_ADV_HZ 1000`. 
* If Extruder motor skips during aggressive prints, increase `ADVANCE_TAU` slightly.
* If the effect feels too “soft” (corners not as crisp), reduce `ADVANCE_TAU` carefully.
* You can script a tau-tower (varying `U`) similar to your K-tower, then bake the chosen `U`  back into firmware.