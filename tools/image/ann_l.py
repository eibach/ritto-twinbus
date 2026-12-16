from PIL import Image, ImageDraw, ImageFont
im=Image.open('front_sharp.png').convert('RGB'); d=ImageDraw.Draw(im)
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
def pt(x,y,t,col,dx=14,dy=-14,r=9):
    d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=3)
    w=d.textlength(t,font=F); d.rectangle((x+dx-3,y+dy-2,x+dx+w+3,y+dy+26),fill=(0,0,0)); d.text((x+dx,y+dy),t,fill=col,font=F)
Y=(255,235,0);C=(0,255,255);M=(255,90,255);W=(255,255,255);G=(120,255,120)
for n,x in zip(['a','b','ED1','ED2'],[301,387,477,558]): pt(x,228,n,C,dx=-14,dy=24)
for n,x in zip(['P3','P2','P1'],[740,799,858]): pt(x,228,n,M,dx=-14,dy=24)
pt(100,307,'T1',W,dx=-20,dy=-42); pt(180,307,'T2',W,dx=-10,dy=-42)
pt(408,441,'V2 (=P1)',M,dx=14,dy=-36)
for i in range(9):
    y=368+i*33.1
    pt(1265,y,str(i+1),Y,dx=-44,dy=-13,r=5)
    pt(1540,y,str(18-i),Y,dx=14,dy=-13,r=5)
im.crop((40,60,1640,720)).save('left_labeled.png')
