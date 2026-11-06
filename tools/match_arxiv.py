#!/usr/bin/env python3
"""按标题在 arXiv 上找会议论文的预印本，补摘要。

会议官网的录用列表常常只有标题和作者（IEEE S&P、CCS 都是），摘要要么在付费库里、
要么还没出版。安全四大会的论文大半有 arXiv 版，用标题搜 arxiv.org/search 能把摘要补上。

用法：
    python3 tools/match_arxiv.py --titles .cache/sec-venues/sp2026.titles.txt \
        --out .cache/sec-venues/sp2026.arxiv.json

输入一行一个标题；输出 {标题: {id, title, abstract, url, pdf, score}}，没匹配上的值为 null。
增量：输出文件里已有的标题不重搜。限速 3.5s/请求（arXiv 的要求，不要调小）。
"""
from __future__ import annotations

import argparse, difflib, json, re, sys, time, urllib.parse, urllib.request
from html import unescape
from pathlib import Path

PACE = 3.5
UA = "paper-reading-static-site/1.0 (site builder; contact via GitHub issues)"
_last = 0.0


def http_get(url: str) -> str:
    global _last
    wait = _last + PACE - time.time()
    if wait > 0:
        time.sleep(wait)
    _last = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def norm(s: str) -> str:
    s = unescape(s).lower()
    s = re.sub(r"[‘’“”]", "'", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def query_words(title: str, n: int = 10) -> str:
    """取标题前 n 个词做短语搜索；去掉会让搜索语法出错的字符。"""
    words = norm(title).split()
    return " ".join(words[:n])


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def search(title: str) -> list[dict]:
    q = urllib.parse.quote(f'"{query_words(title)}"')
    html = http_get(f"https://arxiv.org/search/?query={q}&searchtype=title&abstracts=show&size=25")
    out = []
    for block in re.findall(r'<li class="arxiv-result">(.*?)</li>', html, re.S):
        m = re.search(r'arxiv\.org/abs/([0-9]{4}\.[0-9]{4,5})', block)
        t = re.search(r'<p class="title is-5 mathjax">(.*?)</p>', block, re.S)
        a = re.search(r'<span class="abstract-full[^"]*"[^>]*>(.*?)</span>', block, re.S)
        if not (m and t):
            continue
        abstract = strip_tags(a.group(1)) if a else ""
        abstract = re.sub(r"\s*(△|▽)\s*Less\s*$", "", abstract)
        out.append({"id": m.group(1), "title": strip_tags(t.group(1)), "abstract": abstract,
                    "url": f"https://arxiv.org/abs/{m.group(1)}", "pdf": f"https://arxiv.org/pdf/{m.group(1)}"})
    return out


def best(title: str, cands: list[dict], threshold: float = 0.9) -> dict | None:
    nt = norm(title)
    scored = []
    for c in cands:
        nc = norm(c["title"])
        score = difflib.SequenceMatcher(None, nt, nc).ratio()
        if nt in nc or nc in nt:
            score = max(score, 0.95)
        scored.append((score, c))
    if not scored:
        return None
    score, c = max(scored, key=lambda x: x[0])
    return {**c, "score": round(score, 3)} if score >= threshold else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--titles", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()

    titles = [t.strip() for t in Path(a.titles).read_text(encoding="utf-8").splitlines() if t.strip()]
    out_f = Path(a.out)
    done = json.loads(out_f.read_text(encoding="utf-8")) if out_f.exists() else {}
    # 没搜过的，以及搜到了却没抓到摘要的（早期版本的解析 bug），都重搜
    todo = [t for t in titles if t not in done or (done[t] and not done[t].get("abstract"))]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(titles)} 个标题，已搜 {len(done)}，待搜 {len(todo)}（约 {len(todo) * PACE / 60:.0f} 分钟）", file=sys.stderr)
    hit = sum(1 for v in done.values() if v)
    for i, t in enumerate(todo, 1):
        try:
            done[t] = best(t, search(t))
        except Exception as e:
            print(f"  ✗ {t[:60]}: {e}", file=sys.stderr)
            continue
        hit += bool(done[t])
        if i % 10 == 0 or i == len(todo):
            out_f.parent.mkdir(parents=True, exist_ok=True)
            out_f.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  … {i}/{len(todo)}，累计命中 {hit}/{len(done)}", file=sys.stderr)
    out_f.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ {out_f}: {len(done)} 个标题，arXiv 命中 {hit}")


if __name__ == "__main__":
    main()
