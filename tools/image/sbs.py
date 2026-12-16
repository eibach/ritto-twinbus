import sys
from PIL import Image
f=Image.open('F_lab.png'); b=Image.open('B_lab.png')
def sbs(name,box,w=1900):
    a=f.crop(box); c=b.crop(box)
    W=a.width*2+10; s=min(1,w/W)
    out=Image.new('RGB',(W,a.height),(0,0,0)); out.paste(a,(0,0)); out.paste(c,(a.width+10,0))
    out.resize((int(W*s),int(a.height*s))).save(name)
if __name__=='__main__':
    sbs(sys.argv[1],tuple(map(int,sys.argv[2:6])))
