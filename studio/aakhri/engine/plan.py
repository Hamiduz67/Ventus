import json
CUTS=[0,5,10,15,20,24,28.5,33,39,43,49,54,60,65,70.5,76,81.5,86,88,91,94,97,101]
T=json.load(open('vo/timing6.json'))
dur={c:d for c,s,_,d in T}; start_old={c:s for c,s,_,d in T}
dur.update({24:4.80,25:4.92,26:3.81,27:3.29,28:4.47})
shot_of={1:1,2:2,3:3,4:4,5:5,6:6,7:7,8:8,9:9,10:10,11:11,12:12,13:13,14:14,15:15,16:15,17:16,18:17,20:19,21:20,22:21,23:22}
# extra lines appended after a clip: clip -> new clip
extra={2:24,6:25,9:26,11:27,15:28}
order=[]
for c in [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,20,21,22,23]:
    order.append(c)
    if c in extra: order.append(extra[c])
# fix: E (28) must sit between 15 and 16 -> already (extra after 15)
SUBTXT={24:("Aur Inaya... roz raat yehi\npoochti thi: 'Papa, aaj bhi der?'","N"),
25:("Zain ke haath kaanp rahe the.\nSaat saal, ek bhi galat sign nahi.","N"),
26:("Wahi Rehan, jiske saath usne\nis site ki pehli chai pi thi.","N"),
27:("Jaise koi sab kuch sametkar,\nchupchaap ja chuka tha.","N"),
28:("Beti ki awaaz mein... dar\nthodi der ke liye tham gaya tha.","N")}
segs=[]; clips=[]; t=0.0
for idx in range(1,23):
    cs=[c for c in order if (shot_of.get(c) if c<24 else None)==idx or (c>=24 and shot_of[[k for k,v in extra.items() if v==c][0]]==idx)]
    st=t; old0=CUTS[idx-1]
    if idx==18: ln=2.0
    elif idx==22: ln=4.0
    elif not cs: ln=CUTS[idx]-CUTS[idx-1]
    else:
        off=start_old[cs[0]]-old0
        cur=st+off
        for k,c in enumerate(cs):
            clips.append((c,round(cur,3),dur[c]))
            cur+=dur[c]+0.35
        ln=(cur-0.35-st)+(0.35 if idx==15 else 0.45)
    if idx in (19,20,21) and cs: pass
    segs.append(dict(idx=idx,old0=old0,start=round(st,3),end=round(st+ln,3)))
    t+=ln
json.dump(dict(segs=segs,clips=clips,dur=round(t,2),sub={c:v for c,v in SUBTXT.items()}),open('plan.json','w'))
print(round(t,2)); print(segs); print(clips)
