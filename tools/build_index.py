#!/usr/bin/env python3
"""从 sources/ 下的开源仓库 + 若干只链接收录的列表，生成统一目录 index.csv / index.md"""
import csv, json, os, re, sys, glob, collections
sys.path.insert(0, os.path.dirname(__file__))
from glossary import G
csv.field_size_limit(10**9)
HUB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(HUB, "sources")

# ---- 职业/行业分类规则（按顺序匹配，先中者胜）----
RULES = [
 ("法律", r"\blegal\b|\blaws?\b|lawyer|attorney|legal contract|contract review|contracts? (draft|law)|\bnda\b|litigation|patent|trademark|paralegal|courtroom|court case|法律|律师|合同|诉讼|法务|专利"),
 ("医疗健康", r"medical|medicine|clinical|\bdoctors?\b|physician|patient|hospital|\bnurs|diagnosis of|pharma|\bdrug|\bfda\b|\bmdr\b|dental|dentist|treatment|ehr|healthcare|医生|医疗|医学|护理|诊断|药|健康"),
 ("心理咨询", r"psycholog|therap|mental health|counsel|mindful|心理|情绪|咨询师"),
 ("金融财会", r"financ|accounting|accountant|\btax|financial audit|invoice|budgeting|invest|\bstocks?\b|trading|trader|crypto|bitcoin|defi|\bbanks?\b|banking|insurance|valuation|\bcfo\b|fundrais|\bquant\b|quantitative finance|econom|bookkeep|saas metrics|payment|stripe|金融|财务|会计|税|审计|投资|股票|理财|基金|保险|经济"),
 ("硬件嵌入式", r"embedded|firmware|hardware|microcontroller|arduino|esp32|esp-idf|raspberry|\biot\b|electronic|circuit|\bpcb\b|fpga|robot|cortex|\brtos\b|sensor|stm32|verilog|嵌入式|单片机|硬件|电路|机器人"),
 ("教育培训", r"educat|teacher|teaching|tutor|student|\bcourse|curriculum|lesson|\bexam|quiz|syllabus|instructor|\bmath|homework|ielts|toefl|教师|老师|教学|课程|学习|考试|辅导|高考|雅思|学生|讲解"),
 ("人力资源", r"\bhr\b|recruit|hiring|interview|resume|\bcv\b|onboarding|employee|talent|human resources|career|job seek|cover letter|招聘|面试|简历|人力|员工|职业规划|求职"),
 ("销售", r"\bsales|salesperson|objection|cold call|\bleads?\b|\bcrm\b|prospect|outreach|negotiat|\bpitch|account executive|cold email|销售|客户开发|谈判|线索"),
 ("客户服务", r"customer (support|service|success)|helpdesk|help desk|support ticket|complaint|\bfaq\b|客服|售后|投诉"),
 ("电商零售", r"e-?commerce|shopify|amazon seller|\bstore\b|inventory|retail|product listing|woocommerce|电商|淘宝|闲鱼|店铺|商品|零售|带货"),
 ("市场营销", r"marketing|marketer|\bseo\b|\bads?\b|advertis|campaign|social media|influencer|growth|newsletter|copywrit|landing page|funnel|\bcro\b|conversion|linkedin|twitter|tiktok|youtube|instagram|\bpr\b|public relations|brand|competitor|营销|推广|广告|文案|小红书|抖音|公众号|品牌|新媒体|社交媒体|标题"),
 ("AI绘画与图像生成", r"create an image|generate an image|image generation|image-generation|photorealistic|ultra-realistic|hyper-realistic|selfie|camera angle|\b8k\b|--ar |midjourney|stable diffusion|nano banana|uploaded (photo|image)|image_to_video|text-to-image|文生图|绘图提示|AI绘画"),
 ("设计创意", r"designer|ui design|graphic design|visual design|design system|web design|interior design|logo design|\bui\b|\bux\b|logo|\bart\b|artist|canvas|color palette|theme|figma|illustrat|photograph|\bicons?\b|typograph|interior|fashion|midjourney|stable diffusion|\bimages?\b|drawing|ascii art|\b3d\b|portrait|cinematic|poster|render|graphic|visual|设计|绘画|插画|配色|摄影|图像|海报|美术"),
 ("音视频媒体", r"video|audio|music|musician|composer|podcast|\bfilm|movie|\bgif\b|screenwrit|director|youtube script|视频|音乐|音频|电影|播客|剪辑|编剧"),
 ("科研学术", r"research|scientif|scientist|\bpaper|literature|academic|citation|grant|bioinformatic|biolog|genom|chemi|protein|molecul|physic|astronom|single-cell|rna|dna|neuro|scanpy|rdkit|pubmed|研究|论文|学术|科研|文献"),
 ("数据分析", r"\bdata\b|dataset|analytics|visuali|plot|statistic|\bsql\b|pandas|polars|excel|spreadsheet|xlsx|dashboard|\bbi\b|数据|统计|表格|报表"),
 ("AI与大模型", r"\bllm|\bai\b|ai agent|multi-agent|agentic|prompt eng|prompts?\b|machine learning|\bml\b|mlops|\brag\b|chatbot|\bgpt|fine-?tun|embedding|langchain|skill-creator|mcp|提示词|大模型|智能体"),
 ("翻译语言", r"translat|english|language|grammar|spoken|pronunciation|翻译|英语|语法|语言"),
 ("写作内容", r"writ|novel|story|storytell|poet|poem|blog|article|essay|editor|proofread|journalist|headline|\bbook|content|写作|小说|故事|诗|文章|作文|周报|书|编辑"),
 ("产品经理", r"product manag|product owner|value proposition|swot|stakeholder|persona|jobs.to.be.done|\bprd\b|user stor|roadmap|product strategy|product discovery|产品经理|需求文档|产品"),
 ("项目管理", r"project manag|scrum|agile|jira|confluence|sprint|\bpmo\b|项目管理|项目"),
 ("高管战略", r"\bceo\b|\bcto\b|\bcoo\b|\bcmo\b|\bcpo\b|\bciso\b|c-level|executive|board|strateg|startup|entrepreneur|founder|business plan|consultant|商业|战略|创业|管理咨询"),
 ("合规质量", r"complian|regulat|\biso\b|quality management|\bqms\b|risk|gdpr|soc ?2|hipaa|合规|质量|风险"),
 ("网络安全", r"security|pentest|vulnerab|threat|exploit|malware|\bsoc\b|forensic|cyber|安全|渗透"),
 ("运维与云", r"devops|docker|kubernetes|\bk8s|cloud|\baws\b|azure|\bgcp\b|terraform|deploy|ci/?cd|pipeline|observab|incident|\bsre\b|linux|terminal|server|nginx|运维|部署|服务器"),
 ("游戏开发", r"\bgame|unity|godot|unreal|游戏"),
 ("运营管理", r"operations|supply chain|logistics|procure|process|workflow|automation|okr|meeting|internal comm|运营|供应链|物流|采购|流程"),
 ("办公效率", r"productiv|docx|pptx|\bpdf\b|document|presentation|slides|email|calendar|schedule|file|notion|slack|office|办公|效率|文档|邮件|会议|总结|PPT"),
 ("软件开发", r"code|coding|develop|engineer|program|software|frontend|backend|fullstack|\bapi\b|database|python|javascript|typescript|react|vue|angular|next|node|java|golang|rust|kotlin|swift|ios|android|mobile|flutter|test|debug|refactor|\bgit\b|architect|web|php|ruby|rails|django|laravel|\.net|c\+\+|solidity|regex|编程|代码|开发|程序|函数|正则"),
 ("生活娱乐", r"football|soccer|commentator|travel|chef|recipe|\bfood|\bcook|\bwine|\bcar\b|\bpets?\b|garden|astrolog|tarot|dream|relationship|dating|parent|life|motivat|comedian|stand-up|magician|chess|sports|足球|解说|fitness|yoga|diet|nutrition|旅行|美食|菜|宠物|星座|情感|恋爱|女友|男友|健身|育儿|生活|娱乐|游戏|夸|吵架|抬杠|起名"),
 ("演讲沟通", r"speech|speaker|debate|presentation coach|public speaking|演讲|辩论|沟通"),
 ("哲学人文", r"philosoph|histor|religio|spiritual|哲学|历史|宗教"),
]
RULES = [(p, re.compile(r, re.I)) for p, r in RULES]
def classify(*texts, hint="", bias=None):
    name = texts[0] if texts else ""
    rest = " ".join(x for x in texts[1:] if x)
    if hint:
        for p, rx in RULES:
            if rx.search(hint): return p
    best, bs = "通用/其他", 0
    for p, rx in RULES:
        sc = 4 * len(set(m.group(0).lower() for m in rx.finditer(name))) + len(set(m.group(0).lower() for m in rx.finditer(rest)))
        if bias and p in bias and sc: sc += bias[p]
        if sc > bs: best, bs = p, sc
    return best

