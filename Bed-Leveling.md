If you've completed your automated bed leveling procedure, then you've got a colored grid of numeric values. Are they any good?

**TL;DR: All green means good. A couple of blue squares is good enough.**

## What automated bed leveling does?

Your printer has CRTouch bed leveling sensor that can measure the distances between print head and bed surface. The more points we take measurements at, the more precise bed heights map we can build. When mesh leveling is enabled, the measured height differences are compensated in firmware. If a fade height is configured, correction decreases with height above the bed; it is not a fixed number of layers. Check the actual leveling/fade state with `M420`. The exaggerated drawing below illustrates the compensation:

![Exaggerated view of uneven bed level being compensated by firmware within fade height](https://github.com/user-attachments/assets/d0be65b8-ceb2-4b10-a816-bf1863b778f2)

This means that height differences of 1-2 layers between distant points is pretty much ok. This also means that if you need exactly flat bottom plane for engineering needs you better lower the values discrepancies to minimum.

## Perfect bed level

Here's an example of perfect bed level: all green, distance between lowest and highest points is 0.08mm

![Example of perfect bed leveling](https://github.com/user-attachments/assets/33cba80f-9197-41db-820b-2526ce9e41df)

It's nice to have it, but for most is usually not required.

## Good bed level

Here is an example of bed levels being good enough for most people: all green, but distance between highest and lowest points is 0.46mm

![Example of good bed leveling](https://github.com/user-attachments/assets/ef160b7f-610e-4210-b760-f58aa5f991bf)

## Good enough bed level

Following examples are good enough: it's mostly green and one or two blue values: distance between highest and lowest points is less than 1mm

![Example of good enough bed leveling](https://github.com/user-attachments/assets/92c44e28-dd78-4014-8921-b89b89803a68)

One might want to adjust something to make it better, but arguably this might also work.

## Bad bed level

Anything that shows multiple blue values and height deltas more than 1mm might [require adjusting](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Fixing-Skew)

![Example of worse bed leveling](https://github.com/user-attachments/assets/532842af-9d02-4d85-bd0a-8e74660bdc73)

## Horrible bed level

And example of horrible bed level — some values are right in red zone, skipping the yellow. This [needs adjusting](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Fixing-Skew) badly.

![Example of bed level atrocity](https://github.com/user-attachments/assets/15d5c6f9-0841-487b-b8bd-450d9f3d939d)


## Optional Bed Level Map — technical note, 2026-12-11

The accepted candidates offer `BED_LEVEL_VISUALIZER`, selected as `bed_level_visualizer` in the workflow and OFF by default. It opens under **Leveling → Bed Level Map** and displays a filled isometric heatmap, min/max/range/population standard deviation, a mesh assessment and QR help. It reads a mesh snapshot without moving the printer.

On the reference 6×6 measured mesh, the surface has 5×5 cells between its vertices. Missing measurements are gray/INCOMPLETE, not valid zero heights. This optional assessment uses both range and population standard deviation: PERFECT requires ≤0.3/0.1 mm; GOOD ≤0.5/0.2; OK ≤1.0/0.3; BAD ≤2.0/1.0; exceeding either BAD limit is HORRIBLE. Both limits must be satisfied for a rating.

The original photographs and color advice above remain practical examples. Their colors are not a substitute for those two numerical criteria, and no mesh rating guarantees first-layer adhesion or replaces [Z-offset calibration](Z-offset).

by @eduard-Sukharev