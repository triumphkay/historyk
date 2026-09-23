import pdfplumber, os, sys
H=os.path.expanduser
s,p,x0,y0,x1,y1,name = sys.argv[1],int(sys.argv[2]),*[float(v) for v in sys.argv[3:7]],sys.argv[7]
f=H(f"~/mnt/historyk/temp/pdf/{s}회 한국사_문제지(심화).pdf")
if not os.path.exists(f): f=H(f"~/mnt/historyk/temp/pdf/{s}회 한국사_문제지(심화) .pdf")
with pdfplumber.open(f) as pdf:
    pg=pdf.pages[p-1]; W,Hh=pg.width,pg.height
    pg.crop((x0*W,y0*Hh,x1*W,y1*Hh)).to_image(resolution=300).save(H(f"~/mnt/historyk/temp/pg/{name}.png"))
print("ok",name)