def zh_name(name):
    toks = re.split(r"[-_\s/]+", name.strip().lower())
    out = []
    for w in toks:
        if not w: continue
        v = G.get(w)
        out.append(v if v is not None else w)
    s = "".join(x if re.search(r"[\u4e00-\u9fff]", x) else (" "+x+" ") for x in out)
    return re.sub(r"\s+", " ", s).strip()

def zh_keywords(desc, n=6):
    seen = []
    for w in re.findall(r"[a-zA-Z][a-zA-Z0-9+.\-]*", desc or ""):
        v = G.get(w.lower())
        if v and v not in seen and v not in ("技能","助手","专家"):
            seen.append(v)
        if len(seen) >= n: break
    return seen

def zh_desc(prof, name, desc_en):
    kw = zh_keywords(desc_en)
    s = f"【{prof}】{zh_name(name)}"
    if kw: s += "；关键词：" + "、".join(kw)
    return s

def frontmatter(path):
    try: txt = open(path, encoding="utf-8", errors="ignore").read(6000)
    except Exception: return {}
    m = re.match(r"^---\s*\n(.*?)\n---", txt, re.S)
    d = {}
    if not m: return d
    block = m.group(1)
    for key in ("name", "description", "license"):
        mm = re.search(rf"^{key}:\s*(.*?)(?=^\w[\w-]*:|\Z)", block, re.S | re.M)
        if mm:
            v = mm.group(1).strip()
            v = re.sub(r"^[>|][-+]?\s*", "", v)
            v = re.sub(r"\s+", " ", v).strip().strip('"').strip("'")
            d[key] = v
    return d

