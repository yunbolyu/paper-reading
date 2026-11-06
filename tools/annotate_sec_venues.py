#!/usr/bin/env python3
"""给安全四大会合集做中文翻译 + 主题归类，写 annotations/sec-venues/<id>.json。

和 se-venues 一个口径：没有评分，只有翻译（中文标题、摘要中译、一句话概括）和主题归类（主 topic、次选 topic、
标签、关键词）。主题树在 tools/sec_taxonomy.py。

模型走本地 claude CLI，分三段，按篇缓存在 .cache/annotate/sec-venues/：
  tr  sonnet：tz（中文标题）、az（摘要中译；没摘要就只译标题）
  cls opus  ：tl（一句话概括）、top / alt（主题）、tg（标签）、kw（英文关键词）
  rv  opus  ：对照英文原文复核 tz / az / tl，只改有问题的字段（默认开，--no-review 关）

用法：
    python3 tools/annotate_sec_venues.py                 # 只做还没标的
    python3 tools/annotate_sec_venues.py --ids ndss26-001,sp26-010 --out /tmp/try   # 试跑
    python3 tools/annotate_sec_venues.py --venue "NDSS 2026" --limit 20
"""
from __future__ import annotations

import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sec_taxonomy as TAX  # noqa: E402
from annotate_collection import (  # noqa: E402
    call_claude, parse_json_array, atomic_write, read_cached, BANNED,
)

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "annotations" / "sec-venues" / "_papers.json"
TR_BATCH, CL_BATCH, RV_BATCH, ROUNDS = 5, 8, 4, 3
WORKERS = 4

TERMS = ("side channel=侧信道、transient execution=瞬态执行、prompt injection=提示注入、jailbreak=越狱、backdoor=后门、"
         "poisoning=投毒、membership inference=成员推断、fuzzing=模糊测试、harness=harness（保留英文）、TEE=可信执行环境、"
         "enclave=enclave（保留英文）、zero-knowledge=零知识、SNARK=SNARK、threshold=门限、secret sharing=秘密分享、"
         "garbled circuit=混淆电路、oblivious=不经意、PIR=PIR、PSI=PSI、ORAM=ORAM、differential privacy=差分隐私、"
         "agent=agent（保留英文）、LLM=LLM（保留英文）、open-weight=开放权重（不是「开源」）、"
         "rehosting=重托管、unlearning=遗忘、watermark=水印、fingerprinting=指纹、consensus=共识、"
         "N× / N-fold=增至原来的 N 倍（不是「增加了 N 倍」）")

FACT_RULES = """硬规则：
- 每条事实（数字、系统名、被测对象、「首个」）都必须能在标题或摘要里找到；没有摘要时只能依据标题，不许补全。
- 原文的限定词（「在所测的 X 上」「可能」）要保留；原文没说「首次」「显著」就不要写。
- 中文用全角标点，要用引号请用「」；不要英文双引号、反斜杠、LaTeX。
- 不许出现「值得读」「必读」「推荐阅读」等面向读者的话。"""


# ---------------------------------------------------------------- 翻译

def tr_prompt(batch: list[dict]) -> str:
    slim = [{"id": p["id"], "title": p["t"], "abstract": p.get("a") or ""} for p in batch]
    return f"""把下面 {len(batch)} 篇安全顶会论文的标题和摘要译成中文，给一个公开的论文合集网页用。严禁偷懒、严禁省略。

要求：
- 标题**必须译成中文**，忠实原题；系统 / 方法 / 数据集名保留英文原名，通用术语要译
  （如 concolic execution=concolic 执行、agentic=agent 式、fuzzing=模糊测试），不能原样照抄英文标题。
- 摘要**完整**翻译：逐句对应，不漏句、不概括、不添加原文没有的内容；数字、百分比、倍数、模型名、数据集名照搬。
  abstract 为空的论文只译标题，abstract_cn 给空字符串。
- 用领域惯用译法：{TERMS}。
- 原文里的 LaTeX 改写成纯文本；中文里要用引号一律用「」。

输出格式（严格如下，每篇一段，顺序与输入一致，不要任何其他文字）：
###paper <id>
title_cn: <中文标题>
abstract_cn: <中文摘要，写成一段；没有摘要就留空>

输入：
{json.dumps(slim, ensure_ascii=False)}"""


