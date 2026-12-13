"""Print digests of saved results. Usage: python -I digest.py <mode> <key>...   modes: sum | full | verdicts | task | ctx"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
mode, keys = sys.argv[1], sys.argv[2:]
def load(name):
    return json.load(open(f"results/{name}.json", encoding="utf-8"))
def clip(s, n):
    s = (s or "").strip()
    return s if len(s) <= n else s[:n] + " …"
N = int(__import__("os").environ.get("N", "600"))
for k in keys:
    if mode == "sum":
        a, r = load("dim_" + k), load("refute_" + k)
        print(f"\n######## {k}\nANALYST: {a['summary']}\n\nSKEPTIC: {r['summary']}")
        for v in r.get("verdicts", []):
            print(f"  - {v['id']}: {v['verdict']} / implication {v.get('implication','-')}")
    elif mode == "full":
        a = load("dim_" + k)
        for f in a["findings"]:
            print(f"\n[{f['id']}] ({f['basis']}/{f.get('scope','-')}) {clip(f['claim'], N)}\n   opus: {clip(f.get('opus'), N)}\n   sonnet: {clip(f.get('sonnet'), N)}\n   change: {clip(f.get('change'), N)}\n   saving: {clip(f.get('saving'), N)}\n   solves: {clip(f.get('solve_effect'), N)}")
        print("\nRULED OUT:"); [print("  -", clip(x, N)) for x in a.get("ruled_out", [])]
        print("\nSURPRISES:"); [print("  -", clip(x, N)) for x in a.get("surprises", [])]
        print("\nARCH:"); [print(f"  - {clip(x['idea'], N)} || {clip(x['mechanism'], N)} || bound: {clip(x.get('bound'), N)} || {x.get('scope','-')} || risk: {clip(x.get('risk'), N)}") for x in a.get("architecture_ideas", [])]
    elif mode == "verdicts":
        r = load("refute_" + k)
        for v in r["verdicts"]:
            print(f"\n[{v['id']}] {v['verdict']} / {v.get('implication','-')}\n   corrected: {clip(v.get('corrected'), N)}\n   why: {clip(v.get('why'), N)}")
        print("\nMISSED:"); [print("  -", clip(x, N)) for x in r.get("missed", [])]
    elif mode == "task":
        import glob
        for p in glob.glob(f"results/task_{k}*.json"):
            t = json.load(open(p, encoding="utf-8"))
            print(f"\n######## {p}\nSUMMARY: {t['summary']}\nMIN: {clip(t.get('minimal_work'), N)}\nARMS: {clip(t.get('arm_table'), N)}")
            for m in t.get("mechanisms", []):
                print(f"  MECH [{m.get('scope','-')}] {clip(m['name'], 200)} | {m.get('arms','-')} | {m.get('usd_per_run','-')} | {m.get('pct_of_arm_cost','-')} | change: {clip(m.get('change'), 200)}")
            for u in t.get("unsolved", []):
                print(f"  UNSOLVED [{u['tool_layer']}] {u['run']} {u.get('arm','')} {u.get('model','')}: {clip(u['cause'], 240)}")
            for o in t.get("opportunities", []):
                print(f"  OPP [{o.get('scope','-')}] {clip(o['change'], 300)} | saving {clip(o.get('saving_pct'), 120)} | solves {clip(o.get('solve_effect'), 160)}")
    elif mode == "ctx":
        c = load("ctx_" + k)
        print(f"\n######## {k}\nSUMMARY: {c['summary']}")
        for i in c.get("items", []):
            print(f"  ITEM {clip(i['technique'], 160)} | {clip(i.get('source'), 140)} | effect: {clip(i.get('effect'), N)} | relevance: {clip(i.get('relevance'), 240)} | risk: {clip(i.get('transfer_risk'), 200)}")
        for i in c.get("implications", []):
            print("  IMPL", clip(i, N))
        if c.get("model_visible"):
            print("  VISIBLE:", clip(c["model_visible"], 3000))
        for i in c.get("capabilities", []):
            print(f"  CAP {clip(i['capability'], 160)} | {clip(i['how'], N)} | {clip(i.get('constraints'), N)}")
        for i in c.get("options", []):
            print(f"  OPT {clip(i['option'], 200)} | {clip(i['sketch'], N)} | constraints: {clip(i.get('constraints'), N)} | prior: {clip(i.get('prior_evidence'), 300)}")
        for i in c.get("gotchas", []):
            print("  GOTCHA", clip(i, N))
