import sys
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
B='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
R='/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
L=ImageFont.truetype(B,46); T=ImageFont.truetype(R,30)
def lab(d,xy,t): d.text(xy,t,font=L,fill='black')
# Fig 2
im=Image.open(f'{src}/image2.png').convert('RGB'); d=ImageDraw.Draw(im)
d.rectangle([0,0,im.width,86],fill='white')
for cx,t in [(615,'Brief interactions'),(1660,'Long interactions beginning in high FRET')]:
    w=d.textlength(t,font=T); d.text((cx-w/2,30),t,font=T,fill='black')
lab(d,(8,6),'A'); lab(d,(1095,6),'B'); im.save(f'{out}/fig2.png')
for n,bx in [(3,985),(4,985)]:
    im=Image.open(f'{src}/image{n}.png').convert('RGB')
    c=Image.new('RGB',(im.width,im.height+40),'white'); c.paste(im,(0,40)); d=ImageDraw.Draw(c)
    lab(d,(6,0),'A'); lab(d,(bx,0),'B'); c.save(f'{out}/fig{n}.png')
im=Image.open(f'{src}/image1.png'); bg=Image.new('RGB',im.size,'white'); bg.paste(im,mask=im.split()[3] if im.mode=='RGBA' else None); bg.save(f'{out}/fig1.png')
