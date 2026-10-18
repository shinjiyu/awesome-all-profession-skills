#!/usr/bin/env python3
"""OnlyClaws Skills Hub 命令行工具

用法示例：
  python3 skills.py search 合同                 # 关键词搜索（技能名/中英文简介/职业）
  python3 skills.py search seo -p 市场营销 -n 20  # 关键词 + 职业过滤
  python3 skills.py list -p 法律                  # 列出某职业全部条目
  python3 skills.py professions                   # 各职业条数
  python3 skills.py sources                       # 各来源条数与许可证
  python3 skills.py show legal-advisor            # 查看一条详情（含本地文件内容开头）
  python3 skills.py copy -p 法律 -o ./my-skills   # 把匹配条目的 SKILL.md/规则文件复制出来
  python3 skills.py search pdf --kind skill --json
"""
import argparse, csv, json, os, re, shutil, sys, collections
HUB = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10**9)

def load():
    with open(os.path.join(HUB, "index.csv"), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

_P = {}
def full_prompt(r):
    p = os.path.join(HUB, r["local_path"])
    if p not in _P:
        if p.endswith(".csv"):
            _P[p] = {x["act"].strip(): x["prompt"] for x in csv.DictReader(open(p, encoding="utf-8"))}
        else:
            _P[p] = {x["act"].strip(): x["prompt"] for x in json.load(open(p, encoding="utf-8"))}
    return _P[p].get(r["skill"])

def filt(rows, kw=None, prof=None, source=None, kind=None):
    out = rows
    if prof: out = [r for r in out if prof.lower() in r["profession"].lower()]
    if source: out = [r for r in out if source.lower() in r["source"].lower()]
    if kind: out = [r for r in out if r["kind"].startswith(kind)]
    if kw:
        terms = [t.lower() for t in kw.split()]
        def score(r):
            name = r["skill"].lower(); blob = " ".join([r["desc_zh"], r["desc_en"], r["profession"], r["source"]]).lower()
            if not all(t in name or t in blob for t in terms): return 0
            return sum(3 if t in name else 1 for t in terms) + (1 if r["local_path"] else 0)
        sc = [(score(r), r) for r in out]
        out = [r for s, r in sorted(sc, key=lambda x: -x[0]) if s > 0]
    return out

def show_rows(rows, n, as_json):
    rows = rows[:n] if n else rows
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=1)); return
    for r in rows:
        print(f"[{r['profession']}] {r['skill']}  ({r['source']} · {r['license']})")
        print(f"    {r['desc_zh'][:120]}")
        if r["desc_en"]: print(f"    EN: {r['desc_en'][:120]}")
        print(f"    {r['link']}" + (f"\n    本地: {r['local_path']}" if r['local_path'] else ""))

def main():
    ap = argparse.ArgumentParser(description="全职业 Skills 目录检索")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("search", "list", "copy"):
        p = sub.add_parser(c)
        if c == "search": p.add_argument("keyword")
        else: p.add_argument("keyword", nargs="?")
        p.add_argument("-p", "--profession"); p.add_argument("-s", "--source")
        p.add_argument("-k", "--kind", help="skill / subagent / cursor-rule / prompt")
        p.add_argument("-n", "--limit", type=int, default=30 if c == "search" else 0)
        p.add_argument("--json", action="store_true")
        if c == "copy": p.add_argument("-o", "--out", default="./skills-out")
    sub.add_parser("professions"); sub.add_parser("sources")
    p = sub.add_parser("show"); p.add_argument("name"); p.add_argument("--lines", type=int, default=40)
    a = ap.parse_args(); rows = load()

    if a.cmd == "professions":
        for k, v in collections.Counter(r["profession"] for r in rows).most_common(): print(f"{v:6d}  {k}")
        print(f"{len(rows):6d}  合计"); return
    if a.cmd == "sources":
        c = collections.Counter((r["source"], r["license"].split("（")[0]) for r in rows)
        for (s, l), v in c.most_common(): print(f"{v:6d}  {s}  [{l}]")
        return
    if a.cmd == "show":
        m = [r for r in rows if r["skill"].lower() == a.name.lower()] or filt(rows, a.name)[:1]
        if not m: sys.exit("没找到")
        r = m[0]; print(json.dumps({k: v for k, v in r.items()}, ensure_ascii=False, indent=1))
        lp = os.path.join(HUB, r["local_path"]) if r["local_path"] else ""
        if lp and os.path.isfile(lp) and lp.endswith((".md", ".mdc")):
            print("\n----- 本地文件 -----"); print("".join(open(lp, encoding="utf-8", errors="ignore").readlines()[:a.lines]))
        return
    res = filt(rows, a.keyword, a.profession, a.source, a.kind)
    if a.cmd in ("search", "list"):
        show_rows(res, a.limit, a.json); print(f"\n共匹配 {len(res)} 条", file=sys.stderr); return
    if a.cmd == "copy":
        if a.limit: res = res[:a.limit]
        os.makedirs(a.out, exist_ok=True); n = 0; skipped = 0
        for r in res:
            lp = r["local_path"]
            v = r.get("vendored")
            if v and os.path.isdir(os.path.join(HUB, v)):
                shutil.copytree(os.path.join(HUB, v), os.path.join(a.out, r["profession"], os.path.basename(v)), dirs_exist_ok=True); n += 1; continue
            if lp.endswith(("prompts.csv", "prompts-zh.json")):
                txt = full_prompt(r)
                if txt:
                    dst = os.path.join(a.out, r["profession"], re.sub(r"[^\w\-.]+", "_", r["skill"])[:80]); os.makedirs(dst, exist_ok=True)
                    with open(os.path.join(dst, "PROMPT.md"), "w", encoding="utf-8") as f:
                        f.write(f"# {r['skill']}\n\n> 来源: {r['source']} | 许可证: {r['license']} | {r['link']}\n\n{txt}\n")
                    n += 1; continue
            if not lp or not lp.endswith((".md", ".mdc")) or "专有" in r["license"]:
                skipped += 1; continue
            src = os.path.join(HUB, lp)
            safe = re.sub(r"[^\w\-.]+", "_", r["skill"])[:80]
            dst = os.path.join(a.out, r["profession"], safe)
            if os.path.basename(src) == "SKILL.md":
                shutil.copytree(os.path.dirname(src), dst, dirs_exist_ok=True)   # 连同脚本/参考资料整个技能目录
            else:
                os.makedirs(dst, exist_ok=True); shutil.copy2(src, dst)
            with open(os.path.join(dst, "SOURCE.txt"), "w", encoding="utf-8") as f:
                f.write(f"来源: {r['source']}\n链接: {r['link']}\n许可证: {r['license']}\n")
            n += 1
        print(f"已复制 {n} 个到 {a.out}；跳过 {skipped} 个（仅链接收录/专有许可/无独立文件）")

if __name__ == "__main__":
    main()