ROWS = []
def add(prof, name, desc_zh, desc_en, source, link, lic, local="", kind="skill"):
    ROWS.append(dict(profession=prof, skill=name, desc_zh=desc_zh, desc_en=(desc_en or "")[:300],
                     source=source, link=link, license=lic, kind=kind, local_path=local))

DEVB = {"软件开发":2,"运维与云":2,"网络安全":1,"数据分析":1}
def gh(repo, rel, branch="main"):
    return f"https://github.com/{repo}/tree/{branch}/{rel}"

def scan_skillmd(dirname, repo, default_lic, branch="main", exclude=(), hintfn=None, kind="skill"):
    root = os.path.join(S, dirname)
    for p in sorted(glob.glob(os.path.join(root, "**", "SKILL.md"), recursive=True)):
        rel = os.path.relpath(p, root)
        if any(x in rel for x in exclude): continue
        fm = frontmatter(p)
        name = fm.get("name") or os.path.basename(os.path.dirname(p))
        desc = fm.get("description", "")
        lic = fm.get("license") or default_lic
        if "proprietary" in lic.lower(): lic = "Anthropic 专有（仅可查看，勿再分发）"
        elif "LICENSE.txt" in lic: lic = default_lic
        hint = hintfn(rel) if hintfn else ""
        prof = classify(name, desc, os.path.dirname(rel).replace("/"," "), hint=hint, bias=DEVB if repo.startswith("wshobson") else None)
        add(prof, name, zh_desc(prof, name, desc), desc, repo,
            gh(repo, os.path.dirname(rel), branch), lic, os.path.relpath(p, HUB), kind)

