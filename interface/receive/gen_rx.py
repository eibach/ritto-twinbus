exec(open('helpers.py').read())
def cap_h(x,y,lab):
    w((x-14,y),(x-4,y)); w((x+4,y),(x+14,y))
    S.append(f'<path d="M{x-4},{y-11}v22M{x+4},{y-11}v22" class="w"/>'); t(x,y-16,lab,'middle')
def coil(x,y0,n,dirn):
    d=f'M{x},{y0}'+''.join(f'a12.5,12.5 0 0 {1 if dirn>0 else 0} 0,25' for _ in range(n))
    S.append(f'<path d="{d}" class="w"/>')
def diode_v(x,ytop,down=True):
    if down: S.append(f'<path d="M{x-9},{ytop}L{x+9},{ytop}L{x},{ytop+20}Z" class="fill"/><path d="M{x-9},{ytop+20}h18" class="w"/>')
    else: S.append(f'<path d="M{x-9},{ytop+20}L{x+9},{ytop+20}L{x},{ytop}Z" class="fill"/><path d="M{x-9},{ytop}h18" class="w"/>')
# zones
S.append('<rect x="20" y="40" width="330" height="410" rx="12" class="blk"/>'); t(36,66,'Bus side (floating)','start','bt')
S.append('<rect x="410" y="40" width="850" height="410" rx="12" class="blk2"/>'); t(426,66,'ESP side','start','bt')
# bus side
flag(40,150,'a'); flag(40,330,'b')
w((62,150),(150,150)); w((62,330),(320,330)); dot(110,150); dot(110,330)
w((110,150),(110,218)); S.append('<path d="M101,218L119,218L110,240Z M101,262L119,262L110,240Z" class="fill"/><path d="M98,236l4,4h16l4,4" class="w"/>'); w((110,262),(110,330))
t(126,236,'D1 TVS (optional)'); t(126,252,'SMBJ36CA','start','sm')
cap_h(170,150,'C1 100 nF'); t(170,175,'MKP X2 275 V~','middle','sm'); w((184,150),(215,150)); rh(215,285,150,'R1 2.2 k'); w((285,150),(320,150),(320,190))
coil(320,190,4,1); w((320,290),(320,330))
# core
S.append('<path d="M356,180v120M364,180v120" class="w"/>'); t(360,170,'T1 600:600','middle')
t(360,322,'isolation','middle','sm')
coil(400,190,4,-1); w((400,190),(400,150)); w((400,290),(400,330))
# secondary rails
w((400,150),(800,150)); w((400,330),(680,330))
dot(450,150); dot(450,330); rv(450,150,330,'R2 10 k')
dot(545,150); dot(545,330); w((545,150),(545,200),(530,200),(530,222)); w((545,200),(560,200),(560,222))
diode_v(530,222,True); diode_v(560,222,False); w((530,242),(530,280),(560,280),(560,242)); w((545,280),(545,330))
t(572,256,'D2/D3'); t(572,272,'1N4148','start','sm')
# divider
flag(660,250,'3V3','middle'); w((660,261),(660,275)); rv(660,275,330,'R3 10 k'); dot(660,330)
rv(660,330,395,'R4 10 k'); gnd(660,395)
dot(615,330); w((615,330),(615,355)); cap(615,369,''); t(603,374,'C2 100 nF','end'); gnd(615,383)
flag(680,330,'VMID')
# codec branch
dot(690,150); w((690,150),(690,170)); cap(690,184,'C3 1 µF'); w((690,198),(690,250),(740,250))
S.append('<rect x="740" y="225" width="140" height="50" rx="6" class="r"/>'); t(810,248,'ES8388','middle','bt2'); t(810,266,'LIN1 (speech)','middle','sm')
# comparator
rh(800,880,150,'R5 10 k'); w((880,150),(900,150)); dot(900,150); w((900,150),(900,185),(940,185))
S.append('<path d="M940,165L940,235L1010,200Z" class="r"/>'); t(946,190,'+'); t(946,222,'−'); t(975,252,'LM393 (5 V)','middle','sm')
w((940,215),(920,215)); flag(920,215,'VMID','end')
w((900,150),(900,110)); rh(900,1050,110,'R6 1 M (hysteresis)'); w((1050,110),(1050,200))
w((1010,200),(1140,200)); dot(1050,200)
dot(1110,200); w((1110,200),(1110,190)); rv(1110,130,190,'R7 4.7 k'); flag(1110,118,'3V3','middle')
flag(1140,200,'GPIO → RMT RX')
t(426,440,'VMID = 1.65 V. Feed LM393 from 5 V (its inputs must stay below Vcc − 1.5 V); the open-collector output is pulled to 3.3 V.','start','sm')
open('body_rx.svg','w').write('\n'.join(S))
