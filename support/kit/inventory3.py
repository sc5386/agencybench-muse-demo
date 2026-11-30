import json, os
root = r"C:\Users\csccs\AgencyBench-official\AgencyBench-v2"
total = 0
for cat in sorted(os.listdir(root)):
    cdir = os.path.join(root, cat)
    if not os.path.isdir(cdir):
        continue
    for sc in sorted(os.listdir(cdir)):
        dj = os.path.join(cdir, sc, "description.json")
        if not os.path.isfile(dj):
            continue
        d = json.load(open(dj, encoding="utf-8"))
        n = d.get("subtask_count", 0)
        total += n
        print(f"{cat}/{sc}\t{n}")
print("TOTAL", total)
