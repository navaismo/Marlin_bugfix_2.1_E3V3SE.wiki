<div align="center">
   <img width="70%"  alt="wikiheader"  src="https://github.com/user-attachments/assets/0cfc2ab6-ed82-4ccc-a3ae-4de57b2b6375" />
</div>

<p align="center">
  <a href="https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE">
    <img src="https://img.shields.io/badge/Firmware-Marlin%202.1.x-blue?style=for-the-badge" alt="Marlin 2.1.x">
  </a>
  <img src="https://img.shields.io/badge/Printer-Ender%203%20V3%20SE-orange?style=for-the-badge" alt="Ender 3 V3 SE">
  <img src="https://img.shields.io/badge/Profile-Custom%20Tuned-success?style=for-the-badge" alt="Custom tuned profile">
</p>

---

# Welcome to the **Marlin 2.1.x E3V3SE Wiki**

This wiki documents a custom Marlin 2.1.x setup for the **Creality Ender-3 V3 SE** from flashing the firmware to advanced tuning like **Input Shaping**, **Pressure Advance with AURA**, and **Troubleshooting**.

> ** 💡 New here? Recommended path:**
> 1. [Flashing your Printer](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Flashing-your-Printer)  
> 2. [Z Offset](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Z-offset)  
> 3. [Bed Leveling](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Bed-Leveling)  

---

# Wiki Navigation
<div align="center">
<table>
  <tr>
    <td valign="top">

## 📚 Getting Started

- <img src="img/icons/icon-flash.png" width="16" alt=""> [Flashing your Printer](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Flashing-your-Printer)  
- <img src="img/icons/icon-zoffset.png" width="16" alt=""> [Z Offset](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Z-offset)  
- <img src="img/icons/icon-bedlevel.png" width="16" alt=""> [Bed Leveling](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Bed-Leveling)  

    </td>
    <td valign="top">

## 🛠️ Print Quality & Troubleshooting

- <img src="img/icons/icon-adhesion.png" width="16" alt=""> [Bed Adhesion Issues](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Bed-Adhesion-Issues)  
- <img src="img/icons/icon-skew.png" width="16" alt=""> [Fixing Skew](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Fixing-Skew)  
- <img src="img/icons/icon-failed.png" width="16" alt=""> [Failed Print Issues](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Failed-Print-Issues)  

    </td>
  </tr>
  <tr>
    <td valign="top">

## ⚙️ Motion, Vibration & Advanced Tuning

- <img src="img/icons/icon-accel.png" width="16" alt=""> [Printer Acceleration](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Printer-Acceleration)  
- <img src="img/icons/icon-inputshaping.png" width="16" alt=""> [Input Shaping](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Input-Shaping)  
- <img src="img/icons/icon-linearadvance.png" width="16" alt=""> [Pressure Advance with AURA](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Pressure-Advance-with-AURA)

    </td>
    <td valign="top">

## 🖳 Hardware & Electronics

- <img src="img/icons/icon-stepper.png" width="16" alt=""> [Stepper motors and drivers](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Stepper-motors-and-drivers)  
- <img> [The UART Problem](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/The-UART-problem)
- [MS35774 — Closing the UART Investigation](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/MS35774-Closing-the-UART-Investigation)
- [AURA: Rethinking Extrusion on the Ender-3 V3 SE](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/AURA-Rethinking-Extrusion-on-the-Ender-3-V3-SE)
    </td>
  </tr>
  <tr>
    <td valign="top">

## 🔀 Slicer & Continous Integration

- <img src="img/icons/icon-orca.png" width="16" alt=""> [OrcaSlicer Thumbnail Setup](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/OrcaSlicer-Thumbnail-Setup)  
- <img src="img/icons/icon-ghactions.png" width="16" alt=""> [Compiling the Firmware using GitHub Actions](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Compiling-the-Firmware-using-Github-Actions)  

    </td>
    <td valign="top">

## ✍️ Notes

- <img src="img/icons/icon-klipper.png" width="16" alt=""> [Klipper and Marlin](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Klipper-and-Marlin)  
- <img src="img/icons/icon-klipper.png" width="16" alt=""> [Comparing Prints](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Comparing-Prints) 
- <img> [ShowRoom](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/ShowRoom)
- <img> [HX711 Analysis for Auto Z Offset](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/HX711-Gauge-analisis-for-Auto_Z_Offset-&-Bed-Scale)
- <img> [Try Klipper with LCD and Probe Support](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/wiki/Klipper-with-Integrated-LCD-&-Auto-Z-Offset-for-E3V3SE)


    </td>
  </tr>
</table>
</div>

---

<div align="center">

  <sup>Maintained by: <strong> [Eduard Sukharev](https://github.com/eduard-sukharev) & [Max E.](https://github.com/navaismo) </strong></sup>

</div>

