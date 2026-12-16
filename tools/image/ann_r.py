from PIL import Image, ImageDraw, ImageFont
im=Image.open('front_sharp.png').convert('RGB')
d=ImageDraw.Draw(im)
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
def pt(x,y,t,col,dx=14,dy=-14,r=9):
    d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=3)
    w=d.textlength(t,font=F)
    d.rectangle((x+dx-3,y+dy-2,x+dx+w+3,y+dy+26),fill=(0,0,0)); d.text((x+dx,y+dy),t,fill=col,font=F)
Y=(255,235,0);C=(0,255,255);M=(255,90,255);W=(255,255,255);O=(255,150,0);G=(120,255,120)
pt(1909,716,'X1',C,dx=-50,dy=18); pt(1978,718,'X2',C,dx=14,dy=-44)
for i in range(7): pt(1300+i*63.5,1380,'F%d'%(i+1),Y,dx=-14,dy=-58 if i%2 else -90,r=8)
ox,oy=1250,50
def P(cx,cy,t,col,dx=14,dy=-14,r=8): pt(cx+ox,cy+oy,t,col,dx,dy,r)
# PIC pins
for i in range(9):
    y=318+i*33.1
    P(290,y,str(18-i),Y,dx=14,dy=-13,r=5)
    if i in (0,8): P(18,y,str(i+1),Y,dx=-40,dy=-13,r=5)
# 10uF
P(537,342,'10uF +',G,dx=-120,dy=8,r=10)
# diodes
P(650,478,'D1-L',O,dx=-70,dy=12); P(755,470,'D1-R',O,dx=10,dy=-40)
P(505,213,'D2-L',O,dx=-75,dy=-10); P(605,213,'D2-R',O,dx=10,dy=-36)
# S78
P(440,45,'E',M,dx=12,dy=-20,r=7); P(440,85,'C',M,dx=12,dy=-14,r=7); P(440,128,'B',M,dx=12,dy=-6,r=7)
P(240,52,'390-top',W,dx=-120,dy=-24,r=7); P(240,150,'390-bot',W,dx=-120,dy=6,r=7)
# right 1AW
P(540,572,'Q4-E',C,dx=-82,dy=-36,r=7); P(590,572,'Q4-B',C,dx=4,dy=-40,r=7); P(565,640,'Q4-C',C,dx=-30,dy=16,r=7)
P(695,578,'47k',W,dx=-20,dy=18,r=4)
# LEDs, buttons
P(550,875,'LED1',G,dx=-80,dy=-44,r=10); P(548,1240,'LED2',G,dx=-80,dy=-46,r=10)
P(690,875,'SW Lautst',W,dx=-60,dy=70,r=12); P(690,1240,'SW TUE',W,dx=-50,dy=-70,r=12)
# BCP54
P(45,850,'Q1',O,dx=-10,dy=26,r=8); P(105,850,'Q2',O,dx=-10,dy=26,r=8); P(165,850,'Q3',O,dx=-10,dy=26,r=8)
# BW part
P(380,860,'BW',M,dx=30,dy=-52,r=12)
im.crop((1250,50,2212,1450)).save('right_labeled.png')
