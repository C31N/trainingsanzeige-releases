from PIL import Image,ImageDraw
from pathlib import Path
N=768
im=Image.new('RGBA',(N,N),(0,0,0,0));d=ImageDraw.Draw(im)
d.rounded_rectangle((24,24,744,744),radius=142,fill='#076caa')
d.rounded_rectangle((43,43,725,725),radius=125,outline='#c7eafa',width=10)
# Side-on silhouette, base and dome, deliberately legible at 16px.
d.ellipse((140,544,628,657),fill='#064679')
d.rounded_rectangle((118,420,650,560),radius=38,fill='#182e43',outline='#e3f2fb',width=15)
d.rounded_rectangle((144,441,624,494),radius=18,fill='#40596d')
d.rounded_rectangle((218,380,550,456),radius=19,fill='#a71824',outline='#7b101d',width=14)
d.rounded_rectangle((142,248,626,402),radius=58,fill='#a91628',outline='#651725',width=12)
# curved red top, flattened rim and highlight
d.rounded_rectangle((155,195,613,367),radius=85,fill='#e62a38',outline='#ff8690',width=12)
d.rounded_rectangle((158,306,610,394),radius=31,fill='#d72130')
d.arc((193,210,575,344),start=199,end=337,fill='#ffb3b0',width=15)
d.line((206,361,564,361),fill='#8f1527',width=8)
im=im.resize((192,192),Image.Resampling.LANCZOS)
im.save('Buzzer-Logo.png')
im.save('Buzzer-Werkstatt.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128)])
print('PNG + ICO side-profile red buzzer')

