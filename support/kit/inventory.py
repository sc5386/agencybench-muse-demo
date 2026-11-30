import json, os
root = r"C:\Users\csccs\AgencyBench-official\AgencyBench-v2"
total = 0
for cat in sorted(os.listdir(root)):
    cdir = os.path.join(root, cat)
    if not os.path.isdir(cdir):
        continue
    for sc in sorted(os.listdir(cdir)):
        sdir = os.path.join(cdir, sc)
        dj = os.path.join(sdir, "description.json")
        if not os.path.isfile(dj):
            continue
        try:
            d = json.load(open(dj, encoding="utf-8"))
            subs = d.get("subtasks") or d.get("tasks") or []
            n = len(subs)
            first = ""
            if n:
                t0 = subs[0]
                first = (t0.get("name") or t0.get("title") or t0.get("query") or "")[:60]
            total += n
            print(f"{cat}/{sc}\tsubtasks={n}\t{first}")
        except Exception as e:
            print(f"{cat}/{sc}\tERROR {e}")
print("TOTAL_SUBTASKS", total)
