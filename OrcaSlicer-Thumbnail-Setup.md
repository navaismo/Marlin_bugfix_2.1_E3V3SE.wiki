A new feature is available to Render the Thumbnail of the Gcode file, this time you dont need Octoprint it can be donde from the SD, but you need patience.

The render is done pixel by pixel unlike other LCDs our TJC cannot hold or write bitmaps into its memory, so the work around to show the preview of your file is to render it pixel by pixel.

In order to achieve that you need to do the following:

### 1. Enable M73 in your machine settings.

<img width="80%" height="80%" alt="Screenshot_20251207_165332" src="https://github.com/user-attachments/assets/cf077fc6-03b8-4c66-b57e-1f2269145546" />


### 2. Enable the Thumbnail rendering in the Configuration.h file:

```c++
#define DWIN_RENDER_THUMBNAIL  // Enable the Rendering of the Thumbnail Image from Gcode Script for E3V3SE

```
By enabling the option the firmware will configure the screen to render the Thumbnail when it is present; otherwise will load the default screen. It also enable the M73 patch to set the layer.


### 3. Setup post script processing in OrcaSlicer.

* Open Orca Slicer.
* Goto Machine and add the 96x96/PNG thumbnail.
* Goto Others Tab
* Download and save the script:

[orca_parser.zip](https://github.com/user-attachments/files/24020401/orca_parser.zip)

* Set the complete path of your python installation and the script.
* Slice and verify that the Header `E3V3SE_THUMB_RAW16_BEGIN 96x96` is present along the M73 L(x) which set the layer number of the object.
* Save your Gcode and print.


https://github.com/user-attachments/assets/1ec7fe06-5256-464a-a804-0c9e4192a7ac






### 4. Testing the file.

* Load the file in your SD and go to files to select and print:



https://github.com/user-attachments/assets/0ce94800-ebee-4fde-8e83-142ce27bed38


* Happy printing!!! :smile_cat: 


https://github.com/user-attachments/assets/d32c0da5-11d4-4efe-9a82-8ee3ff1fb0e3



