import pdfplumber, re, os, glob, sys
H=os.path.expanduser
files=sorted(glob.glob(H("~/mnt/historyk/temp/pdf/*.pdf")))
budget=int(sys.argv[1]) if len(sys.argv)>1 else 4
done=0
for f in files:
    s=re.match(r'(\d{2})',os.path.basename(f)).group(1)
    out=H(f"~/hk/pdftext/{s}.txt")
    if os.path.exists(out): continue
    if done>=budget: break
    txt=[]
    with pdfplumber.open(f) as pdf:
        for p in pdf.pages: txt.append(p.extract_text() or "")
    open(out,"w",encoding="utf-8").write("\n".join(txt))
    print(f"{s}회 {len(''.join(txt))}자", flush=True); done+=1
print("done:", sorted(os.path.basename(x)[:2] for x in glob.glob(H("~/hk/pdftext/*.txt"))))
