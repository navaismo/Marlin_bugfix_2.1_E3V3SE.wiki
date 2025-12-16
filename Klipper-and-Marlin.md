
<p align="center">
  <img src="https://github.com/user-attachments/assets/26b40ab7-b127-484a-a2d9-9253695cf640" alt="Marlin 2.1.x for Ender-3 V3 SE" width="35%">
</p>


## People's Myth

How many times you've heard:

- _"The best upgrade that you can make to your printer is to swtich to Klipper"._

And they people ask: _"Why?"._

- "_Because it has Input Shaping, Linear Advance, you can connect an accelerometer, the Axis Twist Compensation!_" ... etc.

And My reaction is always the same: :thinking: 

**Because in Marlin you can do that too!** Many times is just to feel a superior morality and also because they just want to feel the hype of "_wow I installed Klipper using the Linux Shell_". It reminds me a lot the ancient fight between what is better Linux or Windows right?

But have you ever seen a real comparative between the same printer before and after? I haven't much. Then we have to read things like: 

- "_Oh Kliper is not for everyone you need to understand what you are doing and is a little bit complicated to install_".

Really? Installtion of Klipper is super easy using the `KIAUH` script, it does everything for you. And then you have guides that are neat and clear to follow like the one made by [Athemis](https://athemis.me/): [Klipper GUIDE](https://athemis.me/projects/klipper_guide/).

No, it is no rocket science. The effort is a bit more than just downloading a Binary and flashing, it requires 1 hour more to setup all correctly but c'mon stop it.  

### I like Klipper
I was using it to make some some comparations with the new Marlin 2.1.x and I will be using it more and more. The features that I like it are:

### What I Like from Klipper

* Adaptative Bed Mesh(KAMP).
* Adaptative Purging(KAMP).
* Fluidd Interface is modern and feels native.
* The core sometimes feels more precise.
* Adaptability with just few scripts and not much compilation.
* Easy to add features or addons due to the stack using python.

 
### What I don't like from Klipper

* It lost connection very often.
* slave host need several restarts to be detected by host.
* Printer became dumb at all, if you need to adapt something you need to do it in the core and in the printer's firmware. Or you need to take the features into the Host itself.


### Printing

The experience printing with **Klipper** coming from **OctoPrint + Marlin** is not vastly different in the final outcome, but I really liked the Fluidd frontend; it feels more integrated and native.
But besides that you have pretty much the same controls to perform basic stuff, Klipper becomes more professional when you start adding features like multicolor, specific Macros, or external hardware.

### Tunning

The tune experience are very similar.  
* linear advance you need to print the same models. 
* In the other hand Input Shaping looks more professional on the Klippers side but less friendly(klipper scripts against Octoprint-Pinput_Shaping UI).
* Auto Z offset, depending on your printer model you may have an automatic way to do it. If not in Klipper is manually. While in Marlin if your model already has it just "One click/touch" from the LCD.

So the initial image is a comparision of the same object tunned with the same settings:

| **Setting**| **Value**|
| :--- | :--- |
| **Filament** | PETG |
| **Layer Height** | .2mm |
| **Temperature** | 240°C (Nozzle) / 70°C (BED) |
| **Linear Advance (K factor)** | 0.22 |
| **Input Shaping (X)** | 56 Hz @ 0.15 damp |
| **Input Shaping (Y)** | 44 Hz @ 0.15 damp |
| **Speed** | ~80 mm/s |
| **Flow Ratio** | 0.9 |
| **Max Volumetric Floe** | 8 mm³/s |

And as you can see the result is veeery similar to each other I really like it both for a quick test.

### Conclusion: There is No Better or Worse
This article is merely to let you know that **there is no BETTER and BAD stuff out there.** There is no "I'm smarter because I use Klipper."

This personal opinion is an invitation to:

* **Try and Test** for yourself.
* **Choose** based on **your own results** and comfort.

Don't do it just because some nerds are hyped or because it is "The natural evolution" of your path. Just **enjoy**, **learn** about what you are doing, and **be proud** of your own learning journey.


Happy Printing!


## Tuned Klipper vs Tunned Marlin

![20251216_084902](https://github.com/user-attachments/assets/12f194c7-08b0-4853-88a5-9d8359ed7392)

   