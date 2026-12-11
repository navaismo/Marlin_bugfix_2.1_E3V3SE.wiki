Short description of how stepper motors 

## Stepper motors and microstepping

For precise control of the printer movements, a stepper motor is used — it doesn't rotate freely as your fan motor would, but rather can incrementally turn the shaft by an angle and hold it still, event if you try to rotate it. That's why when axis motors are engaged you can't move your print head or bed with your hands.

To control number of steps and direction printer utilizes stepper driver ICs. Stepper motor turns exactly 1.8° per "step", which is not a lot, but not granular enough to provide the precision we need. Stepper drivers have something called microstepping — a way to advance and hold the motor halfway the whole step (½ step), or halfway of halfway of halfway of step (⅛ step), and so on all the way up to 1/32.

Running motor at whole steps would sound like it's dragging it's shaft over a washing board — the resolution is too low and thus movements are jagged. Adding microsteps effectively splits "washing board ribs", which increases precision and reduces the noise.

## Microstepping interpolation

Microstepping is not free, though — firmware has to take those microsteps into account when calculating printer movements. And then again, even though firmware can handle 1/32 microsteps it's still not enough to make it silent.

Modern stepper drivers by TMC have microsteps interpolation, which will further split steps up to 1/256 of a whole step. And this makes a huge difference. It doesn't ask firmware to calculate more steps for movement, but rather smoothly moves between calculated microsteps. Here's a video comparison between old drivers and new "silent" ones:

[![Comparison in noise levels between A4988 and TMC2208 stepper motor drivers](https://i.ytimg.com/vi/Lx40lJkk9NQ/hqdefault.jpg)](https://youtu.be/Lx40lJkk9NQ)

The firmware may declare the TMC2208 driver model, but that declaration does not identify the installed semiconductor. Physical inspection confirmed one RuiMeng MS35774 package on a CR4NS200320C13 sample. Its axis assignment remains provisional; this does not identify the other three drivers or every C13/C14 production lot. See [The UART Problem](The-UART-problem) for the original photographs and evidence limits.

## Stepper driver modes

As seen on firmware [docs](https://marlinfw.org/docs/hardware/tmc_drivers.html#features-and-configuration-options):

- **[stealthChop™](https://www.trinamic.com/technology/adv-technologies/stealthchop/)** — technology that drives the motors using PWM voltage instead of current. The result is nearly inaudible stepping at low velocities. StealthChop has a lower stepping speed limit.
- **[spreadCycle™](https://www.trinamic.com/technology/adv-technologies/spreadcycle/)** — an alternative stepping mode. The driver will use four stages to drive the desired current into the stepper motor. SpreadCycle provides greater torque which might be useful if you’re experiencing skipped steps. The downside is slightly higher noise levels.
- **Hybrid Mode**: under the genuine compatible TMC reference model, the driver can select quiet stealthChop below a configured velocity threshold and spreadCycle above it. That documented model is not proof that an MS35774 or another fitted device implements the same register bits or transition conditions.

**Technical note — 2026-12-11, accepted local C13 reference:** configured thresholds are X100, Y100 and Z3 mm/s. They describe software configuration, not a demonstrated physical transition on every driver. Valid UART/CRC responses, changed software shadows and accepted commands do not establish full register or chopper-mode compatibility. In the recorded experiments M906 correlated with returned current-scale changes, while M569/M913 did not establish the expected physical mode change.

With optional AURA enabled on its supported C13 candidates, XYZ retain the UART driver model and E is selected as `TMC2208_STANDALONE` for conventional pulses. That name is a software stepping policy, not physical chip identification. Standalone E has no UART M906/M569/M913 control; without AURA, retain the actual branch's original driver policy. Do not modify R89, adjust potentiometers or convert E-steps based on these declarations. The independent UART transport fix does not diagnose every extrusion failure.

by @eduard-sukharev