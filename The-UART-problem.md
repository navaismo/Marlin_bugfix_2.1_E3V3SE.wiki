## A journey into the Ender-3 V3 SE stepper drivers

---

> What started as an extrusion problem became a journey
> through firmware internals, software UART implementations,
> interrupt timing, undocumented silicon and the assumptions
> inherited from the original Creality firmware.

This article documents our investigation into the stepper
driver communication problems encountered while migrating
the Ender-3 V3 SE to modern Marlin 2.1.x.

It is not simply a description of a firmware fix.

It is a record of how we investigated the problem, challenged
our original assumptions, recovered communication with the
stepper drivers and eventually discovered that the hardware
deserved an investigation of its own.

Throughout this article, we distinguish between:

- **Confirmed:** supported by experimental or physical evidence.
- **Observed:** behavior recorded during a specific experiment.
- **Hypothesis:** a possible explanation requiring validation.
- **Simulated:** results obtained outside the physical MCU.
- **Pending:** experiments that have not yet been performed.

---

**Research source code:** [c13_tmc_debug][researchbranch] · [Reference revision `59bb710`][researchcommit]

> Experimental research firmware, not a stable production release.

> **Integration note — 2026-12-11:** this article preserves the original experiments and their measured, reported, calculated and simulated evidence classes. The accepted local C13 integration candidates now retain the compatible UART transport and its separate TIM7 lifecycle correction. This is not a new release announcement, C14 UART validation or proof that UART/silicon caused every extrusion failure. The later motion-scheduler timer-width correction concerns a different execution path; it must not be conflated with TIM7 shutdown.


## Table of contents

