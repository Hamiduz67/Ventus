import json, subprocess, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "part02")
SCRIPT = json.load(open(D + "/script.json"))
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]))
SUBS = {1:"Zain ke haath mein chaabi thi.\nTag par naam... ulta likha tha.",
2:"Usne tag palta. Peeche ek\nnumber khuda tha: 207.",
3:"Woh gate par pahuncha.\nRegister mein 14 November.",
4:"Raat ke 2:10 baje.\nEntry: Zain Malik.",
5:"Us raat ka guard-record\nbaaki pannon se alag tha.",
6:"Zain ne wallet khola.\nID card andar hi tha.",
7:"Toh us raat, kisne uska\ncard swipe kiya?",
8:"Wallet mein ek aur cheez thi.\nInaya ki banayi tasveer.",
9:"Papa aur beti, haath pakde.\nNeeche: Thursday, pakka.",
10:"Tabhi phone chamka.\nInaya.",
11:"Papa... aap kahan ho?\nMujhe dar lag raha hai.",
12:"Main aa raha hoon, beta.\nTum so jao.",
13:"Papa... ghar ke bahar\nkoi hai.",
14:"Zain ki saans ruk gayi.",
15:"Phone par bas ek awaaz aayi...\ndarwaze ki ghanti."}
def build():
    clips = []; shots = []; t = 2.2
    for i, (w, tx, _) in enumerate(SCRIPT[:15], 1):
        d = dur(f"{D}/vo/p{i:02d}.wav")
        clips.append(dict(i=i, who=w, start=round(t, 3), dur=round(d, 3)))
        end = t + d
        gap = 0.45 if i in (11, 12) else 1.2
        if i == 10: gap = 3.2                      # phone rings, then Inaya answers
        if i == 15: gap = 0.0
        nxt = end + gap
        shots.append(dict(i=i, start=round(t - 0.0, 3), end=round(nxt, 3)))
        t = nxt
    # fix: shots contiguous
    for k in range(1, len(shots)): shots[k]['start'] = shots[k-1]['end']
    shots[0]['start'] = 0.0
    ring_at = clips[9]['start'] + clips[9]['dur'] + 0.35
    door_at = clips[14]['start'] + clips[14]['dur'] + 0.35
    q0 = door_at + 2.4
    qs = [round(q0 + 3.6 * k, 3) for k in range(3)]
    for k in range(3):
        w, tx, _ = SCRIPT[15 + k]; clips.append(dict(i=16 + k, who=w, start=round(qs[k] + 0.35, 3), dur=round(dur(f"{D}/vo/p{16+k:02d}.wav"), 3)))
    total = round(qs[2] + 3.8 + 1.2, 2)
    return dict(clips=clips, shots=shots, ring_at=round(ring_at, 3), door_at=round(door_at, 3), qs=qs, total=total)
if __name__ == "__main__":
    p = build(); json.dump(p, open("plan_p2.json", "w")); print(p['total'], p['ring_at'], p['door_at'], p['qs'])
