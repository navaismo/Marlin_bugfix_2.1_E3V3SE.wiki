![AURA — Adaptive Unified Rate Advance](images/aura/AURA.svg)

# AURA — Rethinking Extrusion on the Ender-3 V3 SE

*From hardware limitations and intermittent extrusion failures to a validated pressure compensation architecture.*

There was a deceptively simple question behind this project: **why could the same Ender-3 V3 SE print with Pressure Advance under Klipper, yet occasionally stop extruding under Marlin?**

The printer, the extruder, the filament path and the motherboard were the same. We had already spent considerable time trying to understand its unusual stepper drivers, calibrating extrusion and recovering UART communication. Yet solving one problem often revealed another. A correct 100 mm extrusion calibration did not guarantee a successful print. A successful calibration pattern did not guarantee that a small functional object would finish. And a responsive serial connection did not guarantee that the motion scheduler was still making progress.

AURA — **Adaptive Unified Rate Advance** — is the result of that investigation, known internally as **Project R89**. It brings Klipper-inspired pressure compensation and centered triangular smoothing into Marlin's Fixed-Time Motion architecture, with a dedicated conventional STEP/DIR executor for the extruder. The name reflects the design: pressure compensation adapts to the planned extrusion rate, while movement and step execution remain unified with the rest of the printer.

The goal was not to replace Marlin, install a second motion engine or modify the motherboard. It was to make pressure-compensated extrusion work reliably within the architecture and constraints of our original printer.

We went from failed calibration patterns to printing the original BagClip, a **6 h 42 min PLA fruit basket with 32,246,511 scheduled and software-recorded E events**, and the complex PETG components of our EVA-02 project, which we finished assembling on 14 December 2026. Along the way, we integrated the implementation, compared it against an immutable reference and worked within the memory constraints of the applicable C13 firmware variants.