def scan_agents(dirname, repo, lic, pattern, branch="main", hintfn=None):
    root = os.path.join(S, dirname)
    for p in sorted(glob.glob(os.path.join(root, pattern), recursive=True)):
        rel = os.path.relpath(p, root)
        if os.path.basename(p).upper() in ("README.MD", "CHANGELOG.MD", "CLAUDE.MD"): continue
        fm = frontmatter(p)
        if not fm.get("description"): continue
        name = fm.get("name") or os.path.splitext(os.path.basename(p))[0]
        desc = fm["description"]
        prof = classify(name, desc, bias=DEVB)
        add(prof, name, zh_desc(prof, name, desc), desc, repo,
            f"https://github.com/{repo}/blob/{branch}/{rel}", lic, os.path.relpath(p, HUB), "subagent")

# ---------- 1) Anthropic 官方 ----------
scan_skillmd("anthropics_skills", "anthropics/skills", "Apache-2.0", exclude=("template/",))

# ---------- 2) alirezarezvani/claude-skills（按团队目录给提示）----------
AL_HINT = {"marketing":"marketing","c-level":"ceo","finance":"finance","ra-qm":"compliance","compliance":"compliance",
  "product-team":"product manager","project-management":"project management","business-operations":"operations",
  "business-growth":"sales","commercial":"sales","research":"research","productivity":"productivity","engineering":"code"}
def al_hint(rel):
    top = rel.split("/")[0]
    for k, v in AL_HINT.items():
        if top.startswith(k): return v if k not in ("engineering",) else ""
    return ""
scan_skillmd("alirezarezvani_claude-skills", "alirezarezvani/claude-skills", "MIT", exclude=(".gemini/", ".codex/", ".claude/", "templates/"), hintfn=al_hint)

# ---------- 3) wshobson/agents ----------
scan_skillmd("wshobson_agents", "wshobson/agents", "MIT")
scan_agents("wshobson_agents", "wshobson/agents", "MIT", "plugins/*/agents/*.md")

# ---------- 4) K-Dense 科学技能 ----------
def kd_hint(rel): return ""
scan_skillmd("K-Dense-AI_claude-scientific-skills", "K-Dense-AI/scientific-agent-skills", "MIT")
# 科学类：未被更具体规则命中的统一归“科研学术”
for r in ROWS:
    if r["source"].startswith("K-Dense") and r["profession"] in ("数据分析", "AI与大模型", "软件开发", "通用/其他", "写作内容", "办公效率"):
        r["profession"] = "科研学术"; r["desc_zh"] = re.sub(r"^【.*?】", "【科研学术】", r["desc_zh"])

# ---------- 5) VoltAgent subagents ----------
VA = {"08-business-product":"business","10-research-analysis":"research","05-data-ai":"","04-quality-security":"security","03-infrastructure":"devops"}
scan_agents("VoltAgent_awesome-claude-code-subagents", "VoltAgent/awesome-claude-code-subagents", "MIT",
            "categories/*/*.md", hintfn=lambda rel: "")

