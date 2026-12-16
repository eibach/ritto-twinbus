from PIL import Image, ImageDraw, ImageFont
im=Image.open('front_sharp.png').convert('RGB')
d=ImageDraw.Draw(im)
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
Fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
def pt(x,y,t,col,dx=14,dy=-14,f=F,r=9):
    d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=3)
    tw=d.textlength(t,font=f)
    d.rectangle((x+dx-3,y+dy-2,x+dx+tw+3,y+dy+f.size+2),fill=(0,0,0))
    d.text((x+dx,y+dy),t,fill=col,font=f)
Y=(255,235,0);C=(0,255,255);M=(255,90,255);W=(255,255,255);O=(255,150,0)
# PIC pins
for i in range(9):
    y=370+i*33.4
    pt(1262,y,str(i+1),Y,dx=-40,dy=-13,f=Fs,r=6)
    pt(1560,y,str(18-i),Y,dx=14,dy=-13,f=Fs,r=6)
# fingers
for n,x in zip(['a','b','ED1','ED2'],[300,388,478,560]): pt(x,228,n,C,dx=-12,dy=26)
for n,x in zip(['P3','P2','P1'],[740,800,860]): pt(x,228,n,M,dx=-12,dy=26)
# MB6S
for n,x,y,dx,dy in [('B1',182,440,-30,-40),('B2',252,440,14,-14),('B3',185,610,-48,-14),('B4',255,610,14,-14)]: pt(x,y,n,O,dx=dx,dy=dy)
pt(257,412,'V3',W,dx=14,dy=-38,f=Fs,r=7)
# reed
pt(110,377,'R-L',W,dx=-10,dy=-40); pt(605,377,'R-R',W,dx=-10,dy=-40)
# 2.2k
pt(105,490,'2k2 top',W,dx=-70,dy=12,f=Fs); pt(105,566,'2k2 bot',W,dx=-70,dy=14,f=Fs)
# round pads
pt(100,307,'T1',W,dx=-20,dy=-38,f=Fs); pt(180,307,'T2',W,dx=-10,dy=-38,f=Fs); pt(230,297,'V1',W,dx=8,dy=-34,f=Fs)
pt(408,441,'V2',W,dx=8,dy=-34,f=Fs)
# opto
for n,x,y in [('O1',428,1115),('O2',598,1115),('O3',425,1180),('O4',590,1182)]: pt(x,y,n,C,dx=-52 if x<500 else 14,dy=-14)
# 100uF
pt(780,590,'C100',W,dx=-20,dy=-80,f=Fs,r=14)
# jack
for i,x in enumerate([1045,1072,1100,1128]): pt(x,800,'J%d'%(i+1),M,dx=-12,dy=-48,f=Fs,r=6)
# bcp54
for n,x,y in [('Q1',1290,900),('Q2',1355,910),('Q3',1410,905)]: pt(x,y,n,O,dx=-10,dy=30,f=Fs,r=8)
pt(1905,715,'X1',W,dx=-50,dy=-14); pt(1963,715,'X2',W,dx=10,dy=-40)
im.save('ann_full.png')
im.crop((1150,300,1750,720)).resize((1200,840),Image.LANCZOS).save('ann_pic.png')
im.crop((40,150,900,700)).resize((1290,825),Image.LANCZOS).save('ann_bus.png')

im.crop((380,1050,900,1330)).resize((1300,700),Image.LANCZOS).save('ann_opto.png')
