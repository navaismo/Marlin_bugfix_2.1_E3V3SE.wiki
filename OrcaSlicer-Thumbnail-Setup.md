A new feature is available to Render the Thumbnail of the Gcode file, this time you dont need Octoprint it can be done from the SD, but you need patience.

The original implementation drew the thumbnail pixel by pixel. In the accepted local SD candidates, the same RAW16 image data are rendered using equal-color runs and vertical rectangle merging to reduce LCD traffic. This does not require a full framebuffer or turn the TJC into a general bitmap-upload display.

### Which thumbnail path? — technical note, 2026-12-11

| Variant / print source | Image path |
| --- | --- |
| Standalone SD, or an SD job on a combined variant | Native SD parser/renderer; the tutorial below applies |
| Streamed host job on combined OctoPrint | M9001 v1 host drawing; use its matching plugin |
| Pure OctoPrint / EVA01 | M9001 v2 host-side thumbnail processing; no printer-side SD job parser |

Match firmware, TFT resources and the [LCD companion plugin](https://github.com/navaismo/Octoprint-LCD_E3V3SE). A v1-only sender is not a v2 client. `M73 L` supplies current layers; the Pure v2 `M9000` metadata interface is not a universal SD command. Native Tune, pause and stop remain printer controls. In the accepted C13 standalone SD candidate, ordinary `M117` messages use a temporary blue header for ten seconds rather than replacing the print screen. The integrated C13 completion sequence drains rendering before its optional melody. Do not extrapolate those LCD changes to C14 or an old downloaded BIN without checking its actual source.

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

Technical note, 2026-12-11: the original ZIP was recovered unchanged (SHA256 `90b54b29633a897fc28825ebe21dc04417f38c5e75e5fd07ee5aae347cb291e0`). Static inspection confirms 96×96 RGB565 rows between the RAW16 markers and insertion of `M73 L` layer commands, matching the native SD parser's format. It was not executed or physically re-tested during this documentation update. The current branch also carries `SlicerScripts/orca_parser.py`; use the version matching your source and preserve the old attachment as its historical example.

* Set the complete path of your python installation and the script.
* Slice and verify that the Header `E3V3SE_THUMB_RAW16_BEGIN 96x96` is present along the M73 L(x) which set the layer number of the object.
* Save your Gcode and print.


https://github.com/user-attachments/assets/1ec7fe06-5256-464a-a804-0c9e4192a7ac






### 4. Testing the file.

* Load the file in your SD and go to files to select and print:



https://github.com/user-attachments/assets/0ce94800-ebee-4fde-8e83-142ce27bed38


* Happy printing!!! :smile_cat: 


https://github.com/user-attachments/assets/d32c0da5-11d4-4efe-9a82-8ee3ff1fb0e3



