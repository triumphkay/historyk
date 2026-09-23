import fitz,glob,sys,subprocess,os
s,pi=sys.argv[1],int(sys.argv[2])
out=f'/tmp/img/ocr/{s}_{pi}.tsv'
if os.path.exists(out): sys.exit()
d=fitz.open(glob.glob(f'/mnt/user-data/uploads/historyk/data-pipeline/sources/pdf/{s}회*')[0])
png=f'/tmp/img/ocr/{s}_{pi}.png'
d[pi].get_pixmap(dpi=200).save(png)
t=subprocess.run(['tesseract',png,'-','-l','kor+eng','--psm','3','tsv'],capture_output=True,text=True).stdout
open(out,'w').write(t);os.remove(png)
