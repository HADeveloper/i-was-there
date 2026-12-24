import sys; from PIL import Image
f=sys.argv[2:]; W=960; im=[Image.open(__file__.replace('sheet.py','shots/')+x+'.png').convert('RGB').resize((W,540)) for x in f]; c=2; o=Image.new('RGB',(W*c,540*((len(im)+1)//c)))
for i,m in enumerate(im): o.paste(m,((i%c)*W,(i//c)*540))
o.save(sys.argv[1])
