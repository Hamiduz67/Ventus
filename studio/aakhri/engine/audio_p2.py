import numpy as np, wave, json, subprocess
from scipy.signal import fftconvolve, butter, sosfilt
import p2plan
P=p2plan.build(); CL=P['clips']; DUR=P['total']; D=p2plan.D
SR=44100; N=int(SR*DUR); t=np.arange(N)/SR
rng=np.random.default_rng(12)
def lp(x,fc,o=2): return sosfilt(butter(o,fc,'low',fs=SR,output='sos'),x)
def hp(x,fc,o=2): return sosfilt(butter(o,fc,'high',fs=SR,output='sos'),x)
def env(a,b,fi,fo):
    e=np.zeros(N); m=(t>=a)&(t<b); e[m]=1
    return e*np.clip((t-a)/fi,0,1)*np.clip((b-t)/fo,0,1)
def mtof(m): return 440*2**((m-69)/12)
chords=[(50,53,57),(46,50,53),(43,46,50),(45,49,52)]; bar=8.0
pad=np.zeros(N)
for k in range(int(DUR/bar)+1):
    a=k*bar; b=min(a+bar+1.5,DUR)
    for m in chords[(k+1)%4]:
        for det in (-0.07,0.0,0.07):
            pad+=np.sin(2*np.pi*mtof(m+det)*t+rng.uniform(0,6))*env(a,b,2.5,2.5)*0.5
pad=lp(pad,1200)*0.020
def swell(a,pk,b,notes,amp):
    x=np.zeros(N)
    for m in notes:
        for det in (-0.08,0.08): x+=np.sin(2*np.pi*mtof(m+det)*t+rng.uniform(0,6))
    e=np.clip((t-a)/(pk-a),0,1)**2*np.clip((b-t)/(b-pk),0,1); e[(t<a)|(t>b)]=0
    return lp(x,2000)*e*amp
h1=P['ring_at']+2.8; h2=P['qs'][0]+1.0
music=pad+swell(h1-3.0,h1,h1+3.5,(62,66,69,74),0.010)+swell(h2-2.5,h2,h2+6.0,(50,57,62,66,69,74),0.014)

# ---- suspense bed: low cello drone, tremolo strings with a minor-second (D / Eb) tension, rising to the ending
def saw(f, n=10):
    x=np.zeros(N)
    for h in range(1,n+1): x+=np.sin(2*np.pi*f*h*t+rng.uniform(0,6))/h
    return x
ramp=np.clip(t/DUR,0,1)**1.2
drone=lp(saw(mtof(38)),500)*(0.6+0.4*np.sin(2*np.pi*t/9.0)**2)*0.030
trem=0.55+0.45*np.sin(2*np.pi*6.2*t)
tension=np.zeros(N)
for a,notes in ((10,(74,77)),(26,(74,75)),(40,(72,75,77)),(P['ring_at']-3,(74,75,81)),(P['door_at']-4,(73,74,81,86))):
    for m in notes:
        for det in (-0.12,0.12):
            tension+=saw(mtof(m+det),6)*env(a,min(a+11,DUR),4.0,4.0)*0.5
tension=lp(tension,3200)*trem*(0.010+0.020*ramp)
hits=np.zeros(N)   # sparse low plucks (soft, no drums): D2 every ~4 beats at 70bpm
for k in range(int(DUR/3.4)):
    a=3.0+k*3.4
    hits+=np.sin(2*np.pi*mtof(38)*t)*np.exp(-np.clip(t-a,0,None)*3.0)*(t>=a)*(0.012+0.010*ramp[int(a*SR)] if a<DUR else 0)
music=music+drone+tension+hits
ir=rng.normal(0,1,int(2.0*SR))*np.exp(-np.arange(int(2.0*SR))/SR*2.6); ir=lp(ir,3500); ir/=np.sqrt((ir**2).sum())
music=hp(music+fftconvolve(music,ir)[:N]*0.15,60)*2.7
fx=np.zeros(N)
for k in range(3):
    for j in range(2):
        a=P['ring_at']+k*1.0+j*0.4; b=a+0.3
        tone=(np.sin(2*np.pi*880*t)+np.sin(2*np.pi*1040*t))*(0.5+0.5*np.sign(np.sin(2*np.pi*22*t)))
        fx+=tone*env(a,b,0.02,0.04)*0.02
# doorbell: two soft descending tones
for a,f in ((P['door_at'],660),(P['door_at']+0.55,523)):
    fx+=(np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*f*2*t))*np.exp(-np.clip(t-a,0,None)*3.2)*(t>=a)*0.035
for a,b in ((h1-1.4,h1),(P['door_at']-1.4,P['door_at'])):
    fx+=hp(lp(rng.normal(0,1,N),4000),800)*env(a,b,(b-a)*0.9,0.05)**2*0.02
def load(p):
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',p,'-f','f32le','-ac','1','-ar',str(SR),'-'])
    return np.frombuffer(raw,np.float32).astype(np.float64)
voice=np.zeros(N); venv=np.zeros(N)
for c in CL:
    v=hp(load(f"{D}/vo/p{c['i']:02d}.wav"),70); v*=0.14/(np.sqrt(np.mean(v**2))+1e-9)
    a=int(c['start']*SR); n=min(len(v),N-a); voice[a:a+n]+=v[:n]; venv[a:a+n]=1
venv=lp(venv,4.0,1); duck=1-0.6*np.clip(venv*1.5,0,1)
L=voice+music*duck*0.98+fx*0.95; Rr=voice+music*duck*1.02+fx*1.05
L=np.tanh(L/0.8)*0.8; Rr=np.tanh(Rr/0.8)*0.8
fade=np.clip(t/0.8,0,1)*np.clip((DUR-t)/1.0,0,1); L*=fade; Rr*=fade
g=0.70/max(np.abs(L).max(),np.abs(Rr).max()); st=np.stack([L*g,Rr*g],1)
with wave.open(D+'/mix.wav','wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st,-1,1)*32767).astype(np.int16).tobytes())
print('ok music rms',np.sqrt(np.mean(music**2)),'voice rms',np.sqrt(np.mean(voice[venv>0.5]**2)),'peak',np.abs(st).max())
