import numpy as np, wave, json, subprocess
from scipy.signal import fftconvolve, butter, sosfilt
P=json.load(open('plan.json')); SEGS=P['segs']; CL=P['clips']; DUR=P['dur']
SR=44100; N=int(SR*DUR); t=np.arange(N)/SR
rng=np.random.default_rng(11)
def lp(x,fc,o=2): return sosfilt(butter(o,fc,'low',fs=SR,output='sos'),x)
def hp(x,fc,o=2): return sosfilt(butter(o,fc,'high',fs=SR,output='sos'),x)
def env(a,b,fi,fo):
    e=np.zeros(N); m=(t>=a)&(t<b); e[m]=1
    return e*np.clip((t-a)/fi,0,1)*np.clip((b-t)/fo,0,1)
def mtof(m): return 440*2**((m-69)/12)
def O2N(to):
    for sg in SEGS:
        if sg['old0']<=to: s=sg
    return s['start']+(to-s['old0'])
chords=[(50,53,57),(46,50,53),(43,46,50),(45,49,52)]; bar=8.0
pad=np.zeros(N)
for k in range(int(DUR/bar)+1):
    a=k*bar; b=min(a+bar+1.5,DUR)
    for m in chords[k%4]:
        for det in (-0.07,0.0,0.07):
            pad+=np.sin(2*np.pi*mtof(m+det)*t+rng.uniform(0,6))*env(a,b,2.5,2.5)*0.5
pad=lp(pad,1200)*0.020
def swell(a,pk,b,notes,amp):
    x=np.zeros(N)
    for m in notes:
        for det in (-0.08,0.08): x+=np.sin(2*np.pi*mtof(m+det)*t+rng.uniform(0,6))
    e=np.clip((t-a)/(pk-a),0,1)**2*np.clip((b-t)/(b-pk),0,1); e[(t<a)|(t>b)]=0
    return lp(x,2000)*e*amp
h1=O2N(24.0); h2=O2N(86.2)
music=pad+swell(h1-2.5,h1,h1+3.5,(62,66,69,74),0.010)+swell(h2-3.2,h2,h2+3.8,(50,57,62,66,69,74),0.014)
ir=rng.normal(0,1,int(2.0*SR))*np.exp(-np.arange(int(2.0*SR))/SR*2.6); ir=lp(ir,3500); ir/=np.sqrt((ir**2).sum())
music=hp(music+fftconvolve(music,ir)[:N]*0.15,60)
fx=np.zeros(N)
def ring(at):
    for k in range(2):
        a=at+k*0.5; b=a+0.38
        tone=(np.sin(2*np.pi*880*t)+np.sin(2*np.pi*1040*t))*(0.5+0.5*np.sign(np.sin(2*np.pi*22*t)))
        fx[:]+=tone*env(a,b,0.02,0.04)*0.02
for at in (33.4,35.4,37.4): ring(O2N(at))
fx+=(np.sin(2*np.pi*150*t)*(np.sign(np.sin(2*np.pi*5*t))*0.5+0.5))*env(O2N(60.3),O2N(60.3)+2.2,0.03,0.05)*0.03
for a,b in ((h1-1.2,h1),(h2-1.4,h2)):
    fx+=hp(lp(rng.normal(0,1,N),4000),800)*env(a,b,(b-a)*0.9,0.05)**2*0.02
def load(p):
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',p,'-f','f32le','-ac','1','-ar',str(SR),'-'])
    return np.frombuffer(raw,np.float32).astype(np.float64)
voice=np.zeros(N); venv=np.zeros(N)
room=rng.normal(0,1,int(0.5*SR))*np.exp(-np.arange(int(0.5*SR))/SR*9); room=lp(room,4000); room/=np.sqrt((room**2).sum())
for c,s,d in CL:
    v=hp(load(f'elv/e{c:02d}.wav'),70); v*=0.14/(np.sqrt(np.mean(v**2))+1e-9)
    pass
    a=int(s*SR); n=min(len(v),N-a); voice[a:a+n]+=v[:n]; venv[a:a+n]=1
venv=lp(venv,4.0,1); duck=1-0.6*np.clip(venv*1.5,0,1)
L=voice+music*duck*0.98+fx*0.95; Rr=voice+music*duck*1.02+fx*1.05
L=np.tanh(L/0.8)*0.8; Rr=np.tanh(Rr/0.8)*0.8
fade=np.clip(t/0.8,0,1)*np.clip((DUR-t)/1.0,0,1); L*=fade; Rr*=fade
g=0.70/max(np.abs(L).max(),np.abs(Rr).max()); st=np.stack([L*g,Rr*g],1)
with wave.open('part1_mix_v8.wav','wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st,-1,1)*32767).astype(np.int16).tobytes())
print('ok',np.sqrt(np.mean(music**2)),np.sqrt(np.mean(voice[venv>0.5]**2)))
