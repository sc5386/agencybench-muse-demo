import json, os
p = r"C:\Users\csccs\AgencyBench-official\AgencyBench-v2\Game\scenario1\description.json"
d = json.load(open(p, encoding="utf-8"))
print("TOPKEYS:", {k: type(v).__name__ + (f"[{len(v)}]" if isinstance(v, (list, dict)) else "") for k, v in d.items()})
for k, v in d.items():
    if isinstance(v, list) and v and isinstance(v[0], dict):
        print("LISTKEY:", k, "FIRST_ENTRY_KEYS:", list(v[0].keys()))
