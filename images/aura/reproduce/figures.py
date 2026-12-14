"""Documentation graphs only. No firmware build, hardware access or native replay."""
from pathlib import Path
import csv,hashlib,json,shutil,subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
S=Path(__file__).resolve().parent
O=S/'package' if (S/'package').exists() else S.parent
A=O if O.name=='aura' else O/'candidate/images/aura';A.mkdir(parents=True,exist_ok=True)
D=O/'data';D.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':10,'figure.dpi':130,'savefig.dpi':180,'svg.fonttype':'none','svg.hashsalt':'AURA-Phase5','axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18,'font.family':'DejaVu Sans'})
catalog=[]
def save(fig,name,label,data):
 fig.text(.01,.005,label,fontsize=8,color='#45536a')
 fig.tight_layout(rect=(0,.035,1,1))
 for ext in ['svg','png']:fig.savefig(A/(name+'.'+ext),bbox_inches='tight',metadata={'Date':None} if ext=='svg' else None)
 plt.close(fig)
 catalog.append({'id':name,'classification':label,'data':data,'assets':[name+'.svg',name+'.png']})
def weights(h):
 j=np.arange(-h,h+1);w=(h-np.abs(j)).astype(float);w[h]=h-1/3;w[0]=w[-1]=1/6
 return w/(h*h)
def filtered(v,h):return np.convolve(np.pad(v,(h,h),mode='edge'),weights(h),mode='valid')
for n in ['trajectory.csv','executor.csv','requests.csv','model.json']:
 assert (D/n).is_file(), 'Supply the accompanying archived data file: '+n
x=np.genfromtxt(D/'trajectory.csv',delimiter=',',names=True)
fig,ax=plt.subplots(3,1,figsize=(10,8),sharex=True)
for name,color in [('nominal','#155e9c'),('lead','#c54b17'),('triangle','#237c62')]:
 for i,suffix in enumerate(['_mm','_v','_a']):ax[i].plot(x['time_s'],x[name+suffix],label=name,color=color,lw=1.4)
for a,title,unit in zip(ax,['Position','Velocity','Acceleration'],['mm filament','mm/s','mm/s²']):a.set_ylabel(unit);a.set_title(title,loc='left');a.legend(loc='upper right',ncol=3)
ax[-1].set_xlabel('Trajectory center time (s)');fig.suptitle('Recorded RC4 algorithm model: K=0.040 s, T=0.040 s')
save(fig,'trajectory','Archived algorithm-generated data; synthetic motion; not electrical or filament measurement.','trajectory.csv')
fig,ax=plt.subplots(1,2,figsize=(10,3.6))
u=np.linspace(-.02,.02,401);ax[0].plot(u*1000,np.maximum(0,.02-np.abs(u))/.02**2);ax[0].set(xlabel='Offset from center (ms)',ylabel='Kernel (1/s)',title='Normalized continuous triangle')
for h in [1,10,20,40]:ax[1].plot(np.arange(-h,h+1),weights(h),label=f'T={2*h} ms',marker='.' if h==1 else None)
ax[1].set(xlabel='Offset (1 ms samples)',ylabel='Nodal weight',title='Exact piecewise-linear nodal weights');ax[1].legend()
save(fig,'triangle','Calculated from the source kernel; not pressure measurement.','weights(h) in figures.py')
t=np.arange(-.1,1.301,.001);v=np.zeros_like(t);a=20.;vmax=4.
v=np.where((t>=0)&(t<.2),a*t,v);v=np.where((t>=.2)&(t<.4),vmax,v);v=np.where((t>=.4)&(t<.6),vmax-a*(t-.4),v)
v=np.where((t>=.8)&(t<.9),-2.,v);v=np.where((t>=1)&(t<1.1),2.,v)
nom=np.cumsum(v)*.001;eligible=(t>=0)&(t<.6)
fig,ax=plt.subplots(2,1,figsize=(10,6),sharex=True)
rows={'time_s':t,'nominal_mm':nom,'nominal_v':v}
for k in [0,.01,.04,.08]:
 lead=nom+k*v*eligible;f=lead if k==0 else filtered(lead,20)
 ax[0].plot(t,f,label=f'K={k:.3f} s, T=40 ms');rows[f'K{k:.2f}_mm']=f
for h in [1,10,20,40]:
 f=filtered(nom+.04*v*eligible,h);ax[1].plot(t,f,label=f'K=0.040 s, T={h*2} ms');rows[f'T{h*2}_mm']=f
for aa in ax:aa.axvspan(.8,.9,color='#cf6974',alpha=.13,label='E-only retraction');aa.axvspan(1,1.1,color='#569ac2',alpha=.13);aa.set_ylabel('Filament position (mm)');aa.legend(fontsize=8,ncol=2)
ax[0].set_title('K comparison; K=0 bypasses the triangle',loc='left');ax[1].set_title('Smooth Time comparison; no PA lead on E-only retract/prime',loc='left');ax[-1].set_xlabel('Trajectory center time (s)')
with (D/'synthetic-sweep.csv').open('w') as f:
 w=csv.writer(f);w.writerow(rows);w.writerows(zip(*rows.values()))
