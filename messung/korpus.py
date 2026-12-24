"""Every corpus board against its recorded answer, printing what moved.
   python3 messung/korpus.py PART OF [renew]

The conformance test says that a board changed and takes seventy minutes
near the end of suite B; this says which and by how much, with the test's
own tolerance. PART OF splits the work (0 2 and 1 2 for two cores). With
`renew` the moved boards' new answers are written to
/tmp/korpus_neu_PART.json, to be read before they go into the corpus."""
import json
import sys
import time

sys.path.insert(0, "."); sys.path.insert(0, "tests"); sys.path.insert(0, "tools")
import app
import make_fixtures as M

part, of = int(sys.argv[1]), int(sys.argv[2])
data = json.load(open("tests/fixtures/conformance.json"))
tol, moved, t0 = 10 ** -data["places"] * 1.5, {}, time.time()
for j, case in enumerate(data["cases"]):
    if j % of != part:
        continue
    want = case["expect"]
    got = app.run_solve(json.loads(json.dumps(case["payload"])))
    if "error" in want or "error" in got:
        if got.get("error") != want.get("error"):
            print("ERROR", case["name"], got.get("error"), want.get("error"),
                  flush=True)
            moved[case["name"]] = 1
        continue
    diff = [(i + 1, key, value, round(mine[key], 4))
            for i, (mine, old) in enumerate(zip(got["rows"], want["rows"]))
            for key, value in old.items() if abs(mine[key] - value) > tol]
    if diff or got["valid"] != want["valid"]:
        worst = max(diff, key=lambda d: abs(d[2] - d[3])) if diff else None
        print("MOVED", case["name"], want["valid"], "->", got["valid"],
              "worst", worst, flush=True)
        moved[case["name"]] = 1
if "renew" in sys.argv:
    out = {c["name"]: M.answer(json.loads(json.dumps(c["payload"])))
           for c in data["cases"] if c["name"] in moved}
    json.dump(out, open(f"/tmp/korpus_neu_{part}.json", "w"))
print("END", len(moved), "moved", round(time.time() - t0), "s", flush=True)
