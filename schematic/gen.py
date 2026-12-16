S=[]
def w(*pts,d=False):
    p=' '.join(f'{x},{y}' for x,y in pts)
    S.append(f'<polyline points="{p}" class="w{" d" if d else ""}"/>')
def t(x,y,s,a='start',c='lbl'): S.append(f'<text x="{x}" y="{y}" text-anchor="{a}" class="{c}">{s}</text>')
def dot(x,y): S.append(f'<circle cx="{x}" cy="{y}" r="3.5" class="dot"/>')
def gnd(x,y):
    w((x,y),(x,y+8)); S.append(f'<path d="M{x-10},{y+8}h20M{x-6},{y+13}h12M{x-2},{y+18}h4" class="w"/>')
def rv(x,y1,y2,lab,d=False):  # vertical resistor
    m=(y1+y2)/2; w((x,y1),(x,m-16),d=d); w((x,m+16),(x,y2),d=d)
    S.append(f'<rect x="{x-7}" y="{m-16}" width="14" height="32" class="r{" d" if d else ""}"/>'); t(x+12,m+5,lab)
def rh(x1,x2,y,lab,d=False):
    m=(x1+x2)/2; w((x1,y),(m-16,y),d=d); w((m+16,y),(x2,y),d=d)
    S.append(f'<rect x="{m-16}" y="{y-7}" width="32" height="14" class="r{" d" if d else ""}"/>'); t(m,y-12,lab,'middle')
def cap(x,y,lab,d=False):  # vertical cap centered at y
    w((x,y-14),(x,y-4),d=d); w((x,y+4),(x,y+14),d=d)
    S.append(f'<path d="M{x-11},{y-4}h22M{x-11},{y+4}h22" class="w{" d" if d else ""}"/>'); t(x+15,y+5,lab)
def diode_h(x1,y,lab,z=False):  # anode left, 30 wide
    S.append(f'<path d="M{x1},{y-9}L{x1+22},{y}L{x1},{y+9}Z" class="fill"/>')
    S.append(f'<path d="M{x1+22},{y-9}v18" class="w"/>'); t(x1+11,y-14,lab,'middle')
def diode_v_up(x,y1,lab,z=False): # anode bottom, cathode top; y1=top of symbol
    S.append(f'<path d="M{x-9},{y1+22}L{x},{y1}L{x+9},{y1+22}Z" class="fill"/>')
    if z: S.append(f'<path d="M{x-12},{y1+4}l3,-4h18l3,-4" class="w"/>')
    else: S.append(f'<path d="M{x-9},{y1}h18" class="w"/>')
    t(x+14,y1+16,lab)
def bjt(cx,cy,kind,lab,dar=False):
    # base at cx-30, collector (top) cx+10,cy-35 ; emitter (bottom) cx+10,cy+35
    S.append(f'<circle cx="{cx}" cy="{cy}" r="22" class="w"/>')
    w((cx-30,cy),(cx-8,cy)); S.append(f'<path d="M{cx-8},{cy-12}v24" class="w"/>')
    w((cx-8,cy-6),(cx+10,cy-18),(cx+10,cy-35)); w((cx-8,cy+6),(cx+10,cy+18),(cx+10,cy+35))
    if kind=='npn': S.append(f'<path d="M{cx+10},{cy+18}l-9,-1l4,-7z" class="fill"/>')
    else: S.append(f'<path d="M{cx-8},{cy-6}l9,-1l-4,-7z" class="fill"/>')
    t(cx+26,cy+4,lab); 
def flag(x,y,s,a='start',k='net'):
    pad=7; wdt=len(s)*7.6+2*pad
    x0=x if a=='start' else x-wdt
    S.append(f'<rect x="{x0}" y="{y-11}" width="{wdt}" height="22" rx="11" class="{k}"/>')
    t(x0+wdt/2,y+5,s,'middle','nl')
def box(x,y,ww,hh,title):
    S.append(f'<rect x="{x}" y="{y}" width="{ww}" height="{hh}" rx="10" class="blk"/>'); t(x+12,y+22,title,'start','bt')

