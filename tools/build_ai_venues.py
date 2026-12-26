#!/usr/bin/env python3
"""把一届新会议（或已收录会议的新数据）合并进 collections/ai-venues/data/ledger.js。

    python3 tools/fetch_ai_venues.py --edition "NeurIPS 2026"
    python3 tools/build_ai_venues.py --edition "NeurIPS 2026"

输入：.cache/ai-venues/<slug>.papers.json（fetch_ai_venues.py 抓的元数据）
      annotations/ai-venues/<slug>.json（逐篇标注，键是 OpenReview forum id，没有 forum id 的用 site-<会议页面 id>）
重复跑是幂等的：同一届的行在原位整体替换，论文编号 a 不变，和跑的顺序无关。迁入的前九届一个字节都不动。

有下面几种情况会停下来、什么都不写，完整清单在 .cache/ai-venues/<slug>.todo.json：
- 有论文没标注、缺翻译 / 要点 / 评级 / 摘要，或标注里的值不认识（确认可以缺着发布再加 --allow-missing，没标注的论文不会出现在页面上）；
- 已发布的论文一下少了 3% 以上，或者官网数据退回成了快照（多半是上游没放全；确认没错再加 --allow-shrink）。
英文标题 / 摘要和上次发布的不一样时照常写，但会列出来：译文和评级理由是照旧文本写的，要复核。一直列到这篇的标注改过为止；
复核后觉得不用改的，等文件写出来之后从 todo.json 里手工删掉那一条（停着没写时删掉的，下次还会列出来）。

标注口径（从前九届数据反推；下面几条拿那 36,237 行核对过，没有例外）：
- sub（84 个子领域取一）：官方 topic 在 2025/26 三届（RULE_EDITIONS）里只对应一个子领域的，直接按 topic 映射（113 个 topic 里有 82 个）；
  对应多个的、没有官方 topic 的，按论文内容判断，用标注文件里的 sub。
- rel（对软工的相关度）每篇都有。rel 不是 none 的才有 tz / az / tl / rn。
- 摘要原文 ab 只内嵌 rel 不是 none 的和 Oral；q / qa / qw 覆盖 rel 不是 none 的、Oral、Spotlight。
- 作者：rel 不是 none 的最多留 12 位，其余留 3 位；na 是真实人数。
相关度、评级、译文怎么判怎么写，见 annotations/ai-venues/RUBRIC.md。

作者、荣誉、官方 topic 缺哪样就在 provisional 里记哪样，页面照着写「数据还不完整」。能按 topic 映射的不到 40% 就算缺 topic
（没有官方 topic，或者会议换了一套 topic），这一届不计入子领域占比：全靠内容判断和按 topic 映射
不是同一把尺子（ICLR 2026 抽 400 篇实测：智能体类从 11 篇变成 42 篇），混在一起会造出假趋势。官网补上 topic 后重跑 fetch + build 就会计入。
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

from latex_text import plain

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "collections" / "ai-venues" / "data"
CACHE = ROOT / ".cache" / "ai-venues"
ANN = ROOT / "annotations" / "ai-venues"
HOST = {"ICLR": "https://iclr.cc", "ICML": "https://icml.cc", "NeurIPS": "https://neurips.cc"}
RULE_EDITIONS = ("NeurIPS 2025", "ICLR 2026", "ICML 2026")   # topic → 子领域的映射从这三届归纳
BLOCKED = {"relevance", "why", "headline", "overview_cn", "picks", "skip"}
PREFIX, SUFFIX = "window.__LEDGER__=", ";\n"
AREA_PREFIX = "作者自选："
MIN_BY_TOPIC = 0.4       # 2025/26 三届是 52%–75%，NeurIPS 2026 是 72%
MAX_GONE = 0.03
CHANGED = "英文变了，标注要复核"
JUDGED = ("tz", "az", "tl", "rn", "q", "qa", "qw")     # 对着英文写出来的字段


def slug_of(edition):
    return edition.lower().replace(" ", "-")


def cycle_of(edition):
    """NeurIPS 2025、ICLR 2026、ICML 2026 是同一个周期 2025/26。"""
    conf, year = edition.split()
    start = int(year) if conf == "NeurIPS" else int(year) - 1
    return f"C{start - 2022}", f"{start}/{(start + 1) % 100:02d}"


def load_ledger():
    s = (DATA / "ledger.js").read_text(encoding="utf-8")
    return json.loads(s[len(PREFIX):s.rindex("}") + 1])


def topic_rules(L, ix):
    seen = defaultdict(set)
    for r in L["rows"]:
        if L["venues"][r[ix["v"]]] in RULE_EDITIONS:
            seen[L["area_list"][r[ix["oa"]]]].add(r[ix["sub"]])
    return {t: next(iter(s)) for t, s in seen.items() if t and len(s) == 1}


def index_of(lst, value):
    if value not in lst:
        lst.append(value)          # 只往后加：旧行里存的是下标
    return lst.index(value)


def fold(text):
    """比较标题 / 摘要是不是同一段文字：不看大小写、标点和空格。"""
    return re.sub(r"\W+", "", text).lower()


def bad_values(L, a):
    """标注里不认识的值。"""
    if not isinstance(a, dict):
        return ["整条"]
    bad = [f for f, allowed in (("rel", L["rels"]), ("sub", L["subs"]), ("q", L["tier_list"]), ("qa", L["archetypes"]))
           if f in a and not (isinstance(a[f], str) and a[f] in allowed)]
    return bad + [f for f in ("tz", "az", "tl", "rn", "qw") if f in a and not isinstance(a[f], str)] + ([] if "rel" in a else ["rel"])


def build_edition(L, ix, edition, allow_missing, allow_shrink):
    cache = CACHE / f"{slug_of(edition)}.papers.json"
    ann_f = ANN / f"{slug_of(edition)}.json"
    for f in (cache, ann_f):
        if not f.exists():
            sys.exit(f"缺 {f.relative_to(ROOT)}")
    src = json.loads(cache.read_text(encoding="utf-8"))
    ann = json.loads(ann_f.read_text(encoding="utf-8"))
    rules = topic_rules(L, ix)
    v = index_of(L["venues"], edition)
    conf, year = edition.split()
    site = index_of(L["site_list"], f"{HOST[conf]}/virtual/{year}")
    old = {r[ix["pu"]] or f"site-{r[ix['si']]}": r for r in L["rows"] if r[ix["v"]] == v}
    here = {p["forum"] for p in src["papers"]}
    next_a = max(int(r[ix["a"]]) for r in L["rows"]) + 1
    same_title = Counter(fold(r[ix["t"]]) for r in old.values())
    by_title = {fold(r[ix["t"]]): k for k, r in old.items() if same_title[fold(r[ix["t"]])] == 1 and k not in here}
    by_si = {r[ix["si"]]: k for k, r in old.items() if r[ix["si"]] and k not in here}
    report = CACHE / f"{slug_of(edition)}.todo.json"
    # 上次列出来还没处理的：新英文已经发布了，这次比不出差别，要靠上次的清单接着列
    listed = {k for k, _ in json.loads(report.read_text(encoding="utf-8")).get(CHANGED, [])} if report.exists() else set()

    rows, conditional, todo, by_topic = [], [], defaultdict(list), 0
    for p in src["papers"]:
        title = plain(p["title"])
        # 官网偶尔不给 OpenReview 链接：按标题、再按会议页面 id 认回已发布的那一篇；反过来，先没有链接、后来有了的也认得
        site_key = f"site-{p['si']}"
        key = p["forum"] or by_title.pop(fold(title), None) or by_si.get(p["si"]) or site_key
        forum = "" if key.startswith("site-") else key
        a = ann.get(key, ann.get(site_key))
        if a is None:
            todo["没有标注"].append((key, title))
            continue
        if bad_values(L, a):
            todo["标注的值不对"].append((key, "、".join(bad_values(L, a))))
            continue
        honor = p["honor"]
        relevant, graded = a["rel"] != "none", a["rel"] != "none" or honor in ("Oral", "Spotlight")
        shown = relevant or honor == "Oral"
        abstract = plain(p["abstract"]) if shown else ""
        sub = rules.get(p["topic"])
        by_topic += sub is not None
        if sub is None:
            if not a.get("sub"):
                todo["缺子领域"].append((key, title))
                continue
            sub = L["subs"].index(a["sub"])
        for need, have, label in ((relevant, all(a.get(f) for f in ("tz", "az", "tl", "rn")), "缺翻译或要点"),
                                  (graded, all(a.get(f) for f in ("q", "qa", "qw")), "缺评级"), (shown, abstract, "缺摘要原文")):
            if need and not have:
                todo[label].append((key, title))
        was = old.get(key) or old.get(site_key)
        if was:
            number = was[ix["a"]]
        else:
            number, next_a = f"{next_a:05d}", next_a + 1
        if p.get("conditional"):
            conditional.append(number)
        row = {
            "a": number, "v": v, "h": L["honors"].index(honor), "sub": sub, "rel": L["rels"].index(a["rel"]),
            "t": title, "tz": a.get("tz", "") if relevant else "", "au": [plain(n) for n in p["authors"][:12 if relevant else 3]], "na": len(p["authors"]),
            "ab": abstract, "az": a.get("az", "") if relevant else "",
            "tl": a.get("tl", "") if relevant else "", "rn": a.get("rn", "") if relevant else "", "kw": [], "hp": [],
            "oa": index_of(L["area_list"], p["topic"] or (AREA_PREFIX + p["area"] if p["area"] else "")),
            "pu": forum, "sb": site, "sk": p["sk"], "si": p["si"],
            "q": L["tier_list"].index(a.get("q", "")) if graded else 0, "qa": a.get("qa", "") if graded else "", "qw": a.get("qw", "") if graded else "",
        }
        rows.append([row[f] for f in L["fields"]])
        if was and graded and all(row[f] == was[ix[f]] for f in JUDGED) and (
                {key, site_key} & listed or fold(was[ix["t"]]) != fold(title) or was[ix["ab"]] and abstract and fold(was[ix["ab"]]) != fold(abstract)):
            todo[CHANGED].append((key, title))

    now = {r[ix["a"]] for r in rows}
    gone = [(k, r[ix["t"]]) for k, r in old.items() if r[ix["a"]] not in now]
    if gone:
        todo["这次没有了"] = gone
    report.unlink(missing_ok=True)
    if todo:
        report.write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
        for label, items in todo.items():
            print(f"  ! {edition} {label}：{len(items)} 篇，如 {items[0][0]} {items[0][1][:60]}")
        print(f"    完整清单在 {report.relative_to(ROOT)}")
    provisional = L["provisional"].get(edition)
    if set(todo) - {"这次没有了", CHANGED} and not allow_missing:
        sys.exit("标注不齐，不写文件（确认可以缺着发布再加 --allow-missing）")
    if len(gone) > MAX_GONE * len(old) and not allow_shrink:
        sys.exit(f"已发布的 {len(old)} 篇里有 {len(gone)} 篇这次没有了，不写文件（确认没错再加 --allow-shrink）")
    if old and src["source"] != "virtual" and (provisional or {}).get("source", "virtual") == "virtual" and not allow_shrink:
        sys.exit(f"{edition} 已经是官网数据，这次抓到的却是快照，不写文件（确认没错再加 --allow-shrink）")

    rows.sort(key=lambda r: (r[ix["h"]], r[ix["rel"]] == 0, r[ix["a"]]))
    at = next((i for i, r in enumerate(L["rows"]) if r[ix["v"]] == v), len(L["rows"]))
    rest = [r for r in L["rows"] if r[ix["v"]] != v]
    L["rows"] = rest[:at] + rows + rest[at:]
    lacking = [name for name, have in (("authors", any(p["authors"] for p in src["papers"])),
                                       ("honors", any(p["honor"] != "Poster" for p in src["papers"])),
                                       ("topics", by_topic >= MIN_BY_TOPIC * len(rows))) if not have]
    if lacking:
        L["provisional"][edition] = {"source": src["source"], "asof": src["asof"], "lacking": lacking, "conditional": sorted(conditional)}
    else:
        L["provisional"].pop(edition, None)
    print(f"✓ {edition}：{len(rows)} 篇，{dict(Counter(L['honors'][r[ix['h']]] for r in rows))}，"
          f"与软工相关 {sum(r[ix['rel']] != 0 for r in rows)}，评级 {sum(bool(r[ix['q']]) for r in rows)}；"
          f"子领域按 topic 映射 {by_topic} 篇、按内容判断 {len(rows) - by_topic} 篇"
          + (f"；暂定，还缺 {'、'.join(lacking)}" if lacking else "") + ("，不计入占比" if "topics" in lacking else ""))


def aggregate(L, ix):
    """周期、占比趋势、统计。前三个周期的数与原数据完全一致（build 时会核对）。"""
    before = {"trend": {s["id"]: list(s["trend"]) for a in L["areas"] for s in a["subs"]}, "area": {t["zh"]: dict(t) for t in L["evidence"]["area_trend"]}}
    g = lambda r, k: r[ix[k]]
    cycles = {}
    for e in L["venues"]:
        cid, label = cycle_of(e)
        c = cycles.setdefault(cid, {"id": cid, "label": label, "venues": [], "counted": []})
        c["venues"].append(e)
        if "topics" not in L["provisional"].get(e, {}).get("lacking", []):
            c["counted"].append(e)
    cycles = [cycles[k] for k in sorted(cycles)]
    for c in cycles:
        c["partial"] = len(c["counted"]) < 3
    L["cycles"] = cycles
    of = {e: i for i, c in enumerate(cycles) for e in c["counted"]}
    n_sub, total, se = defaultdict(lambda: [0] * len(cycles)), [0] * len(cycles), [Counter() for _ in cycles]
    for r in L["rows"]:
        i = of.get(L["venues"][g(r, "v")])
        if i is None:
            continue
        n_sub[L["subs"][g(r, "sub")]][i] += 1
        total[i] += 1
        se[i][L["rels"][g(r, "rel")]] += 1
    trend = []
    for a in L["areas"]:
        for s in a["subs"]:
            s["trend"] = n_sub[s["id"]]
        row = {"zh": a["zh"]}
        for i in range(len(cycles)):
            row[f"c{i + 1}"] = round(100 * sum(s["trend"][i] for s in a["subs"]) / total[i], 2) if total[i] else 0.0
        trend.append(row)
    full = [i + 1 for i, c in enumerate(cycles) if not c["partial"]]
    order = {t["zh"]: i for i, t in enumerate(L["evidence"]["area_trend"])}
    trend.sort(key=lambda t: (-round(t[f"c{full[-1]}"] - t["c1"], 2), order[t["zh"]]))
    E = L["evidence"]
    E["area_trend"] = trend
    E["cycle_totals"] = {c["id"]: total[i] for i, c in enumerate(cycles)}
    E["se_by_cycle"] = {c["id"]: {k: se[i][k] for k in L["rels"]} for i, c in enumerate(cycles)}
    # 前三个周期不该因为加了新数据而变
    for a in L["areas"]:
        for s in a["subs"]:
            if s["trend"][:3] != before["trend"][s["id"]][:3]:
                sys.exit(f"{s['id']} 前三个周期的篇数变了：{before['trend'][s['id']]} → {s['trend']}，停")
    for t in trend:
        if any(abs(t[k] - before["area"][t["zh"]][k]) > 0.011 for k in ("c1", "c2", "c3")):
            sys.exit(f"{t['zh']} 前三个周期的占比变了，停")
    L["stats"] = {"total": len(L["rows"]), "translated": sum(bool(g(r, "tz")) for r in L["rows"]),
                  "with_abstract": sum(bool(g(r, "ab")) for r in L["rows"]), "graded": sum(bool(g(r, "q")) for r in L["rows"])}


def check(L, ix, editions):
    if BLOCKED & set(L["fields"]):
        sys.exit(f"私人字段出现在公开数据里：{BLOCKED & set(L['fields'])}")
    ids = [r[ix["a"]] for r in L["rows"]]
    if len(ids) != len(set(ids)):
        sys.exit("论文编号重复")
    # 只查这次写入的届次：已发布的 ICML 2026 里有 15 篇 Oral 因为 Oral 与 Poster 标题不同被记成了两行，是原始状态，不动
    forums = Counter((L["venues"][r[ix["v"]]], r[ix["pu"]]) for r in L["rows"] if r[ix["pu"]])
    dup = [k for k, n in forums.items() if n > 1 and k[0] in editions]
    if dup:
        sys.exit(f"同一届里同一篇论文出现两次：{dup[:5]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edition", action="append", required=True, help='如 "NeurIPS 2026"，可以给多次')
    ap.add_argument("--allow-missing", action="store_true", help="标注不齐也写（默认不写）")
    ap.add_argument("--allow-shrink", action="store_true", help="已发布的论文大量消失、或官网数据退回快照时也写（默认不写）")
    args = ap.parse_args()
    L = load_ledger()
    ix = {f: i for i, f in enumerate(L["fields"])}
    L.setdefault("provisional", {})
    for e in args.edition:
        if not re.fullmatch(r"(ICLR|ICML|NeurIPS) 20\d\d", e):
            sys.exit(f"不认识的届次 {e!r}")
        build_edition(L, ix, e, args.allow_missing, args.allow_shrink)
    aggregate(L, ix)
    check(L, ix, args.edition)

    out, meta_f, st = DATA / "ledger.js", DATA / "meta.json", L["stats"]
    before = meta_f.read_text(encoding="utf-8")
    meta = json.loads(before)
    meta.update({"venues": L["venues"], "count": st["total"], "translated": st["translated"],
                 "with_abstract": st["with_abstract"], "graded": st["graded"], "provisional": L["provisional"]})
    for f, text in ((out, PREFIX + json.dumps(L, ensure_ascii=False, separators=(",", ":")) + SUFFIX),
                    (meta_f, json.dumps(meta, ensure_ascii=False, indent=1) + ("\n" if before.endswith("\n") else ""))):
        tmp = f.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(f)
    print(f"✓ 共 {st['total']} 篇 / {len(L['venues'])} 届，翻译 {st['translated']}，内嵌摘要 {st['with_abstract']}，评级 {st['graded']}；"
          f"ledger.js {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
