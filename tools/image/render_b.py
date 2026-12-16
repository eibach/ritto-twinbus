import cv2, numpy as np, json
from PIL import Image, ImageDraw, ImageFont
im=cv2.imread('back_sharp.png')
D=json.load(open('nets_b.json')); vias=D['vias']; nets={int(k):v for k,v in D['nets'].items()}
lab=np.load('lab_b.npy')
# number vias: reading order by rows of 60 px bands, then x
order=sorted(range(len(vias)),key=lambda i:(round(vias[i][1]/45),vias[i][0]))
num={i:k+1 for k,i in enumerate(order)}
rng=np.random.RandomState(4)
cols=[(255,80,80),(80,200,255),(255,220,60),(120,255,120),(255,120,255),(255,160,40),(160,160,255),(60,255,200),(255,100,160),(200,255,60)]
ov=im.copy()
multi=[k for k,v in nets.items() if k!=0 and len(v)>=2]
for j,k in enumerate(multi):
    c=cols[j%len(cols)]
    ov[lab==k]=(0.45*ov[lab==k]+0.55*np.array(c[::-1])).astype(np.uint8)
pil=Image.fromarray(cv2.cvtColor(ov,cv2.COLOR_BGR2RGB)); d=ImageDraw.Draw(pil)
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
FB=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
for i,(x,y) in enumerate(vias):
    t=str(num[i]); w=d.textlength(t,font=F)
    d.rectangle((x+9,y-26,x+9+w+4,y-26+22),fill=(0,0,0))
    d.text((x+11,y-26),t,fill=(255,255,255),font=F)
def lbl(x,y,t,c):
    w=d.textlength(t,font=FB)
    d.rectangle((x,y,x+w+6,y+30),fill=(0,0,0)); d.text((x+3,y),t,fill=c,font=FB)
# fingers (back view: a rightmost of the four)
for t,x in zip(['ED2','ED1','b','a'],[1650,1725,1815,1895]): lbl(x-25,40,t,(0,255,255))
for t,x in zip(['P1','P2','P3'],[1355,1415,1470]): lbl(x-20,40,t,(255,90,255))
for k,x in enumerate([543,601,668,731,795,860,925]): lbl(x-20,1500,'F%d'%(k+1),(255,235,0))
lbl(215,770,'T1',(255,255,255)); lbl(290,770,'T2',(255,255,255))
pil.save('back_nets_full.png')
json.dump({str(num[i]):vias[i] for i in range(len(vias))},open('via_nums.json','w'))
print(len(multi),'multi nets')
# net table
tab=[]
for k in multi: tab.append(sorted(num[i] for i in nets[k]))
print(sorted(tab))