# ---------- 6) Cursor rules ----------
root = os.path.join(S, "PatrickJS_awesome-cursorrules", "rules")
for p in sorted(glob.glob(os.path.join(root, "*.mdc"))):
    name = os.path.basename(p)[:-4].replace("-cursorrules-prompt-file", "")
    fm = frontmatter(p); desc = fm.get("description", "")
    prof = classify(name, desc, hint="")
    if prof in ("通用/其他", "设计创意", "AI与大模型", "数据分析") and not re.search(r"design|figma|ai|data", name): prof = "软件开发"
    add(prof, name, zh_desc(prof, name, desc) + "（Cursor 规则）", desc, "PatrickJS/awesome-cursorrules",
        f"https://github.com/PatrickJS/awesome-cursorrules/blob/main/rules/{os.path.basename(p)}", "CC0-1.0",
        os.path.relpath(p, HUB), "cursor-rule")

# ---------- 7) prompts.chat (f/awesome-chatgpt-prompts) ----------
for r in csv.DictReader(open(os.path.join(S, "f_awesome-chatgpt-prompts", "prompts.csv"), encoding="utf-8")):
    act = (r.get("act") or "").strip()
    if not act: continue
    pr = r.get("prompt") or ""
    prof = classify(act, pr[:400])
    add(prof, act, zh_desc(prof, act, pr[:300]) + "（角色提示词）", pr[:300], "f/prompts.chat",
        "https://prompts.chat/?q=" + re.sub(r"\s+", "+", act), "CC0-1.0",
        "sources/f_awesome-chatgpt-prompts/prompts.csv", "prompt")

# ---------- 8) 中文：PlexPt ----------
for i, r in enumerate(json.load(open(os.path.join(S, "PlexPt_awesome-chatgpt-prompts-zh", "prompts-zh.json"), encoding="utf-8"))):
    act = r["act"].strip(); pr = re.sub(r"\s+", " ", r["prompt"]).strip()
    prof = classify(act, pr[:300])
    add(prof, act, f"【{prof}】{pr[:80]}…", "", "PlexPt/awesome-chatgpt-prompts-zh",
        "https://github.com/PlexPt/awesome-chatgpt-prompts-zh#" + act, "MIT",
        "sources/PlexPt_awesome-chatgpt-prompts-zh/prompts-zh.json", "prompt")

# ---------- 9) 中文：LangGPT wonderful-prompts（README 中的 ### 小节）----------
txt = open(os.path.join(S, "langgptai_wonderful-prompts", "README.md"), encoding="utf-8").read()
sec = None; skip = {"目录","贡献指南","Prompt 资料","精选 Prompt 教程","ChatGPT 使用交流","技巧"}
cur_h2 = ""
in_code = False
for line in txt.splitlines():
    if line.startswith("```"): in_code = not in_code; continue
    if in_code: continue
    m = re.match(r"^(##|###) (.+)$", line)
    if not m: continue
    title = m.group(2).strip()
    if m.group(1) == "##": cur_h2 = title
    if cur_h2 in skip or title in skip: continue
    if m.group(1) == "##" and title in ("编程","写作","绘画与图像","有趣玩法","Prompt 生成优化"): continue
    if re.match(r"^(Profile|背景|约束|输出格式|使用说明|Role|Rules|Workflow|Init|Goals|Skills|Constrains|Examples|Initialization|Background|Preferences|Description|OutputFormat|知识库|Instructions|Output|Add detail|Set the|Choose)", title, re.I): continue
    prof = classify(title, cur_h2, hint=title)
    add(prof, title, f"【{prof}】{title}（结构化中文提示词，分组：{cur_h2}）", "", "langgptai/wonderful-prompts",
        "https://github.com/langgptai/wonderful-prompts", "MIT", "sources/langgptai_wonderful-prompts/README.md", "prompt")

# ---------- 10) 仅链接收录：ComposioHQ（仓库未声明许可证，不做本地副本）----------
for name, desc, rel in json.load(open(os.path.join(HUB, "tools", "composio_meta.json"))):
    prof = classify(name, desc)
    add(prof, name, zh_desc(prof, name, desc), desc, "ComposioHQ/awesome-claude-skills",
        f"https://github.com/ComposioHQ/awesome-claude-skills/tree/master/{rel}", "未声明（仅链接，勿复制再分发）", "", "skill(link)")

