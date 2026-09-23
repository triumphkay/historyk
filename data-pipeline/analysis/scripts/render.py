import pdfplumber, os, sys, json
H=os.path.expanduser
NEED={57:[1,4,5],58:[4],59:[2],60:[3],61:[7],62:[2],63:[3,11],64:[1],65:[1,6],66:[1,4],
      67:[1,4,6],68:[3,12],69:[2,4],70:[1,7],71:[2,4],72:[4,6],73:[2,6],74:[3,5,6],
      75:[1,5,12],76:[1,4,7],77:[1,3]}
budget=int(sys.argv[1]); done=0
for s in sorted(NEED):
    f=H(f"~/mnt/historyk/temp/pdf/{s}회 한국사_문제지(심화).pdf")
    if not os.path.exists(f): f=H(f"~/mnt/historyk/temp/pdf/{s}회 한국사_문제지(심화) .pdf")
    todo=[p for p in NEED[s] if not os.path.exists(H(f"~/hk/pg/{s}_{p}.png"))]
    if not todo: continue
    if done>=budget: break
    with pdfplumber.open(f) as pdf:
        for p in todo:
            pdf.pages[p-1].to_image(resolution=125).save(H(f"~/hk/pg/{s}_{p}.png"))
    print(f"{s}회 {todo}", flush=True); done+=1
