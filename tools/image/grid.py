import sys
from PIL import Image, ImageDraw, ImageFont
def grid(name,box,step=50,scale=1.0):
    b=Image.open('back_enh.png'); f=Image.open('front_enh.png')
    a=f.crop(box); c=b.crop(box)
    if scale!=1:
        a=a.resize((int(a.width*scale),int(a.height*scale)),Image.LANCZOS); c=c.resize(a.size,Image.LANCZOS)
    o=Image.new('RGB',(a.width*2+10,a.height)); o.paste(a,(0,0)); o.paste(c,(a.width+10,0))
    d=ImageDraw.Draw(o); F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14)
    x0,y0,x1,y1=box
    for y in range((y0//step+1)*step,y1,step):
        for off in (0,a.width+10):
            Y=(y-y0)*scale; d.line((off,Y,off+a.width,Y),fill=(255,255,0),width=1); d.text((off+2,Y+1),str(y),fill=(255,255,0),font=F)
    for x in range((x0//step+1)*step,x1,step):
        for off in (0,a.width+10):
            X=off+(x-x0)*scale; d.line((X,0,X,a.height),fill=(0,255,255),width=1); d.text((X+2,2),str(x),fill=(0,255,255),font=F)
    o.save(name)
if __name__=='__main__':
    grid(sys.argv[1],tuple(map(int,sys.argv[2:6])),int(sys.argv[6]),float(sys.argv[7]))
