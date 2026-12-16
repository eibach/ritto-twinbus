import struct,sys
def dec(blob):
    i=0;out=[]
    while i<len(blob):
        if (blob[i]>>6)+1>len(blob)-i: out.append(("TRUNC",blob[i:].hex()));break
        x=blob[i];t=x>>6
        if t==0:v=x&0x3f;n=1
        elif t==1:v=((x&0x3f)<<8)|blob[i+1];n=2
        elif t==2:v=((x&0x3f)<<16)|(blob[i+1]<<8)|blob[i+2];n=3
        else:v=((x&0x3f)<<24)|(blob[i+1]<<16)|(blob[i+2]<<8)|blob[i+3];n=4
        out.append(v);i+=n
    return out
def load(fn):
    b=open(fn,'rb').read();chunks=[];p=40
    while p<len(b)-48:
        s,e,l=struct.unpack_from('<QQQ',b,p)
        if l and e-s==l and 0<l<1<<28 and s>1e7:
            k,st,nb=struct.unpack_from('<QQQ',b,p+24)
            if nb<len(b) and p+48+nb<=len(b):
                chunks.append((s,e,k,st,dec(b[p+48:p+48+nb])));p+=48+nb;continue
        p+=1
    return chunks
if __name__=='__main__':
    for fn in sys.argv[1:]:
        ch=load(fn);print(fn,len(ch))
        for s,e,k,st,d in ch[:40]:print(' ',s,e-s,k,st,len(d),sum(v for v in d if type(v)==int),d[:6],d[-3:])
