# pastes pictures from shots/ on one sheet: sheet.py name name ...
import sys; from PIL import Image; from pathlib import Path
d=Path(__file__).parent/'shots'; n=sys.argv[1:]; c=2; o=Image.new('RGB',(960*c,540*((len(n)+1)//c)))
for i,k in enumerate(n): o.paste(Image.open(d/f'{k}.png').convert('RGB').resize((960,540),Image.LANCZOS),(i%c*960,i//c*540))
o.save(d/'sheet.jpg',quality=92)
