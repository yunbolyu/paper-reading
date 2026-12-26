#!/usr/bin/env python3
"""给 SE 四大会合集抓「官网顺序」，写 collections/se-venues/data/order.js。

官网（conf.researchr.org 的研究轨道页）有两种顺序，页面上两种都能切：
  list      Accepted Papers 标签页，按标题排
  sessions  Program 标签页，按日期 → 时段 → 场次排，带场次名和会议室

论文按标题对应到 data/ledger.js 里的 id；标题对不上的再按作者名单认（官网定稿后会改标题，
这种记进 renamed，页面上标出官网现在的标题）。录用列表必须和 ledger 一篇不多一篇不少，
对不上就报错退出、不写文件。没排期的论文，官网列在日程最后的 Unscheduled Events 里，也当一个场次收。
ledger.js 不动：那份数据由 build_se_venues.py 导出，源文件不在仓库里。

用法：
    python3 tools/fetch_se_order.py            # 抓官网（4 个页面，间隔 3 秒）
    python3 tools/fetch_se_order.py --cached   # 用 .cache/se-order/ 里上次抓的页面重新生成
"""
from __future__ import annotations

import argparse
import json
import re
import ssl
import sys
import time
import unicodedata
import urllib.request
from html import unescape
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "collections" / "se-venues" / "data"
CACHE = REPO / ".cache" / "se-order"
UA = "Mozilla/5.0 (compatible; paper-list-reader)"
PACE = 3.0

TRACKS = {
    "ICSE 2026": "icse-2026/icse-2026-research-track",
    "FSE 2026": "fse-2026/fse-2026-research-papers",
    "ASE 2026": "ase-2026/ase-2026-research-track",
    "ISSTA 2026": "issta-2026/issta-2026-research-papers",
}

try:  # macOS 自带 Python 没有根证书，每个请求都会 CERTIFICATE_VERIFY_FAILED
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = ssl.create_default_context()


def text(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip()


def key(title: str) -> str:
    t = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", t)


def title_of(anchor: str) -> str:
    """标题链接里还塞着获奖、线上参会之类的徽章，都在 pull-right 里。"""
    return text(anchor.split('<span class="pull-right">')[0])


def events(html: str) -> list[tuple[str, str]]:
    return [(i, title_of(a)) for i, a in
            re.findall(r'<a[^>]*data-event-modal="([0-9a-f-]+)"[^>]*>(.*?)</a>', html, re.S)]


def accepted(page: str) -> list[tuple[str, str, frozenset]]:
    """录用列表：(官网事件 id, 标题, 作者名单)，顺序就是页面上的顺序。"""
    s = page.find('id="event-overview"')
    if s < 0:
        return []
    out = []
    for row in page[s:page.find("</table>", s)].split("<tr>"):
        ev = events(row)
        if ev:
            who = re.search(r'<div class="performers">(.*?)</div>', row, re.S)
            names = re.findall(r'class="navigate"[^>]*>(.*?)</a>', who.group(1), re.S) if who else []
            out.append((*ev[0], frozenset(key(text(n)) for n in names)))
    return out


def sessions(page: str) -> list[dict]:
    s, e = page.find('id="program"'), page.find('id="event-overview"')
    if s < 0:
        return []
    prog = page[s:e if e > s else len(page)]
    out = []
    for m in re.finditer(r'<table data-facet-date="([^"]*)"([^>]*)class="[^"]*session-table[^"]*"[^>]*>(.*?)</table>', prog, re.S):
        body = m.group(3)
        info = re.search(r'<div class="session-info-in-table">(.*?)</div>', body, re.S)
        slot = re.search(r'<div class="slot-label">(.*?)</div>', body, re.S)
        room = re.search(r'data-facet-room="([^"]*)"', m.group(2))
        name = text(re.split(r'<span class="pull-right">|<br\s*/?>', info.group(1))[0]) if info else ""
        out.append({"day": m.group(1), "time": text(slot.group(1)) if slot else "", "name": name,
                    "room": unescape(room.group(1)) if room else "", "events": [i for i, _ in events(body)]})
    u = prog.find("Unscheduled Events")
    if u >= 0:
        out.append({"day": "", "time": "", "name": "Unscheduled Events", "room": "", "events": [i for i, _ in events(prog[u:])]})
    return out


def load(venue: str, cached: bool) -> str:
    f = CACHE / (TRACKS[venue].split("/")[1] + ".html")
    if cached:
        if not f.exists():
            sys.exit(f"没有缓存 {f.relative_to(REPO)}，先不带 --cached 跑一次")
        return f.read_text(encoding="utf-8")
    req = urllib.request.Request(f"https://conf.researchr.org/track/{TRACKS[venue]}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90, context=CTX) as r:
        page = r.read().decode("utf-8", "replace")
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(page, encoding="utf-8")
    time.sleep(PACE)
    return page


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cached", action="store_true", help="用 .cache/se-order/ 里上次抓的页面")
    a = ap.parse_args()

    raw = (DATA / "ledger.js").read_text(encoding="utf-8")
    papers = json.loads(re.match(r"\s*window\.__[A-Z_]+__\s*=\s*(.*?);?\s*$", raw, re.S).group(1))["papers"]
    out, bad = {}, []
    for venue in TRACKS:
        page = load(venue, a.cached)
        ours = [p for p in papers if p["v"] == venue]
        by_title, by_authors = {}, {}
        for p in ours:
            by_title.setdefault(key(p["t"]), []).append(p["id"])
            by_authors.setdefault(frozenset(key(n) for n in p["au"]), []).append(p["id"])
        acc = accepted(page)
        id_of = {i: by_title[key(t)][0] for i, t, _ in acc if len(by_title.get(key(t), [])) == 1}
        renamed = {}
        for i, t, who in acc:
            left = [x for x in by_authors.get(who, []) if x not in id_of.values()]
            if i not in id_of and who and len(left) == 1:
                id_of[i], renamed[left[0]] = left[0], t
        only_site = [t for i, t, _ in acc if i not in id_of]
        only_ours = [p["t"] for p in ours if p["id"] not in id_of.values()]
        if only_site or only_ours or len(set(id_of.values())) != len(acc):
            bad.append(f"{venue}：官网 {len(acc)} 篇，合集 {len(ours)} 篇；只在官网 {only_site[:5]}；只在合集 {only_ours[:5]}")
            continue
        ses, seen = [], set()
        for s in sessions(page):
            ids = [id_of[i] for i in s["events"] if i in id_of]
            if ids:
                ses.append({"day": s["day"], "time": s["time"], "name": s["name"], "room": s["room"], "ids": ids})
                seen.update(ids)
        out[venue] = {"url": f"https://conf.researchr.org/track/{TRACKS[venue]}",
                      "list": [id_of[i] for i, *_ in acc], "sessions": ses, "renamed": renamed}
        print(f"{venue}：录用列表 {len(acc)} 篇；日程 {len(ses)} 个场次、{len(seen)} 篇"
              + (f"，日程里找不到 {len(acc) - len(seen)} 篇" if len(seen) < len(acc) else "")
              + (f"；官网改了标题 {len(renamed)} 篇" if renamed else ""))
    if bad:
        sys.exit("❌ 和合集对不上，没有写文件：\n" + "\n".join(bad))
    f = DATA / "order.js"
    f.write_text("window.__SE_ORDER__=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    print(f"✅ {f.relative_to(REPO)} · {f.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
