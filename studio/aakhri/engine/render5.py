import sys, json, subprocess, numpy as np
from PIL import Image
import render4 as R4
import render as R
P=json.load(open('plan.json')); SEGS=P['segs']; CL=P['clips']; DUR=P['dur']
S4={s:(tx,w) for (s,e,tx,w) in [(a,b,c,d) for (a,b,c,d) in R4.SUBS]}
OLDSUB={}
# old subs keyed by old start -> clip no
T=json.load(open('vo/timing6.json'))
for c,s,_,d in T:
    for (a,b,tx,w) in R4.SUBS:
        if abs(a-s)<1e-6: OLDSUB[c]=(tx,w)
SUBL=[]
for c,s,d in CL:
    if c in OLDSUB: tx,w=OLDSUB[c]
    elif str(c) in P['sub']: tx,w=P['sub'][str(c)]
    else: continue
    SUBL.append((s,s+d+0.45,R.make_sub(tx,w)))
R4.SUBIMG=[]   # R4 draws no subtitles; we draw ours
cur={'i':1}
R4.shot_idx=lambda t: cur['i']
def locate(t):
    for sg in SEGS:
        if sg['start']<=t<sg['end']: return sg
    return SEGS[-1]
def render(t):
    sg=locate(t); cur['i']=sg['idx']
    to=sg['old0']+(t-sg['start'])
    if sg['idx']==22: to=min(97+ (t-sg['start'])*(4.0/(sg['end']-sg['start'])),100.99)
    fr=R4.render(to)
    for s,e,img in SUBL:
        if s-0.2<=t<=e+0.2:
            a=R4.smooth(s-0.2,s+0.1,t)*(1-R4.smooth(e-0.1,e+0.2,t))
            R4.blend(fr,img,(R4.W-img.shape[1])//2,1590,a)
    return fr
if __name__=="__main__":
    if sys.argv[1]=="frames":
        for t in map(float,sys.argv[2:]): Image.fromarray(render(t)).save(f"t5_{t:05.1f}.png")
    else:
        p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{R4.W}x{R4.H}","-r",str(R4.FPS),"-i","-","-i",sys.argv[3],"-c:v","libx264","-preset","veryfast","-crf","24","-maxrate","12M","-bufsize","24M","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",sys.argv[2]],stdin=subprocess.PIPE)
        for n in range(int(DUR*R4.FPS)):
            p.stdin.write(render(n/R4.FPS).tobytes())
            if n%240==0: print("frame",n,flush=True)
        p.stdin.close(); p.wait()
