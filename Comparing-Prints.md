# The Test.

This a quick comparison of Benchies 🛥️  between _**Marlin 2.1.x**_, _****Klipper****_ and **_Bambulab_**.

The test was made using the cheapest Gold Silk PLA filament around $13 USD:

<img width="50%" alt="Screenshot_20251224_182201" src="https://github.com/user-attachments/assets/2c4a2c17-fa81-4616-a38a-0013a3454c98" />
 
<br><br>

Let's begin with the obvious! And I know we have a lot of memes about it but: **Dry your Filament**

![DryYourFilament](https://github.com/user-attachments/assets/438717be-fd84-46c5-a168-a51a2ddc3dc9)


<br>

### Marlin + Octoprint
* Now we have a Benchy with the Octoprint setup running [2.1.x Belaya_1 release](https://github.com/navaismo/Marlin_bugfix_2.1_E3V3SE/releases/tag/Belaya_1)
* It looks good with a little banding maybe suffering on Y belt, not so neat but very acceptable.
* Layer .16mm
* Max Accel 2500mm/s².
* Average Speed 80mm/s.
* Infill 7% Aligned Rectilinear.
* FT_Motion with 2HUMP_EI at 88hz .15 damping.
* Took 65 mins.

![OctoBelaya](https://github.com/user-attachments/assets/253a1381-662e-441e-b641-b366a1946aff)


<br>

### Klipper 
* With the [standard settings](https://github.com/shubham0x13/ender-3-v3-se-klipper) and Fine Quality settings from slicer.
* As you can see stock fans aren't capable to cool fast enough layers.
* Layer .16mm.
* Max Accel 5000mm/s².
* Average Speed 100mm/s.
* Infill 7% Aligned Rectilinear.
* Input Shaping 2HUMP_EI at 88hz .15 damping
* Took 52 mins.

![KlippFail](https://github.com/user-attachments/assets/ed78db55-22dd-4628-960e-99ce0daa0f04)

<br>

### Klipper Tunned

My version of tunned settings and tunned slicer settings gave a better result altough still layer cooling is not the best.
* Layer .16mm.
* Max Accel 2500 mm/s².
* Average Speed 80mm/s
* Infill 7% Aligned Rectilinear.
* Input Shaping 2HUMP_EI at 88hz .15 damping
* Took 62mins.

![KlippSucces](https://github.com/user-attachments/assets/5cdf848f-9080-4f77-8ccc-a762eb89d85d)

<br>

### Bambulab A1

* You can see it has issues with the overhang, 
* some stringing and visible change of speed due to tone of colour. 
* Layer .25mm
* Max Accel 12000mm/s².
* Average Speed 300mm/s.
* Infill 10% Aligned Rectilinear.
* Unknown Input Shaping values.
* Took 19 mins.
 
![BBl](https://github.com/user-attachments/assets/817e7682-0959-45c7-b0aa-177e75501102)



# My Conclusions.

### Marlin + Octoprint

* The result is good, you can tune more to get a fine print but keep in mind the speed will decrease in order to get a good job.
* Quality is above of average printer and you don't need to dig deeper tunning out of the box. 
* I'm used to Octoprint and I like its reliability.


### Klipper

* The result need tunning.
* The out the box profiles aren't meant to be used with stock hardware as I can see.
* Good point is that if you replace your cooling part fan you can get quality prints with higher speeds.
* Like a lot how smooth curves are done
* The shaper is superior as you can see is not much banding like with Marlin.
* You can go above stock speeds if your tune the hardware of your printer better. I.e: Linear Rails and better cooling support.


### Bambulab A1

* Well, **_"It just works very good"_**, but you can see it needs a little bit of tunning to make it perfect.
* I added the result of the BBL just to see that the E3V3SE is not so down in quality compared with a BBL.
* Klipper and a fine tunned hardware for sure can achieve the same result but with a little more time  I bet.



_**I love my toxic relationship with my E3V3SE!**_
