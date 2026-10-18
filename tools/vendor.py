"""把许可证允许再分发（MIT/Apache/CC0/BSD）的条目从 sources/ 复制到 skills/<职业>/<名称>/"""
import csv, json, os, re, shutil, sys, collections
csv.field_size_limit(10**9)
HUB = sys.argv[1]; OUT = sys.argv[2]
OK = re.compile(r"MIT|Apache|CC0|BSD", re.I); BAD = re.compile(r"专有|NC|GPL|Noncommercial|Unknown|CC-BY|by/4|Biopython|未声明|见原仓库", re.I)
IGN = shutil.ignore_patterns(".git", "node_modules", "tests", "test", "__pycache__", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.webp", "*.mp4", "*.pdf", "*.zip", "*.whl", ".DS_Store")
P = {}
def prompt(r):
    p = os.path.join(HUB, r["local_path"])
    if p not in P:
        P[p] = {x["act"].strip(): x["prompt"] for x in (csv.DictReader(open(p, encoding="utf-8")) if p.endswith(".csv") else json.load(open(p, encoding="utf-8")))}
    return P[p].get(r["skill"])
rows = list(csv.DictReader(open(os.path.join(HUB, "index.csv"), encoding="utf-8-sig")))
inc = collections.Counter(); exc = collections.Counter(); used = set(); out_rows = []
for r in rows:
    lp, lic = r["local_path"], r["license"]
    if not lp or BAD.search(lic) or not OK.search(lic): exc[(r["source"], lic[:30])] += 1; r["vendored"] = ""; out_rows.append(r); continue
    safe = re.sub(r"[^\w\-.]+", "_", r["skill"])[:80] or "item"
    d = os.path.join(r["profession"], safe); i = 2
    while d in used: d = os.path.join(r["profession"], f"{safe}-{i}"); i += 1
    dst = os.path.join(OUT, d); hdr = f"来源: {r['source']}\n链接: {r['link']}\n许可证: {lic}\n"
    if lp.endswith(("prompts.csv", "prompts-zh.json")):
        t = prompt(r)
        if not t: exc[(r["source"], "no-text")] += 1; r["vendored"] = ""; out_rows.append(r); continue
        os.makedirs(dst); open(os.path.join(dst, "PROMPT.md"), "w").write(f"# {r['skill']}\n\n> 来源: {r['source']} | 许可证: {lic} | {r['link']}\n\n{t}\n")
    else:
        src = os.path.join(HUB, lp)
        if not os.path.exists(src): exc[(r["source"], "missing")] += 1; r["vendored"] = ""; out_rows.append(r); continue
        if os.path.basename(src) == "SKILL.md": shutil.copytree(os.path.dirname(src), dst, ignore=IGN)
        else: os.makedirs(dst); shutil.copy2(src, dst)
    open(os.path.join(dst, "SOURCE.txt"), "w").write(hdr)
    used.add(d); inc[r["source"]] += 1; r["vendored"] = "skills/" + d; out_rows.append(r)
with open("index.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys())); w.writeheader(); w.writerows(out_rows)
print("included", sum(inc.values()), dict(inc)); print("excluded", sum(exc.values()), dict(exc))
