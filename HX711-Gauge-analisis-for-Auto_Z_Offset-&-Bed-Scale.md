
# Bedscale / HX711: thermal-state drift, force calibration and contact-estimation experiments

**Project:** Ender-3 V3 SE / Klipper `bedscale` development branch  
**Observation period:** October 23–November 1, 2026 (with earlier historical sensor experiments)  
**Status:** Experimental findings; **not a validated force scale or automatic Z-offset calibration**.

> **TL;DR:** A bed-mounted load cell read through the HX711 can detect nozzle contact, but translating ADC counts into a reliable force and then into a reproducible Z reference has proved much more artisanal than expected. A strong short-term measurement does not guarantee long-term, thermal-state, or spatial repeatability. The numbers below distinguish directly measured ADC data from reconstructed or simulated estimates and from unresolved hypotheses.

## 1. Hardware and test configuration

- Ender-3 V3 SE bed load cell; HX711-compatible acquisition, A-128 gain, configured for 80 samples/s.
- MCU pins: clock `PA4`, data `PC6`; compression decreases signed raw counts (`inverted` force orientation).
- A previously saved conversion was **114.88636 counts/g**, with persistent reference **−436,490 counts**. This scale is a historical configuration value, **not** a validated calibration.
- Auto-Z test defaults included **50 °C bed / 170 °C nozzle**, nominal 75 g trigger and 200 g monitoring limit, 0.5 mm/s probing descent (one separate test used 0.2 mm/s).
- The independently print-validated `bltouch.z_offset` was **1.065 mm** during the offline analysis and was not overwritten by these experiments.

The load cell measures **reaction transmitted through the bed assembly**, rather than the nozzle's contact force directly. Support stiffness, location, cable strain, preload, settling and thermal expansion can change what reaches the sensor.

## 2. Why temperature is suspected, but a °C calibration curve is not yet justified

Observed reference/baseline variation

<img width="1440" height="720" alt="Image" src="https://github.com/user-attachments/assets/7419fb2b-101d-44da-a448-f40b7a3f111d" />


Reported reference/zero ADC values span substantially different conditions:

| Observation | ADC counts | Context |
|---|---:|---|
| Persisted reference | −436,490 | Old configured baseline; temperature at recording not established |
| Cold 116-g cycle 1, unloaded before placement | −430,583.11 | Cold load/unload test |
| Cold 116-g cycle 2, unloaded before placement | −430,492.28 | Second cold load/unload test |
| Separate reported baseline | −387,904 | Another operating/reference condition; matching temperature, mounting and preload not established |

The **difference between −436,490 and −387,904 is 48,586 counts**, equivalent to **423.0 g indicated** *if* divided by the historical 114.88636 counts/g scale. This is an **equivalent-count displacement only**, not proof of 423 g of physical load or a temperature coefficient. The difference between the two cold pre-load zero readings is **90.83 counts** (approximately 0.89 g at ~102 counts/g).

**Critical limitation:** these are *not* paired, controlled ADC-versus-temperature measurements at identical mechanical state. We cannot infer counts/°C, linearity, thermal hysteresis, or whether heating alone produced the 48,586-count change. Thermal expansion, bed preload, wiring, mechanical settling and electronic offset drift remain possible contributors. A true thermal plot requires simultaneous time-stamped bed temperature, sensor/body temperature if available, raw ADC counts, heater state and consistent unloaded conditions across heat-up, soak and cooldown. Do not fit or ship a temperature compensation constant from the data above.

## 3. The calibration problem: identical nominal loads, different slopes

Calibration sensitivities

<img width="1440" height="720" alt="Image" src="https://github.com/user-attachments/assets/24a40389-8de5-422e-90c4-02081e5726fe" />

Earlier trials with an indicated **660 g** reference mass yielded markedly different force responses:

| Trial | Displayed change after subtracting local zero | Inferred count change (using old scale) | Effective sensitivity |
|---|---:|---:|---:|
| 660 g, trial 1 | 492.8 − 0.5 = 492.3 g | ~56,559 counts | ~85.69 counts/g |
| 660 g, trial 2 | 555.4 − (−1.4) = 556.8 g | ~63,969 counts | ~96.92 counts/g |
| Cold 116 g, cycle 1 | Raw before/load/after | 11,792.265 counts | **101.65746 counts/g** |
| Cold 116 g, cycle 2 | Raw before/load/after | 11,841.895 counts | **102.08530 counts/g** |
| Previous configured value | Not a comparable new experiment | N/A | 114.88636 counts/g |

