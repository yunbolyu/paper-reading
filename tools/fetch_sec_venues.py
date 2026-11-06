#!/usr/bin/env python3
"""把四个安全顶会官网抓下来的录用列表整理成统一的原始数据。

抓取本身在浏览器里做（云端环境进不了这几个站，而且 S&P / CCS 的页面结构各不相同），
每个会存成一个 JSON 放在 .cache/sec-venues/ 下，本脚本只做清洗与合并：

  ndss2026.json    {url: {title, authors, abstract, pdf}}        官网逐篇详情页，带摘要
  usenix2026.json  {url: {title, authors, abstract, pdf, bib}}   技术议程页 + 逐篇详情页，带摘要
  sp2026.json      [{cycle, title, authors, affs}]               录用列表，无摘要
  ccs2026.json     [{cycle, title, authors}]                     录用列表，无摘要
  <slug>.arxiv.json {title: {id, title, abstract, url, pdf, score} | null}   tools/match_arxiv.py 按标题补的 arXiv 版
  awards.json      {slug: {奖项名: [标题, ...]}}                   官网奖项页（USENIX 的在议程页上直接标了）

输出 annotations/sec-venues/_papers.json（进仓库；下划线开头的文件不算逐篇标注）：
  [{id, v, k, t, au:[...], af:[...], a, u, pu, src}]
  id 形如 ndss26-001，按会议内标题排序编号，重跑不变。

用法：
    python3 tools/fetch_sec_venues.py
"""
from __future__ import annotations

import json, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CACHE = REPO / ".cache" / "sec-venues"
OUT = REPO / "annotations" / "sec-venues" / "_papers.json"

VENUES = [  # (slug, 展示名, 简称)
    ("sp2026", "IEEE S&P 2026", "sp26"),
    ("usenix2026", "USENIX Security 2026", "usenix26"),
    ("ccs2026", "ACM CCS 2026", "ccs26"),
    ("ndss2026", "NDSS 2026", "ndss26"),
]


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def split_top(s: str, sep: str = ",") -> list[str]:
    """按括号深度为 0 的分隔符切分（机构名里常有嵌套括号和逗号）。"""
    out, depth, cur = [], 0, []
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [clean(x) for x in out if clean(x)]


def split_ndss(authors: str) -> tuple[list[str], list[str]]:
    """'A (Inst), B (Inst (MOE), School, Univ)' —— 括号里可以嵌套括号和逗号，按深度切。"""
    names, affs = [], []
    for part in split_top(authors):
        m = re.match(r"(.*?)\s*\((.*)\)\s*$", part, re.S)
        if m:
            names.append(clean(m.group(1))); affs.append(clean(m.group(2)))
        elif part:
            names.append(part); affs.append("")
    return names, affs


INST_WORDS = re.compile(r"\b(Universit|Universidad|Universit[éäa]t|Univ\b|Institut|Labs?\b|Laborator|College|School|Inc\b|Corp|Research|Center|Centre|Technolog|Tech\b|Group\b|"
                        r"Academy|Ltd|GmbH|LLC|Foundation|Department|Agency|Company|Microsoft|Google|IBM|Intel|Meta\b|"
                        r"Apple\b|Amazon|CISPA|ETH\b|EPFL|MIT\b|CMU\b|KAIST|Max Planck|Fraunhofer|INRIA|CNRS|"
                        r"Laboratory|Security|Systems|Sciences?\b|Engineering|Polytechnic|National|State Key|"
                        r"China|USA|U\.S\.|UK\b|Germany|France|Japan|Korea|Singapore|Australia|Canada|India|Italy|Spain|"
                        r"Netherlands|Switzerland|Israel|Austria|Belgium|Sweden|Norway|Denmark|Finland|Brazil|Taiwan|"
                        r"Hong Kong|Greece|Portugal|Ireland|Czech|Poland|Turkey|Saudi|Qatar|UAE)", re.I)


def is_inst(s: str) -> bool:
    return bool(INST_WORDS.search(s) or re.search(r"[()\d]", s))


def split_usenix(authors: str) -> tuple[list[str], list[str]]:
    """'A, B, and C, Inst; D, Inst2' —— 分号分机构组，组内末尾像机构的几段合起来是机构，前面是人名。
    机构名里也可能带逗号（'Key Lab of X (CAS), Institute of Software, CAS'），所以按「像不像机构」判，不是只取最后一段。"""
    names, affs = [], []
    authors = re.sub(r"Distinguished \w+ Award Winner", "", authors)   # 议程页把奖项角标也混进了作者行
    for grp in authors.split(";"):
        grp = clean(grp)
        if not grp:
            continue
        parts = [clean(x) for x in grp.split(",") if clean(x)]
        # 同一个人的多个机构也用分号隔开（'…; and State Key Lab …'）：整组都像机构就并到前一个人身上
        if names and (parts[0].startswith("and ") or all(is_inst(x) for x in parts)):
            extra = ", ".join(x[4:] if x.startswith("and ") else x for x in parts)
            last_aff = affs[-1]
            for i in range(len(affs) - 1, -1, -1):
                if affs[i] != last_aff:
                    break
                affs[i] = (affs[i] + "; " + extra) if affs[i] else extra
            continue
        # 从第一段像机构的开始，后面全算机构（城市、国家之类的尾巴不单独判）
        k = next((i for i in range(1, len(parts)) if is_inst(parts[i])), len(parts))
        people, aff = parts[:k], ", ".join(parts[k:])
        if not people:  # 整组都像机构：最前一段当人名
            people, aff = parts[:1], ", ".join(parts[1:])
        for p in people:
            for name in re.split(r"\s+and\s+", re.sub(r"^and\s+", "", p)):
                name = clean(name)
                if name:
                    names.append(name); affs.append(aff)
    return names, affs


