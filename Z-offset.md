## The New Z-Offset routines.

> [!CAUTION]
> The new routines demands you COMPLETE ATTENTION of the process.
> You need to keep an eye on it, in case the nozzle goes too low, so you need to turn off the printer before 
> your BED sheet get a damage.
>
> As usual we are not responables of any damage on you or your printer if you do not know what you are doing.
<br>

For this version you can Enable 2 routines to calculate the Z offset based on 5 or 4 points of the BED.

> **Technical note — 2026-12-11, accepted local candidates:** the point layouts below remain useful, but the current estimator starts from the median, rejects gross outliers using median absolute deviation and uses residual/spatial weighting for the retained finite measurements. It does not apply the old `NOZ_AUTO_OFT_MM = 0.02` description as a universal added offset. Keep the numerical adjustments in the original print examples below as observations from those tests.


### X Routine

![X_Zoffset](https://github.com/user-attachments/assets/f6977688-94e3-4438-b58a-fdf8a378cf0a)

Enable in configuration.h
```c++
#define X_ROUTINE_AUTO_OFFSET  // Enable this to calculate the Z offset automatically using the 5 points of the bed, (X) pattern
```

In this mode the nozzle will attempt to make a lecture of the Z offset in the points:

```c++
    {  28,  28, 0},   // Left front
    { 110, 110, 0},   // center approx
    { 180, 180, 0},   // back-right this point is too far from the load cell, could cause damage in the bed disable if needed
    { 180,  28, 0},   // Right front
    {  28, 180, 0},   // Back left
``` 

The original version described this as median compensation with `NOZ_AUTO_OFT_MM = 0.02`. For the current estimator, use the dated technical note above rather than adding 0.02 manually.

### Delta Routine

![D_Zoffset](https://github.com/user-attachments/assets/f0a8cc2a-b196-4064-a417-54862a30370d)

Enable in configuration.h
```c++
#define D_ROUTINE_AUTO_OFFSET  // Enable this to calculate the Z offset automatically using the 4 points of the bed, (Delta) pattern
```

The Delta routine removes the farest probe point of the bed this to avoid any damage on that spot due to the distance in the load cell may cause damage by pushing much the nozzle in order to get a reading from the sensor. 
If you arent sure how your bed behaves this is your safest option to calculate the Z offset on the below points:

```c++
    {  28,  28, 0},   // Left front
    { 110, 110, 0},   // center approx
    { 180,  28, 0},   // Right front
    {  28, 180, 0},   // Back left
``` 

The original version described this as median compensation with `NOZ_AUTO_OFT_MM = 0.02`. For the current estimator, use the dated technical note above rather than adding 0.02 manually.


Here is a video on how it looks the X Routine running (you can see how the bed bends on the farest point).


https://github.com/user-attachments/assets/9cae099f-053a-4c28-a833-e894f2bfd1a0




<br>
<hr>
<br>

## Failure handling and recovery — technical note, 2026-12-11

In the accepted candidates, a failed CRTouch/stow measurement, non-finite result, lost homing state or pressure search without contact aborts the complete automatic calibration. The pressure search retains its bounded descent. Failure preserves the previous Z-offset and mesh, marks Z untrusted and does not save a new calibration or start the subsequent G29. FT Motion is suspended within calibration and restored afterward; this does not permanently select another printing engine.

The LCD displays **“Could not calculate calibration data.”** and a **“Home / Main menu”** button. That explicit click attempts homing; it returns to the main menu only after successful homing. If homing fails, the error screen remains for another explicit attempt. It does not resume a print, retry calibration or restart heaters that a stop turned off. Fatal/initializing firmware is not restarted by this button.

These source safeguards cannot guarantee that an electrically failed probe will signal contact. Keep the original attention/collision warning above. After a successful run, check the first layer manually as described below. The optional mesh display is explained in [Bed Leveling](Bed-Leveling).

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

by @eduard-sukharev


## Testing the first Layer.

After all the explanations above and the D or X routine has been completed you can start a first layer test.
You can use the following gcode file that will test your first layer and the Change Filament routine, the file is courtesy of @eduard-sukharev and you can use it to tune your Z offset.

[FirstLayerColorChangeTest.gcode.txt](https://github.com/user-attachments/files/24019888/FirstLayerColorChangeTest.gcode.txt)


The following video shows the procedure to print the above file:


https://github.com/user-attachments/assets/d7fb340a-949c-46d3-9e79-0cd9c67cd9cc



As you can see the calculated Z offset was a little bit tight so in my case I increased(positive number) the Offset starting by 0.02 which is the compensation offset of the routine calculation.

With that changed, proceed to make another test like the video below to see the results. Which in this case was perfectly tunned to produce a neat Ironed layer.



https://github.com/user-attachments/assets/13d14620-9234-48ea-abce-cd4985b78014


