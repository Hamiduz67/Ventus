import json,os,sys,base64,subprocess
sys.path.insert(0,'.'); from pairs import S
text=" ".join(u for u,_ in S)
key=open(os.path.expanduser("~/.secrets/elevenlabs_key")).read().strip()
body={"text":text,"model_id":"eleven_v4","voice_settings":{"stability":0.5,"similarity_boost":0.75}}
r=subprocess.run(["curl","-sS","-m","180","-w","\n%{http_code}","-H","xi-api-key: "+key,"-H","Content-Type: application/json","-d",json.dumps(body),
 "https://api.elevenlabs.io/v1/text-to-speech/4lxVZaT02EygbY54Kk1x/with-timestamps?output_format=mp3_44100_128"],capture_output=True,text=True)
out,code=r.stdout.rsplit("\n",1)
if code!="200": sys.exit("TTS failed "+code+" "+out[:300])
d=json.loads(out); bank="../voice_bank"
open(bank+"/ep013_pile_foundation.mp3","wb").write(base64.b64decode(d["audio_base64"]))
open(bank+"/ep013_pile_foundation.txt","w").write(text+"\n")
al=d.get("alignment") or d["normalized_alignment"]
json.dump(al,open("align.json","w"))
print("ok",len(text),al["character_end_times_seconds"][-1])
