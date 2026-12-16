"""Schematic placement of every part, grouped by function (positions in mm on an A3 sheet)."""
import json, board_data as B
G=2.54
blocks = [  # (title, x0, y0, refs, cols, dx, dy)
 ("1 Bus entry / ED input", 20, 40, ["J1","BR1","R1","U2","C4","C5","R10","SW4"], 4, 22, 25),
 ("2 Data TX", 20, 105, ["Q1","R18","R20","R21","R19","R17"], 3, 22, 25),
 ("3 Mic feed", 20, 165, ["D4","Q2","R14","R16","Q5","R15"], 3, 22, 25),
 ("4 Quiet rail / earpiece", 20, 225, ["Q6","R3","R4","D5","C1","Q3","R12","J2"], 4, 22, 25),
 ("6 Receive (Q4) / VDD", 120, 150, ["Q4","R23","R24","D1","D2","R22","C13"], 4, 22, 25),
 ("7 Buttons, LEDs", 120, 215, ["SW1","SW2","SW3","Q10","LED1","LED2","D3","R29","R30"], 5, 22, 25),
 ("8 Function not yet known", 250, 135, ["Q7","Q8","Q9","R2","R5","R6","R7","R8","R9","R11","R13","R25","R26","R27","R28","D6","C3","C6","C7","C8","C14","NP1","NP2","NP3","NP4"], 7, 22, 23),
 ("9 Test pads", 250, 240, sorted([k for k in B.PARTS if k.startswith("TP")],key=lambda s:int(s[2:])), 11, 15, 22),
 ("5 PIC16F628A", 245, 45, ["C9","C10","C11","C12","C2","JP1","J3"], 4, 22, 30),
]
def snap(v): return round(round(v/G)*G,2)
comps=[]; titles=[]
for title,x0,y0,refs,cols,dx,dy in blocks:
    titles.append((title,x0-8,y0-14))
    for i,r in enumerate(refs):
        lib,val,fp,_,_=B.PARTS[r]
        comps.append({"lib_id":lib,"reference":r,"value":val,"footprint":fp,"x":snap(x0+(i%cols)*dx),"y":snap(y0+(i//cols)*dy)})
lib,val,fp,_,_=B.PARTS["U1"]
comps.append({"lib_id":lib,"reference":"U1","value":val,"footprint":fp,"x":snap(190),"y":snap(70)})
titles.append(("5 PIC16F628A",160,31))
json.dump({"components":comps,"titles":titles},open("sch_layout.json","w"))
print(len(comps), max(c['x'] for c in comps), max(c['y'] for c in comps))