def split_sp(authors: str, affs_str: str) -> tuple[list[str], list[str]]:
    """'A^1,2, B^3' + '^1: Inst1, ^2: Inst2'。"""
    table = {}
    for m in re.finditer(r"\^(\d+):\s*(.*?)(?=,?\s*\^\d+:|$)", affs_str):
        table[m.group(1)] = clean(m.group(2)).rstrip(",")
    names, affs = [], []
    # 上标里也有逗号（^1,2），只在后面不是数字的逗号处切
    parts = [clean(x) for x in re.split(r",\s*(?=[^\d\s,])", authors)]
    merged: list[str] = []
    for part in parts:  # 「Jana Hofmann,^1」这种名字和上标之间多了个逗号的，把上标并回前一个人
        if re.fullmatch(r"\^[\d,]+", part) and merged:
            merged[-1] += part
        elif part:
            merged.append(part)
    for part in merged:
        m = re.match(r"(.*?)\^([\d,]+)$", part)
        if m:
            names.append(clean(m.group(1)))
            affs.append("; ".join(table.get(i, "") for i in m.group(2).split(",") if table.get(i)))
        else:
            names.append(part); affs.append("")
    return names, affs


def split_ccs(authors: str) -> tuple[list[str], list[str]]:
    names, affs = [], []
    for part in split_top(authors, ";"):
        m = re.match(r"(.*?)\s*\((.*)\)$", part, re.S)
        if m:
            names.append(clean(m.group(1))); affs.append(clean(m.group(2)))
        elif part:
            names.append(part); affs.append("")
    return names, affs


def load(slug: str):
    f = CACHE / f"{slug}.json"
    if not f.exists():
        sys.exit(f"缺 {f.relative_to(REPO)}，先在浏览器里抓（见本脚本开头）")
    return json.loads(f.read_text(encoding="utf-8"))


def load_arxiv(slug: str) -> dict:
    f = CACHE / f"{slug}.arxiv.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def main() -> None:
    papers = []
    aw_f = CACHE / "awards.json"
    awards = json.loads(aw_f.read_text(encoding="utf-8")) if aw_f.exists() else {}
    for slug, vname, short in VENUES:
        data = load(slug)
        ax = load_arxiv(slug)
        rows = []
        if slug == "ndss2026":
            for u, p in data.items():
                au, af = split_ndss(p.get("authors") or "")
                rows.append({"v": vname, "k": "Research Track", "t": clean(p["title"]), "au": au, "af": af,
                             "a": clean(p.get("abstract")), "u": u, "pu": p.get("pdf") or "", "src": "venue"})
        elif slug == "usenix2026":
            for u, p in data.items():
                if not p.get("pdf"):
                    # 技术议程页上混着特邀报告 / panel / Test-of-Time 演讲，它们没有论文 PDF，不是录用论文
                    print(f"  跳过非论文条目：{p.get('title', '')[:60]}", file=sys.stderr)
                    continue
                au, af = split_usenix(p.get("authors") or "")
                rows.append({"v": vname, "k": "Research Track", "t": clean(p["title"]), "au": au, "af": af,
                             "a": clean(p.get("abstract")), "u": u, "pu": p.get("pdf") or "", "src": "venue",
                             **({"aw": p["aw"].replace(" Winner", "")} if p.get("aw") else {})})
        elif slug == "sp2026":
            for p in data:
                au, af = split_sp(p.get("authors") or "", p.get("affs") or "")
                rows.append({"v": vname, "k": p["cycle"].replace("cycle", "Cycle ").replace("other", "Research Track"), "t": clean(p["title"]), "au": au, "af": af,
                             "a": "", "u": "https://sp2026.ieee-security.org/accepted-papers.html", "pu": "", "src": ""})
        elif slug == "ccs2026":
            for p in data:
                au, af = split_ccs(p.get("authors") or "")
                rows.append({"v": vname, "k": p["cycle"].replace("First Cycle", "Cycle 1").replace("Second Cycle", "Cycle 2"),
                             "t": clean(p["title"]), "au": au, "af": af, "a": "",
                             "u": "https://www.sigsac.org/ccs/CCS2026/program/accepted-papers.html", "pu": "", "src": ""})
        for name, titles in awards.get(slug, {}).items():
            want = {norm_title(t) for t in titles}
            for r in rows:
                if norm_title(r["t"]) in want:
                    r["aw"] = name
        # 没摘要的用 arXiv 版补；有摘要的也记下 arXiv 链接
        for r in rows:
            hit = ax.get(r["t"])
            if hit:
                if not r["a"]:
                    r["a"], r["src"] = hit["abstract"], "arxiv"
                if not r["pu"]:
                    r["pu"] = hit["pdf"]
                r["arxiv"] = hit["id"]
        rows.sort(key=lambda r: r["t"].lower())
        for i, r in enumerate(rows, 1):
            r["id"] = f"{short}-{i:03d}"
        papers += rows
        n_abs = sum(1 for r in rows if r["a"])
        print(f"  {vname}: {len(rows)} 篇，有摘要 {n_abs}（arXiv 补 {sum(1 for r in rows if r['src']=='arxiv')}）", file=sys.stderr)

    # 粗查作者切分：没切出作者的、作者名里带括号或数字的
    odd = [r["id"] for r in papers if not r["au"] or any(re.search(r"[()\d^]", a) for a in r["au"])]
    if odd:
        print(f"  ⚠ 作者切分可疑 {len(odd)} 篇：{odd[:8]}", file=sys.stderr)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(papers, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ {len(papers)} 篇 → {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
