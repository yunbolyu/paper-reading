#!/usr/bin/env python3
"""抓 ICLR / ICML / NeurIPS 某一届**主会**的录用论文，写进 .cache/ai-venues/<slug>.papers.json。

    python3 tools/fetch_ai_venues.py --edition "NeurIPS 2026"
    python3 tools/fetch_ai_venues.py --edition "ICLR 2027"

数据来源，按顺序试：
1. **会议官网 virtual site 的静态 JSON**（<host>/static/virtual/data/<conf>-<year>-orals-posters.json 加 -abstracts.json）：
   作者、Oral / Spotlight / Poster、官方 topic、会议页面 id 都有。
2. 官网还没有主会论文（录用结果刚公布、论文页面还没上线时，比如 2026-12 的 ICLR 2027）：Paper Copilot 在 Hugging Face 上公开的
   OpenReview 按日快照，取录用的论文。录用刚公布时 status 只写 Accept / Conditional Accept，过一阵会换成 Poster / Spotlight / Oral，两种都认。
   **快照没有官方 topic，刚公布时也没有作者（双盲未解除）和 Oral / Spotlight。**官网发布后重跑一遍本脚本再跑 build_ai_venues.py 就会补上。
   读快照要 zstandard：python3 -m pip install zstandard

只收投给主会的论文（<Conf>.cc/<year>/Conference），一篇一行，Oral 与 Poster 两个事件合并；Datasets & Benchmarks、Position、TMLR、JMLR 等
期刊轨道、Blog 都不收。迁入的前九届比这个宽一点：ICML 2024 有 75 篇 Position，2025/26 三届里有 28 篇期刊轨道论文，是原始状态，没有动。
"""
import argparse, io, json, re, sys, time, urllib.error, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "ai-venues"
UA = "paper-reading-static-site/1.0 (site builder; contact via GitHub issues)"
HOST = {"ICLR": "https://iclr.cc", "ICML": "https://icml.cc", "NeurIPS": "https://neurips.cc"}
ORGROUP = {"ICLR": "ICLR.cc", "ICML": "ICML.cc", "NeurIPS": "NeurIPS.cc"}
ARCHIVE = "https://huggingface.co/datasets/papercopilot/openreview/resolve/main/venues"


def slug_of(edition):
    return edition.lower().replace(" ", "-")


def ssl_ctx():
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300, context=ssl_ctx()) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
        time.sleep(5 * (i + 1))
    sys.exit(f"取不到 {url}：{err}")


def norm(t):
    return re.sub(r"\s+", " ", t or "").strip()


def forum_of(event):
    m = re.search(r"id=([\w-]+)", event.get("paper_url") or "")
    return "" if not m or re.match(r"20\d\d-", m.group(1)) else m.group(1)     # 有些届的 Oral 事件挂的是 2026-Oral--… 这种假 id


def is_main(event, conf, year):
    """主会轨道：sourceurl 指向 <Conf>.cc/<year>/Conference；异地分会场会带 -cdmx 之类的后缀，也算主会。"""
    group = (event.get("sourceurl") or "").split("id=")[-1]
    return re.fullmatch(rf"{re.escape(ORGROUP[conf])}/{year}/Conference(-[\w-]+)?", group) is not None


def honor_of(events):
    """有 Oral 事件或 decision 写着 oral 就是 Oral（ICML 的 oral 论文 decision 写的是 spotlight）。"""
    decisions = " ".join((e.get("decision") or "").lower() for e in events)
    if "oral" in decisions or any(e.get("eventtype") == "Oral" for e in events):
        return "Oral"
    return "Spotlight" if "spotlight" in decisions else "Poster"


def parse_virtual(events, abstracts, conf, year):
    by_paper, group_of = defaultdict(list), {}
    for e in events:
        if is_main(e, conf, year):
            group_of[e["id"]] = forum_of(e) or f"event-{e['id']}"
            by_paper[group_of[e["id"]]].append(e)
    # 有些届的 Oral 事件挂的不是论文自己的 forum id（ICLR 2026 是假 id，NeurIPS 2025 一部分是假 id、一部分是空的），要并回 Poster 那条，否则一篇 Oral 会算成两篇。
    # 先认官网给的关联事件，没有再按标题（标题会有出入，所以排在后面）。只并「只有 Oral 事件」的组：两篇同名的 Poster 是真的两篇。
    title = lambda e: re.sub(r"\W+", "", (e.get("name") or "").lower())
    has_poster = {group_of[e["id"]]: title(e) for evs in by_paper.values() for e in evs if e.get("eventtype") == "Poster"}
    by_title = {t: k for k, t in has_poster.items()}
    for k in [k for k, evs in by_paper.items() if all(e.get("eventtype") == "Oral" for e in evs)]:
        linked = [group_of[i] for e in by_paper[k] for i in e.get("related_events_ids") or [] if group_of.get(i) in has_poster]
        home = linked[0] if linked else by_title.get(title(by_paper[k][0]))
        if home:
            by_paper[home] += by_paper.pop(k)
        else:
            print(f"  ! 有 Oral 事件找不到对应的 Poster，单独算一篇：{by_paper[k][0].get('name')}")
    out = []
    for forum, evs in by_paper.items():
        posters = [e for e in evs if e.get("eventtype") == "Poster"]
        main = (posters or evs)[0]
        first = lambda f: next((v for v in (f(e) for e in [main] + evs) if v), "")
        out.append({
            "forum": "" if forum.startswith("event-") else forum,
            "si": str(main["id"]), "sk": "poster" if posters else "oral",
            "honor": honor_of(evs), "title": norm(main.get("name")),
            "authors": [n for n in (norm(a.get("fullname")) for a in main.get("authors") or []) if n],
            "topic": norm(first(lambda e: e.get("topic"))), "area": "",
            "abstract": norm(first(lambda e: abstracts.get(str(e["id"])) or e.get("abstract"))),
        })
    return sorted(out, key=lambda p: int(p["si"]))