- [1. The extrusion problem](#1-the-extrusion-problem)
- [2. The E-steps mystery](#2-the-e-steps-mystery)
- [3. Understanding EDGE_STEPPING](#3-understanding-edge_stepping)
- [4. The community's previous discoveries](#4-the-communitys-previous-discoveries)
- [5. The missing UART connection](#5-the-missing-uart-connection)
- [6. The TMC2208 assumption](#6-the-tmc2208-assumption)
- [7. Discovering the MS35774](#7-discovering-the-ms35774)
- [8. Understanding the communication architecture](#8-understanding-the-communication-architecture)
- [9. Losing communication in Marlin 2.1.x](#9-losing-communication-in-marlin-21x)
- [10. Establishing a factory baseline](#10-establishing-a-factory-baseline)
- [11. Investigating the software UART](#11-investigating-the-software-uart)
- [12. Understanding UART timing](#12-understanding-uart-timing)
- [13. The TIM3 and TIM7 experiments](#13-the-tim3-and-tim7-experiments)
- [14. Reconstructing Creality's communication behavior](#14-reconstructing-crealitys-communication-behavior)
- [15. Restoring UART communication](#15-restoring-uart-communication)
- [16. Optimizing the TIM7 lifecycle](#16-optimizing-the-tim7-lifecycle)
- [17. Looking beyond M122](#17-looking-beyond-m122)
- [18. Investigating individual registers](#18-investigating-individual-registers)
- [19. Proving that register writes are accepted](#19-proving-that-register-writes-are-accepted)
- [20. The chopper mode problem](#20-the-chopper-mode-problem)
- [21. The hybrid threshold problem](#21-the-hybrid-threshold-problem)
- [22. Software state versus hardware state](#22-software-state-versus-hardware-state)
- [23. Physical motherboard inspection](#23-physical-motherboard-inspection)
- [24. The RP4 potentiometer](#24-the-rp4-potentiometer)
- [25. Project R89](#25-project-r89)
- [27. Could we develop MSStepper?](#27-could-we-develop-msstepper)
- [28. Next steps](#28-next-steps)
- [29. Current research status](#29-current-research-status)
- [30. Conclusion](#30-conclusion)
- [References](#references)
- [Acknowledgements](#acknowledgements)

---

# Part I - The problem

## 1. The extrusion problem

During the development of our Marlin 2.1.x firmware,
several users began reporting unexpected extrusion behavior.

Some printers exhibited general under-extrusion.

Others would print normally for several layers before
the extruder suddenly stopped moving, while the rest
of the printer continued executing the print job.

These reports were particularly interesting because
some of the affected G-code files worked correctly
with previous firmware versions.

### Community reports

| Issue | Description |
|---|---|
| [#11][issue11] | General under-extrusion |
| [#18][issue18] | Unexpected default extruder steps/mm |
| [#21][issue21] | Extruder stops during a print |
| [#23][issue23] | Extruder stops while motion continues |
| [#43][issue43] | Extruder squeals and becomes unresponsive |
| [#90][issue90] | Possible relationship with EDGE_STEPPING |

Initially, the investigation included several possible causes:

- Linear Advance.
- Changes in the motion planner.
- Fixed-Time Motion.
- Extruder acceleration.
- Stepper driver configuration.
- Incorrect E-steps.
- Filament resistance and mechanical limitations.
- Stepper motor current.
- Differences between firmware generations.

The difficulty was that these symptoms could originate
from different layers of the system.

```mermaid
flowchart TD
    A[Extrusion failure] --> B[Mechanical system]
    A --> C[Motion planner]
    A --> D[STEP generation]
    A --> E[Driver configuration]
    A --> F[Electrical system]

    B --> G[Filament resistance]
    C --> H[Linear Advance / FTM]
    D --> I[STEP timing and edges]
    E --> J[UART and registers]
    F --> K[Current and motor torque]
```

The purpose of the UART investigation was not to assume
that every extrusion issue had the same root cause.

Instead, we wanted to eliminate uncertainty surrounding
the communication and configuration of the stepper drivers.

---

## 2. The E-steps mystery

One of the earliest indications that something unusual
was happening appeared in the extruder calibration.

Creality's original firmware used:

```cpp
#define DEFAULT_AXIS_STEPS_PER_UNIT \
  { 80, 80, 400, 424.9 }
```

During our Marlin 2.1.x development, the extruder
calibration on our reference printer became:

```gcode
M92 E715.12
```

This represented an increase of approximately 68.3%.

The extruder's mechanical transmission had not been
intentionally modified to account for such a difference.

That immediately raised several questions.

Why would the same mechanical system require a
significantly different number of steps?

Was the driver operating at a different microstep
resolution?

Was Marlin generating a different type of STEP signal?

Was the extruder driver receiving the configuration
that Marlin believed it was receiving?

![Extruder calibration comparison](images/uart/esteps-comparison.svg)



*Figure 1. Comparison between the original calibration,
our measured calibration and the theoretical double-edge
compensation.*

| Configuration | E-steps/mm |
|---|---:|
| Creality stock | 424.90 |
| Our Marlin 2.1.x calibration | 715.12 |
| Theoretical double-edge compensation | 849.80 |

The theoretical value is not a measured calibration.

The difference between 715.12 and 849.80 also prevents
us from attributing the entire discrepancy to a simple
factor-of-two explanation without further measurements.

---

## 3. Understanding EDGE_STEPPING

Issue [#90][issue90] introduced an important observation
regarding the differences between Creality's original
firmware and modern Marlin.

The original firmware contained the option:

```cpp
SQUARE_WAVE_STEPPING
```

Modern Marlin uses:

```cpp
EDGE_STEPPING
```

The relevant distinction is how a STEP event is
represented electrically.

### 3.1 Conventional stepping

A conventional STEP signal uses a complete pulse
for each requested step.

```text
STEP

      ┌───┐       ┌───┐       ┌───┐
      │   │       │   │       │   │
──────┘   └───────┘   └───────┘   └────

      ↑           ↑           ↑
    Step 1      Step 2      Step 3
```

A rising-edge receiver recognizes three steps.

The falling edges return the signal to its original
state but do not represent additional movement.

### 3.2 Dual-edge stepping

When both transitions are interpreted as valid steps,
the waveform can be represented differently.

```text
STEP

      ┌───────────┐           ┌───────────┐
      │           │           │           │
──────┘           └───────────┘           └────

      ↑           ↓           ↑           ↓
    Step 1      Step 2      Step 3      Step 4
```

A compatible dual-edge receiver recognizes four steps.

A rising-edge-only receiver recognizes two.

### 3.3 The potential mismatch

If the firmware assumes that the driver recognizes
both edges, but the driver only recognizes one,
the commanded movement and actual movement can differ.

```text
Firmware STEP events:        4
Dual-edge driver movement:   4
Single-edge driver movement: 2
```

Under those specific conditions:

```text
Actual movement = Requested movement / 2
```

And the theoretical E-steps compensation becomes:

```text
424.9 × 2 = 849.8 steps/mm
```

![STEP edge comparison](images/uart/step-comparison-standard.svg)



*Figure 2. Native Standard Motion pulse comparison, not a physical capture.*

![Native FT Motion pulse comparison](images/uart/step-comparison-ft.svg)



![Native step event counts](images/uart/F06-step-event-counts.svg)



For 192 logical events, the archived Standard and FT simulations emit 192 transitions (96 rising edges) in the UART/DEDGE case, versus 384 transitions (192 rising edges) in the standalone candidate. Actual driver edge interpretation remains unverified.

### 3.4 Why UART matters

A configurable stepper driver may require a register
write to enable dual-edge stepping.

If the firmware cannot communicate with that driver,
it cannot necessarily establish the expected stepping
configuration.

This becomes especially important when one driver
operates differently from the other three.

The actual EDGE_STEPPING behavior of the MS35774
must be established experimentally.

---

# Part II - The hardware assumptions

## 4. The community's previous discoveries

Our investigation did not begin from scratch.

On July 6, 2024, community member HorochovPL published
a reverse-engineered pin mapping of the Ender-3 V3 SE
motherboard.

The investigation used physical hardware inspection,
continuity measurements and a programming interface
to identify motherboard connections.

Original discussion:

[Ender-3 V3 SE configuration and motherboard
reverse engineering][horochov]

One of the most important discoveries was the
identification of the UART connections associated
with the stepper drivers.

| Axis | MCU connection |
|---|---|
| X | PB12 |
| Y | PB13 |
| Z | PB14 |
| E | PB15 |

The extruder connection included an unpopulated
component identified as R89.

This observation would eventually become the basis
for our own hardware research initiative.

### 4.1 Previous Marlin investigations

Previous community investigations involving Marlin
also helped establish the relationship between
driver communication, configuration and step generation.

These contributions are important because they
demonstrate that a firmware configuration alone
cannot establish the actual operating mode of
a physical stepper driver.

[Marlin issue #28248](https://github.com/MarlinFirmware/Marlin/issues/28248), opened by `yrabbit`, led to work by David Buezas (`dbuezas`) and Scott Lahteine (`thinkyhead`). [PR #28257](https://github.com/MarlinFirmware/Marlin/pull/28257) introduced FT direction-change hold behavior. The [FT extrusion simulator](https://dbuezas.github.io/ftmotion-extrusion-simulator/) and [discussion of electrical setup versus longer hold](https://github.com/MarlinFirmware/Marlin/issues/28248#issuecomment-3708199915) help explain the timing issue. This is distinct from our UART transport recovery.

---

## 5. The missing UART connection

The reported motherboard topology suggested that
the extruder driver was electrically different
from the X, Y and Z drivers.

```mermaid
flowchart LR
    MCU[GD32F303RET6]

    MCU -->|PB12| RX[UART resistor]
    MCU -->|PB13| RY[UART resistor]
    MCU -->|PB14| RZ[UART resistor]
    MCU -.->|PB15| RE[R89 not populated]

    RX --> X[X driver]
    RY --> Y[Y driver]
    RZ --> Z[Z driver]
    RE -.-> E[Extruder driver]

    style RE stroke:#d9534f,stroke-dasharray:5 5
```

*Figure 3. Conceptual UART topology based on the
community pin mapping. The E connection requires
independent electrical verification.*

This raised an important possibility:

The extruder might be operating in standalone mode,
while the other drivers receive digital configuration
through their UART connections.

If this is correct, the firmware could be attempting
to configure a driver that is physically unable to
receive those commands.

That possibility would become particularly relevant
during the investigation of:

- Motor current.
- Microstep configuration.
- Dual-edge stepping.
- Chopper mode.
- Driver diagnostics.
- Extruder reliability.

---

## 6. The TMC2208 assumption

The original Creality firmware declares the stepper
drivers using the following configuration:

```cpp
#define X_DRIVER_TYPE  TMC2208
#define Y_DRIVER_TYPE  TMC2208
#define Z_DRIVER_TYPE  TMC2208
#define E0_DRIVER_TYPE TMC2208
```

Source:

[Creality official Ender-3 V3 SE firmware][creality]

This naturally led us to use the existing Marlin
Trinamic driver infrastructure.

The software architecture could be represented as:

```mermaid
flowchart TD
    A[Marlin G-code commands]
    A --> B[Marlin TMC utilities]
    B --> C[TMCStepper]
    C --> D[SoftwareSerial]
    D --> E[MCU GPIO]
    E --> F[Physical stepper driver]
```

The entire stack assumes that the physical device
implements the expected communication protocol
and register behavior.

However, these are different statements:

```text
The firmware declares a TMC2208.
```

```text
The installed semiconductor is a TMC2208.
```

```text
The installed semiconductor behaves exactly
like a TMC2208.
```

The first statement does not prove the other two.

At the beginning of the investigation, this distinction
was not sufficiently visible in our firmware diagnostics.

---

## 7. Discovering the MS35774

Eventually, we decided to inspect the physical
motherboard rather than continue relying exclusively
on firmware declarations.

The reference motherboard was identified as:

```text
CR4NS200320C13
```

The installed microcontroller was identified as:

```text
GD32F303RET6
```

![Original motherboard](images/uart/c13-overview.jpg)



*Figure 4. Original CR4NS200320C13 motherboard.*

![Motherboard rear](images/uart/c13-rear.jpg)



*Figure 5. Rear side of the motherboard and available
test points.*

After removing a stepper driver heatsink, the
semiconductor marking revealed:

```text
MS35774
```

![MS35774 package](images/uart/ms35774-marking.jpg)


*Figure 6. Physical identification of the MS35774.*

This device is manufactured by RuiMeng. See the [manufacturer product page](https://www.relmon.com/en/products/driver/stepper-motor-driver-universal/7683). The available MS35774/MS35774A documentation does not establish a complete UART register contract.


The discovery changed the direction of the investigation.

We were no longer investigating only a Trinamic
communication problem.

We were investigating a device whose behavior was
being interpreted through a Trinamic software model.

### 7.1 What this discovery establishes

- At least one MS35774 is physically installed on
  the inspected motherboard.
- The firmware identifies its driver implementation
  as TMC2208.
- The software declaration does not identify the
  physical semiconductor.

### 7.2 What this discovery does not establish

- That every driver on the motherboard is an MS35774.
- That every C13 motherboard uses identical components.
- That C14 motherboards use the same driver.
- That the MS35774 is completely compatible with
  the TMC2208.
- That every TMC2208 register exists on the MS35774.
- That every TMC2208 operating mode is implemented.

The physical identity of each driver and each board
revision must be documented independently.

---

## 8. Understanding the communication architecture

The investigation now required us to separate
three different layers.

### Layer 1: Electrical transport

This includes:

- GPIO configuration.
- Voltage levels.
- Single-wire communication.
- UART timing.
- Signal direction.
- TX/RX turnaround.
- Interrupt scheduling.

### Layer 2: Communication protocol

This includes:

- Synchronization bytes.
- Device addressing.
- Register addresses.
- Read and write datagrams.
- Response format.
- CRC validation.

### Layer 3: Semiconductor behavior

This includes:

- Register meaning.
- Supported configuration bits.
- Current regulation.
- Chopper operation.
- Microstepping.
- Status reporting.
- Fault detection.

```mermaid
flowchart TD
    A[Marlin motion and configuration]
    A --> B[Driver software model]
    B --> C[Register protocol]
    C --> D[UART transport]
    D --> E[Physical semiconductor]
    E --> F[Motor behavior]

    B -.-> G[Software interpretation]
    E -.-> H[Actual hardware capabilities]
```

A successful UART transaction proves that some
communication is possible.

It does not prove that every register is implemented
or that the device responds physically as expected.

This distinction became one of the central principles
of the investigation.

---

# Part III - Recovering UART

## 9. Losing communication in Marlin 2.1.x

During testing of the modern firmware, the driver
diagnostic command:

```gcode
M122
```

reported failures on all four axes.

The relevant output was:

```text
Testing X connection... Error: All LOW
Testing Y connection... Error: All LOW
Testing Z connection... Error: All LOW
Testing E connection... Error: All LOW
```

This result was especially concerning because the
printer could still execute movements.

The motor drivers were clearly capable of receiving
STEP and DIR signals.

However, the configuration and diagnostic channel
was not functioning correctly.

```mermaid
flowchart LR
    A[Marlin] -->|STEP / DIR| B[Driver]
    A -.->|UART failure| B
    B --> C[Motor movement]
```

The motion path and the configuration path are
not the same thing.

A printer can move even when the firmware cannot
communicate with its stepper drivers.

---

## 10. Establishing a factory baseline

Before modifying additional firmware components,
we needed to establish whether the original
Creality firmware could communicate with the
same physical hardware.

The reference firmware was Creality version 1.0.7.

The comparison produced the following result:

| Axis | Creality 1.0.7 | Affected Marlin 2.1.x |
|---|---|---|
| X | OK | All LOW |
| Y | OK | All LOW |
| Z | OK | All LOW |
| E | All LOW | All LOW |

![UART connectivity comparison](images/uart/uart-connectivity.svg)


*Figure 7. Communication results across firmware
implementations on the reference motherboard.*

This was a decisive observation.

The same physical motherboard could communicate
with the X, Y and Z drivers when using the
original firmware.

Therefore, a complete hardware communication
failure was not a sufficient explanation.

The investigation needed to focus on what had
changed in the firmware communication path.

The extruder remained a separate case because
it failed in both firmware implementations.

---

## 11. Investigating the software UART

The original Creality firmware and the modern
Marlin firmware use software-based serial
communication for the stepper drivers.

Unlike a dedicated hardware UART peripheral,
a software UART must coordinate GPIO transitions
and sampling through software timing.

The implementation must correctly manage:

1. Transmission timing.
2. Reception timing.
3. Start-bit detection.
4. Sampling positions.
5. Stop-bit handling.
6. Interrupt latency.
7. GPIO direction switching.
8. Listener activation.
9. Transaction completion.
10. Timeout behavior.

An error in any of these operations can prevent
communication even when the nominal baud rate
appears correct.

| Layer | Creality reference | Modern reference | Corrected C13 |
|---|---|---|---|
| Serial | Libmaple SoftwareSerialM 1.0.0 | STM32duino 2.6.0 | Dedicated compatible backend |
| TMCStepper | 0.7.3 | 0.8.10 | 0.8.10 with scoped patch |
| Timer cycles/tick at 72 MHz | 1225 | 1250 | 1225 |

The port preserves the modern framework rather than globally downgrading TMCStepper.

### 11.1 Why single-wire communication is sensitive

The MCU and the driver share the communication line.

The MCU must finish transmitting its request and
release the line in time for the driver to respond.

```text
Time ───────────────────────────────────────>

MCU TX:     [ Request frame ]
                             \
                              Release line

Driver TX:                       [ Response frame ]

MCU RX:                    [ Listening ........... ]
```

If the MCU switches to reception too late,
the beginning of the response may be lost.

If the line is released incorrectly, the response
may be corrupted.

If sampling occurs at the wrong time, the received
bytes may fail CRC validation.


---

## 12. Understanding UART timing

The nominal communication rate used during
the investigation was:

```text
19,200 baud
```

The theoretical bit duration is:

```text
1 / 19200 = 52.083333 microseconds
```

For an implementation using three timer ticks
per bit:

```text
52.083333 / 3 = 17.361111 microseconds
```

The Creality-compatible implementation used a
timer interval of approximately:

```text
17.014 microseconds
```

Assuming three timer ticks per bit:

```text
17.014 × 3 = 51.042 microseconds
```

The corresponding calculated rate is:

```text
1,000,000 / 51.042 = approximately 19,592 baud
```

### Timing comparison

| Parameter | Nominal | Compatible implementation |
|---|---:|---:|
| Timer interval | 17.361 us | 17.014 us |
| Bit duration | 52.083 us | 51.042 us |
| Calculated baud rate | 19200 | 19592 |
| Baud deviation | Reference | Approximately +2.04% |

![UART timing comparison](images/uart/F07-source-derived-uart-periods.svg)


*Figure 9. Calculated timing comparison. Physical
logic analyzer verification is pending.*

The important observation is not that a particular
baud rate is universally correct.

It is that reproducing the original timing and
communication sequence restored functionality
on our reference hardware.

### 12.1 Sampling positions

A simplified representation of three timing
intervals per UART bit is:

```text
One UART bit

|--------|--------|--------|
    T1       T2       T3

Total bit duration = 3 × timer interval
```

The actual sampling behavior depends on the
software UART state machine.

Interrupt latency, GPIO operations and the
transition between transmission and reception
must also be considered.

The timing values in this section are calculated
from the implementation and are not presented
as physical signal measurements.

---

## 13. The TIM3 and TIM7 experiments

The investigation included experiments with
different timer configurations.

Both TIM3 and TIM7 were evaluated in the
software UART communication path.

However, changing the timer alone did not
immediately restore reliable communication.

Earlier diagnostic experiments produced
results including:

```text
CRCerror = 1
```

With diagnostic read durations in the range of:

```text
31.2 - 31.9 milliseconds
```

This indicated that the investigation could
not be reduced to a simple timer selection.

The software UART behavior also needed to
be examined as a complete transaction.

```mermaid
flowchart TD
    A[UART failure]
    A --> B[Evaluate timer configuration]
    B --> C[Evaluate nominal baud rate]
    C --> D[CRC errors remain]
    D --> E[Compare original SoftwareSerial]
    E --> F[Investigate listener sequencing]
    E --> G[Investigate TX/RX turnaround]
    E --> H[Investigate timing and waits]
    F --> I[Creality-compatible transport]
    G --> I
    H --> I
```

These unsuccessful experiments were important.

They demonstrated that restoring communication
required more than selecting a different
hardware timer or inserting additional delays.

---

## 14. Reconstructing Creality's communication behavior

Instead of continuing to introduce arbitrary
timing adjustments, we investigated the original
Creality communication implementation.

The resulting experimental compatibility
path was introduced under:

```cpp
TMC_UART_CRE_COMPAT
```

The objective was to reproduce the relevant
behavior of the original transport while
preserving integration with modern Marlin.

The main areas of modification were:

| Area | Objective |
|---|---|
| Timer | Preserve compatible TIM7 operation |
| Listener | Restore Creality-compatible sequencing |
| Transmission | Reproduce the expected TX behavior |
| Reception | Restore the compatible RX sequence |
| Turnaround | Correctly coordinate the shared line |
| Timing | Reproduce the working timer interval |
| Delay | Remove an unnecessary 3 ms delay |
| Waits | Introduce bounded completion waits |

### 14.1 Why bounded waits matter

A communication implementation must account
for the possibility that a driver does not respond.

This is especially important on a motherboard
where one driver may not have a complete UART
connection.

An unbounded wait could cause a communication
failure to propagate into other firmware operations.

The compatibility implementation therefore
included bounded waiting behavior.

### 14.2 Transaction lifecycle

The intended transaction can be represented
conceptually as:

```mermaid
sequenceDiagram
    participant M as Marlin
    participant S as SoftwareSerial
    participant T as TIM7
    participant D as Driver

    M->>S: Request register access
    S->>T: Prepare timing
    S->>D: Transmit request
    S->>S: Switch to receive state
    D-->>S: Register response
    S->>S: Complete reception
    S-->>M: Return received data
    M->>M: Validate and interpret response
```

This diagram describes the conceptual flow.

The exact state transitions and code-level
implementation should be documented using
the corresponding source revision.

### Source changes

The accepted local integration history records the UART transport separately at `c472be614adb04267264dcb07858e6aab6e84080` and the TIM7 lifecycle correction at `ebd57ed4b3801d8e65760b3239ecddeeeae6dd24`. These identify source changes in the local candidate lineage, not an assertion that a new distribution release was published. The original experiment preceded those commits and was identified by preserved source/dependency snapshots and patches rather than by a dedicated commit at that time.

The reproducible dependency adjustment is `buildroot/share/e3v3se/patches/TMCStepper-0.8.10-creality-uart.patch`; the backend is `Marlin/src/e3v3se/CrealityTMCSerial.*`. It preserves STM32duino 2.6.0 and TMCStepper 0.8.10 instead of downgrading the global framework. The independent original lifecycle patch and before/after ELF/MAP/native test evidence remain in the preserved research package.

The compatibility backend resets and refreshes the counter, clears pending update state, preloads HIGH, drives F1 push-pull at 50 MHz and releases to pull-up input. It preserves the prior interrupt mask and watchdog handling, with bounded waits and a 5 ms reply window. These changes were made together; no individual change has been isolated as the sole cause.

![Native UART comparison](images/uart/uart-comparison.svg)


*Archived native simulation, not a physical logic analyzer capture.*

See the [published research revision][researchcommit].

---

## 15. Restoring UART communication

The Creality-compatible transport restored
communication with the X, Y and Z drivers.

The experimental firmware identified itself as:

```text
Marlin v2.1.x ZelyonD_TMC
```

The resulting connection test was:

```text
Testing X connection... OK
Testing Y connection... OK
Testing Z connection... OK
Testing E connection... Error: All LOW
```

The diagnostic read also produced:

```text
CRCerror = 0
```

One reported IOIN value was:

```text
Decimal: 536871757
Hex:     0x2000034D
```

The diagnostic duration decreased to approximately:

```text
8.3 - 9.2 milliseconds
```

### 15.1 Before and after

| Metric | Earlier experiment | Compatible transport |
|---|---|---|
| X connection | Failed | OK |
| Y connection | Failed | OK |
| Z connection | Failed | OK |
| E connection | Failed | Failed |
| CRC | Error | Valid |
| Diagnostic duration | 31.2-31.9 ms | 8.3-9.2 ms |

![UART recovery results](images/uart/uart-recovery.svg)


*Figure 10. Communication recovery results.*

![Diagnostic latency comparison](images/uart/F01-reported-uart-read-times.svg)



*Figure 11. Four successful firmware-reported reads after recovery (8845, 8997, 8299 and 9182 µs); not a wire-level capture.*

Using the midpoint of the reported ranges:

```text
Earlier diagnostic:   31.55 ms
Corrected diagnostic:  8.75 ms
```

This corresponds to an approximate reduction
of 72.3% in diagnostic duration.

These are representative values derived from
reported ranges, not statistical averages from
a complete benchmark dataset.

### 15.2 What had been recovered

We had established that modern Marlin could
communicate with the X, Y and Z drivers on
the reference motherboard.

The communication result now matched the
connectivity pattern of the original
Creality firmware.

The extruder remained inaccessible.

However, restoring the UART transport did not
establish complete semiconductor compatibility.

---

# Part IV - Optimizing the implementation

## 16. Optimizing the TIM7 lifecycle

After recovering communication, we investigated
the cost of maintaining the software UART.

The timer interval was approximately:

```text
17.014 microseconds
```

A continuously running timer at this interval
can generate approximately:

```text
1,000,000 / 17.014

= 58,775 timer events per second
```

This raised an important question.

Why should the MCU continue servicing software
UART timer interrupts when no UART transaction
is taking place?

### 16.1 The continuous timer problem

A continuously active timer can generate
interrupts during idle periods.

```text
UART activity:

_________[ Transaction ]___________________

TIM7:

||||||||||||||||||||||||||||||||||||||||||||
```

Even when no useful communication is occurring,
the timer can continue requesting CPU attention.

This is particularly relevant in a firmware
that must also execute:

- Motion planning.
- Step generation.
- Fixed-Time Motion.
- Temperature regulation.
- Endstop handling.
- Display updates.
- Host communication.
- Other periodic tasks.

The existence of these interrupts does not
automatically prove that they caused printing
defects.

However, unnecessary interrupts represent
avoidable scheduling overhead.

### 16.2 Transaction-driven timing

The optimization changed the timer lifecycle
so that timing activity is associated with
active communication.

```text
UART activity:

_________[ Transaction ]___________________

TIM7:

_________|||||||||||||||___________________
```

![TIM7 lifecycle](images/uart/F02-tim7-lifecycle.svg)



*Figure 12. Archived native simulation at 72 MHz; TX traces overlay, and the proposal shuts down after the final guard. Not a physical capture.*

The objective was to preserve the recovered
UART behavior while eliminating unnecessary
idle interrupts.

### 16.3 State machine

```mermaid
stateDiagram-v2
    [*] --> Idle

    Idle --> Active: UART operation begins
    Active --> Active: Process timing events
    Active --> Complete: Transaction finishes
    Complete --> Idle: Stop timer
```

This is a conceptual representation of the
optimized lifecycle.

The exact implementation must be evaluated
against the corresponding source code and
terminal interrupt path.

### 16.4 Native simulation results

The reported native simulation compared
idle behavior during a 50 ms interval.

| Metric | Original | Optimized |
|---|---:|---:|
| Idle observation window | 50 ms | 50 ms |
| Idle interrupts | 2939 | 0 |

```text
Original:

2939 interrupts / 0.05 seconds

= 58,780 interrupts per second
```

The result is consistent with the expected
timer interval.

The archived suite records 500 passing executions (250 per variant). The 2939 residual ticks occur after write-only or read-then-write cases; startup and read-ending cases already stop in the baseline. The defect is therefore not universal idle activity.

![TIM7 idle interrupt benchmark](images/uart/F03-residual-timer-ticks.svg)



*Figure 13. Native simulation results for idle
timer interrupts.*

### 16.5 Firmware resource cost

The reported implementation comparison
produced the following changes:

| Resource | Reported change |
|---|---:|
| Flash | +40 bytes |
| Static RAM | 0 bytes |
| Terminal ISR transient stack | +48 bytes |

![Linked resource comparison](images/uart/F04-linked-resource-comparison.svg)



Archived linked Flash totals were 234280 and 234320 bytes; static RAM remained 18116 bytes.

The additional stack usage must be considered
separately from static RAM consumption.

The native simulation establishes the tested
timer lifecycle behavior in that environment.

It does not establish physical CPU utilization,
interrupt latency or print-quality improvements
on the actual microcontroller.

### 16.6 Why the optimization matters

The goal was not simply to make UART
communication faster.

It was to ensure that restoring communication
did not unnecessarily consume resources when
the communication subsystem was idle.

This is particularly valuable when integrating
modern motion features into resource-constrained
embedded firmware.

The frozen `C13_UART_TIM7_FIXED.bin` has SHA256 `d0aba740d3376ce192ef44d0dc32e6ae809d21bbc307de01a7f0fc1b6ab3592e`. Its archived baseline BIN is `3404b3f428061a3bff16913511327ea7455c81efb4d9bd0f41266fa506a46c93`. These file hashes identify historical firmware artifacts; their file lengths are not the linked Flash metric.

The original lifecycle patch is archived as `2026-12-01-TIM7-Lifecycle/candidate/patches/tim7-lifecycle.patch`. Its reported 500 native executions and section/stack comparison belong to those exact artifacts. No new oscilloscope trace, physical CPU-utilization measurement or universal print-quality result is supplied by that native evidence.

---

# Part V - Investigating the semiconductor

## 17. Looking beyond M122

After recovering communication, the existing
Marlin diagnostics became available again.

However, we now knew that the physical
motherboard contained an MS35774.

This introduced a new problem.

The diagnostic system was interpreting
the received data using the TMC2208 model.

A valid CRC establishes that the received
datagram passed the expected integrity check.

It does not establish that every returned
bit has the expected semiconductor meaning.

For example:

```text
Firmware reports: stealthChop enabled
```

This may originate from:

- A software configuration value.
- A cached register value.
- A hardware register read.
- An interpretation of a hardware status bit.

These are not equivalent forms of evidence.

We needed to establish where each reported
value originated.

---

## 18. Investigating individual registers

The investigation began separating
individual register operations from the
higher-level diagnostic presentation.

The experimental diagnostic extensions
included:

```gcode
M122 Q
M122 F
```

These are research commands associated
with our experimental firmware and should
not be assumed to exist in upstream Marlin.

Their purpose was to provide greater
visibility into the communication and
register behavior.

### 18.1 Reference register inventory

The following names and addresses belong
to the reference TMC2208 register model.

Their inclusion does not establish full
MS35774 equivalence.

| Address | Register | Reference purpose |
|---|---|---|
| 0x00 | GCONF | Global configuration |
| 0x01 | GSTAT | Global status |
| 0x02 | IFCNT | Interface write counter |
| 0x03 | SLAVECONF | Interface configuration |
| 0x04 | OTP_PROG | OTP programming |
| 0x05 | OTP_READ | OTP readback |
| 0x06 | IOIN | Input state and version |
| 0x07 | FACTORY_CONF | Factory configuration |
| 0x10 | IHOLD_IRUN | Motor current settings |
| 0x11 | TPOWERDOWN | Power-down timing |
| 0x12 | TSTEP | Step timing |
| 0x13 | TPWMTHRS | PWM threshold |
| 0x22 | VACTUAL | Internal velocity control |
| 0x6A | MSCNT | Microstep counter |
| 0x6B | MSCURACT | Microstep current values |
| 0x6C | CHOPCONF | Chopper configuration |
| 0x6F | DRV_STATUS | Driver status |
| 0x70 | PWMCONF | PWM configuration |
| 0x71 | PWM_SCALE | PWM scaling |
| 0x72 | PWM_AUTO | Automatic PWM values |

The proposed research inventory covers
20 registers and 640 possible bit positions.

This is an inventory of the reference
register space, not a verified MS35774
register map.

OTP programming is explicitly excluded
from exploratory write experiments.

### 18.2 Device identification

The recovered IOIN response included:

```text
0x2000034D
```

Under the reference TMC2208 interpretation,
the upper byte would be:

```text
0x20
```

However, the physical package inspection
identified an MS35774.

Therefore, a familiar IOIN version value
cannot be treated as sufficient evidence
of genuine Trinamic silicon.

---

## 19. Proving that register writes are accepted

The next investigation focused on IFCNT.

Under the reference TMC2208 model,
IFCNT is an interface transmission counter
that increments when a valid write
datagram is accepted.

This provides a useful way to distinguish
between attempting a write and observing
a response consistent with an accepted write.

### 19.1 The experimental sequence

The reported sequence was:

| Operation | IFCNT | Change |
|---|---:|---:|
| Initial state | 16 | - |
| M569 S0 X | 17 | +1 |
| M906 X400 | 20 | +3 |
| M906 X600 | 23 | +3 |
| M569 S1 X | 24 | +1 |

![IFCNT write progression](images/uart/ifcnt-progression.svg)



*Figure 14. Reported interface counter progression
during configuration experiments.*

The observed progression was consistent
with the driver accepting UART write
datagrams.

![Accepted writes and physical state](images/uart/F05-accepted-writes-and-physical-state.svg)



*Structured physical reports, separate trials. IFCNT does not identify the exact accepted payload.*

### 19.2 Current configuration

The current adjustment experiment was
particularly interesting.

The commands included:

```gcode
M906 X400
M906 X600
```

The IHOLD_IRUN configuration changed.

The current-scale field interpreted from
DRV_STATUS also changed.

| Configured current | Reported CS_ACTUAL |
|---|---:|
| 600 mA | 12 |
| 400 mA | 8 |
| 600 mA | 12 |

![Current scale response](images/uart/current-scale.svg)



*Figure 15. Reported current-scale field response
to motor current configuration.*

This provided stronger evidence than
a software configuration value alone.

The device returned a changing status
field correlated with the requested
current configuration.

Nevertheless, the physical motor phase
current has not yet been independently
measured.

We can establish that the returned
register state changed.

We cannot yet establish that the
requested milliamperes correspond
exactly to the actual motor current.

---

## 20. The chopper mode problem

The next experiment investigated whether
the device responded to operating-mode
changes in the same way as a TMC2208.

The relevant Marlin command was:

```gcode
M569 S0 X
```

Under the expected TMC2208 behavior,
the command requests a change away
from stealthChop operation.

The corresponding reference GCONF
field is:

```text
en_spreadCycle
```

Under the reference register layout,
this is bit 2.

### 20.1 Expected register behavior

Starting with:

```text
GCONF = 0xC0
```

Setting bit 2 would produce:

```text
0xC0 | 0x04 = 0xC4
```

Binary representation:

```text
Bit:       7 6 5 4 3 2 1 0

Original:  1 1 0 0 0 0 0 0
Expected:  1 1 0 0 0 1 0 0
Observed:  1 1 0 0 0 0 0 0
```

### 20.2 Actual observation

The interface counter increased:

```text
IFCNT: 16 -> 17
```

But the expected GCONF readback
change was not observed.

```text
Expected: 0xC4
Observed: 0xC0
```

![GCONF bit comparison](images/uart/gconf-comparison.svg)


*Figure 16. Expected and observed GCONF values
during the operating-mode experiment.*

This result is particularly important.

The communication path accepted a write
according to the observed counter behavior.

However, the expected register state
did not appear.

The original Creality firmware reportedly reproduced the S0 discrepancy. This does not establish the physical identity of the tested X-axis package.

### 20.3 Possible explanations

Several possibilities remain:

- The bit is not implemented.
- The bit has a different meaning.
- The bit is read-only or masked.
- The requested mode requires additional conditions.
- The register interpretation is incomplete.
- The software and physical device have different
  capability models.

The experiment does not prove that the
MS35774 lacks spreadCycle or an equivalent
chopper mode.

It establishes that the expected TMC2208
configuration behavior was not reproduced
in this experiment.

---

## 21. The hybrid threshold problem

The investigation also included the
hybrid threshold configuration exposed
through:

```gcode
M913
```

Under the reference TMC2208 model,
the relevant register is:

```text
TPWMTHRS
```

One experiment produced a configured
threshold value of approximately:

```text
TPWMTHRS = 9882
```

During movement, the reported TSTEP
values were approximately:

```text
934 - 937
```

However, the expected transition in
the reported operating mode was not
observed.

The driver continued reporting a
state interpreted as stealthChop.

![Hybrid threshold experiment](images/uart/hybrid-threshold.svg)



*Figure 17. Reported TSTEP range compared with
the configured threshold.*

<h3><span>The missing transition: StealthChop to SpreadCycle</span></h3><p><span>One of the most significant findings of this investigation was not a communication failure, but a functional discrepancy that persisted even after UART communication had been successfully restored.</span></p><p><span>Throughout our physical validation, we never observed a successful transition from StealthChop to SpreadCycle through the available register diagnostics.</span></p><p><span>This behavior was initially observed using the original Creality firmware compiled with TMC_DEBUG and was subsequently reproduced using our corrected UART implementation.</span></p><h4><span>Direct chopper mode selection</span></h4><p><span>Under the documented TMC2208 register model, executing:</span></p><pre><code><span>M569 S0 X</span></code></pre><p><span>should set bit 2 (</span><code><span>en_spreadCycle</span></code><span>) of the GCONF register.</span></p><p><span>With an initial GCONF value of </span><code><span>0x000000C0</span></code><span>, the expected result was </span><code><span>0x000000C4</span></code><span>.</span></p><p><span>However, the physical register readback remained </span><code><span>0x000000C0</span></code><span>.</span></p><p><span>The introduction of the IFCNT diagnostic allowed us to investigate whether this behavior was simply caused by unsuccessful UART writes.</span></p>
Operation | IFCNT | Physical observation
-- | -- | --
Initial state | 16 | GCONF = 0xC0
M569 S0 X | 17 | GCONF = 0xC0
M906 X400 | 20 | CS_ACTUAL decreased from 12 to 8
M906 X600 | 23 | CS_ACTUAL increased from 8 to 12
M569 S1 X | 24 | GCONF = 0xC0

<p><span>All IFCNT diagnostic reads in this sequence completed with CRCerror = 0.</span></p><p><span>The interface counter increased following the SpreadCycle request, while the requested GCONF bit remained unchanged.</span></p><p><span>Furthermore, the current-control experiments produced observable changes in CS_ACTUAL, demonstrating that UART communication was capable of affecting at least some driver functions.</span></p><p><span>This substantially weakens the hypothesis that the interface was globally incapable of accepting configuration writes.</span></p><h4><span>Speed-dependent chopper mode selection</span></h4><p><span>A separate experiment attempted to trigger the transition through the hybrid threshold mechanism:</span></p><pre><code><span>M913 X1</span></code></pre><p><span>During subsequent physical X-axis movement, the following values were reported:</span></p><ul><li><p><span>TPWMTHRS: 9882 (0x269A)</span></p></li><li><p><span>TSTEP: 934–937 (0x3A6–0x3A9)</span></p></li><li><p><span>DRV_STATUS: 0x40180000</span></p></li></ul><p><span>Despite the reported TSTEP values being below the configured threshold, the StealthChop status flag remained active under the TMC2208 register interpretation.</span></p><p><span>It is important to clarify that TPWMTHRS is a write-only register in the TMC2208 reference model. The displayed threshold originated from the TMCStepper software shadow and was therefore not an independently verified physical register readback.</span></p><h4><span>Communication compatibility versus functional compatibility</span></h4><p><span>These experiments reveal an important distinction:</span></p><p><span>A device may respond to TMC-compatible UART transactions, accept write datagrams and implement certain configuration functions without necessarily implementing the complete TMC2208 register contract.</span></p><p><span>Our results establish that:</span></p><ul><li><p><span>Valid UART communication was restored.</span></p></li><li><p><span>The interface write counter responded to configuration transactions.</span></p></li><li><p><span>Current-control changes produced observable register effects.</span></p></li><li><p><span>Direct SpreadCycle selection did not produce the expected GCONF readback.</span></p></li><li><p><span>Speed-dependent chopper mode switching was not observed through the available diagnostics.</span></p></li></ul><p><span>However, these observations do not prove that the MS35774 lacks SpreadCycle or an equivalent current-control mechanism.</span></p><p><span>The actual implementation of the chopper mode selection bits, the hybrid threshold mechanism and the status register semantics remains undocumented in the publicly available MS35774 datasheet.</span></p><p><span>Physical waveform characterization and comparison against a genuine TMC2208 are required to determine whether the discrepancy originates from incomplete register compatibility, different internal chopper control, configuration restrictions or another device-specific behavior.</span></p><p><strong><span>Successful UART communication must not be interpreted as proof of complete TMC2208 functional compatibility.</span></strong></p>

### 21.1 The write-only register limitation

TPWMTHRS is write-only under the
reference TMC2208 model.

A software library may maintain a
local shadow value representing the
last requested configuration.

Reading that shadow value does not
prove that the physical semiconductor
stored or implemented the setting.

This creates a diagnostic limitation:

```text
Software requests threshold
            |
            v
Library stores shadow value
            |
            v
UART write is attempted
            |
            v
Physical behavior remains unverified
```

The configured threshold and the
actual hardware operating mode must
therefore be evaluated separately.

---

## 22. Software state versus hardware state

The register experiments exposed a
fundamental problem with using a
single diagnostic report as proof
of driver behavior.

Consider the following evidence levels.

| Evidence | What it establishes |
|---|---|
| G-code command accepted | Firmware parsed the command |
| Software value changed | Internal configuration changed |
| UART frame transmitted | Communication was attempted |
| Valid CRC response | Response passed integrity validation |
| IFCNT incremented | Behavior consistent with accepted write |
| Register readback changed | Observable device state changed |
| Motor current measured | Physical electrical behavior |
| Motor movement measured | Physical mechanical behavior |

```mermaid
flowchart TD
    A[G-code accepted]
    A --> B[Software configuration]
    B --> C[UART transmission]
    C --> D[Write acceptance]
    D --> E[Register readback]
    E --> F[Electrical behavior]
    F --> G[Mechanical behavior]
```

Each stage answers a different question.

A robust driver implementation should
avoid presenting a software shadow value
as if it were independently verified
hardware state.

This distinction is one of the reasons
we began investigating a native MS35774
software architecture.

---

# Part VI - Returning to the hardware

## 23. Physical motherboard inspection

Once the limitations of the software
diagnostics became apparent, we returned
to the physical motherboard.

The objective was to identify:

- Semiconductor markings.
- Repeated driver circuits.
- UART resistor positions.
- Sense resistors.
- Current adjustment components.
- Programming connections.
- Available test points.


![Driver circuit comparison](images/uart/driver-resistors.jpg)


*Figure 19. Comparison of the repeated stepper
driver circuit sections.*

The repeated circuit structure provides
an opportunity to compare a working UART
channel with the inaccessible extruder
channel.

The presence of similar components does
not establish identical electrical
connections.

Continuity measurements remain necessary.

---

## 24. The RP4 potentiometer

The physical inspection also revealed
a populated potentiometer near the
extruder driver.

The PCB reference designator is:

```text
RP4
```

![Extruder potentiometer](images/uart/extruder-rp4.jpg)


*Figure 20. RP4 potentiometer near the
extruder driver section.*

This was an important discovery because
it was consistent with an analog current
adjustment architecture.

The publicly available MS35774 information
describes an external current reference
architecture.

A potentiometer in the corresponding
driver circuit therefore provides a
plausible hardware explanation for
standalone current configuration.

### Manufacturer's reference circuit

![MS35774 typical application circuit](images/uart/ms35774-vref-application.png)



*Figure 20a. Official MS35774/MS35774A typical application circuit showing a 50 kΩ potentiometer (RP1) connected to the VREF input (pin 17). Source: RuiMeng Technology, datasheet V1.6, page 12.*

The presence of RP4 on the C13 motherboard is particularly interesting when compared with the manufacturer's reference circuit. The official application diagram explicitly illustrates an analog current reference implemented using an external potentiometer.

Although this strengthens our hypothesis that RP4 provides the extruder driver's analog current reference, its actual electrical connection and resistance value remain to be verified.

[Official MS35774 product page and datasheet](https://www.relmon.com/en/products/driver/stepper-motor-driver-universal/7683)


### 24.1 Proposed standalone architecture

```mermaid
flowchart LR
    A[MCU STEP / DIR] --> D[Extruder driver]
    B[RP4 potentiometer] -.->|Possible VREF| D
    C[PB15 UART] -.->|R89 absent| D
    D --> E[Extruder motor]
```

This is a hypothesis diagram, not a
verified schematic.

### 24.2 Questions raised by RP4

- Is RP4 connected directly to the driver's VREF input?
- What is the factory VREF voltage?
- Does analog VREF remain active during UART operation?
- Can digital current configuration override VREF?
- Does the driver combine both current references?
- Does the extruder require additional configuration
  components to operate through UART?

The original potentiometer position
must be preserved.

It should not be adjusted until the
factory electrical configuration has
been measured and documented.

---

## 25. Project R89

R89 became the name of the next stage
of our investigation.

The missing component represents a
possible opportunity to establish UART
communication with the extruder driver.

However, the objective is not simply
to install a resistor and hope that
communication begins working.

The objective is to understand the
complete electrical and software
configuration of the extruder driver.

![R89 location](images/uart/r89-reference.jpg)


*Figure 21. Reference close-up of R89; attribution and correspondence to our board remain to be verified before publication.*

### 25.1 Initial resistance observations

An initial in-circuit measurement of
a corresponding component suggested
a resistance near 50 Ω.

This makes values such as 47 or 51 Ω
possible candidates.

However, in-circuit measurements may
be influenced by other electrical paths.

The nominal resistor value has not
yet been established.

### 25.2 Verification before modification

The following must be established:

- Continuity from PB15 to the expected R89 pad.
- Continuity from the opposite pad to the driver.
- Equivalent connections on a functional axis.
- Nominal resistance and package size.
- Original VREF configuration.
- Driver supply and logic voltage.
- Any additional mode-selection components.

### 25.3 Dedicated experimental hardware

A second C13 motherboard has been
acquired specifically for this research.

This allows the production printer
to remain operational while the
experimental motherboard is used for:

- Continuity measurements.
- Programming experiments.
- Logic analyzer captures.
- Firmware comparisons.
- Driver characterization.
- Potential hardware modifications.

No R89 modification has yet been
validated.

---

# Part VIII - Beyond TMCStepper

## 27. Could we develop MSStepper?

If future experiments establish enough of the MS35774 register behavior, a native capability-aware driver library, tentatively called MSStepper, might become possible. This is a nice-to-have research direction, not an implemented feature or a commitment to deliver one.

```mermaid
flowchart TD
    A[Marlin motion infrastructure] --> B[Driver abstraction]
    B --> C[TMCStepper]
    B -.-> D[Possible MSStepper]
    C --> E[TMC register model]
    D -.-> F[Verified MS capabilities]
    E --> G[UART transport]
    F -.-> G
```

Any native support would depend on evidence rather than assumed TMC compatibility. We may discover that only a limited subset of functionality can be documented.

---

# Part IX - The experimental roadmap

## 28. Next steps

We would like to capture factory and corrected UART traffic, compare STEP/DIR behavior and investigate the MS35774 register protocol against independently identified reference hardware. We also hope to verify RP4 and R89 electrically and, if justified, attempt to restore extruder UART communication.

Whether these experiments lead to native driver support or a solution to the extrusion problems remains open.

---

## 29. Current research status

| Investigation | Status |
|---|---|
| Original extrusion issues | Documented |
| E-steps discrepancy | Observed |
| EDGE_STEPPING hypothesis | Under investigation |
| C13 MCU identification | Confirmed |
| MS35774 physical identification | Confirmed for inspected package |
| Original firmware UART baseline | Confirmed |
| Modern Marlin UART failure | Reproduced |
| Creality-compatible UART recovery | Confirmed |
| X/Y/Z communication | Restored |
| E communication | Unresolved |
| Compatible UART timing | Calculated |
| Physical UART timing capture | Pending |
| TIM7 lifecycle optimization | Implemented experimentally |
| Idle interrupt elimination | Native simulation |
| Physical MCU performance validation | Pending |
| IFCNT progression | Observed |
| Current configuration response | Observed |
| Physical motor current | Pending |
| GCONF discrepancy | Observed |
| Chopper mode compatibility | Unverified |
| Hybrid threshold behavior | Unverified |
| RP4 potentiometer | Physically identified |
| RP4 electrical function | Pending verification |
| R89 missing component | Reported and under investigation |
| R89 nominal resistance | Unverified |
| Dedicated research motherboard | Acquired |
| Reference driver comparison | Pending |
| MSStepper architecture | Proposed |
| Native MS35774 implementation | Pending |

---

## 30. Conclusion

The original problem appeared to be
an extrusion issue.

Investigating that problem exposed
a discrepancy in extruder calibration.

The calibration discrepancy raised
questions about STEP signal interpretation.

Those questions led us to investigate
the stepper driver configuration.

The configuration investigation exposed
a broken UART communication path.

Recovering that communication required
understanding the original Creality
software UART behavior.

Once communication was restored,
we identified an opportunity to
eliminate unnecessary timer interrupts.

The recovered communication then
allowed us to investigate individual
registers.

Those experiments demonstrated that
successful communication did not
necessarily imply complete compatibility
with the expected driver model.

Finally, physical motherboard inspection
revealed a semiconductor that deserved
an investigation of its own.

```mermaid
flowchart TD
    A[Extrusion problems]
    A --> B[E-steps discrepancy]
    B --> C[EDGE_STEPPING hypothesis]
    C --> D[UART investigation]
    D --> E[Factory firmware comparison]
    E --> F[Creality-compatible transport]
    F --> G[UART restored]
    G --> H[TIM7 optimization]
    H --> I[Register investigation]
    I --> J[MS35774 capability questions]
    J --> K[Physical hardware investigation]
    K --> L[Project R89]
    L --> M[Native driver research]
```

The most important lesson is that
a firmware declaration, a valid UART
response and a verified physical
capability are three different things.

We recovered communication.

We have not yet established everything
the device can do.

That is the next challenge.

**Project R89 continues.**

> **Research follow-up — December 21, 2026**
>
> Subsequent experiments demonstrated automatic,
> velocity-dependent chopper-mode switching at the register
> level on the loaded Z axis, despite the unsuccessful direct
> GCONF mode-selection attempts documented in this article.
>
> The exact electrical implementation remains uncharacterized.
> Extruder UART availability, the missing R89 component, and
> their possible relationship with the original Linear Advance
> failure remain open research questions.
>
> AURA has achieved its practical pressure-compensation
> objective without motherboard modifications.
>
> Project R89's root-cause investigation is currently paused,
> pending further physical experiments.
>
> Read the complete follow-up:
> [MS35774 — Closing the UART Investigation](MS35774-Closing-the-UART-Investigation).

---

## References

### Community reports

- [Issue #11: General Under Extrusion][issue11]
- [Issue #18: Default extruder steps/mm][issue18]
- [Issue #21: Extruder stops in mid print][issue21]
- [Issue #23: Extruder stops extruding mid-print][issue23]
- [Issue #43: Extruder squealing and then stopping][issue43]
- [Issue #90: EDGE_STEPPING investigation][issue90]

### Hardware reverse engineering

- [HorochovPL's Ender-3 V3 SE motherboard
  investigation][horochov]

### Firmware and software

- [Creality official Ender-3 V3 SE firmware][creality]
- [Marlin firmware][marlin]
- [Marlin Trinamic driver documentation][tmcdocs]
- [TMCStepper library][tmcstepper]
- [Our Ender-3 V3 SE firmware repository][ourrepo]

### Research evidence

The preserved research package indexes the following evidence. Original logs may be structured physical reports rather than complete raw sessions; a listed research objective is not proof that the measurement exists:

- Original experimental firmware commit hashes.
- SoftwareSerial implementation comparisons.
- TIM7 lifecycle implementation.
- Native simulation reports.
- Firmware ELF and map comparisons.
- Raw register diagnostic logs.
- Original motherboard photographs.
- Semiconductor datasheets.
- Logic analyzer captures where actually recorded; the missing physical UART capture remains pending.
- Graph generation scripts.
- Experimental hardware schematics.
- Evidence integrity checksums.

---

## Acknowledgements

Thanks to the community members who reported
extrusion problems, questioned the original
firmware configuration, reverse-engineered
the motherboard and contributed to the
understanding of the Ender-3 V3 SE.

This investigation builds upon their work.

---

[issue11]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/11
[issue18]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/18
[issue21]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/21
[issue23]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/23
[issue43]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/43
[issue90]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/issues/90
[horochov]: https://forum.creality.com/t/ender-3-v3-se-config-settings-to-roll-our-own-firmware-please/6333/53
[creality]: https://github.com/CrealityOfficial/Ender-3V3-SE
[marlin]: https://github.com/MarlinFirmware/Marlin
[tmcdocs]: https://marlinfw.org/docs/hardware/tmc_drivers.html
[tmcstepper]: https://github.com/teemuatlut/TMCStepper
[ourrepo]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE
[researchbranch]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/tree/c13_tmc_debug
[researchcommit]: https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/tree/59bb71065467762a8b3f9d4bb8c8fd546ab37ada