The second 660 g effective sensitivity was roughly **13.1% higher** than the first. In contrast, the two short-duration 116 g cold cycles differ by roughly **0.42%**. These results are from different test setups and must **not be averaged into a new universal conversion coefficient**. In particular, the 660 g count changes are *inferred from displayed, rounded forces* using an old configured scale, whereas the 116 g values come from raw ADC means.

### Reproducible calculation for the cold 116 g cycles

For each load/unload test, bracket the loaded reading with before and after unloaded means:

```text
baseline_center = (adc_before + adc_after) / 2
counts_per_gram = abs(adc_loaded - baseline_center) / known_mass_g
```

| Cold cycle | Before | Loaded | After | Mean bracketing zero | Absolute delta | Counts/g |
|---|---:|---:|---:|---:|---:|---:|
| 1 | −430,583.11 | −442,353.62 | −430,539.60 | −430,561.355 | 11,792.265 | 101.65746 |
| 2 | −430,492.28 | −442,350.44 | −430,524.81 | −430,508.545 | 11,841.895 | 102.08530 |

A simple midpoint of the two short-cycle slopes is **101.87138 counts/g**, but this is only a *candidate for controlled follow-up*, not an accepted force calibration. One diagnostic reported 828 ADC samples with no acquisition errors or saturation.

Cold mass loading and unloading

<img width="1360" height="768" alt="Image" src="https://github.com/user-attachments/assets/f495e1cc-ddfa-44d7-ba18-ca8ba9be0333" />

Bracketing the loaded observation with both zero readings reduces bias from approximately linear baseline drift during a cycle. It does **not** remove non-linear drift, preload variation, load-position dependence or unequal settling times.

### Why `TARE` cannot solve this alone

`TARE` moves the **zero reference**; it does not calibrate the slope (counts/g) or eliminate variable mechanical coupling. The applicable force conversion is:

```text
force_g = -(adc_counts - tare_counts) / counts_per_gram
```

At the same time, a raw safety window may be centered either on a saved reference or on a freshly measured local reference. The nominal ±200 g range therefore changes with the selected center and with the **unvalidated** counts/g value. It is a monitoring policy, not proof that applying a certain physical load is safe.

## 4. The most surprising effect: contact estimation moves far more than ADC noise would imply

Three continuous-descent captures recorded on **October 30, 2026** were evaluated offline using the existing Klipper estimator and a simulation of the Marlin `c13_sd` estimator. They contained **1,279 / 1,337 / 1,342 samples**, respectively.

Contact estimation drift

<img width="1360" height="720" alt="Image" src="https://github.com/user-attachments/assets/3b913a82-63fc-424f-9590-a63250188796" />

| Capture | CR Touch `test_z` (mm) | Klipper `LCBestFit` (mm) | Simulated Marlin first trigger (mm) | Reconstructed Marlin contact Z (mm) |
|---|---:|---:|---:|---:|
| 14:24 | 1.171667 | 1.094167 | 1.084167 | 0.087500 |
| 15:39 | 1.211667 | 1.502229 | 1.444167 | −0.232500 |
| 15:42 | 1.212500 | 1.515000 | 1.525000 | −0.312500 |

From 14:24 to 15:39, the **Klipper estimate shifted +0.408062 mm** and the simulated Marlin first-trigger estimate shifted **+0.360000 mm**. A comparison with the same pre-trigger cutoff produced a simulated **+0.410000 mm** change. This suggests the inter-run discrepancy was already present in the force-versus-commanded-Z relationship and was not solely a final estimator arithmetic issue.

**Important simulation caveat:** Marlin samples after blocking 0.02 mm Z moves, whereas Klipper's original data were captured during a continuous ~0.5 mm/s descent (~82.7 samples/s measured in this set). The offline Marlin result is not a physical firmware replay; commanded reconstructed Z is not independent nozzle-position metrology. Temperature, sensor mechanics and contact-surface state were not isolated as causes.

