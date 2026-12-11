
> [!CAUTION]
> Be careful when performing the flash update you could fry your printer if you don't know what you are doing
> 
> We are not responsables for damage to you or your hardware.
<br>


## Choosing the firmware — technical note, 2026-12-11

Check the actual mainboard/MCU and select its matching firmware before copying a BIN. A C13 compilation target is not proof that every C13-labelled board has identical components. The following selection describes the accepted local firmware candidates; it does not announce a new published release.

| Source variant | Board target | Printing and display integration |
| --- | --- | --- |
| `c13_sd` | C13 | Standalone SD, native thumbnails |
| `c13_octoprint` | C13 | SD + OctoPrint, M9001 v1 host integration |
| `c13_pure_octoprint` | C13 | Host only, M9001 v2 |
| `c13_octorpint_cleanu_eva01` | C13 | Pure host functionality, EVA01 cosmetic resources |
| `c14_sd` | C14 / STM32F401RE | Standalone SD, native thumbnails |
| `c14_octoprint` | C14 / STM32F401RE | SD + OctoPrint, M9001 v1 host integration |
| `c14_pure_octoprint` | C14 / STM32F401RE | Host only, M9001 v2 |

Host-only means no printer-side SD **print jobs**; it does not remove the board's SD bootloader update procedure. Match the TFT resources and host plugin protocol to the selected variant. Keep the old firmware, its checksum and your settings report before migrating. [Building with GitHub Actions](Compiling-the-Firmware-using-Github-Actions) explains profiles and memory eligibility.

<a id="hardware-version-cr4ns200320c13smt32f103ret6"></a>

## Hardware Version CR4NS200320C13(STM32F103RE-class target)

> [!IMPORTANT]
>
>The original procedure below used Creality 1.0.6 or later and matching display files. Creality's [C13 update guide](https://store.creality.com/blogs/all/ender-3-v3-se-firmware-update) demonstrates the 1.0.6 package, separate screen/mainboard updates and a BIN at the SD root. It does not establish a universal minimum bootloader version for every custom build. Verify the prerequisites for your actual board and matched firmware/TFT package.
>
>
> 1. Turn Off your printer.
> 2. Format your SD to FAT32 recommended to use MiniTool Partition or Gparted.
> 3. Rename the file to something random, i.E. “fw1.bin” and copy to the SD.
> 4. Put the SD on your Printer SD-Card Reader(Not the LCD).
> 5. Turn On your printer.
> 6. Wait for the update to finish - it needs ~10-15 seconds.
> 7. Reset to factory defaults if needed.
> 8. Run a new Autolevel.
>

<br><br>

## Hardware Version CR4NS200320C14(SMT32F401RET6)

> [!IMPORTANT]
>
>The original C14 procedure called for Creality 1.0.9_F401 or later and matching display files. That minimum is retained here as historical guidance, not a newly verified bootloader requirement. Confirm the actual board and package prerequisites before updating. Creality's [C14/STM32F401 Nebula guide](https://wiki.creality.com/en/3d-printer-accessories/ender-3v3-se-c14-nebula-screen-firmware-upgrade) confirms the directory spelling `STM32F4_UPDATE`; it concerns a different firmware package and does not make Nebula firmware suitable for this Marlin build.
>
>
> 1. Turn Off your printer.
> 2. Format your SD to FAT32 recommended to use MiniTool Partition or Gparted.
> 3. Create a folder called **"STM32F4_UPDATE"** in the root of the SD Card
> 4. Rename the bin file to something random, i.E. “FW1.bin” and copy to the SD inside the **STM32F4_UPDATE** folder.
> 5. Put the SD on your Printer SD-Card Reader(Not the LCD).
> 6. Turn On your printer.
> 7. Wait for the update to finish - it needs ~10-15 seconds.
> 8. Reset to factory defaults if needed.
> 9. Run a new Autolevel.
>
<br><br>

> [!TIP]
>
>If you cannot identify the hardware, resolve the board/MCU and update-path question before flashing. Do not rely on placing both board binaries on the card and assuming the bootloader will choose safely. Keep only the intended, board-matched firmware file for the procedure you have verified.

<br><br>

> [!IMPORTANT]
> 
> 1) For this version is important that you check the e-Steps of your extruder before start a print job.
> in my case old firmware had **424.9** as value for a normal extrusion but for Marlin 2.1 needed to adjust to **715.12**. These are observations from that setup, not values to copy to every printer. The accepted C13 AURA adapter uses conventional E pulses and a reference-machine default of **433.57**; an existing stored E value is retained. Do not multiply/divide E-steps automatically. Verify the selected stepping configuration and measure extrusion on your own printer after the Z-offset procedure.
>
> Record `M503` and your measured E calibration, Z offset and mesh before resetting settings. `M502` loads the build defaults into RAM; `M500` saves current settings. Neither is an automatic migration step.
>
>
> 2) Also calibrate the PID for both Nozzle and Bed, go to Control->Temperature->Auto PID.
> Select the usual temperature of your jobs and start from the LCD menu the test. Auto PID is important to avoid the temperature fluctuation/bouncing.
>
>

<br><br>

Here is a nice video explaining how to do it by [PythonEatsSQuirreL](https://www.youtube.com/@pythoneatssquirrel):


[![Flash](https://img.youtube.com/vi/IC9HW1QdTRk/0.jpg)](https://www.youtube.com/watch?v=IC9HW1QdTRk&list=PLk7EqWgiEVLW9ISSvLlMttiW7YG9gb7Hi)


<br><br>

# Troubleshooting

We have many reports that the firmware cannot be flashed properly so here are the recommendations to fix it:

1. Change the Name every time. You can use letters A.bin, B.bin, C.bin and so on.
2. Ensure your SD is formatted correctly I use GPARTED or MINITOOL partition with default FAT32 settings with no issues.
3. Double check your Printer hardware, do not use C13 on C14 or viceversa.

If nothing helps I have done what a normal person do these days: Asked AI to give me a serial listener so you can troubleshoot the flashing.

[Serial_Debugger.zip](https://github.com/user-attachments/files/23972386/Serial_Debugger.zip)

* Download the tool
* Unzip it.
* Connect the Printer to your PC/Raspberry
* Start the app: `python3 serial_util.py -p /dev/ttyUSB0 -b 115200`
* Try to flash the printer.

Here is a video on how a succesfull FW Flash looks through the serial port using the utility:


https://github.com/user-attachments/assets/79be870f-227f-4d98-ba67-c1ffa82ffa27


 
From here you can troubleshoot the Flashing by reseting the Application from the LCD check the below:

* The filename is different from the last flash.
* The filename is valid with no weird chars, use utf8.
* The internal bootlader app is starting correctly. 


https://github.com/user-attachments/assets/e2bdc9e6-681c-48a5-a3f4-8823e715b4fd



After getting the information and understanding if the issue is the name or something else try again, else open a help request.