def parse_tr(text: str) -> dict[str, dict]:
    text = re.sub(r"^\s*```\w*\s*$", "", text, flags=re.M)
    got, seen = {}, set()
    for chunk in re.split(r"^#{2,}\s*paper\s+", text, flags=re.M | re.I)[1:]:
        head, _, body = chunk.partition("\n")
        pid = head.strip().strip("<>").strip()
        if pid in seen:
            got.pop(pid, None)
            continue
        seen.add(pid)
        t = re.search(r"^\s*title_cn[:：]\s*(.+)$", body, re.M)
        a = re.search(r"^\s*abstract_cn[:：]\s*(.*?)(?=\n\s*\n|^\s*(?:#{2,}|title_cn|abstract_cn)|\Z)", body, re.M | re.S)
        if t:
            got[pid] = {"tz": t.group(1).strip(), "az": " ".join((a.group(1) if a else "").split())}
    return got


def tr_ok(p: dict, x: dict) -> str | None:
    if not x.get("tz"):
        return "没有中文标题"
    if len(re.findall(r"[一-鿿]", x["tz"])) < 2:
        return "中文标题里没中文"
    if p.get("a"):
        cn = x.get("az") or ""
        if not cn:
            return "有摘要但没译"
        ratio = len(p["a"]) / max(1, len(cn))
        if ratio > 5.5:
            return f"摘要疑似不完整（长度比 {ratio:.1f}）"
        if ratio < 1.3:
            return f"摘要疑似混入别的内容（长度比 {ratio:.1f}）"
        if len(re.findall(r"[一-鿿]", cn)) < 0.3 * len(cn):
            return "摘要里中文太少"
    elif x.get("az"):
        x["az"] = ""   # 没摘要却给了译文：丢掉
    return None


# ---------------------------------------------------------------- 归类

def topics_text() -> str:
    out = []
    for th in TAX.THEMES:
        out.append(f"## {th['zh']}（{th['en']}）：{th['blurb']}")
        for t in th["topics"]:
            out.append(f'- "{t["id"]}" {t["zh"]}（{t["en"]}）：{t["def"]}')
    return "\n".join(out)


def cl_prompt(batch: list[dict]) -> str:
    slim = [{"id": p["id"], "venue": p["v"], "title": p["t"], "abstract": p.get("a") or "（无摘要，只有标题）"} for p in batch]
    tags = "\n".join(f'- "{t["id"]}"：{t["zh"]}（{t["en"]}）' for t in TAX.TAGS)
    return f"""你在给一个**公开的**安全四大会（IEEE S&P / USENIX Security / CCS / NDSS 2026）论文合集做主题归类与一句话概括。严禁偷懒、严禁省略。

下面是 {len(batch)} 篇论文：
{json.dumps(slim, ensure_ascii=False)}

主题树（topic id 严格取其一，按论文的**主要贡献**归类；每个 topic 的定义末尾常写了和相邻 topic 的边界，照着判）：
{topics_text()}

标签（可多选，0-3 个，只选明显成立的）：
{tags}

{FACT_RULES}

为每一篇输出一个对象，字段：
- "id": 原样抄
- "tl": 一句中文概括（约 30-70 字）：做了什么 + 关键结果；只有标题时写「做了什么」即可，不要编结果
- "top": 主 topic 的 id
- "alt": 次选 topic 的 id；没有明显次选就给空字符串
- "tg": 标签 id 的数组
- "kw": 3-5 个英文关键词的数组（小写，领域术语，如 "rowhammer"、"private set intersection"）

只输出一个 JSON 数组，长度必须是 {len(batch)}，顺序与输入一致，不要任何解释文字。"""