## 5. The bed is not a spatially uniform force sensor

At **50 °C bed / 170 °C nozzle**, four contact points were tested on October 30:

Spatial contact gradient

<img width="1360" height="720" alt="Image" src="https://github.com/user-attachments/assets/bee34b62-29a2-4860-a394-4388d46bdae3" />

| Point | XY (mm) | Median contact candidate (mm) | Within-point range (mm) |
|---|---|---:|---:|
| P1 | 28, 28 | 1.462007 | 0.017410 |
| P2 | 110, 110 | 1.464676 | 0.008254 |
| P3 | 180, 28 | 1.502586 | 0.022240 |
| P4 | 28, 180 | 1.506984 | 0.011899 |

The across-point median span is **0.044977 mm** (~0.044978 mm reported during the test), above the **0.025 mm** acceptance threshold used in that run. The global candidate was therefore correctly rejected and **not saved**. This gradient does not establish whether the cause is bed geometry, thermal deformation, nozzle force transmission or another mechanism. It should not be silently averaged away into one Z offset.

## 6. What makes this process unusually manual

The iteration has involved repeatedly placing and removing known masses, measuring cold baseline counts, re-taring, changing conversion constants, comparing positions on the bed, warming the bed and nozzle, waiting for stabilization, and replaying captured force curves against different estimators. Each adjustment can make one run look convincing without demonstrating that the model holds for the next run.

Our current evidence separates three distinct problems:

1. **Zero / thermal-state stability:** substantial cross-condition raw-reference changes, but no controlled temperature response curve yet.
2. **Force-scale reproducibility:** encouraging 116 g cold repeatability but incompatible earlier 660 g slopes.
3. **Contact Z reproducibility:** pronounced inter-run and spatial differences that simple recalibration of counts/g may not cure.

A single scale factor can alter the trigger's *physical interpretation*, but multiplying every force sample by a constant does not inherently correct the inferred location of an ideal contact onset. Likewise, aggressive re-taring may hide drift rather than explain it.

## 7. Next experiments required before merging a calibration strategy

1. Capture the **raw zero ADC and temperature time series** throughout cold → heating → thermal soak → cooling, without repeated re-tare; document bed target, actual bed temperature, nozzle temperature, time, heater duty/state and physical setup. Plot counts versus time and counts versus actual temperature with heating and cooling separately.
2. At a **single fixed location**, repeat an independently verified, mechanically safe mass at least five times, with documented placement/settling time, using before-and-after zero brackets. Do not increase mass merely to satisfy an ADC percentage threshold.
3. Compare **cold and stabilized hot** counts/g and full unloading recovery, checking hysteresis and whether the thermal response is reversible.
4. Measure **different XY points independently**. If effective counts/g changes with position, avoid representing it as a universal force scale without a validated mechanical model.
5. Retain **MCU-side stopping limits**, sensor-error handling and bounded search moves; reject poor-quality results and preserve the verified **1.065 mm** Z offset unless independent first-layer validation justifies changing it.

### Proposed engineering acceptance targets (not yet achieved)

| Test | Initial proposed criterion |
|---|---|
| Same-mass repeatability | Range of count deltas ≤2% of median |
| Small placement shift | Sensitivity change ≤2% |
| Settling | Last two five-second windows differ ≤0.5% of reference signal |
| Zero recovery / per-cycle drift | ≤1% of reference signal |
| Linearity / hysteresis | ≤2% where uncertainty supports testing |
| Cold versus hot sensitivity | ≤2% before accepting one shared scale |

## Conclusion

**Bedscale is promising as a nozzle-contact sensing method, but it is not yet a trustworthy calibrated scale.** Short, cold load/unload runs can look highly repeatable while longer-term changes, warming, mechanical force paths and probe location still undermine a globally reliable force or Z estimate. The next milestone is **controlled, time-synchronized temperature and raw-ADC characterization**, not another guessed offset or thermal compensation constant.

---

**Data provenance:** numerical observations and earlier offline analysis recovered from the project's conversation history and existing notes (including the October 30 offline estimator report and October 31 calibration audit).
