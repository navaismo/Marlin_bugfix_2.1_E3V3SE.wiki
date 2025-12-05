## Z-Offset meaning and calibration

Z-offset stands for the vertical distance between the triggering point of bed leveling sensor and the actual nozzle tip. It's obvious that when extended the CRTouch sensor tip is below the nozzle (otherwise the nozzle would collide with print bed first). Z-Offset defines how much the nozzle needs to move down to meet the point where bed leveling sensor was triggered.

![Z-Offset in the overall scheme of extruder assembly](https://github.com/user-attachments/assets/dc9b07e7-a2fd-41ec-9908-643d287c3b13)

## One Z-Offset to fit everyone

Every machine is different and there are slight differences in hotend assembly which make Z-Offset unique to one's current setup. Single Z-Offset will not work for different machines. Single Z-Offset will have to be calibrated if any of part of the hotend or CRTouch mounting are fiddled with. This means, changing nozzle requires Z-Offset calibration. Upgrading to ceramic block needs Z-Offset calibration. Removing and re-attaching the CRTouch or it's bracket needs Z-Offset calibration.

**Good news is, until you mess with hotend assembly, your calibrated Z-Offset will stay the same and can be manually restored to it's known good value.**

## How Z-Offset affects first layer

Properly calibrated Z-Offset should place the nozzle low enough so that it squishes the filament into the print bed surface, but not too low so that the extruded filament amount is too high to fit between nozzle and bed and it starts to squeeze to sides and up, which then starts to look like ridges on the layer surface, or even delamination.

![image](https://github.com/user-attachments/assets/b4de624b-4a2d-4da6-922c-3c5c14d3b3c9)

Too high and it won't stick. Too low and it will bulge up and delaminate unevenly.

## Calibrating Z-Offset

Your [bed leveling might be spot on](Bed-Leveling), but if your Z-Offset is wrong you'll be printing either too high, resulting in filament not sticking to the bed, or too low, resulting in filament being too squished into the bed surface and thus being dragged by the nozzle and being scraped off the bed surface.

The auto level function will try to determine this, which relies on the tension sensor under the front left bed corner to estimate the triggering point of when the nozzle touches the bed. This isn't very reliable way to measure it, thus **automatic Z-Offset is usually not very good**.

### Calibrating with sheet of paper

Go to `Prepare` → `Preheat PLA` or `Control` → `Temperature` and set nozzle and bed temperatures to preheat nozzle and bed, so that to take materials thermal expansions into account. Go to `Prepare` → `Move`, wait until printer properly homes. Put a sheet of paper on the heated bed. Go to `Prepare` → `Move` → `Move Z` and move to somewhere around `1.0`. Now carefully approach the `0.0` value, one step at a time, while gently pulling the paper. At `0.0` if you feel slight resistance, it indicates that the Z-Offset seem to be ok. If not, go to `Prepare` → `Z-Offset` and adjust Z-offset value so that the nozzle doesn't pinch the paper, but is close enough to add that slight resistance to the moving paper. Save that Z-Offset value in `Control` → `Store configuration`.

### Calibrating during test print

Open your slicer of choice and add a simple cube primitive (usually can be found in test geometry, in additional plug-ins, downloaded as STL or just created in 3D modelling software). Select `Scale` tool and disable `Uniform scale` (or `Proportional scaling`). Scale the cube along Z axis to the size of single printing layer (i.e. 0.2 mm). Scale the cube along one axis to be around 100mm so that it becomes a flat rectangle. Turn that rectangle 45° so that when sliced layer lines go across.

![image](https://github.com/user-attachments/assets/3a433f45-c0ad-42e5-ac93-aab84a4a00c3)

Start printing it. After perimeters are done, the print head will start going back and forth filling those lines. Go to `Tune` → `Z-Offset` menu and start adjusting the value by 0.01 every 10 lines. Start either increasing the value, or decreasing, not both. After the first print, you'll probably get the stripe of 10 lines that looks the best, with no overextrusion, bulging or delamination. If not, repeat the print going the opposite direction in Z-Offset.

by @eduard-shukarev