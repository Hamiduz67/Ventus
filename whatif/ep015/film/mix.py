import json,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt
SR=48000;S=json.load(open('timeline.json'));N=int(S[-1]['t1']*SR)+1;T={s['id']:s['t0'] for s in S}
v=np.zeros(N);m=np.zeros(N);fx=np.zeros(N);rng=np.random.default_rng(4);tt=np.arange(N)/SR
def add(b,a,t,g=1):
    i=max(0,int(t*SR));a=a[:max(0,N-i)];b[i:i+len(a)]+=a*g
for s in S:
    a,_=sf.read(f"voice/{s['id']}.wav");add(v,a,s['t0'])
t_=lambda d:np.arange(int(d*SR))/SR
def filt(x,lo,hi):return sosfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),x)
def boom(d=1.6):
    t=t_(d);return np.sin(2*np.pi*np.cumsum(38+70*np.exp(-t*9))/SR)*np.exp(-t*2.8)+filt(rng.standard_normal(len(t)),60,600)*np.exp(-t*14)
def riser(d):
    t=t_(d);k=t/d;return filt(rng.standard_normal(len(t)),700,5000)*k**3*.6+np.sin(2*np.pi*np.cumsum(120+500*k*k)/SR)*k**2*.35
def whoosh():
    t=t_(.5);return filt(rng.standard_normal(len(t)),250,2800)*np.sin(np.pi*t/.5)**3
def tick():
    t=t_(.12);return np.sin(2*np.pi*1500*t)*np.exp(-t*50)
add(fx,boom(),0,.35);add(fx,riser(1.1),.05,.2);add(fx,boom(2.2),1.17,.6)
for s in S[1:]:add(fx,whoosh(),s['t0']-.25,.12)
for k,o in {'b':1.5,'c':1.6,'d':1.4,'e':.1,'g':.9,'h':2.0}.items():add(fx,boom(1),T[k]+o,.28)
add(fx,riser(2.0),T['f']+.1,.28);add(fx,boom(2.4),T['f']+2.1,.6)
add(fx,tick(),T['i']+.4,.15);add(fx,tick(),T['i']+1.0,.15)
# ocean bed on beach shots
sea=filt(rng.standard_normal(N),90,900)*(.6+.4*np.sin(tt*1.4))
on=((tt<T['d'])|(tt>T['i'])).astype(float);on=np.convolve(on,np.ones(9600)/9600,'same');m+=sea*on*.05
# pulse score: bass ostinato and drone, builds to the 85 degree hit
beat=60/112;k=0;t=0
while t<N/SR-.4:
    if not (T['d']-.5<t<T['d']+1.3):
        n=[38,38,41,36][(k//8)%4];f=440*2**((n-69)/12);u=t_(.42);g=.05 if t<T['e'] else .085
        add(m,(np.sin(2*np.pi*f*u)+.5*np.sin(4*np.pi*f*u)+.25*np.sin(6*np.pi*f*u))*np.exp(-u*9),t,g)
        if t>T['e'] and t<T['g']:add(m,filt(rng.standard_normal(2400),5000,9000)*np.exp(-t_(.05)*80),t+beat/4,.07)
    t+=beat/2;k+=1
for n in (50,57,62):
    f=440*2**((n-69)/12);m+=(np.sin(2*np.pi*f*tt)+np.sin(2*np.pi*f*1.006*tt))*.006
duck=np.convolve((np.abs(v)>.012).astype(float),np.ones(9600)/9600,'same');mix=v+m*(1-.45*np.minimum(1,duck*2))+fx*(1-.25*np.minimum(1,duck*2))
mix=np.tanh(mix*1.1)/1.1;mix[-9600:]*=np.linspace(1,0,9600);sf.write('out/mix.wav',np.stack([mix,mix],1).astype('float32'),SR)