This article is the engineering account of that work. For installation, calibration and choosing a firmware variant, see the [Ender-3 V3 SE project guide](https://navaismo.github.io/Marlin_bugfix_2.1_E3V3SE/). AURA availability depends on the published firmware sources and the board/variant described in Part VI.

## Contents

- [I. The problem that started it all](#i-the-problem-that-started-it-all)
- [II. The engineering behind AURA](#ii-the-engineering-behind-aura)
- [III. Project R89: the road to production](#iii-project-r89-the-road-to-production)
- [IV. Evidence, not assumptions](#iv-evidence-not-assumptions)
- [V. What does quality mean?](#v-what-does-quality-mean)
- [VI. Production integration, memory and portability](#vi-production-integration-memory-and-portability)
- [VII. Acknowledgements and conclusions](#vii-acknowledgements-and-conclusions)

## I. The problem that started it all

### From under-extrusion to a much more difficult failure

The first warning was not a crash. It was under-extrusion after migrating to Marlin 2.1.x. The older firmware had printed the same files correctly. In [issue #11 — General Under Extrusion](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/11), we experimented with extrusion, jerk and shaping, then found that the value required to deposit the expected amount of filament was unexpectedly high.

The historical numbers tell the story:

| Configuration or observation | Extrusion steps/mm |
| --- | ---: |
| Earlier Creality-derived firmware | 424.90 |
| Historical Klipper comparison reported in #11 | 417.40 |
| First Marlin 2.1.x workaround reported in #11 | 714.30 |
| Later fork calibration/default | 715.12 |
| @mvelec's measured value in the double-edge discussion | Within 1% of 849.8 |
| Project R89 conventional-edge calibration on our C13 | 433.57 |

These are observations from different firmware configurations and machines, not six interchangeable extruder presets. The original [calibration discussion](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/11#issuecomment-3597974488) documented the workaround, not the mechanism.

[Eduard Sukharev (@eduard-sukharev)](https://github.com/eduard-sukharev) returned to this question in [issue #18](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/18). He pointed out that a large change in steps/mm could not simply be attributed to the firmware name: the gearing and motor had not changed, leaving the stepping configuration as an important variable. His observation was particularly relevant after resetting EEPROM, when the new default replaced previously stored calibration.

The community then brought us more difficult examples:

| Original discussion | What it contributed |
| --- | --- |
| [#21 — Extruder stops in mid print](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/21) | @laidix documented an extruder that stopped during a temperature tower while the printhead continued moving. The discussion also encountered host-streaming trouble, so it was not a clean isolation of the extrusion fault. |
| [#23 — Extruder stops extruding mid-print](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/23) | Eduard supplied the original BagClip G-code and a reproducible SD-print failure. This became a particularly valuable regression because it could stop extrusion without a host connection. |
| [#43 — Extruder squealing and then stopping](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/43) | @chambersryan and other users described an unresponsive extruder during initial moves or printing. The discussion led to [upstream Marlin issue #28294](https://github.com/MarlinFirmware/Marlin/issues/28294). |
| [#90 — Possible culprit for higher E-steps](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/90) | @mvelec investigated the relationship between stepping mode, missing E UART and the apparent near-doubling of calibration. |

BagClip deserves special mention. It was an ordinary useful object, not a deliberately pathological benchmark. Yet it repeatedly reproduced a failure that other geometries did not. Disabling S-curve acceleration and experimenting with driver settings did not consistently remove the problem. Comparing the same G-code with and without K eventually led us to [recommend disabling advance](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/23#issuecomment-6220432290) in the affected configurations. That was a prudent workaround, but giving up pressure compensation was not the result we wanted.

### What @mvelec discovered about EDGE_STEPPING

In [issue #90](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/90), **@mvelec** identified one of the most important clues in this history. Creality's older Marlin configuration left `SQUARE_WAVE_STEPPING` disabled; the newer Marlin configuration enabled its successor, `EDGE_STEPPING`. The optimization permits a driver configured for double-edge stepping to advance on both transitions of the STEP signal.

The catch was that our E driver had no working factory UART connection. Firmware could assume double-edge operation without actually being able to configure the receiver that way.

Consider four logical step events:

```text
Logical event:   1   2   3   4
                 ↑   ↓   ↑   ↓
STEP level:   ___|‾‾‾|___|‾‾‾|___

Double-edge receiver:  4 accepted events
Rising-edge receiver:   2 accepted events
```

*Conceptual illustration of a mode mismatch, not a measured signal from the MS35774.*

In that controlled example, the receiver advances only half as often as intended. Doubling configured E-steps can compensate for the average distance, but it does not make the firmware's edge assumption correct. @mvelec reported calibration within 1% of twice the 424.9 stock value and [reported good operation after disabling edge stepping globally](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/90#issuecomment-6501423762). [@egormanga](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/90#issuecomment-6498544612) suggested a more targeted solution: disable it for E only.

![Native Standard Motion STEP edge comparison](images/uart/step-comparison-standard.svg)

![Native Standard and FT event accounting](images/uart/F06-step-event-counts.svg)

In the archived Standard and FT comparisons, 192 logical events produce 192 transitions (96 rises) in the UART/DEDGE model and 384 transitions (192 rises) in the standalone model. Those software-generated counts explain the contract change; they do not measure how the physical driver interprets the edges.

This was an important change in perspective. Instead of treating an unusually large E-steps number as a purely mechanical calibration problem, we began to consider the contract between the producer of logical steps and the hardware receiving the electrical edges. The hypothesis explains the ideal factor-of-two case; it does not, by itself, explain every reported ratio or prove the cause of every lockup. AURA ultimately gives E conventional rising-edge pulse semantics without requiring the XYZ implementation to adopt the same classification.

### The Klipper paradox

Our own Klipper installation printed with pressure advance on the original factory hardware. No modified R89 connection or E UART object was needed. The extruder was configured as a generic STEP/DIR device. With a rotation distance of 7.663 mm, 200 full steps/revolution and 16 configured microsteps, its configuration implied approximately 417.59 commanded events/mm:

$$
\frac{200\times16}{7.663}\approx417.59\text{ events/mm}
$$

This is a useful reference, not an instruction to copy Klipper's rotation distance into Marlin. The successful Klipper configuration gave us something more important: a working counterexample to the idea that restoring E UART or replacing the driver must be a prerequisite for useful pressure compensation.

We studied [Klipper's extruder kinematics implementation](https://github.com/Klipper3d/klipper/blob/bfa207399193e5c72bed284e351177eff3b8961c/klippy/chelper/kin_extruder.c), its pressure model, temporal smoothing and delivery of timed steps to the MCU. Klipper computes trajectories on the host, integrates compensated position over continuous move segments, solves step times and transfers compressed work to the microcontroller. Marlin performs its planning, fixed-time trajectory generation and real-time step execution on the printer itself.

The important observation was not that one firmware is universally better than the other. It was that **pressure processing and pulse execution can be engineered differently on the same hardware**. Klipper gave us a mathematical and architectural reference for a working approach. The differences were precisely what Project R89 needed to investigate.

### The hardware behind the problem

The project began with the factory CR4NS200320C13 motherboard. The photographed board carries a GD32F303RET6; our build environment is STM32F103RE-class with STM32duino 2.6.0. The compiler environment should not be confused with the physical MCU marking.

![Original C13 motherboard](images/uart/c13-overview.jpg)

*The original motherboard used in the investigation.*

Removing a heatsink revealed a RuiMeng MS35774 driver package. This was a substantial finding because the firmware had been treating the drivers as TMC2208-compatible devices. The marking identifies one exposed package; it does not establish the identity of every axis, or of the components on every C13 or C14 board.

![MS35774 marking on the exposed driver](images/uart/ms35774-marking.jpg)

The detailed experiments are documented in [The UART Problem](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/The-UART-problem). Their implications for AURA are:

- Reimplementing the Creality-compatible half-duplex serial behavior recovered valid XYZ responses and CRC checks. Merely moving the experiment from TIM7 to TIM3 had not solved the transport. The recorded diagnostic improved from 31.2–31.9 ms with a CRC error to 8.3–9.2 ms with valid CRC after matching the factory transport.
- Current changes requested with `M906` were supported by changes in the returned current-scale and PWM fields. Those observations are stronger than a library's cached current value, but are not an independent electrical current measurement.
- Attempts to change stepping/chopper modes with `M569` or thresholds with `M913` did not demonstrate the intended mode change. In particular, GCONF remained at `0xC0` in the tested mode-write sequence even though IFCNT incremented. We cannot infer genuine TMC register semantics merely from a successful UART transaction.
- E remained unavailable over UART, including in the stock-derived reference. Historical mapping of PB15 and the unpopulated R89 position came from [HorochovPL's Creality forum contribution](https://forum.creality.com/t/ender-3-v3-se-config-settings-to-roll-our-own-firmware-please/6333/53).

![Hardware boundaries: independent evidence for UART, driver identity and STEP/DIR](images/aura/hardware-boundaries.svg)

*The firmware pin mapping, physical package marking and historical R89 mapping are different evidence sources; this is not a traced electrical schematic.*

The absence of E UART makes the factory hardware current-adjustment path particularly relevant. RP4, the potentiometer near the extruder driver, is consistent with an analog VREF configuration. Its exact connection and electrical function remain to be verified; the potentiometer is not a measured motor-current value.

![Extruder current-adjustment reference](images/uart/extruder-rp4.jpg)

![Manufacturer reference circuit with potentiometer at VREF](images/uart/ms35774-vref-application.png)

*RuiMeng MS35774/MS35774A datasheet V1.6, p.12: the reference circuit illustrates an analog current reference. It is not a verified schematic of RP4 on our board.*

R89 gave the investigation its name. Restoring that connection was considered as a hardware experiment, but R89 was **not populated as a requirement for the validated AURA implementation**. We instead selected Marlin's `TMC2208_STANDALONE` software policy for E, excluded its unsupported UART control path and explicitly managed conventional STEP/DIR pulses. That software type is not a claim that the unexposed extruder IC is a genuine TMC2208.

The [MS35774 product reference](https://www.relmon.com/en/products/driver/stepper-motor-driver-universal/7683) and the archived MS35774/MS35774A V1.6 timing diagram provided useful physical constraints. The latter marks rising STEP edges and gives a 20 ns minimum DIR setup/hold; its 100 ns STEP high/low entries are in the typical column despite the minimum-oriented wording. We therefore did not interpret it as a documented double-edge contract. AURA's configured source guards are considerably more conservative; their actual electrical behavior still needs target waveform measurement.

## II. The engineering behind AURA

### Pressure Advance starts with position, not a motor-speed correction

When accelerating a print move, the extruder must build pressure in the melt zone. When decelerating, the stored pressure can continue pushing material out of the nozzle. Nominal extrusion based solely on path length cannot compensate for this response.

Let $e_n(t)$ denote nominal filament position in millimeters. Its velocity is $v_e(t)=\dot e_n(t)$, and its acceleration is $a_e(t)=\ddot e_n(t)$. An empirical first-order position correction is:

$$
e_c(t)=e_n(t)+K\,v_e(t).
$$

K has units of seconds in this model: length of advance per unit of filament velocity. It is a tunable compensation coefficient, not measured nozzle pressure.

For constant K and unchanged compensation eligibility, the corresponding velocity is:

$$
\dot e_c(t)=v_e(t)+K\,a_e(t).
$$

This derivative explains a crucial difficulty. Even with positive nominal extrusion, a change in acceleration can create a sharp change in compensated velocity, potentially including a brief reversal. Retractions and eligibility transitions introduce other boundaries. Increasing K is therefore not just adding a little more filament; it changes the trajectory the extruder must realize.

In the configured trapezoidal FT generator, AURA computes the lead analytically using the planned path velocity $\dot s(t)$ and the block's extrusion ratio $r_E$:

$$
e_c(t)=e_n(t)+K\,r_E\dot s(t).
$$

Only eligible positive-extrusion blocks with XY motion receive the lead. Pure E-only purge/prime moves and retractions do not. A bounded local-difference fallback exists for non-trapezoidal generation; the documented physical tests principally exercise the configured trapezoidal path.

### The centered triangular filter

The central mathematical element of AURA is **Klipper-inspired centered triangular Pressure Advance smoothing**, rather than simply enabling the existing advance calculation with a different default K.

Let $T$ be the full smoothing window (Smooth Time), and $H=T/2$. Define:

$$
w(u)=\frac{\max(0,H-|u|)}{H^2}.
$$

The smoothed compensated extrusion position is:

$$
e_s(t)=\int_{-H}^{H} w(u)e_c(t+u)\,du.
$$

The area of the kernel is one, and it is symmetric about zero. It preserves constant position and linear motion, while distributing short-time changes over neighboring samples. Symmetry preserves the temporal center of the signal; it does not eliminate the need for lookahead or equivalent execution delay.

![Centered triangular kernel and exact weights](images/aura/triangle.svg)

*Calculated kernel and weights, not a measurement of melt pressure.*

Klipper integrates across its continuous, piecewise-defined move trajectory. Marlin FT Motion supplies sampled positions at a 1 kHz rate, so our adaptation integrates the piecewise-linear interpolant of the samples rather than copying the host-side solver.

For sample interval $\Delta=0.001\;\mathrm{s}$ and integer half-window $h=H/\Delta$, the exact normalized weights of that interpolant are:

$$
q_0=\frac{h-1/3}{h^2},\qquad
q_j=\frac{h-|j|}{h^2}\ (0<|j|<h),\qquad
q_{\pm h}=\frac{1}{6h^2}.
$$

The nonzero endpoint weight matters: the interpolation basis still contributes inside the filter support even though the triangle itself reaches zero at the endpoints. This is not simply point-sampling a triangle.

For numerical stability with large absolute E positions, the code uses an equivalent center-subtracted form:

$$
e_s[n]=e_c[n]+\frac{1}{h^2}\sum_{j=1}^{h}b_j
\left((e_c[n-j]-e_c[n])+(e_c[n+j]-e_c[n])\right),
$$

where $b_j=h-j$ for interior samples and $b_h=1/6$. The validated floating-point operation order is retained in the implementation. The [filter source](images/aura/source/AURA_TRIANGLE.txt) and [static equation reference](images/aura/equations.svg) accompany the derivation.

At the default Smooth Time of 0.040 s, the half-window spans 20 samples. With the supported 0.002–0.080 s full-window range, the maximum half-width is 40 samples and the buffers hold up to 81 E samples and 41 per XYZ coordinate. The existing shaper alignment is preserved and XYZ receives the corresponding additional half-window delay when the triangle is active.

![Calculated trajectory from the actual RC4 filter class](images/aura/trajectory.svg)

*Nominal, compensated and filtered trajectories for synthetic motion, K=0.040 s and T=0.040 s. Velocity and acceleration are calculated from 1 ms differences; the curves are aligned to the trajectory center. This is actual filter-class output, not a motor or pressure-sensor measurement.*

Changing K alters the advance demand; changing T redistributes that demand in time. They are distinct controls. Extending the window is not a universal guarantee of mechanically safe speed or acceleration.

![K and Smooth Time sweep including retraction](images/aura/parameter-sweep.svg)

*Source-derived synthetic comparison. The E-only retraction and prime receive no pressure lead, while the active triangle can still span them. These illustrative curves use higher-precision calculations than the production float path.*

With K=0, both lead and triangular processing are bypassed, preserving the dedicated E executor and nominal FT alignment. With positive K, a move that is ineligible for lead is still part of the surrounding position history.

On startup, histories are anchored to the current position. G92 or coordinate rebasing offsets the E history consistently. A parameter change synchronizes the motion pipeline before changing interpretation of its history. End padding supplies the remaining support needed for the filter to settle; only then can the final quantized events drain. This is why an apparently simple smoothing function requires careful lifecycle integration.

![Temporal alignment and position quantization](images/aura/alignment-quantization.svg)

*The triangle's additional delay is matched on XYZ. Continuous positions then enter the existing FT quantization process, not an independent extruder trajectory clock.*

### Two motion paths, one coordinated scheduler

![AURA architecture within Marlin Fixed-Time Motion](images/aura/architecture.svg)

The architecture retains the most important parts of Marlin: G-code interpretation, lookahead, ordinary extrusion and acceleration constraints, Fixed-Time Motion, existing Input Shaping, quantization and the event ring.

The processing sequence is:

1. Marlin's planner creates ordinary motion blocks.
2. FT Motion generates nominal axis trajectories; AURA adds the eligible analytic pressure lead.
3. Existing XYZ shaping and E alignment are applied.
4. The centered triangle processes E while XYZ receives the matching half-window delay.
5. The existing FT direction-reversal hold is applied.
6. The existing producer converts positions into quantized targets and publishes coordinated events.
7. The STEP consumer executes those events, with AURA owning the E STEP/DIR pin state.

The quantizer retains its Q48.16 representation and rounded integer target calculation `(q + 32768) >> 16`. AURA does not create a competing planner or separate event queue.

| Component | Responsibility |
| --- | --- |
| `module/planner.cpp` | Existing block planning, lookahead, feed/flow and calibration |
| `module/ft_motion.cpp` | Fixed-time trajectories, shaping, integration and lifecycle |
| `e3v3se/aura/FTMotionCompensate.inc` | Analytic pressure lead |
| `TriangularAdvance.h`, `PositionDelay.h` | Bounded E history and XYZ delay |
| `module/ft_motion/stepping.h` | Existing quantization, frame production and event ring |
| `module/stepper.cpp` | Existing STEP ISR, coordinated consumption and timer scheduling |
| `PulseExecutor.h`, `StepperIO.inc` | Dedicated E pin/edge ownership and C13 timing/GPIO binding |

The same conventional E executor serves Standard Motion when AURA is compiled, so manual movement and homing continue to use the ordinary Marlin lifecycle. The triangular PA path belongs to FT Motion; turning FT off does not enable a separate classic Linear Advance implementation.

### STEP/DIR: an event must be completed before ownership is released

For the C13 implementation, AURA explicitly protects the E STEP pulse: configured high and low guards of 2 µs each, and existing DIR setup/hold guards of 50 µs. XYZ preserves its existing double-edge classification. These are source-configured timing requirements, not measured electrical minima from a logic analyzer.

A pending high pulse must fall before another rise can be accepted. The executor timestamps the falling GPIO operation after the write, so the subsequent low interval is not shortened by GPIO cost. For a reversal it honors the hold interval, writes DIR, and then waits for setup. The `prepare()` path returns the remaining positive wait until accepting the event is safe.

![Native executor-class sequence with direction and STEP transitions](images/aura/step-events.svg)

*Actual executor-class behavior with a synthetic clock and zero modeled GPIO latency. It demonstrates the guarded order of operations, not measured jitter or achievable physical step rate.*

If E is not ready, the consumer retains the **whole coordinated event** — including XYZ bits and logical count — instead of advancing the other axes independently. This is the meaning of a dedicated executor within a unified motion system. There is no second STEP timer for E. The C13 adapter uses DWT cycle timing, unsigned elapsed-time arithmetic and upward rounding when converting a positive wait into scheduler ticks. Idle service expires obsolete guards rather than leaving them across arbitrary clock wraps.

The 2 µs high + 2 µs low arithmetic implies a 250 kHz pulse-only ceiling, but that is not the sustained rate of the printer. ISR work, direction guards, concurrent axes and mechanical/material limits remain relevant.

### The scheduler defect: where a valid interval becomes an invalid deadline

During V2.2, we narrowed the problem to something we could reproduce independently of the triangular algorithm. The existing wrapper accumulated multiple phase intervals before programming a timer path with a 16-bit representable interval.

Even when every individual interval is valid, the sum can exceed the timer's capacity:

$$
1+65535=65536>65535.
$$

![Accumulated interval and representable timer budget](images/aura/scheduler-budget.svg)

The correction passes the remaining representable budget into phase selection **before** decrementing logical countdowns, and bounds the counter-plus-margin floor. If the full logical delay cannot fit in the next programmed interval, the remaining countdown is retained for a subsequent service opportunity. It uses the HAL interval limit rather than assuming that every platform has C13's timer width.

The original code violates a reproducible timer-range invariant; the corrected version passes the boundary tests. A modeled dequeue cost also exposes the baseline violation in the BagClip replay. This was an engineering breakthrough, but it does not reconstruct the exact electrical/IRQ chronology of a historical physical lockup. The correction applies whether AURA pressure compensation is enabled or not.

### Final drainage and the independent TIM7 correction

![Motion ownership across completion, cancellation and restart](images/aura/lifecycle.svg)

An empty ring is not sufficient to declare motion complete. A selected event may still be retained, or the last STEP pulse may still be high. Busy/synchronize accounting must include both. That lets parameter changes, cancellation, filament changes and subsequent jobs reuse the motion state only after the relevant ownership has been resolved.

The native tests exercise final-edge races, timer wrap, event publication, reset and the next job. Optional diagnostics provide bounded software observations without making periodic driver polling a prerequisite for printing.

Our UART work also needed a separate lifecycle correction. The Creality-compatible transport used nominal 17.014 µs oversampling at 19200 baud on TIM7. A later correction stopped unnecessary periodic timer activity after the last transaction and guard. Recovering valid communication and removing residual idle interrupts were important engineering improvements, but neither was the triangular PA algorithm nor the accumulated STEP timer fix.

These are three independent results:

- **AURA:** compensated trajectory, centered smoothing, temporal alignment and conventional E pulse ownership.
- **STEP scheduling:** keep the programmed deadline representable without losing logical countdown time.
- **UART/TIM7:** reproduce the working serial transport and release its timer when the transaction is complete.

Keeping those responsibilities separate makes them possible to test, maintain and port without depending on an unexplained collection of changes.

## III. Project R89: the road to production

### V1 — Independent extrusion was not enough

The first experiment made E a standalone conventional STEP/DIR axis. We measured 100 mm of filament after calibrating to E433.57, homed successfully and printed BagClip in PETG with K=0. Yet the increasing-K PA Pattern still failed.

![Original 3 December PA Pattern failure](images/aura/pa-failure.jpg)

*The missing lines show where extrusion stopped. Comparing our observations with the serial log and G-code put the onset at approximately K0.010, not K0.10.*

The serial connection continued responding before cancellation, and the observed temperatures remained close to target. This did not look like a demonstrated board reset or thermal protection shutdown. Our first hypothesis was incomplete: a cleaner pulse interface could solve one problem while leaving abrupt compensation demand untouched.

### V2 — Bringing the triangular model into Marlin

V2 introduced the analytic pressure lead, centered triangle and matching axis delay. For the first time in this experimental series, the PA Pattern and a small flame print completed with the new pressure-processing path.

![Completed V2 PA Pattern](images/aura/pa-completed.jpg)

![Small flame from the V2 validation](images/aura/flame.jpg)

We had made real progress, but the original BagClip could still stop following a change in K. The fact that short calibration patterns passed was not good enough. It was time to stop relying on simplified trajectories and inspect the actual planner-to-ISR path.

### V2.1 — Follow the actual motion

Early models used part of Klipper's lookahead with selected Marlin limits. They could help isolate mathematical differences but were not full Marlin reproductions. V2.1 advanced to extracting the actual planner, fixed-time producer, event ring and consumer for replay.

We found large post-hold targets in the earlier comparison path, investigated retained events and added bounded observations. An early BagClip record captured 3000 ms without observed progress. Some native replays still completed when consumer cost was modeled as zero. Clearly, a passing replay under an idealized clock could miss the defect we were looking for.

### V2.2 — The breakthrough

By progressively adding the real scheduling constraints and modeled dequeue cost, we found the accumulated timer-width violation described in Part II. The minimal baseline failed, the candidate passed, and a **648-case scheduler boundary matrix** tested the correction.

We returned to the troublesome input: the original BagClip completed with the original acceleration settings and K0.02. The pressure-processing path and the scheduler correction now had complementary evidence. Instead of continuing to edit this working experiment, we froze its source, dependencies, configuration and binary.

That became **AURA V2.2 Golden**, an immutable engineering reference against which the production implementation could be compared.

### RC1 to RC4 — Preserve the behavior, integrate the firmware

We moved the experimental code into an AURA implementation maintained in our fork, with small integration points in Marlin. We checked that Pure OctoPrint and EVA01 shared the same motion behavior while EVA01 retained its own visual identity.

RC1's Diagnostics Cleanup V2 binary provided a specifically identified physical milestone. Across the subsequent release candidates, we refined configuration and lifecycle integration, removed temporary experimental interfaces, retained the validated arithmetic and expanded native, ARM and EEPROM checks. RC4 provided the engineering control set of 13 ARM builds, plus documented physical use in the Pure/EVA01 lineage.

The work did not end at the release candidate. A full-featured SD build had different resource costs from the host-only build. Production integration therefore required a separate memory-constrained phase, without changing the verified extrusion behavior simply to make a binary fit.

## IV. Evidence, not assumptions

### The G-code files that shaped the investigation

We used short calibration inputs to isolate particular behavior, functional prints to reproduce real failures, and longer jobs to exercise sustained execution.

| Test input | Engineering purpose | What we learned |
| --- | --- | --- |
| Original BagClip from #23 | Reproduce a real mid-print extrusion stop | Different slicer outputs and K values mattered; the eventual Golden regression completed with PA |
| PA Pattern | Increase K over repeated short extrusion paths | V1 failed near K0.010; V2 and later lineage completed |
| Flame | Functional geometry after the pressure model change | V2 completed despite the remaining BagClip issue |
| Dynamic-K BagClip variants | Runtime parameter change, retractions and short segments | Helped expose the remaining scheduler boundary |
| PA Lines | Independent calibration geometry | Later Pure/EVA01/RC4 physical coverage passed |
| Filament-change inputs | Leave and return to compensated printing using M600 | Later physical validation included M600 with PA |
| Generated native fixtures | K0, positive K, short segments, G92, M82/M83, M400 and drainage | Exact Golden trace comparison |
| Fruit Basket and EVA-02 | Sustained extrusion and practical multi-part printing | Physical evidence described below |

We identify our replay fixtures by SHA256 rather than by filenames alone. For example, `original-bagclip` and `bagclipstronger_ori.gcode` are different files. The [G-code inventory](images/aura/data/CAMPAIGN_GCODE.json) distinguishes the replay inputs from the files we could identify in the physical tests. It all started with the original [BagClip discussion](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/23).

The early traces also show why failed experiments were worth preserving. A 3 December snapshot reports 1,118,829 scheduled E events and recorded rises, net 319263, 2545 deferrals and 1279 reversals. A separate 4 December PA snapshot reaches 1,118,821 with the same recorded net/deferral/reversal values. These are separate observations — not the totals from the Golden print. We kept the [early serial excerpt](images/aura/source/serial2.log.excerpt.txt) and [BagClip observation](images/aura/source/serial_bg3.log.excerpt.txt) so we could compare these failures with our later results.

### The Golden Print — 6 hours and 42 minutes

After BagClip completed, we wanted a much longer practical print. A fruit basket offered open geometry, changing extrusion rates, repeated travel and a long run through the same trajectory/step machinery. A short PA Pattern can expose an abrupt transition; thousands of seconds of printing exercise queue reuse, temporal history, coordinated execution and the ability to finish with the motion pipeline drained.

![Golden PLA fruit basket body on the Ender-3 V3 SE build plate](images/aura/golden-body-on-bed.jpg)

*The original completed white basket body, photographed on 5 December.*

We completed the Golden V2.2 print in **6 h 42 min with K0.04 and Smooth Time 0.040 s**, Fixed-Time Motion active and the centered triangular mode. This long print became our physical reference for the Golden architecture.

![Golden print duration and cumulative diagnostic accounting](images/aura/golden-physical-summary.svg)

| Recorded property | Result |
| --- | ---: |
| Material | PLA |
| Elapsed time | 6 h 42 min |
| (K) | 0.04 s |
| Smooth Time | 0.040 s |
| FT / historical triangle mode | 1 / 1 |
| Scheduled E events | **32,246,511** |
| Software-recorded E rising callbacks | **32,246,511** |
| Difference of the two cumulative counters | **0** |
| Recorded / scheduled ratio | **1.000** |
| Mean software-recorded rises per second over the print duration | **≈1,337/s** |
| Final E_pending / planner / ft / bits | 0 / 0 / 0 / 0 |
| Signed-net overflow flag (`invariant`) | 0 |
| Sampled no-progress observer (`no_progress_ms`) | 0 |
| Subsequent UART check | XYZ OK; CRCerror=0; ≈9,075 µs |

We divided the recorded rise count by the 24,120 seconds of print time to estimate the whole-job average, including slow and non-extruding intervals, rather than peak throughput.

The two cumulative counts describe different stages: the producer adds the magnitude of successive rounded E target changes, while the consumer records execution of the software STEP-high callback. Their equality is valuable aggregate accounting evidence. It is not a logic-analyzer pulse count, and cannot independently exclude compensating omissions/duplications or establish the motor's physical displacement. The final zero states show drainage at the observation boundary. The overflow flag and approximately 250 ms sampled no-progress observer have specific reset/sampling scopes; neither is a general electrical-error detector.

![Original Golden completion photograph showing the elapsed 06:42](images/aura/golden-lcd-completed.jpg)

*Completed, 100%, 498/498 layers, displayed 0.280 mm layer height and 06:42 elapsed. The 07:58 ETA is an estimate, not the actual elapsed duration. Speed 115% and flow 100% are snapshot settings, not a reconstructed print history.*

Our `Fruit_basket_PLA_7h59m.gcode` contains K0.04, 498 layers and a slicer estimate of 7 h 58 min 44 s. We no longer have the complete serial session to confirm the exact uploaded file, so we keep the slicer estimate separate from the actual 6 h 42 min. This was a test of sustained AURA operation, not a speed benchmark.

![The completed basket in use](images/aura/golden-basket-side.jpg)

*The finished fruit basket in use, with its separate green insert.*

This was more than a successful print. We had a physical result, a frozen implementation, an empty motion pipeline at completion and matching numerical counters. We kept the [print record](images/aura/source/golden-physical-record.txt), [counter implementation](images/aura/source/golden-Diagnostics.h.txt) and [machine-readable summary](images/aura/data/GOLDEN_PHYSICAL_SUMMARY.json) for anyone who wants to explore the results in more detail.

### From Golden to EVA — printing useful geometry with PA

The next step was practical multi-part printing. **EVA01 is the firmware variant; EVA-02 is the model project.** They share a context, not a different motion algorithm.

For EVA-02, we took on a project totaling **25 h 21 min of printing**. During this campaign, we successfully printed complex PETG components for **more than seven hours with AURA and Pressure Advance enabled**, using K values between 0.080 and 0.096. We adjusted our settings from job to job; the total project time is not a single uninterrupted AURA test. On **14 December 2026**, we finally put the completed model together.

![EVA supported arm and hand on the build plate](images/aura/eva-arms-bed.jpg)

![Supported EVA components during printing](images/aura/eva-body-printing.jpg)

*Original 10 December photographs. The fingers, curved shapes, supports and separate islands present practical transitions among extrusion, travel and retraction.*

![Finished red EVA arm component](images/aura/eva-arm-finished.jpg)

![Supported EVA component](images/aura/eva-supported-component.jpg)

Unlike a calibration line, these multi-part shapes require frequent changes in extrusion rate and movement between islands. Printing the arms, hands and body gave us the opportunity to exercise AURA on the kind of complex geometry we actually wanted to print.

![EVA body during printing](images/aura/eva-body-midprint.jpg)

![EVA body after printing](images/aura/eva-body-finished.jpg)

![Runtime display snapshot during the EVA body print](images/aura/eva-body-lcd-progress.jpg)

During one of the body prints, we captured the screen at 90% (763/899 layers): PETG, 0.120 mm layer height, 90% speed override, 100% flow, nozzle 225/227 °C and bed 55/55 °C. In another job during the EVA campaign, we queried AURA and got:

```text
AURA enabled=1 FT=1 PA=1 K=0.082000 Smooth_s=0.040 Mode=1
```

At that point, we were printing with FT and PA enabled, K0.082 and a 40 ms smoothing window.

![EVA-02 project time and AURA printing milestone](images/aura/eva-campaign-scope.svg)

*Our full EVA-02 project and the milestone of more than seven hours of successful PETG printing with AURA and PA.*

The final assembled model is shown in the [closing gallery](#eva-02-the-finished-model).

Golden and EVA answer complementary questions. With Golden, we established a long-print reference and checked the diagnostic counters. With EVA, we brought the same engineering work into everyday, complex PETG printing. We also tested PA Lines, pause/resume and M600 with compensation in the Pure/EVA01/RC4 lineage.

## V. What does quality mean?

Successful physical printing is essential, but it is not the only validation a firmware implementation needs. The next build should preserve the behavior of the successful build. The implementation also has to behave at motion boundaries — a cancellation, an empty queue, a direction reversal, a parameter change and the beginning of a subsequent job.

### Golden Replay: make success reproducible

The frozen reference is `aura-v2.2-golden`, source identity `36adf519c0f775a20d8ef31c9136c8f3d4ca9e31`. The preserved original C13 experimental BIN SHA256 is:

```text
24b650c6b3172453e06846e3ac43b462dc1f5996b7b7fc673fdf64beeefa9314
```

The original binary was rebuilt byte-for-byte. Debug/source paths caused a difference in the ELF, which is why both artifacts were preserved. [Golden identity and build record](images/aura/source/GOLDEN_ID.txt).

The native replay extracts the actual Marlin planner, trajectory producer, shapers, pressure history, reversal hold, event ring and ISR/executor paths. Twelve generated mode/K inputs and nine historical toolpaths formed **21 equivalence cases**. Exact serialized frame, block, reversal and progress traces and recorded statistics were compared against the frozen reference. Later integration retained four focused reference cases: K0, K0.04, original BagClip and PA Pattern.

We deliberately distinguish exact trace equality from a claim of identical physical motion on a printer. The native environment models the timing, GPIO and parts of ingestion/peripherals. It cannot recreate motor response, material pressure or real electrical interrupt latency. The value of the test is that it detects a change in the actual software trajectory and execution contract.

The preserved native test interface, with the pinned Golden sources and fixtures locally available, is:

```bash
python3 test/aura/prepare.py
AURA_GOLDEN_NATIVE_ROOT=/path/to/verified-golden-native-source \
  python3 test/aura/equivalence.py --case mode1-K0.00 \
  --case mode1-K0.04 --case original-bagclip --case pa-pattern
```

The [fixture notice](images/aura/fixtures/NOTICE.txt) distinguishes synthetic native test inputs from printable jobs and third-party toolpaths. The command requires the matching source/evidence checkout; it is not a standalone download or flashing command.

The figures also carry their own reproducibility path: [source trajectory data](images/aura/data/trajectory.csv), [model metadata](images/aura/data/model.json), and [figure generator](images/aura/reproduce/figures.py). The independent numerical reconstruction of the archived filter output agreed within approximately 9.9e-8 mm (check tolerance 2e-6 mm). That check is distinct from exact Golden replay trace equality.

### Validation at several levels

| Exercise | Recorded evidence | Remaining boundary |
| --- | --- | --- |
| Conventional extrusion | Physical 100 mm V1 calibration; native executor | E calibration remains machine-specific |
| Positive-K lead and triangular smoothing | Physical patterns and prints; mathematical/native tests | Not proof of all material/K combinations |
| PA Pattern / PA Lines | Physical passes in the documented lineage | Separate calibration geometries |
| Original BagClip | Physical Golden with K0.02; native replay | Earlier failure records preserved |
| Retractions and reversals | Physical print coverage and actual executor/consumer tests | No target electrical waveform qualification |
| Homing and manual extrusion | Physical passes and existing lifecycle integration | Board-dependent |
| M600 with PA | Physical pass in RC4 lineage and SD reference | Not every build/material combination |
| Pause/resume and cancellation | Physical host lifecycle passes; native regression | Per-variant physical coverage differs |
| Final drainage and subsequent jobs | Final Golden state and native races/reset/restart | Not an emergency electrical-stop timing test |
| PLA | Golden 6 h 42 min print | No general statistical reliability estimate |
| PETG | PA/functional prints and EVA component use | Per-job settings can differ |
| Standalone SD | Physical identified C13 integration reference, K0.082/T40 ms, SD/PA Pattern/M600/pause-resume | Dedicated long-duration SD and cancel/restart trials not recorded for that reference |
| TPU | Reduced Lace and Low Poly Cat completed | Other feeding failures, including a historical K0 case, remain unresolved |
| C14 / C13 combined | Separate non-AURA build work | No validated AURA port or eligible combined recipe |

The RC4 engineering controls add complementary scale:

| Control | Result |
| --- | ---: |
| Logical E events exercised in native RC4 consumer tests | 10,810,669 |
| Modeled ISR calls | 26,902,267 |
| Native UART lifecycle regression executions | 500 |
| ARM build controls | 13 |
| Physical hardware modifications required on the validated C13 extrusion configuration | 0 |

The 13 builds comprise twelve OFF/ON/diagnostic variant controls plus one Pure FT-compiled-out control. The 500 UART executions exercise modeled lifecycle conditions; they are not 500 hardware power cycles. The [native consumer record](images/aura/source/RC4_CONSUMER_LOG.txt), [RC4 physical account](images/aura/source/rc4-physical-record.txt) and [subsequent physical record](images/aura/source/PHASE1_PHYSICAL.txt) preserve the different validation scopes.

## VI. Production integration, memory and portability

### Memory engineering: an implementation must fit responsibly

C13 cannot be treated as an unlimited development platform. The configured environment accounts for 512 KiB Flash and 64 KiB RAM, with a bootloader region of 0x7000. The project additionally enforces a conservative configuration gate of **241,172 Flash bytes and 26,214 static RAM bytes**, distinct from linker capacity. Flash accounting is .text + .rodata + .data; static RAM is .data + .bss. Neither measures runtime stack high-water by itself.

Early RC4 AURA-on Pure used 235,344 Flash and 19,304 static RAM bytes. The early SD preview used 249,376 and 24,024 respectively, beyond the project Flash gate. We optimized shared functionality and profile configuration, then measured the final recipes rather than relying on a predicted sum of feature costs.

![Measured final C13 memory comparison](images/aura/memory.svg)

| Measured build recipe | Flash (bytes) | Static RAM (bytes) | Gate result |
| --- | ---: | ---: | --- |
| Pure Production OFF (matched) | 208,676 | 17,536 | Pass |
| Pure Production ON (matched) | 217,572 | 18,732 | Pass |
| EVA01 Production ON (matched) | 217,564 | 18,732 | Pass |
| SD Production OFF | 229,428 | 22,464 | Pass |
| SD Production ON | 238,308 | 23,660 | Pass |
| SD Diagnostic ON | 242,048 | 24,024 | Reject: +876 Flash |
| C13 Combined default, AURA OFF | 252,260 | 28,284 | Reject: both |

The matched Pure recipe gives an AURA cost of **+8,896 bytes Flash and +1,196 bytes static RAM**; the SD ON/OFF comparison is +8,880/+1,196. For SD Production ON, the remaining margin to the project gate is 2,864 Flash and 2,554 static RAM bytes. The Pure workflow checkbox defaults with AURA enabled produce 222,296/18,752 bytes, distinct from the stripped matched recipe.

These numbers belong to the exact measured configurations; optional feature costs can overlap. The gate applies both in GitHub Actions and direct PlatformIO builds. A recipe that exceeds it is rejected rather than silently changing feature selections or being presented as passing because the linker happens to accept it. The [memory data](images/aura/data/memory.csv) provides the configuration-specific reference.

### Firmware variants

AURA is optional and off by default. The following table shows which firmware variants support it and where we have validated it.

| Branch | Board and use | AURA |
| --- | --- | --- |
| `c13_sd` | C13, standalone SD | Optional; Production recipe fits; identified SD physical reference |
| `c13_pure_octoprint` | C13, host only | Optional; validated C13 lineage |
| `c13_octorpint_cleanu_eva01` | C13, host only, EVA01 | Optional; RC4-lineage physical use; same engine |
| `c13_octoprint` | C13, combined host + SD | Unsupported with the current memory-constrained recipe |
| `c14_sd` | C14, SD | AURA unavailable |
| `c14_octoprint` | C14, combined host + SD | AURA unavailable |
| `c14_pure_octoprint` | C14, host only | AURA unavailable |

### Why C14 remains a separate problem

C14 is not a forgotten edition of C13. The STM32F401RE-targeted firmware has its own board mapping, HAL, timer and memory policy. The AURA C13 cycle-clock/GPIO adapter, supported driver assumptions and timer/execution validation were developed against the C13 environment. Compiling a C14 binary or copying C13 settings would not validate those contracts.

A C14 port needs its own hardware verification, STEP/DIR timing adapter, review of timer representability and interrupt behavior, driver classification, dependency checks, Golden replay, target builds and physical printing/lifecycle tests. We have not established that complete chain on a dedicated C14 validation board. Consequently C14 remains without AURA in all three variants — **not because it has been proven impossible, but because a qualified port has not yet been demonstrated**. Existing non-AURA C14 firmware is a separate distribution.

The same distinction applies to other Marlin platforms: portability is an engineering task, not a claim inherited from a source-level compile.

### Interfaces and maintenance

The public source selector is `AURA` in the advanced configuration. Optional `AURA_DIAGNOSTICS` is separate and depends on AURA. The policy derives the required FT support, configures E standalone and rejects incompatible motion producers and unsupported board/HAL combinations. The retained transport dependency is TMCStepper 0.8.10 with the project-local transport patch; continuous TMC monitoring remains disabled in this configuration.

| Interface | Purpose |
| --- | --- |
| `M900 K...` | Set the shared advance coefficient; K has units of seconds in this model |
| `M900 K0` | Bypass lead and triangle; E executor remains |
| `M9002` | Lightweight AURA inclusion, FT/PA, K, Smooth Time and mode status |
| `M9002 T...` | Set full Smooth Time in seconds; 0.002–0.080, rounded to 2 ms increments |
| `M9002 S1` | Select the default centered mode |
| `M493 S1` / `M493 S0` | Enable/disable FT at runtime; not equivalent to removing compiled AURA |
| `M92 E...` | Ordinary measured extrusion calibration |

Smooth Time and mode are volatile and are not saved by M500. The historical diagnostics-only `M9002 S0` comparison mode and `R` reset option are not supported by Production. The [M900](images/aura/source/M900.txt), [M9002](images/aura/source/M9002.txt) and [configuration policy](images/aura/source/AURA_C13.txt) source excerpts describe the exact semantics.

AURA's compiled validation-machine E-steps default is 433.57. Existing EEPROM may still contain 715.12 or another historical calibration. Neither flashing the firmware nor enabling the feature measures the amount of filament moved. There is no automatic half/double conversion; users must verify their actual feed when changing stepping policy.

Matched ON/OFF builds with the same FT/features preserve the ordinary EEPROM layout, including calibration, mesh and Z-offset. Compiling FT out changed a historical Pure structure from 771 to 731 bytes despite retaining the V93 version string. A matching version alone is therefore insufficient to prove compatibility. Rollback must also account for the E calibration and the difference between UART and standalone driver settings.

Installation, everyday tuning and rollback instructions belong in the [project user guide](https://navaismo.github.io/Marlin_bugfix_2.1_E3V3SE/), not in the engineering derivation.

### Remaining engineering questions

The validated C13 work does not establish all undocumented MS35774 modes, restore E UART, identify every chip or solve all material-feeding problems. Dedicated electrical STEP/DIR captures, measured ISR worst-case latency and runtime stack high-water are still distinct evidence needs. In particular, the native timing tests cannot substitute for those measurements.

AURA provides a deliberate architecture for pressure compensation and E execution; the independent UART and scheduler corrections address additional firmware boundaries. We do not claim that every extrusion problem ever reported has one common mechanism, that a successful test guarantees all future jobs, or that C14 and combined host/SD builds inherit the C13 results.

## VII. Acknowledgements and conclusions

This work would not have taken its present form without the projects and people who helped us ask better questions.

- **[Marlin](https://github.com/MarlinFirmware/Marlin) and its developers** — for the planner, Fixed-Time Motion, Input Shaping, HAL and lifecycle architecture on which AURA is built.
- **[Kevin O'Connor](https://github.com/KevinOConnor) and the [Klipper contributors](https://github.com/Klipper3d/klipper)** — for the pressure-compensation model, centered triangular integration and electrical step-execution principles that provided the reference for our sampled, in-firmware adaptation. AURA retains Marlin's execution architecture rather than reproducing Klipper's host solver.
- **[David Buezas (@dbuezas)](https://github.com/dbuezas) and [Scott Lahteine (@thinkyhead)](https://github.com/thinkyhead)** — for the upstream FT direction-hold work in [Marlin PR #28257](https://github.com/MarlinFirmware/Marlin/pull/28257). That contribution is independent of our later STEP scheduler and UART/TIM7 corrections.
- **[HorochovPL](https://forum.creality.com/t/ender-3-v3-se-config-settings-to-roll-our-own-firmware-please/6333/53)** — for sharing board and pin-mapping research that helped establish the physical context for Project R89.
- **[@mvelec](https://github.com/mvelec)** — for identifying the relationship between the near-doubled E-steps, `EDGE_STEPPING` and the absence of E UART, explaining the possible edge interpretation and timing discrepancy, and reporting the results of conventional-edge operation in [issue #90](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/90).
- **[@egormanga](https://github.com/egormanga)** — for proposing the targeted extruder-only edge policy in the same discussion.
- **[Eduard Sukharev (@eduard-sukharev)](https://github.com/eduard-sukharev)** — for questioning the extrusion calibration in #18, contributing reproducible failure reports and providing the original BagClip regression in #23. An ordinary G-code file became one of the most important tests of our implementation.
- **[@laidix](https://github.com/laidix), [@chambersryan](https://github.com/chambersryan), [@kerryland](https://github.com/kerryland), [@wiznutaggie](https://github.com/wiznutaggie) and the other users who shared their failures, test files, observations and firmware results** — for showing that the community needed more than a workaround and for helping narrow the circumstances in which extrusion failed.
- **The contributors and users of the Ender-3 V3 SE fork** — for sustaining the project, questioning assumptions and reporting reproducible results.

The original [Klipper source reference](https://github.com/Klipper3d/klipper/blob/bfa207399193e5c72bed284e351177eff3b8961c/klippy/chelper/kin_extruder.c) is pinned for reproducibility. The original source copyright notices and [GPLv3 terms](images/aura/source/GPL-3.0.txt) remain with the implementation. Attribution is part of the engineering record, as is distinguishing the work derived from other projects, our own adaptations and hypotheses that remain unverified.

### Conclusion

A successful print is not, by itself, sufficient evidence of a reliable firmware implementation.

Quality requires repeatable behavior, predictable motion, safe lifecycle transitions, hardware compatibility, maintainable source code and a consistent user experience.

Project R89 began with an unusual E-steps value, a missing connection and reports of a printer that could simply stop extruding. Comparing the same machine under Klipper led us to question the pressure trajectory and the exact ownership of every logical step. The unsuccessful experiments forced us to follow that trajectory all the way through a scheduler defect and into the final electrical-edge state.

The most satisfying result was being able to return to the original BagClip problem and then print an ordinary fruit basket for almost seven hours, with pressure compensation active, on our original motherboard. The EVA campaign brought that engineering result into everyday printing. After weeks of investigation, failed experiments, corrections and physical validation, it is particularly rewarding to see that story end not with another calibration pattern, but with a finished model.

AURA was developed with these principles in mind — not simply to make Pressure Advance work, but to make extrusion a dependable part of the Ender-3 V3 SE printing experience.

### EVA-02: the finished model

**14 December 2026 — EVA-02, fully assembled.** After weeks of research, testing and printing, we finally have something tangible to celebrate. This is how we wanted to close Project R89.

| Front view | Three-quarter view |
| :---: | :---: |
| ![Completed EVA-02, full frontal view](images/aura/eva-final/eva02-front.png) | ![Completed EVA-02, alternate front three-quarter view](images/aura/eva-final/eva02-three-quarter.png) |
| **Rear view** | **Opposite three-quarter view** |
| ![Completed EVA-02 from behind](images/aura/eva-final/eva02-rear.png) | ![Completed EVA-02, opposite three-quarter view](images/aura/eva-final/eva02-opposite.png) |

*EVA-02, finally assembled on 14 December 2026. From our first extrusion tests to this finished model — what a journey!*


---

*Technical references: [The UART Problem](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/The-UART-problem) · [Klipper pressure implementation](https://github.com/Klipper3d/klipper/blob/bfa207399193e5c72bed284e351177eff3b8961c/klippy/chelper/kin_extruder.c) · [TMC2208 datasheet Rev. 1.14](https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2202_tmc2208_tmc2224_datasheet_rev1.14.pdf) · [Asset provenance](images/aura/asset-provenance.json). The accompanying source excerpts, figures and machine-readable data use their original evidence identities; native and electrical observations are not interchangeable.*
