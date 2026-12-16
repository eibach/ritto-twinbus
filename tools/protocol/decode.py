import struct,sys
sys.path.insert(0,'/home/claude/cap')
from sal import dec
b=open('x/digital-0.bin','rb').read()
# real chunks: find headers with len 253952 and k 12000000
tr=[]  # absolute transition times (s)
p=40
while p<len(b)-48:
    s,e,l,k,st,nb=struct.unpack_from('<QQQQQQ',b,p)
    if l==253952 and e-s==l and k==12000000 and nb<20000:
        d=[v for v in dec(b[p+48:p+48+nb]) if type(v)==int]
        t=s*2
        for v in d[:-1]:
            t+=v; tr.append(t/24e6)
        p+=48+nb; continue
    p+=1
tr.sort(); print(len(tr), tr[0], tr[-1])
import json; json.dump(tr,open('tr.json','w'))
iv=[(tr[i+1]-tr[i])*1e6 for i in range(len(tr)-1)]
import collections
h=collections.Counter(int(x//5)*5 for x in iv if x<400)
print(sorted(h.items()))
