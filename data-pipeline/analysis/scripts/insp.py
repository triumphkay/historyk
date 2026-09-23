import json,os,sys
H=os.path.expanduser
SRC=H("~/mnt/historyk/data-pipeline/sources/original/{}.json")
OLD=H("~/mnt/historyk/data-pipeline/sources/{}.json")
def show(s,nums):
    raw={q['number']:q for q in json.load(open(SRC.format(s)))}
    old={q['number']:q for q in json.load(open(OLD.format(s)))}
    for n in nums:
        r=raw[n]; o=old[n]
        print(f"\n########## {s}회 {n}번 (배점 {r['score']}) form={o.get('form')} type={o.get('type')}")
        print("[발문]",r['question'])
        for p in r.get('passage-origin',[]): print("  |",p)
        if r.get('timeline'):
            for t in r['timeline']: print("  T|",t)
        if r.get('statements'):
            for t in r['statements']: print("  B|",t)
        for i,x in enumerate(r['options'],1): print(f"  {i}) {x}")
        print("  정답:",r['answer'],"actual:",r.get('actual-answer'))
        print("  [old passage-analyze]",o.get('passage-analyze'))
        for a in (o.get('analyze') or []): print("   A|",a)
show(int(sys.argv[1]),[int(x) for x in sys.argv[2:]])
