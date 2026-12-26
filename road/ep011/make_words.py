import json
from pairs import S
al=json.load(open('align.json')); ch=al['characters']; st=al['character_start_times_seconds']; en=al['character_end_times_seconds']
text=" ".join(u for u,_ in S); assert "".join(ch)==text,(len(ch),len(text))
words=[];sent_start=[];sent_end=[];pos=0
for si,(u,r) in enumerate(S):
    uw=u.split(); rw=r.split(); assert len(uw)==len(rw),(si,len(uw),len(rw))
    first=None
    for a,b in zip(uw,rw):
        i=text.index(a,pos); j=i+len(a); pos=j
        words.append([si,b,round(st[i],2),round(en[j-1],2)])
        if first is None: first=words[-1][2]
    sent_start.append(first); sent_end.append(words[-1][3])
json.dump({"words":words,"sent_start":sent_start,"sent_end":sent_end},open('words11.json','w'),ensure_ascii=False)
print(sent_start,sent_end)