def normalize_cl(x: dict) -> dict:
    out = {"tl": str(x.get("tl") or "").strip(), "top": str(x.get("top") or "").strip(),
           "alt": str(x.get("alt") or "").strip(), "tg": x.get("tg") or [], "kw": x.get("kw") or []}
    if isinstance(out["tg"], str):
        out["tg"] = [t.strip() for t in re.split(r"[,，、]", out["tg"]) if t.strip()]
    if isinstance(out["kw"], str):
        out["kw"] = [t.strip() for t in re.split(r"[,，;]", out["kw"]) if t.strip()]
    out["tg"] = [t for t in out["tg"] if t in TAX.TAG_IDS][:3]
    out["kw"] = [str(k).strip().lower() for k in out["kw"] if str(k).strip()][:5]
    if out["alt"] == out["top"]:
        out["alt"] = ""
    return out


def cl_ok(x: dict) -> str | None:
    if not x.get("tl") or len(x["tl"]) < 10:
        return "tl 太短"
    if x.get("top") not in TAX.TOPIC_IDS:
        return f"top={x.get('top')!r}"
    if x.get("alt") and x["alt"] not in TAX.TOPIC_IDS:
        return f"alt={x['alt']!r}"
    if not isinstance(x.get("kw"), list) or len(x["kw"]) < 2:
        return "kw 太少"
    if m := BANNED.search(x["tl"]):
        return f"禁用措辞「{m.group()}」"
    return None


# ---------------------------------------------------------------- 复核

def rv_prompt(batch: list[dict]) -> str:
    items = [{"id": p["id"], "title": p["t"], "abstract": p.get("a") or "",
              "annotation": {k: p["_rec"].get(k, "") for k in ("tz", "az", "tl")}} for p in batch]
    return f"""你在复核一个**公开的**安全顶会论文合集的中文标注。默认怀疑：逐篇对照英文原文找错。

{json.dumps(items, ensure_ascii=False)}

逐篇检查：
1. tz（中文标题）、az（摘要中译）：漏句、添加原文没有的内容、误译术语、数字 / 百分比 / 倍数 / 系统名与原文不一致。
   领域译法：{TERMS}。abstract 为空时 az 必须为空。
2. tl（一句话概括）：{FACT_RULES}

为每一篇输出 {{"id": "<id>", "fix": {{字段: 改正后的完整新值, ...}}}}。只放**需要改**的字段；完全没问题就给空对象 {{}}。
改 az 时给整段新译文，不要只给片段。只输出一个 JSON 数组，长度 {len(batch)}，顺序与输入一致，不要任何解释文字。"""


def normalize_fix(fix) -> dict | None:
    if not isinstance(fix, dict):
        return None
    return {k: str(v).strip() for k, v in fix.items() if k in ("tz", "az", "tl") and isinstance(v, str)}


def rv_ok(p: dict, x: dict) -> str | None:
    new = {**p["_rec"], **x["fix"]}
    return tr_ok(p, new) or cl_ok({**new, "top": p["_rec"]["top"], "kw": p["_rec"]["kw"]})


# ---------------------------------------------------------------- 调度

