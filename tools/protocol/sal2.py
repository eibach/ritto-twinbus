import struct
def dec(blob):
    i=0;out=[]
    while i<len(blob):
        x=blob[i];n=(x>>6)+1
        v=x&0x3f
        for j in range(1,n): v=(v<<7)|(blob[i+j]&0x7f)
        rep=1
        if n>1 and blob[i+n-1]&0x80:
            rep=blob[i+n]+1; i+=1
        out+= [v+1] if rep==1 else [("IDLE",(v+1)*rep)]; i+=n
    return out
def transitions(fn):
    b=open(fn,'rb').read();p=40;tr=[];chunks=0
    while p<len(b)-48:
        s,e,l,k,st,nb=struct.unpack_from('<QQQQQQ',b,p)
        if l==253952 and e-s==l and k==12000000 and nb<20000:
            d=dec(b[p+48:p+48+nb]);chunks+=1
            t=s
            for v in d:
                if type(v)==tuple: t+=v[1]; continue
                t+=v
                if t<e: tr.append(t)
            if chunks<6: print('chunk',s,'sum',sum(v if type(v)==int else v[1] for v in d),'len',l,'n',len(d))
            p+=48+nb;continue
        p+=1
    return sorted(set(tr))
if __name__=='__main__':
    import json;tr=transitions('x/digital-0.bin');print(len(tr))
    json.dump([t/12e6 for t in tr],open('tr.json','w'))
