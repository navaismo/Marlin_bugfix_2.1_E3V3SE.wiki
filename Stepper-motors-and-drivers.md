Short description of how stepper motors 

## Stepper motors and microstepping

For precise control of the printer movements, a stepper motor is used — it doesn't rotate freely as your fan motor would, but rather can incrementally turn the shaft by an angle and hold it still, event if you try to rotate it. That's why when axis motors are engaged you can't move your print head or bed with your hands.

To control number of steps and direction printer utilizes stepper driver ICs. Stepper motor turns exactly 1.8° per "step", which is not a lot, but not granular enough to provide the precision we need. Stepper drivers have something called microstepping — a way to advance and hold the motor halfway the whole step (½ step), or halfway of halfway of halfway of step (⅛ step), and so on all the way up to 1/32.

Running motor at whole steps would sound like it's dragging it's shaft over a washing board — the resolution is too low and thus movements are jagged. Adding microsteps effectively splits "washing board ribs", which increases precision and reduces the noise.

## Microstepping interpolation

Microstepping is not free, though — firmware has to take those microsteps into account when calculating printer movements. And then again, even though firmware can handle 1/32 microsteps it's still not enough to make it silent.

Modern stepper drivers by TMC have microsteps interpolation, which will further split steps up to 1/256 of a whole step. And this makes a huge difference. It doesn't ask firmware to calculate more steps for movement, but rather smoothly moves between calculated microsteps. Here's a video comparison between old drivers and new "silent" ones:

[![Comparison in noise levels between A4988 and TMC2208 stepper motor drivers](https://i.ytimg.com/vi/Lx40lJkk9NQ/hqdefault.jpg)](https://youtu.be/Lx40lJkk9NQ)

The stock MCU board for this printer uses TMC2208 drivers, also referred to as "silent drivers" or "silent motherboard" in general.

## Stepper driver modes

As seen on firmware [docs](https://marlinfw.org/docs/hardware/tmc_drivers.html#features-and-configuration-options):

- **[stealthChop™](https://www.trinamic.com/technology/adv-technologies/stealthchop/)** — technology that drives the motors using PWM voltage instead of current. The result is nearly inaudible stepping at low velocities. StealthChop has a lower stepping speed limit.
- **[spreadCycle™](https://www.trinamic.com/technology/adv-technologies/spreadcycle/)** — an alternative stepping mode. The driver will use four stages to drive the desired current into the stepper motor. SpreadCycle provides greater torque which might be useful if you’re experiencing skipped steps. The downside is slightly higher noise levels.
- **Hybrid Mode**: the driver will automatically change between stepping modes based on a switching velocity. If the velocity is lower than the threshold the stepper is in quiet stealthChop mode. When the axis velocity increases the driver will automatically switch to spreadCycle.

This firmware is configured for Hybrid Mode and has preset velocity thresholds of 100 mm/s to switch between `stealthChop` and `spreadCycle`.

by @eduard-sukharev