def run_stage(kind: str, papers: list[dict], cache: Path, model: str) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    size = {"tr": TR_BATCH, "cl": CL_BATCH, "rv": RV_BATCH}[kind]
    for rnd in range(ROUNDS):
        todo = [p for p in papers if not (cache / f"{p['id']}.json").exists()]
        if not todo:
            return
        batches = [todo[i:i + size] for i in range(0, len(todo), size)]
        print(f"  [{kind}·{model}] 第 {rnd + 1} 轮：{len(todo)} 篇 / {len(batches)} 批", file=sys.stderr)

        def work(batch: list[dict]) -> tuple[int, list[str]]:
            by_id = {p["id"]: p for p in batch}
            if kind == "tr":
                out = call_claude(tr_prompt(batch), model)
                got = parse_tr(out or "")
            else:
                out = call_claude(cl_prompt(batch) if kind == "cl" else rv_prompt(batch), model)
                arr = [x for x in parse_json_array(out or "") if isinstance(x, dict)]
                ids = [str(x.get("id", "")) for x in arr]
                if kind == "cl":
                    got = {pid: normalize_cl(x) for pid, x in zip(ids, arr) if ids.count(pid) == 1}
                else:
                    got = {pid: {"fix": normalize_fix(x.get("fix", {}))} for pid, x in zip(ids, arr)
                           if ids.count(pid) == 1 and normalize_fix(x.get("fix", {})) is not None}
            if not got:
                print(f"    {kind} 批无可解析输出：{(out or '')[:160]!r}", file=sys.stderr)
            ok, bad = 0, []
            for pid, x in got.items():
                if pid not in by_id:
                    continue
                why = tr_ok(by_id[pid], x) if kind == "tr" else cl_ok(x) if kind == "cl" else rv_ok(by_id[pid], x)
                if why:
                    bad.append(f"{pid}: {why}")
                    continue
                atomic_write(cache / f"{pid}.json", json.dumps(x, ensure_ascii=False))
                ok += 1
            bad += [f"{pid}: 模型没给" for pid in by_id if pid not in got]
            return ok, bad

        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs = [ex.submit(work, b) for b in batches]
            for i, f in enumerate(as_completed(futs), 1):
                try:
                    ok, bad = f.result()
                except Exception as e:
                    print(f"    批失败: {e}", file=sys.stderr)
                    continue
                print(f"    {kind} 批 {i}/{len(batches)}：过 {ok}" + (f"，退回 {bad[:3]}" if bad else ""), file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids")
    ap.add_argument("--venue")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out")
    ap.add_argument("--tr-model", default="sonnet")
    ap.add_argument("--cl-model", default="opus")
    ap.add_argument("--rv-model", default="opus")
    ap.add_argument("--no-review", action="store_true")
    ap.add_argument("--workers", type=int, default=WORKERS)
    a = ap.parse_args()
    globals()["WORKERS"] = a.workers

    if not RAW.exists():
        sys.exit(f"没有 {RAW.relative_to(REPO)}，先跑 tools/fetch_sec_venues.py")
    papers = json.loads(RAW.read_text(encoding="utf-8"))
    ann_dir = Path(a.out) if a.out else RAW.parent
    cache = (Path(a.out) / ".cache") if a.out else REPO / ".cache/annotate/sec-venues"
    ann_dir.mkdir(parents=True, exist_ok=True)

    if a.ids:
        want = {x.strip() for x in a.ids.split(",") if x.strip()}
        todo = [p for p in papers if p["id"] in want]
        for p in todo:
            for part in ("tr", "cl", "rv"):
                (cache / part / f"{p['id']}.json").unlink(missing_ok=True)
    else:
        todo = [p for p in papers if not (ann_dir / f"{p['id']}.json").exists()]
    if a.venue:
        todo = [p for p in todo if p["v"] == a.venue]
    if a.limit:
        todo = todo[:a.limit]
    print(f"sec-venues：待标注 {len(todo)} 篇（翻译 {a.tr_model} / 归类 {a.cl_model}）", file=sys.stderr)
    if not todo:
        return

    with ThreadPoolExecutor(max_workers=2) as ex:
        for f in [ex.submit(run_stage, "tr", todo, cache / "tr", a.tr_model),
                  ex.submit(run_stage, "cl", todo, cache / "cl", a.cl_model)]:
            f.result()

    ready, missing = [], []
    for p in todo:
        tr = read_cached(cache / "tr" / f"{p['id']}.json", lambda x, p=p: tr_ok(p, x))
        cl = read_cached(cache / "cl" / f"{p['id']}.json", cl_ok)
        if not (tr and cl):
            missing.append(p["id"])
            continue
        p["_rec"] = {"id": p["id"], **tr, **cl}
        ready.append(p)

    if not a.no_review and ready:
        run_stage("rv", ready, cache / "rv", a.rv_model)
    written, changed = 0, 0
    for p in ready:
        rec = p["_rec"]
        rv = read_cached(cache / "rv" / f"{p['id']}.json", lambda x, p=p: rv_ok(p, x))
        if rv is None and not a.no_review:
            missing.append(p["id"])
            continue
        if rv is not None and rv["fix"]:
            changed += 1
            rec = {**rec, **rv["fix"]}
        atomic_write(ann_dir / f"{p['id']}.json", json.dumps(rec, ensure_ascii=False, indent=1))
        written += 1
    print(f"  复核改动了 {changed}/{written} 篇", file=sys.stderr)
    print(f"✅ 写入 {written} 篇 → {ann_dir}" + (f"；还缺 {len(missing)} 篇 {missing[:5]}，重跑会补" if missing else ""))
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
