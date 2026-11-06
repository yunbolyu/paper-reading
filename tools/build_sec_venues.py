#!/usr/bin/env python3
"""把安全四大会的原始数据 + 逐篇标注合成公开数据。

输入：
  annotations/sec-venues/_papers.json     fetch_sec_venues.py 的原始数据（标题、作者、摘要、链接）
  annotations/sec-venues/<id>.json        annotate_sec_venues.py 的逐篇标注（tz / az / tl / top / alt / tg / kw）
  annotations/sec-venues/_awards.json     可选：{id: "Distinguished Paper Award"} 之类的奖项

输出：
  collections/sec-venues/data/ledger.js   window.__SEC_ATLAS__ = {papers, themes, tags}（与 se-venues 同构）
  collections/sec-venues/data/meta.json

没标注的论文照样发（只有英文标题与摘要），和 se-venues 一样；主题树只留真有论文的 topic。

用法：
    python3 tools/build_sec_venues.py
"""
from __future__ import annotations

import json, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sec_taxonomy as TAX  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ANN = REPO / "annotations" / "sec-venues"
OUT = REPO / "collections" / "sec-venues" / "data"
VENUES = ["IEEE S&P 2026", "USENIX Security 2026", "ACM CCS 2026", "NDSS 2026"]
PUBLIC = ["id", "v", "k", "t", "tz", "a", "az", "tl", "au", "top", "alt", "tg", "kw", "u", "pu", "aw", "arxiv"]
BLOCKED = {"rel", "rn", "relevance", "why", "headline", "overview_cn", "picks", "skip"}


def main() -> None:
    raw_f = ANN / "_papers.json"
    if not raw_f.exists():
        sys.exit(f"没有 {raw_f.relative_to(REPO)}，先跑 tools/fetch_sec_venues.py")
    raw = json.loads(raw_f.read_text(encoding="utf-8"))
    awards_f = ANN / "_awards.json"
    awards = json.loads(awards_f.read_text(encoding="utf-8")) if awards_f.exists() else {}

    papers, n_ann = [], 0
    for p in raw:
        rec = dict(p)
        f = ANN / f"{p['id']}.json"
        if f.exists():
            a = json.loads(f.read_text(encoding="utf-8"))
            for k in ("tz", "az", "tl", "top", "alt", "tg", "kw"):
                if a.get(k) not in (None, "", []):
                    rec[k] = a[k]
            n_ann += 1
        if awards.get(p["id"]):
            rec["aw"] = awards[p["id"]]
        rec = {k: rec[k] for k in PUBLIC if rec.get(k) not in (None, "", [])}
        rec.setdefault("au", [])   # 页面直接读 p.au.length，作者列表必须在
        leaked = BLOCKED & set(rec)
        if leaked:
            sys.exit(f"内部错误：{p['id']} 带出了私人字段 {leaked}")
        papers.append(rec)

    order = {v: i for i, v in enumerate(VENUES)}
    papers.sort(key=lambda p: (order.get(p["v"], 99), p["id"]))

    used = {p.get("top") for p in papers} | {p.get("alt") for p in papers}
    themes = []
    for th in TAX.THEMES:
        topics = [t for t in th["topics"] if t["id"] in used]
        if topics:
            themes.append({**th, "topics": topics})
    tag_used = {g for p in papers for g in p.get("tg", [])}
    tags = [t for t in TAX.TAGS if t["id"] in tag_used]

    OUT.mkdir(parents=True, exist_ok=True)
    ledger = {"papers": papers, "themes": themes, "tags": tags}
    (OUT / "ledger.js").write_text(
        "window.__SEC_ATLAS__=" + json.dumps(ledger, ensure_ascii=False, separators=(",", ":")) + ";",
        encoding="utf-8")

    by_venue = Counter(p["v"] for p in papers)
    meta = {
        "slug": "sec-venues",
        "title": "安全四大会 · 2026",
        "venues": VENUES,
        "count": len(papers),
        "by_venue": {v: by_venue.get(v, 0) for v in VENUES},
        "with_abstract": sum(1 for p in papers if p.get("a")),
        "translated": sum(1 for p in papers if p.get("az")),
        "classified": sum(1 for p in papers if p.get("top")),
        "themes": len(themes),
        "topics": sum(len(t["topics"]) for t in themes),
        "awards": sum(1 for p in papers if p.get("aw")),
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    size = (OUT / "ledger.js").stat().st_size
    print(f"✅ sec-venues: {len(papers)} 篇 · ledger.js {size/1024/1024:.2f} MB · 标注 {n_ann}")
    print(f"   {dict(meta['by_venue'])}")
    print(f"   摘要 {meta['with_abstract']}/{len(papers)} · 中译 {meta['translated']} · 归类 {meta['classified']} · "
          f"{meta['themes']} 主题 / {meta['topics']} 子题 · 奖项 {meta['awards']}")


if __name__ == "__main__":
    main()
