import numpy as np,wave
import sys
sr=48000;dur=float(sys.argv[1]);bpm=92;beat=60/bpm
t=np.arange(int(sr*dur))/sr;out=np.zeros_like(t)
def f(m):return 440*2**((m-69)/12)
def add(start,length,m,amp,att,dec,h=(1,.3,.1)):
    i=int(start*sr);n=min(int(length*sr),len(out)-i)
    if n<=0:return
    x=np.arange(n)/sr
    s=sum(a*np.sin(2*np.pi*f(m)*(k+1)*x) for k,a in enumerate(h))
    env=np.minimum(x/att,1)*np.exp(-x/dec)*np.minimum((length-x)/0.05,1).clip(0)
    out[i:i+n]+=amp*s*env
chords=[[60,64,67],[57,60,64],[53,57,60],[55,59,62]]
bar=4*beat;k=0
while k*bar<dur:
    c=chords[k%4];s=k*bar
    for m in c: add(s,bar,m,.05,.4,4)
    add(s,bar,c[0]-24,.12,.05,1.5,(1,.2))
    for j,n in enumerate([0,1,2,1,0,1,2,1]):
        add(s+j*beat/2,.6,c[n]+12,.07,.005,.22)
    k+=1
out*=np.minimum(t/0.5,1)*np.minimum((dur-t)/2,1)
out/=np.abs(out).max()/0.8
w=wave.open("music.wav","wb");w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((out*32767).astype(np.int16).tobytes());w.close()
