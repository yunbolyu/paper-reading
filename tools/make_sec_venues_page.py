#!/usr/bin/env python3
"""从 se-venues 的页面生成安全四大会的合集页：collections/sec-venues/index.html。

模板永远是 collections/se-venues/index.html（改页面只改它，然后重跑本脚本）。
每条替换都校验命中次数，模板变了会直接报错——和 make_cr_page.py 一个做法。

用法：
    python3 tools/make_sec_venues_page.py
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATE = REPO / "collections/se-venues/index.html"
DST = REPO / "collections/sec-venues/index.html"

REPLACEMENTS = [
    # (旧, 新, 应命中次数)
    ("SE 四大会 · 2026", "安全四大会 · 2026", 2),                       # <title> 与品牌 h1
    ("ICSE · FSE · ASE · ISSTA 2026 research tracks · 全部录用论文",
     "IEEE S&amp;P · USENIX Security · CCS · NDSS 2026 · 全部录用论文", 1),
    ("window.__SE_ATLAS__", "window.__SEC_ATLAS__", 1),
    # 阅读标记每个合集各存一份
    ('const LS = "paper-reading:se-venues";', 'const LS = "paper-reading:sec-venues";', 1),
    # 安全四大会没有抓官网顺序：不载入 order.js，页面就不会显示「顺序」按钮
    ('<script src="data/order.js"></script>\n', "", 1),
    ('const VENUES = ["ICSE 2026","FSE 2026","ASE 2026","ISSTA 2026"];',
     'const VENUES = ["IEEE S&P 2026","USENIX Security 2026","ACM CCS 2026","NDSS 2026"];\n'
     'const SHORT = {"IEEE S&P 2026":"S&P","USENIX Security 2026":"USENIX","ACM CCS 2026":"CCS","NDSS 2026":"NDSS"};', 1),
    ("<span>${v.split(\" \")[0]}</span>", "<span>${SHORT[v]||v}</span>", 1),
    ("收录 ICSE / FSE / ASE / ISSTA 2026 研究轨道的全部录用论文，每篇配中文标题、一句话概括与摘要中译。色条显示每个主题里四个会议的构成。",
     "收录 IEEE S&amp;P / USENIX Security / CCS / NDSS 2026 的全部录用论文，每篇配中文标题、一句话概括与摘要中译。"
     "NDSS 与 USENIX 的摘要来自官网；S&amp;P 与 CCS 官网只有标题和作者，摘要按标题从 arXiv 补，没有预印本的只有标题。"
     "色条显示每个主题里四个会议的构成。", 1),
    ("arXiv / OpenReview ↗", "arXiv / PDF ↗", 1),
    ("该论文尚未公开摘要（部分新录用论文暂无预印本）。", "官网录用列表没有摘要，也没找到 arXiv 版。", 1),
    ("${p.aw?`<span class=\"award\">★ Distinguished<br>Paper Award</span>`:\"\"}",
     "${p.aw?`<span class=\"award\">★ ${esc(p.aw)}</span>`:\"\"}", 1),
    ('[data-scope="SE"]', '[data-scope="SEC"]', 2),
    # 配色：SE 合集是青绿，安全合集换成靛蓝，两个会议合集一眼能分开
    ("--se:#0f6e66;", "--se:#3f51a3;", 1),
    ("--se-soft:#dceceb;", "--se-soft:#e3e6f5;", 1),
    ("--focus:#0f6e66;", "--focus:#3f51a3;", 1),
    ("--se:#4cb5a9;", "--se:#8f9fe8;", 2),
    ("--se-soft:#12322f;", "--se-soft:#1e2447;", 2),
    ("--focus:#4cb5a9;", "--focus:#8f9fe8;", 2),
    ("title=\"返回合集总览\">", "title=\"返回合集总览\">", 1),   # 占位：确认品牌链接还在
]


def transform(h: str) -> str:
    for old, new, times in REPLACEMENTS:
        n = h.count(old)
        if n != times:
            sys.exit(f"模板里「{old[:50]}」命中 {n} 次（应为 {times}），模板变了，先更新本脚本")
        h = h.replace(old, new)
    return h


def main() -> None:
    h = transform(TEMPLATE.read_text(encoding="utf-8"))
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(h, encoding="utf-8")
    print(f"✅ 生成 {DST.relative_to(REPO)}")


if __name__ == "__main__":
    main()
