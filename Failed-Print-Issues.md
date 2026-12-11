Apart from the [bed adhesion issues](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Bed-Adhesion-Issues) there're many ways your prints could fail later in the print process. Here are some most popular issues and their possible solutions.

# Print failures

## Print moves printhead, but model stopped printing

![print_fail_stop_midprint](https://github.com/user-attachments/assets/beec21f6-5d7a-4d89-be10-a5bdc74581ae)

Your printer started off with good print and you left it to print, but returned to incomplete model, while printer reports successful print or even still attempts to print something with "invisible filament".

_The Reason:_
 - _nozzle clog_
 - _hotend clog / heat creep_
 - _no filament left_
 - _tangled filament_

**Solution:**
 - **cleanup the nozzle with precision needle for nozzle cleaning; print a simple [filament filter](https://www.printables.com/search/models?q=filament+filter) and thread your filament through it, from now on**
 - **check the tiny 25x25 fan that cools the hotend heatsink; if printing in enclosure or the fan slowly fails, the heat creeps up into the cold part of hotend and solidifies there, leading to clog**
 - **check that you have enough filament before starting the print; add filament runout sensor to trigger print pause when filament runs out**
 - **check the filament at the spool — when handled improperly it tends to make knots later during the print, which prevents filament feeding; print a [filament clip](https://www.printables.com/search/models?q=filament+clip) and always keep the free filament end tightly and securely attached to spool**

### Distinguish the failure before changing firmware — technical note, 2026-12-11

- A stationary extruder motor does not establish whether STEP commands stopped, the driver stopped responding or the motor is mechanically blocked. The screen's progress is not an electrical measurement.
- A rotating gear with no filament transport points to a different observation: inspect grip, buckling, heat creep, blockage and filament condition. Accordion-deformed TPU is not proof of missing software STEP pulses.
- A filament-runout or M600 pause should present the native filament-change/purge/continue flow. For a streamed OctoPrint job, LCD pause is a host action; it is not an SD M25 operation. Preserve the serial log and distinguish a user prompt from a stalled print.
- For an SD job, log messages reporting card release/removal deserve separate media/reader investigation even if the card stayed inserted. They do not by themselves prove a filament sensor defect.

The [UART investigation](The-UART-problem) separates transport, register interpretation and physical hardware. Its successful XYZ communication does not prove that every historical extrusion failure is fixed. Preserve exact firmware identity, G-code and settings with a report; neither driver research nor optional AURA is a universal repair for mechanical/material failures.

## Layer shift

![print_fail_layer_shift](https://github.com/user-attachments/assets/1e7fdaf0-7b81-4110-8d66-932354de3648)

Although rare with this printer, it still may happen. The model seem like it was sliced at some point, above which all the layers seem to be shifted by one or multiple axis.

_The reasons:_
 - _motor currents set incorrectly_
 - _excessive acceleration and/or feedrates_
 - _motors overheat_
 - _loose/over-tightened belts_

**Solutions:**
 - **Check the exact firmware/profile and loaded `M503` settings before changing current. Firmware driver declarations or cached values do not prove the physical chip/current; standalone E has no UART current control. Keep a settings report before any reset.**
 - **Check the configured acceleration/feedrate limits and the slicer requests for your actual setup. Unlocked limits are not a universal safe operating range. Reduce demand and calibrate deliberately; resetting defaults can replace saved E/Z/mesh settings and is not a diagnosis.**
 - **This printer should not overheat it's motors, unless printing in insulated enclosure, in which case it is advised to add heatsinks to motors**
 - **[Tune your belts tension](https://belt.connect.prusa3d.com/)**

## Failed support structure

[![image](https://github.com/user-attachments/assets/8c7a692d-7922-45ad-966d-ebb9aec5a629)](https://www.youtube.com/watch?v=NNWLzobyQ9A)

Sometimes support structures get knocked off or delaminate from the print bed.

_The reason:_
 - _support structure is too sparse and had little sideways connections_
 - _support structure had too small bed contact area_
 - _bed surface might have been dirty under support structure_

**Solution:**
 - **[clean up the bed](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Bed-Adhesion-Issues)**
 - **use interconnected support structures in your slicer**
 - **use different support type (regular vs tree-like)**
 - **set minimum support structure width (for tree-like supports)**

## Big blob of death

![print_fail_blob_of_death](https://github.com/user-attachments/assets/73bda711-00d1-4635-b8de-5afc1fb7da52)

You decided to leave your printer for an hour or two and returned to IT. The huge blob of molten filament bulging from the hotend. It looks horrible and it is not very easy to fix.

_The reason: your hotend was not tightened enough and molten filament leaked through threads between heatbreak and heatblock or heatblock and nozzle._

**Solution: First, remove the plastic cover from the print head, held by side screws. Use a heat gun to soften the blob of filament and carefully pull the filament away using pliers. You may want to heat up your nozzle so that it comes off of it easier, but keep an eye on it and temperature readings: the wires might have lost their insulation and could be shorting, which is pretty dangerous.**

**Bit by bit, clean up the mess. Replace all the damaged parts. Make sure to properly install and tighten up all the threaded parts of hotend**


by @eduard-sukharev