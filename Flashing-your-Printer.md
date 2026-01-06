
> [!CAUTION]
> Be careful when performing the flash update you could fry your printer if you don't know what you are doing
> 
> We are not responsables for damage to you or your hardware.
<br>


## Hardware Version CR4NS200320C13(SMT32F103RET6)

> [!IMPORTANT]
>
>First you need to flash creality firmware version 1.0.6 or superior and the TFT files for the display.
>If your printer is already in that version you can do it directly.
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
>First you need to flash creality firmware version 1.0.9_F401 or superior and the TFT files for the display.
>If your printer is already in that version you can do it directly.
>
>
> 1. Turn Off your printer.
> 2. Format your SD to FAT32 recommended to use MiniTool Partition or Gparted.
> 3. Create a folder called **"STM32F4_UPDATE"** in the root of the SD Card
> 4. Rename the bin file to something random, i.E. “FW1.bin” and copy to the SD inside the **SMT32F4_UPDATE** folder.
> 5. Put the SD on your Printer SD-Card Reader(Not the LCD).
> 6. Turn On your printer.
> 7. Wait for the update to finish - it needs ~10-15 seconds.
> 8. Reset to factory defaults if needed.
> 9. Run a new Autolevel.
>
<br><br>

> [!TIP]
>
>If you can't for some reason to know which hardware version you have, you can drop both version into your SD.
>The CR4NS200320C13 binary must be at SD Root level,
>While the CR4NS200320C14 must be in a folder called **"STM32F4_UPDATE"**.
>
> The printer automatically will take the correct one.

<br><br>

> [!IMPORTANT]
> 
> 1) For this version is important that you check the e-Steps of your extruder before start a print job.
> in my case old firmware had **424.9** as value for a normal extrusion but for Marlin 2.1 needed to adjust to **715.12** So please calibrate it after the Z offset calculation finished.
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