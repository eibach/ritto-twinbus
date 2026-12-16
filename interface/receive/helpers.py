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

