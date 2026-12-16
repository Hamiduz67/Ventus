"""Rudransh voice for Road Se Roof Tak. Key: ~/.secrets/elevenlabs_key (never commit).
  tts_road.py NAME "<Urdu script>"  -> voice_bank/NAME.mp3 + NAME.txt. Reuses the file if it already exists."""
import json,os,subprocess,sys
bank=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","voice_bank"); os.makedirs(bank,exist_ok=True)
name,text=sys.argv[1],sys.argv[2]; out=os.path.join(bank,name+".mp3")
if os.path.exists(out): sys.exit(print("already in bank",out))
key=open(os.path.expanduser("~/.secrets/elevenlabs_key")).read().strip()
body={"text":text,"model_id":"eleven_v4","voice_settings":{"stability":0.5,"similarity_boost":0.75}}
r=subprocess.run(["curl","-sS","-m","180","-o",out,"-w","%{http_code}","-H","xi-api-key: "+key,"-H","Content-Type: application/json","-d",json.dumps(body),
  "https://api.elevenlabs.io/v1/text-to-speech/4lxVZaT02EygbY54Kk1x?output_format=mp3_44100_128"],capture_output=True,text=True)
if r.stdout!="200":
    err=open(out,errors="replace").read()[:300]; os.remove(out); sys.exit("TTS failed %s %s"%(r.stdout,err))
open(os.path.join(bank,name+".txt"),"w").write(text+"\n"); print("saved",name,len(text),"chars")
