import json
tr=json.load(open('tr.json'))
# glitch filter: drop transition pairs closer than 10us
f=[]
for t in tr:
    if f and t-f[-1]<10e-6: f.pop()
    else: f.append(t)
H=29.6e-6  # half cell estimate, refined below
iv=[b-a for a,b in zip(f,f[1:])]
s=[x for x in iv if 50e-6<x<70e-6]; print('L mean us',sum(s)/len(s)*1e6)
s2=[x for x in iv if 22e-6<x<40e-6]; print('S mean us',sum(s2)/len(s2)*1e6)
H=(sum(s)/len(s)/2+sum(s2)/len(s2))/2; print('H',H*1e6)
json.dump(f,open('trf.json','w'))
# segments: split at gaps > 4 half cells
segs=[];cur=[f[0]]
for a,b in zip(f,f[1:]):
    if b-a>4.5*H: segs.append(cur);cur=[b]
    else: cur.append(b)
segs.append(cur)
out=[]
for sg in segs:
    if len(sg)<4: continue
    n=[round((b-a)/H) for a,b in zip(sg,sg[1:])]
    s=''.join(str(k) for k in n)   # run lengths in half cells
    out.append((sg[0],(sg[-1]-sg[0])*1e3,s))
json.dump(out,open('segs.json','w'))
for t,d,s in out: print(f'{t:9.5f} {d:6.2f}ms {s[:170]}')
