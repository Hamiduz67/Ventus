import json,soundfile as sf
SUB={"a":["AAJ RAAT CHAAND GAYAB…","aur khatra andhera NAHI hai!"],
"b":["Pehle samandar badlega.","Jwaar-bhata sirf ek-tihaai."],
"c":["Raatein kaali. Aur grahan?","Hamesha ke liye KHATAM."],
"d":["Magar asli khatra…","Zameen ka JHUKAAV hai."],
"e":["Isi se mausam bante hain,","aur chaand ise sambhalta hai."],
"f":["Ek research ke mutabiq,","chaand ke bina yeh","0° se 85° tak bhatak sakta tha!"],
"g":["Nayi research: itna nahi,","aur woh bhi lakhon saal mein."],
"h":["Aur sach? Chaand ABHI BHI","door ja raha hai.","Har saal ~4 cm."],
"i":["Batao: samandar daraavna,","ya mausam?"]}
t=0.0;S=[]
for i,c in SUB.items():
    a,sr=sf.read(f'voice/{i}.wav');d=len(a)/sr;n=sum(map(len,c));x=t;cs=[]
    for s in c: l=d*len(s)/n;cs.append([round(x,3),round(x+l,3),s]);x+=l
    t1=t+d+(0.3 if i=='c' else 0.08)
    if i=='i': t1=max(t1+1.1,30.2)
    S.append(dict(id=i,t0=round(t,3),t1=round(t1,3),vd=d,cues=cs));t=t1
open('timeline.js','w').write('window.TL='+json.dumps(S)+';');json.dump(S,open('timeline.json','w'));print(t)
f=lambda x:'00:00:%02d,%03d'%(int(x),int(x*1000%1000))
open('chaand.srt','w').write(''.join(f"{n+1}\n{f(c[0])} --> {f(c[1])}\n{c[2]}\n\n" for n,c in enumerate(c for s in S for c in s['cues'])))
