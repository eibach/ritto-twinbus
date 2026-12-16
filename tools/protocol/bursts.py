import json
tr=json.load(open('tr.json'))
bursts=[];cur=[tr[0]]
for a,b in zip(tr,tr[1:]):
    if b-a>0.0005: bursts.append(cur);cur=[b]
    else: cur.append(b)
bursts.append(cur)
def sym(us):
    if 22<=us<=40: return 'S'
    if 48<=us<=70: return 'L'
    if 80<=us<=105: return 'X'
    return '?'
for i,bu in enumerate(bursts):
    iv=[(y-x)*1e6 for x,y in zip(bu,bu[1:])]
    s=''.join(sym(u) for u in iv)
    print(f'{i:3d} t={bu[0]:9.5f} n={len(bu):4d} dur={(bu[-1]-bu[0])*1e3:6.2f}ms gap_before={(bu[0]-bursts[i-1][-1])*1e3 if i else 0:8.1f}ms {s[:150]}')
