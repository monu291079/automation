import json,re,sys
segs=[(0.13,1.16),(1.51,3.18),(3.38,5.53),(6.32,8.45),(8.82,9.92),(10.12,12.42),(12.86,17.05),(17.55,20.10),(20.90,24.42),(25.03,26.32),(26.84,27.88),(28.37,30.55),(30.86,33.20),(34.08,35.62),(36.22,38.94),(39.58,41.30),(41.92,44.54),(44.98,46.54),(46.65,47.69),(47.80,48.97),(49.20,49.99),(50.16,50.68),(50.80,52.48),(52.68,53.45)]
groups=[
 ([0],"*Teen *log..."),
 ([1],"ek *Super *Deluxe kamra..."),
 ([2],"sirf *₹3,505!"),
 ([3],"Aur subah ka *breakfast *buffet..."),
 ([4],"*unlimited!"),
 ([5],"Pushkar me hum ruke *Hotel *Golden *Heritance me."),
 ([6],"*MakeMyTrip se teen adults ka kamra book kiya, kul *₹3,505 me."),
 ([7],"Yaani har aadmi ka kharcha *₹1200 se bhi kam!"),
 ([8],"Hotel ka reception aur baaki area bahut *saaf aur *luxury jaisa dikhta hai!"),
 ([9,10],"Aur subah ka breakfast... *unlimited *buffet,"),
 ([11],"itna achha menu, itne saare items..."),
 ([12],"ki samajh hi nahi aaya kya *khaayein aur kya *chhodein!"),
 ([13],"Haan, ek baat *imaandaari se:"),
 ([14],"kuch kamron me *safaai thodi aur behtar ho sakti thi."),
 ([15],"Isliye *kamra *dekhkar hi check-in kijiye."),
 ([16],"*Lake yahan se lagbhag *dedh se do kilometer door hai,"),
 ([17],"to *auto ya *e-rickshaw lagega."),
 ([18,19],"Pushkar ghoomne ja rahe hain? Poora *travel *guide chahiye?"),
 ([20,21],"Comment me likhiye... *PUSHKAR!"),
 ([22,23],"Aur aise hi sachche travel reviews ke liye *follow zaroor kijiye!"),
]
def syl(w):
    w=w.lower().strip('*.,!…?-')
    if w.startswith('₹3'): return 9
    if w.isdigit() or w.startswith('₹'): return 4
    n=len(re.findall(r'[aeiouy]+',w)); return max(1,n)+0.3
out=[]
for gi,(si,txt) in enumerate(groups):
    words=txt.split()
    ws=[syl(w) for w in words]; tot=sum(ws)
    spans=[segs[i] for i in si]; dur=sum(b-a for a,b in spans)
    def tmap(x):  # x in [0,dur] -> real time
        for a,b in spans:
            if x<=b-a+1e-9: return a+x
            x-=b-a
        return spans[-1][1]
    c=0
    for w,s in zip(words,ws):
        t0=tmap(c/tot*dur); c+=s; t1=tmap(c/tot*dur)
        out.append(dict(w=w.strip('*'),hl=w.startswith('*'),s=round(t0,3),e=round(t1,3),g=gi))
json.dump(out,open(sys.argv[1],'w'),ensure_ascii=False,indent=0)
for o in out: print(o['s'],o['w'])