# ---------- Block 1: bus entry
box(20,40,320,250,'1  Bus entry')
flag(40,120,'a'); flag(40,200,'b')
w((62,120),(120,120)); w((62,200),(120,200))
S.append('<rect x="120" y="100" width="100" height="120" class="r"/>'); t(170,160,'MB6S','middle','bt2')
t(128,116,'B2 ~'); t(128,214,'B1 ~'); t(214,116,'B3 +','end'); t(214,214,'B4 −','end')
w((220,120),(260,120)); flag(260,120,'LINE+')
w((220,200),(250,200),(250,215)); gnd(250,215)
t(40,262,'a→B2, b→B1: polarity-free'); 
# ---------- Block 2: TX
box(360,40,330,250,'2  Data transmit')
flag(450,78,'LINE+'); w((470,89),(470,100)); rv(470,100,150,'390 Ω'); w((470,150),(470,170))
w((470,170),(470,175)); bjt(460,210,'npn','S78 Darlington')
gnd(470,245)
w((430,210),(415,210)); dot(415,210)
rh(375,415,210,'100 k',d=True); flag(375,210,'PIC 17','end','netd')
w((415,210),(415,232),d=True); rv(415,232,262,'',d=True); t(372,252,'270 k','end'); gnd(415,262)
# ---------- Block 3: mic switch
box(710,40,420,250,'3  Microphone feed (switched by PIC)')
flag(730,90,'LINE+'); w((786,90),(800,90)); diode_h(800,90,''); w((822,90),(950,90),(950,175))
bjt(940,210,'pnp','AD (PNP)')
w((950,245),(950,262)); flag(950,262,'J1 mic')
w((910,210),(895,210)); rh(855,895,210,'4.7 k'); w((855,210),(840,210),(840,215))
bjt(830,250,'npn','1AW'); 
w((840,285),(840,288)); gnd(840,288)
w((800,250),(790,250)); rh(750,790,250,'4.7 k'); flag(750,250,'PIC 2','end')
t(810,72,'diode','middle')
# ---------- Block 4: reference + earpiece driver
box(20,310,530,300,'4  Quiet rail (C100) and earpiece driver')
flag(40,350,'LINE+'); w((96,350),(240,350))
w((130,350),(130,360)); rv(130,360,420,'100 k'); dot(130,350)
w((240,350),(240,365)); rv(240,365,415,'100 k'); w((240,415),(240,430))
w((130,420),(130,465),(200,465)); dot(130,465)
bjt(230,465,'npn','1B')
w((130,465),(130,480)); diode_v_up(130,480,'zener',z=True); w((130,502),(130,520)); gnd(130,520)
w((240,500),(240,520)); dot(240,520); cap(240,545,'100 µF (C100)'); gnd(240,559)
w((240,520),(330,520)); flag(330,520,'J4 earpiece')
flag(470,350,'J2 earpiece','middle'); w((470,361),(470,430))
bjt(460,465,'npn','BCP54'); gnd(470,500)
w((430,465),(400,465),(400,450)); rv(400,395,450,'2.2 k'); flag(400,385,'receive ?','middle','netd')
t(40,595,'C100 is held at Vz − 0.7 V; 100 k feed = reference, not a power rail')
# ---------- Block 5: handset
box(570,310,240,300,'5  Handset (cord)')
for i,(lab,y) in enumerate([('J1',370),('J3',450),('J4',500),('J2',580)]): flag(590,y,lab)
w((620,370),(700,370),(700,390)); S.append('<circle cx="700" cy="410" r="18" class="w"/>'); t(724,414,'mic 7.6 k'); w((700,428),(700,450),(620,450))
w((620,500),(700,500),(700,520)); S.append('<rect x="686" y="520" width="28" height="40" class="r"/>'); t(724,545,'earpiece 93 Ω'); w((700,560),(700,580),(620,580))
t(590,470,'J3 = GND','start','sm')
# ---------- Block 6: ED input
box(830,310,520,300,'6  ED input (floor-call contact?)')
flag(850,400,'ED1'); w((884,400),(900,400)); rh(900,960,400,'2.2 k'); w((960,400),(1040,400))
S.append('<rect x="1040" y="355" width="150" height="130" rx="6" class="r"/>'); t(1115,478,'opto LTV-356T?','middle','sm')
t(1046,372,'O1'); t(1046,404,'O3'); t(1184,372,'O2','end'); t(1184,452,'O4','end')
S.append('<path d="M1085,370L1085,396M1073,381l12,15l12,-15z" class="w"/>')
rh(985,1040,368,'R ?',d=True); flag(985,368,'? source','end','netd')
w((1190,368),(1240,368)); flag(1240,368,'PIC 10 · F1')
w((1190,448),(1220,448),(1220,470)); gnd(1220,470)
flag(850,540,'ED2'); w((884,540),(910,540),(910,555)); gnd(910,555)
t(850,590,'O3 ← 2.2 k ← ED1; O4 = ED2 = GND; LED shunted by 2.2 k + 2 caps (photo)','start','sm')
# ---------- Block 7: PIC
box(20,630,700,360,'7  PIC16F628A: what each pin does so far')
pins=[('1','RA2','?'),('2','RA3','mic switch (1AW)'),('3','RA4','?'),('4','MCLR','programming clip'),('5','VSS','GND'),('6','RB0','?'),('7','RB1','?'),('8','RB2','?'),('9','RB3','?')]
pr=[('18','RA1','? (receive?)'),('17','RA0','TX Darlington (photo)'),('16','RA7','?'),('15','RA6','?'),('14','VDD','10 µF +'),('13','RB7/PGD','X1 · F3'),('12','RB6/PGC','F2'),('11','RB5','?'),('10','RB4/PGM','opto O2 · F1')]
S.append('<rect x="290" y="670" width="140" height="300" rx="6" class="r"/>'); t(360,825,'PIC','middle','bt2')
for i,(n,f,u) in enumerate(pins):
    y=690+i*32; w((260,y),(290,y)); t(296,y+5,n,'start','sm'); t(254,y+5,f'{u}  ·  {f}','end','sm' if u=='?' else 'lbl')
for i,(n,f,u) in enumerate(pr):
    y=690+i*32; w((430,y),(460,y)); t(424,y+5,n,'end','sm'); t(466,y+5,f'{f}  ·  {u}','start','sm' if u.startswith('?') else 'lbl')
# ---------- Block 8: connectors & open
box(740,630,610,360,'8  Connectors and open leads')
rows=['Top fingers: a, b, ED1, ED2 | P1 → BW emitter | P2 n.c. | P3 GND',
      'Bottom fingers: F1 pin 10 · F2 pin 12 (PGC) · F3 pin 13 (PGD)',
      'F4 GND · F5–F7 not connected',
      'X1 = pin 13 (jumper to X2 = GND?) · T1 = GND',
      'Programming: F2/F3/F4 + clip pin 4 (MCLR) + 10 µF + (VDD)',
      'Open: receive input — LINE+ → 47 k → Q4 base (photo)',
      'Open: VDD source — D1 (anode left) beside the 10 µF',
      'Open: P1/LED1 — BW PNP, LED1 across E–C, base not PIC-driven',
      'Open: O1 resistor far end · BCP54 bias · PIC 17 link']
for i,r in enumerate(rows): t(760,680+i*32,r,'start','lbl' if i<5 else 'sm')
open('body.svg','w').write('\n'.join(S))