def from_virtual(conf, year):
    base = f"{HOST[conf]}/static/virtual/data/{conf.lower()}-{year}"
    raw = get(f"{base}-orals-posters.json")
    events = json.loads(raw).get("results") or [] if raw else []
    other = Counter((e.get("sourceurl") or "").split("id=")[-1] for e in events if not is_main(e, conf, year))
    print("  官网还没有论文数据" if not events else f"  官网有 {len(events)} 条事件，不属于主会轨道、没有收的 {sum(other.values())} 条：{dict(other.most_common(12))}")
    if len(events) == sum(other.values()):
        return []
    raw = get(f"{base}-abstracts.json")
    return parse_virtual(events, json.loads(raw) if raw else {}, conf, year)


def accepted_as(status):
    """快照里的 status → 荣誉；没录用的返回空。"""
    label = (status or "").strip().lower()
    if not re.match(r"(conditional[\s_-]*)?(accept|poster|spotlight|oral)", label):
        return ""
    return "Oral" if "oral" in label else "Spotlight" if "spotlight" in label else "Poster"


def from_archive(conf, year):
    try:
        import zstandard
    except ImportError:
        sys.exit("读 OpenReview 快照需要 zstandard：python3 -m pip install zstandard")
    venue = {"NeurIPS": "nips"}.get(conf, conf.lower())
    folder = f"{ARCHIVE}/{venue}/{venue}{year}"
    raw = get(f"{folder}/meta.json")
    if not raw:
        print("  OpenReview 快照也还没有这一届")
        return [], ""
    snapshots = {n: s for n, s in json.loads(raw)["snapshots"].items() if s.get("completed_at")}
    if not snapshots:
        sys.exit("OpenReview 快照的 meta.json 里没有一份是完成的，过一会儿再跑")
    name = max(snapshots, key=lambda n: snapshots[n]["completed_at"])
    print(f"  改用 OpenReview 快照 {name}（{snapshots[name]['completed_at'][:10]}）", flush=True)
    packed = get(f"{folder}/{name}")
    if packed is None:
        sys.exit(f"meta.json 里列了快照 {name}，但文件取不到（404），多半是还没传完，过一会儿再跑")
    stream = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(packed))
    rows = [json.loads(line) for line in io.TextIOWrapper(stream, encoding="utf-8") if line.strip()]
    print(f"  {len(rows)} 篇投稿：{dict(Counter(r.get('status') for r in rows).most_common())}")
    out = [{
        "forum": r["id"], "si": "", "sk": "", "honor": accepted_as(r["status"]), "title": norm(r.get("title")),
        "authors": [n for n in (norm(a) for a in (r.get("author") or "").split(";")) if n],
        "topic": "", "area": norm(r.get("primary_area")), "abstract": norm(r.get("abstract")),
        "conditional": r["status"].lower().startswith("conditional"),
    } for r in rows if r.get("track") == "main" and accepted_as(r.get("status"))]
    return sorted(out, key=lambda p: p["forum"]), snapshots[name]["completed_at"][:10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edition", required=True, help='如 "NeurIPS 2026"')
    args = ap.parse_args()
    m = re.fullmatch(r"(ICLR|ICML|NeurIPS) (20\d\d)", args.edition)
    if not m:
        sys.exit('--edition 要写成 "ICLR 2027" / "ICML 2027" / "NeurIPS 2026"')
    conf, year = m.groups()

    papers, source, asof = from_virtual(conf, year), "virtual", time.strftime("%Y-%m-%d")
    if not papers:
        (papers, asof), source = from_archive(conf, year), "openreview-snapshot"
    if not papers:
        sys.exit(f"{args.edition}：官网和 OpenReview 快照里都没有录用论文")

    ids = [p["forum"] or p["si"] for p in papers]
    if len(ids) != len(set(ids)):
        sys.exit("有重复的论文 id，检查上游数据")
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"{slug_of(args.edition)}.papers.json"
    if out.exists():
        before = json.loads(out.read_text(encoding="utf-8"))["papers"]
        if len(papers) < 0.9 * len(before):
            sys.exit(f"这次只抓到 {len(papers)} 篇，上次是 {len(before)} 篇，多半是上游没放全，缓存没有覆盖（确认没错就先删掉 {out.relative_to(ROOT)}）")
        # 官网可能先放论文列表、后放摘要：这时留着上次抓到的摘要
        known = {p["forum"]: p["abstract"] for p in before if p["forum"] and p["abstract"]}
        kept = [p for p in papers if not p["abstract"] and p["forum"] in known]
        for p in kept:
            p["abstract"] = known[p["forum"]]
        if kept:
            print(f"  {len(kept)} 篇这次没有摘要，沿用上次缓存里的")
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps({"edition": args.edition, "source": source, "asof": asof, "papers": papers}, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out)
    print(f"✓ {args.edition}：{len(papers)} 篇（{dict(Counter(p['honor'] for p in papers))}），"
          f"无作者 {sum(not p['authors'] for p in papers)}、无摘要 {sum(not p['abstract'] for p in papers)}、无官方 topic {sum(not p['topic'] for p in papers)}"
          f" → {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