# ---------- 11) 仅链接收录：VoltAgent/awesome-agent-skills 列表（各大厂官方+社区）----------
for line in open(os.path.join(S, "VoltAgent_awesome-agent-skills", "README.md"), encoding="utf-8"):
    m = re.match(r"^- \*\*\[([^\]]+)\]\(([^)]+)\)\*\*\s*-\s*(.*)$", line.strip())
    if not m: continue
    name, link, desc = m.groups()
    short = name.split("/")[-1]
    prof = classify(short, desc)
    add(prof, name, zh_desc(prof, short, desc), desc, "VoltAgent/awesome-agent-skills(列表)", link,
        "见原仓库", "", "skill(link)")

# ---------- 12) 仅链接收录：Giky API ----------
add('电商零售', 'giky-marketplace-seasonal',
    '【电商零售】用已获授权的商品图规划节庆背景、保留商品轮廓并预估单图费用；生成需自备账号和预付余额',
    'Plan a seasonal marketplace background from an approved product photo, preserve the product silhouette, and check a per-image estimate. Paid generation requires prepaid credit.',
    'shisan12323/giky-api-visual-planner',
    'https://github.com/shisan12323/giky-api-visual-planner/blob/7e894edac96bd933d539e4aea6cf74e843b023b6/skills/giky-marketplace-seasonal/SKILL.md',
    '未声明（仅链接，勿复制再分发）', kind="skill(link)")

# 提示词库里的出图提示词统一归“AI绘画与图像生成”
_IMG = dict(RULES)["AI绘画与图像生成"]
_IMG2 = re.compile(r"image|photo|portrait|render|cinematic|lighting|composition|aspect ratio|lens|\{\s*\"(subject|scene|style)", re.I)
for r in ROWS:
    if r["kind"] == "prompt" and r["profession"] in ("设计创意", "通用/其他", "生活娱乐") and (_IMG.search(r["desc_en"]) or len(_IMG2.findall(r["desc_en"])) >= 2):
        r["profession"] = "AI绘画与图像生成"; r["desc_zh"] = re.sub(r"^【.*?】", "【AI绘画与图像生成】", r["desc_zh"])
# ---------- 去重 + 输出 ----------
seen = set(); out = []
for r in ROWS:
    k = (r["source"], r["skill"].lower())
    if k in seen: continue
    seen.add(k); out.append(r)
out.sort(key=lambda r: (r["profession"], r["source"], r["skill"].lower()))
cols = ["profession","skill","desc_zh","source","link","license","kind","local_path","desc_en"]
with open(os.path.join(HUB, "index.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)
cnt = collections.Counter(r["profession"] for r in out)
src = collections.Counter(r["source"] for r in out)
with open(os.path.join(HUB, "index.md"), "w", encoding="utf-8") as f:
    f.write(f"# 全职业 Skills 目录（OnlyClaws Skills Hub）\n\n共 {len(out)} 条，生成于构建脚本 tools/build_index.py。\n\n")
    f.write("## 按职业统计\n\n| 职业/行业 | 条数 |\n|---|---|\n")
    for p, n in cnt.most_common(): f.write(f"| {p} | {n} |\n")
    f.write("\n## 按来源统计\n\n| 来源 | 条数 |\n|---|---|\n")
    for p, n in src.most_common(): f.write(f"| {p} | {n} |\n")
    for p, _ in cnt.most_common():
        f.write(f"\n## {p}\n\n| 技能 | 简介 | 来源 | 许可证 |\n|---|---|---|---|\n")
        for r in out:
            if r["profession"] != p: continue
            d = r["desc_zh"].replace("|", "/").replace("\n", " ")
            f.write(f"| [{r['skill'].replace('|','/')}]({r['link']}) | {d} | {r['source']} | {r['license']} |\n")
print(len(out)); print(cnt.most_common()); print(src.most_common())
