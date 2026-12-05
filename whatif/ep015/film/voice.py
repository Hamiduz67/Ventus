# series voice: studio/whatif/tts.py output -> atempo 1.15 (series tempo) + long pauses shortened
import subprocess,sys,numpy as np,soundfile as sf
EP=sys.argv[1]
for n,i in enumerate("abcdefghi"):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',f'{EP}/v{n:02d}.wav','-af','atempo=1.15','-f','f32le','-ac','1','-ar','48000','-'])
    a=np.frombuffer(raw,np.float32).copy();h=480
    e=np.array([np.abs(a[k:k+h]).max() for k in range(0,len(a),h)]);loud=e>.02*e.max();idx=np.where(loud)[0];keep=[];run=0
    for k in range(max(0,idx[0]-3),min(len(e),idx[-1]+8)):
        run=0 if loud[k] else run+1
        if run<=24: keep.append(a[k*h:(k+1)*h])
    a=np.concatenate(keep);a=a/np.abs(a).max()*.9;sf.write(f'voice/{i}.wav',a,48000);print(i,round(len(a)/48000,2))
