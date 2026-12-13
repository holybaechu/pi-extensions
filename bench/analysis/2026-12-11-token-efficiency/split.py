"""Split a workflow journal into one JSON file per agent label and print sizes.
Usage: python -I split.py <journal.jsonl> <out dir>"""
import json, os, re, sys
journal, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
labels, n = {}, 0
for line in open(journal, encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    rec = json.loads(line)
    if rec.get("type") == "started":
        labels[rec["key"]] = rec.get("label")
    elif rec.get("type") == "result":
        label = labels.get(rec.get("key"), str(rec.get("key")))
        value = rec.get("result") if "result" in rec else rec.get("value")
        name = re.sub(r"[^\w.-]+", "_", label)
        with open(os.path.join(out, name + ".json"), "w", encoding="utf-8") as fh:
            json.dump(value, fh, ensure_ascii=False, indent=1)
        n += 1
        print(label, len(json.dumps(value, ensure_ascii=False)) if value is not None else 0)
print(n, "results")
