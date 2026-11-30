"""Interim relabel of Figs 1, 2 and 4B from frames to seconds (40 frames/s).
Replace by regenerating the figures from data (see HANDOFF.md)."""
from PIL import Image, ImageDraw, ImageFont
F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def put(d,box,text,size,pad=3):
    (x0,y0,x1,y1)=box
    d.rectangle([x0-pad,y0-pad,x1+pad,y1+pad],fill='white')
    f=ImageFont.truetype(F,size); w=d.textlength(text,font=f)
    cx=(x0+x1)/2; d.text((cx-w/2,y0-2),text,font=f,fill='black')
# Fig 1
im=Image.open('fig1.png').convert('RGB'); d=ImageDraw.Draw(im)
d.rectangle([520,15,980,48],fill='white')
for (x0,x1),t in zip([(267,315),(519,567),(772,820),(1024,1072),(1275,1325)],['80','85','90','95','100']):
    put(d,(x0,977,x1,992),t,19)
put(d,(619,1005,957,1023),'Time (s)',19); im.save('fig1.png')
# Fig 2
im=Image.open('fig2.png').convert('RGB'); d=ImageDraw.Draw(im)
labs=['50–125','150–250','275–625','1–2.5','2.5–7.5','7.5–25','>25']
for (x0,x1),t in zip([(118,153),(554,605),(992,1057),(1176,1260),(1467,1565),(1754,1869),(2069,2147)],labs):
    put(d,(x0,835,x1,852),t,22)
put(d,(471,869,689,890),'Duration (ms)',22); put(d,(1554,869,1772,890),'Duration (s)',22); im.save('fig2.png')
# Fig 4B
im=Image.open('fig4.png').convert('RGB'); d=ImageDraw.Draw(im)
for (x0,x1),t in zip([(1101,1188),(1356,1457),(1603,1729),(1884,1970)],labs[3:]):
    put(d,(x0,782,x1,805),t,24)
put(d,(1287,818,1785,841),'High-entry interaction duration (s)',24); im.save('fig4.png')
