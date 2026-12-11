While [bed leveling](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Bed-Leveling) procedure can build a height map of your steel plate and compensate for it's unevenness, the whole bed assembly or your ZX-gantry might be skewed, which will show as gradient of values on a height map.

![Exaggerated image of XZ-gantry skew](https://github.com/user-attachments/assets/8a10965a-c8ad-4b95-a1dd-a4d953f39245)

Sometimes the skew might be so huge that measured height map of your bed will exceed reasonable values and the bed leveling will fail completely, leaving you with a printer in a broken state.

## Fix X-axis skew

The basic idea is to use two identical objects of at least 6cm high to check if the left side of the X-axis beam is at the same height as the right one, then loosening one of the Z-rod syncing pulley screws, aligning the gantry and tightening pulley screws back. See the official Creality video for details:

[![Adjustment of X axis leveling tutorial by Creality After sales](https://i.ytimg.com/vi/Cmwq9r5tePk/hqdefault.jpg)](https://www.youtube.com/watch?v=Cmwq9r5tePk)

## Adjusting bed screws

This is sometimes recommended on the community, but quite questionable solution. Remove the steel sheet plate and observe the 4 screw heads in coutouts of magnetic layer. Adjust quarter turn at a time, turn clockwise to lower the overall corner of the bed, counter-clockwise to raise. 

Mind that if the bed frame plane would've been mounted on 3 screws, raising one side inevitably lowers the opposite and vice versa, but since our bed is mounted on 4 screws, changing tightening or loosening one screw and keeping the opposite one will create heated plate tension.

## Improve bed level

### Bed shims

Sometimes it's recommended to use shims of thin PLA under the lower parts of your bed to compensate for unevenness. This might be quite finicky, as you'll often be removing the steel sheet plate and that probably would shift shims elsewhere. 

### Silicon spacers

Your heated bed plate is held above the bed frame with plastic spacers — two longer on the right and two shorter on the left. These can be replaced with a 2+2 set of silicon spacers, which should further reduce any bed skew.


## Skew Menu and Skew MCode

  This feature compensates for coordinate-axis misalignment. It does not flatten the bed or mechanically square the gantry; keep the mechanical checks above separate from the numerical correction.
 
  Take the following steps to get the bed skew in the XY plane:
   1. Print a test square (e.g., https://www.thingiverse.com/thing:2563185)
   2. For XY_DIAG_AC measure the diagonal A to C
   3. For XY_DIAG_BD measure the diagonal B to D
   4. For XY_SIDE_AD measure the edge A to D
 
  Marlin automatically computes skew factors from these measurements.
  Skew factors may also be computed and set manually:
 
   - Compute AB     : SQRT(2*AC*AC+2*BD*BD-4*AD*AD)/2
   - XY_SKEW_FACTOR : TAN(PI/2-ACOS((AC*AC-AB*AB-AD*AD)/(2*AB*AD)))

To Enable Skew Factor in configuration.h

```c++
#define SKEW_CORRECTION
```

To Enable the UI Menu
```c++
#define DWIN_SKEW_MENU     // Enable LCD Menu to Configure Skew Factor Parameters
```


https://github.com/user-attachments/assets/b0cfd4e4-a3df-43d9-b6e5-b62e3c0a6cf0

### Selecting and saving the optional menu — technical note, 2026-12-11

In the accepted local workflows, `dwin_skew_menu` derives `SKEW_CORRECTION`; the menu and core correction remain optional and OFF by default. Select the options offered by the actual branch and check the linked memory report. After deliberate source edits, derive/check that branch's active profile rather than copying another board's generated configuration:

```sh
python3 buildroot/share/e3v3se/config_profile.py derive
python3 buildroot/share/e3v3se/config_profile.py check
```

`M852` reports/sets the compiled skew correction. Save intentional changes with `M500` only when EEPROM-backed storage is enabled; this saves current settings, not just the last skew change. Keep the original measurements and verify the result with a new test print. See [the build/profile guide](Compiling-the-Firmware-using-Github-Actions) for selectable dependencies and budgets.

### M852


Use the MCode M852 through the serial port to set directly the Skew Factor

```c++  
M852 I0.42
```




by @eduard-sukharev