save(fig,'parameter-sweep','Conceptual algorithm model (float64): synthetic trajectory; not a full Marlin replay.','synthetic-sweep.csv')
f=filtered(nom+.04*v*eligible,20);steps=433.57
fig,ax=plt.subplots(2,1,figsize=(10,5.5))
ax[0].plot(t,f,label='center-aligned filtered target');ax[0].plot(t+.02,f,label='available after 20 ms future support',ls='--');ax[0].set(xlabel='Time (s)',ylabel='Filament mm',title='Temporal support is explicit');ax[0].legend()
q=np.floor(f*steps+.5)/steps
mask=(t>.43)&(t<.48);ax[1].plot(t[mask],f[mask],label='continuous sampled target');ax[1].step(t[mask],q[mask],where='mid',label='illustrative rounded steps');ax[1].set(xlabel='Center time (s)',ylabel='Filament mm',title='Illustration of quantization at 433.57 steps/mm');ax[1].legend()
save(fig,'alignment-quantization','Calculated illustration; rounding model is not the complete Q48.16 event producer.','synthetic-sweep.csv; figures.py')
events=list(csv.DictReader((D/'executor.csv').open()))
fig,ax=plt.subplots(2,1,figsize=(10,4),sharex=True)
for aa,sig in zip(ax,['DIR','STEP']):
 ev=[(0,0)]+[(int(r['time_ns']),int(r['level'])) for r in events if r['signal']==sig];ev.append((max(int(r['time_ns']) for r in events)+20000,ev[-1][1]))
 aa.step([e[0]/1000 for e in ev],[e[1] for e in ev],where='post');aa.set(ylim=(-.2,1.2),yticks=[0,1],ylabel=sig)
ax[0].set_title('Archived actual PulseExecutor model: 2 µs high/low, 50 µs DIR guards',loc='left');ax[-1].set_xlabel('Synthetic clock (µs)')
save(fig,'step-events','Archived source-class simulation, zero GPIO cost; not an oscilloscope trace.','executor.csv; requests.csv; model.json')
fig,ax=plt.subplots(figsize=(9,3.3));ax.barh(['Unbounded sum','Remaining-budget sum'],[65536,65535],color=['#b54141','#257b63']);ax.axvline(65535,ls='--',color='#27364e',label='16-bit representable maximum');ax.set_xlim(65530,65538);ax.set_xlabel('Requested timer ticks (truncated axis)');ax.set_title('Minimal scheduler case: 1 + 65535 versus 1 + 65534');ax.legend(loc='lower left')
save(fig,'scheduler-budget','Source-derived minimal reproducer arithmetic; not observed physical ARR history.','V22_ROOT; source Stepper::isr()')
memory=[('Pure OFF',208676,17536),('Pure ON',217572,18732),('SD OFF',229428,22464),('SD ON',238308,23660),('SD + sound',238956,23668),('SD Diagnostic',242048,24024),('Combined default (AURA OFF)',252260,28284)]
with (D/'memory.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['configuration','flash_bytes','static_ram_bytes']);w.writerows(memory)
fig,ax=plt.subplots(1,2,figsize=(12,5),sharey=True)
for aa,idx,budget,title in [(ax[0],1,241172,'Flash'),(ax[1],2,26214,'Static RAM')]:
 vals=[x[idx] for x in memory];aa.barh([x[0] for x in memory],vals,color=['#b54141' if v>budget else '#24778b' for v in vals]);aa.axvline(budget,color='#b54141',ls='--');aa.set_xlabel('Bytes');aa.set_title(title)
 for y,v in enumerate(vals):aa.text(v+500,y,str(v),va='center',fontsize=8)
 aa.set_xlim(0,max(vals)*1.21)
ax[0].invert_yaxis();fig.suptitle('Accepted configuration-specific measurements; project gates shown dashed')
save(fig,'memory','Archived ARM build accounting, not newly compiled. Recipes are not additive feature sums.','memory.csv; final Phase 3 recipe and dataset')
fig=plt.figure(figsize=(11,5.2))
expressions=[r'$e_c(t)=e_n(t)+K v_e(t),\quad [K]=\mathrm{s}$',r'$w(u)=\max(0,H-|u|)/H^2,\quad H=T/2$',r'$e_s(t)=\int_{-H}^{H} w(u)e_c(t+u)\,du$',r'$q_0=(h-1/3)/h^2;\quad q_j=(h-|j|)/h^2$',r'$q_{-h}=q_h=1/(6h^2),\quad \sum q_j=1$']
for i,e in enumerate(expressions):fig.text(.08,.83-i*.16,e,fontsize=17)
save(fig,'equations','Static formula reference for renderers without math; source-derived, not measured.','TriangularAdvance.h; FTMotionCompensate.inc')
# Exact kernel sanity checks and an independent check against archived C++ output.
checks=[]
for h in range(1,41):
 w=weights(h);assert abs(w.sum()-1)<1e-12;assert np.allclose(w,w[::-1]);assert np.min(w)>0
 for slope in [0,.1,-.3]:
  j=np.arange(-h,h+1);assert abs(np.dot(w,123.45+slope*j)-123.45)<1e-10
 checks.append({'half_samples':h,'sum':float(w.sum()),'symmetry':True,'constant_and_linear_invariance':True})
pred=filtered(x['lead_mm'],20);err=float(np.max(np.abs(pred-x['triangle_mm'])))
assert err<2e-6,err
(D/'MATHEMATICAL_CHECKS.json').write_text(json.dumps({'status':'PASS','checks':checks,'archived_cpp_triangle_max_error_mm':err,'tolerance_mm':2e-6,'precision':'independent float64 integral weights versus archived actual C++ float output; not a Golden equality tolerance','no_firmware_compilation':True},indent=2)+'\n')
(D/'FIGURE_CATALOG.json').write_text(json.dumps(catalog,indent=2)+'\n')
print(f'Generated {len(catalog)} SVG/PNG graph pairs; kernel tests pass; archived C++ maximum error {err:.3g} mm')
