import cv2, numpy as np, json
from scipy import ndimage as ndi
im=cv2.imread('back_sharp.png')
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
G=im[...,1].astype(np.float32)
V=json.load(open('vias_b2.json'))
bad=[(405,130),(1598,238),(1942,238),(1013,900),(1270,903),(895,515),(978,733),(1690,738),(2020,588)]
out=[]
for x,y,r in V:
    if 300<x<390 and y>1000: continue
    if any((x-a)**2+(y-b)**2<14**2 for a,b in bad): continue
    if r<10: continue
    out.append((x,y))
# keep the real vias near deleted dups (895,515)/(1690,738) have partners already
# fingers' vias bottom row + T pads
extra=[(543,1362),(601,1362),(668,1362),(731,1362),(795,1362),(860,1362),(925,1362),(250,730),(318,730)]
for e in extra:
    if all((e[0]-a)**2+(e[1]-b)**2>14**2 for a,b in out): out.append(e)
# dedupe
dd=[]
for p in out:
    if all((p[0]-q[0])**2+(p[1]-q[1])**2>14**2 for q in dd): dd.append(p)
out=dd
# traces
gm=((hsv[...,0]>35)&(hsv[...,0]<90)&(hsv[...,1]>80)).astype(np.uint8)
board=cv2.morphologyEx(gm,cv2.MORPH_CLOSE,np.ones((31,31),np.uint8))
bi=cv2.erode(board,np.ones((25,25),np.uint8))
bg=cv2.GaussianBlur(G,(0,0),22)
tr=((G-bg)>6).astype(np.uint8)&bi
# exclude jack notch zone
tr[880:1500,985:1300]=0
tr=cv2.morphologyEx(tr,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
tr=cv2.morphologyEx(tr,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
m=tr.copy()
for x,y in out: cv2.circle(m,(int(x),int(y)),17,1,-1)
# finger pads (silver rectangles): add via local rect near finger vias
for x in (1355,1415,1470): cv2.rectangle(m,(x-5,120),(x+5,262),1,-1)
for x in (1650,1725,1815,1895): cv2.rectangle(m,(x-5,120),(x+5,262),1,-1)
for x in (543,601,668,731,795,860,925): cv2.rectangle(m,(x-5,1362),(x+5,1470),1,-1)
lab,n=ndi.label(m)
nets={}
for i,(x,y) in enumerate(out):
    l=lab[int(y),int(x)]
    nets.setdefault(int(l),[]).append(i)
print(len(out),'vias',n,'comps')
sizes={k:len(v) for k,v in nets.items()}
print(sorted(sizes.values(),reverse=True)[:12])
json.dump({'vias':out,'nets':{str(k):v for k,v in nets.items()}},open('nets_b.json','w'))
np.save('lab_b.npy',lab)
