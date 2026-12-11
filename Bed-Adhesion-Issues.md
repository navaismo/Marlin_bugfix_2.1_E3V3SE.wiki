One of the most popular issues many newcomers encounter is the problem when filament doesn't stick to the bed, although [bed leveling](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Bed-Leveling) seem to be fine, or when printed part is get knocked off the bed mid print.

**TL;DR: calibrate Z-offset, keep your bed clean, use different infill patterns**

# Main causes of bed adhesion issues

## Wrong Z-offset

To make filament stick to the bed the nozzle must be at optimal height above the bed. The [auto Z-offset calibration](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Z-offset) is not very precise and thus requires manual calibration.

**Solution: manualy calibrate Z-offset**

Technical note, 2026-12-11: the accepted firmware candidates improve automatic-calibration failure handling, but a successful run still needs a manual first-layer check. Follow [Z-offset](Z-offset) and [Bed Leveling](Bed-Leveling); firmware cannot correct a dirty surface, loose mechanics or unsuitable material conditions.

## Dirty bed

Human skin is always covered with dirt, sweat and grease, especially on fingertips. Once they touch the bed surface it leaves greasy, but invisible stains on surface which prevent filament from sticking to bed.

**Solution: wash the bed with dish soap (or regular soap without skin softening oils) in warm water, wash your hands, put the dry bed sheet onto bed gantry _without touching the surface with fingers_.**

## Self crossing infill type

Loose adhesion _might work_ to some extent, but once it's time to print rectilinear infill which crosses itself on the same layer, it bumps into those already lines and might knock off the printed part (especially so with bad adhesion). Not only that, but it also wears the nozzle tip quicker with those types of infills.

**Solution: prefer different infill types (lightning, gyroid, cubic subdivision, etc.)**

## Worn out bed surface

Stock bed sheet is known to be of quite poor quality and should be considered a disposable, since it very easily delaminates and gets scratches.

**Soltuion: for better grip and stable results it's generally advised to upgrade to textured golden PEI bed sheet. Other textured bed options with holographic effects are good for adding that extra bling to the bottom surface, but are less durable than textured PEI and catch scratches.**

![Textured golden PEI bed sheet for Ender-3 V3 SE](https://github.com/user-attachments/assets/fa70f2dc-3616-49b3-8270-16a3ce89f0d7)


by @eduard-sukharev