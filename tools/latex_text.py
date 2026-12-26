#!/usr/bin/env python3
"""把会议官网 / OpenReview 标题与摘要里的 LaTeX 记号变成能直接读的纯文本。页面不渲染公式，原样放出来读者看到的是 \\textbf{…}、R\\&D。

    plain(r"4.2$\\times$ faster on \\textbf{FooBench} (88.1\\%)")  →  "4.2× faster on FooBench (88.1%)"

只做有把握的替换：$…$ 里有一个命令不认识，整段公式保留原样；作者自定义又没展开的宏（\\method、\\ours）也保留原样，不猜它是什么。
直接运行本文件会跑一遍自带的样例。
"""
import html, re, sys, unicodedata

SYMBOLS = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ",
    "vartheta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ",
    "tau": "τ", "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ",
    "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω", "ell": "ℓ",
    "times": "×", "cdot": "·", "pm": "±", "mp": "∓", "div": "÷", "sim": "~", "approx": "≈", "leq": "≤", "le": "≤", "leqslant": "≤",
    "geq": "≥", "ge": "≥", "geqslant": "≥", "ll": "≪", "gg": "≫", "neq": "≠", "ne": "≠", "equiv": "≡", "lesssim": "≲", "gtrsim": "≳",
    "propto": "∝", "infty": "∞", "partial": "∂", "nabla": "∇", "int": "∫", "sum": "∑", "prod": "∏", "in": "∈", "notin": "∉",
    "subset": "⊂", "subseteq": "⊆", "cup": "∪", "cap": "∩", "wedge": "∧", "vee": "∨", "forall": "∀", "exists": "∃", "emptyset": "∅",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "leftrightarrow": "↔", "Rightarrow": "⇒", "Leftrightarrow": "⇔", "mapsto": "↦",
    "mid": "|", "vert": "|", "Vert": "‖", "star": "*", "ast": "*", "dagger": "†", "circ": "∘", "oplus": "⊕", "otimes": "⊗",
    "ldots": "…", "dots": "…", "cdots": "…", "checkmark": "✓", "ie": "i.e.", "eg": "e.g.", "langle": "⟨", "rangle": "⟩",
    "lvert": "|", "rvert": "|", "lVert": "‖", "rVert": "‖", "lceil": "⌈", "rceil": "⌉", "lfloor": "⌊", "rfloor": "⌋", "top": "⊤",
    "downarrow": "↓", "uparrow": "↑", "setminus": "∖", "varsigma": "ς",
}
FUNCTIONS = "log ln exp min max sup inf lim limsup liminf Pr arg argmin argmax sin cos tan det dim ker deg gcd poly polylog NL AC TC NC NP".split()
SPACING = "left right big Big bigl bigr Bigl Bigr displaystyle textstyle scriptstyle limits nolimits".split()
# 只改字体、不改内容的命令：留下花括号里的字
FONTS = ("textbf textit emph textsc texttt textrm textsf textnormal text underline mathrm mathbf mathit mathsf mathtt mathcal mathbb "
         "mathfrak mathscr boldsymbol bm operatorname ensuremath mbox url revised").split()
SWITCHES = "bf em it rm sc tt sl itshape bfseries scshape ttfamily".split()       # {\bf …} 这种写法
ACCENTS = {"'": "\u0301", "`": "\u0300", '"': "\u0308", "^": "\u0302", "~": "\u0303", "=": "\u0304", ".": "\u0307",
           "c": "\u0327", "v": "\u030c", "H": "\u030b", "u": "\u0306", "r": "\u030a", "k": "\u0328"}
MATH_ACCENTS = {"hat": "\u0302", "widehat": "\u0302", "tilde": "\u0303", "widetilde": "\u0303", "bar": "\u0304", "overline": "\u0304",
                "dot": "\u0307", "vec": "\u20d7"}
LETTERS = {"ss": "ß", "o": "ø", "O": "Ø", "l": "ł", "L": "Ł", "ae": "æ", "AE": "Æ", "aa": "å", "AA": "Å", "oe": "œ", "OE": "Œ", "i": "ı"}
SUPER = dict(zip("0123456789+-n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ"))
SUB = dict(zip("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋"))
DOLLAR, OPEN, CLOSE, PERCENT = "\ue000", "\ue001", "\ue002", "\ue003"     # 转义过的字面字符，先换成私有区字符占位
GROUP = r"\{([^{}]*)\}"


def words(names):
    return "|".join(sorted(names, key=len, reverse=True))


def ding(m):
    n = int(m.group(1))
    if 172 <= n <= 181:
        return chr(0x2460 + n - 172)
    if 182 <= n <= 191:
        return chr(0x2776 + n - 182)
    return {51: "✓", 52: "✔", 55: "✗", 56: "✘"}.get(n, m.group(0))


def script(table, mark):
    def sub(m):
        x = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
        if mark == "^" and x in ("∘", "*", "†", "′"):
            return {"∘": "°"}.get(x, x)
        if x and all(c in table for c in x):
            return "".join(table[c] for c in x)
        # 2L、3D 这种以可转字符开头的也要括号，否则下一轮只会把第一个字符转掉
        return mark + (x if re.fullmatch(r"[\w\u0300-\u036f]+|.", x) and x[0] not in table else f"({x})")
    return sub


def wrap(x):
    """分式、根号里的式子：带运算符或空格才加括号；开头的负号不算。"""
    x = x.strip()
    return x if re.fullmatch(r"-?[\w.²³√∞̃̂̄]+", x) else f"({x})"


def fraction(m):
    """旁边紧挨着别的因子时整个分式加括号：1/2U(O) 会读成 1/(2U(O))。"""
    x = f"{wrap(m.group(1))}/{wrap(m.group(2))}"
    before, after = m.string[:m.start()].rstrip()[-1:], m.string[m.end():].lstrip()[:1]
    return f"({x})" if before.isalnum() or before == ")" or after.isalnum() or after and after in "([\\√" else x


def symbol(m):
    """\\Delta x、F\\wedge M 里命令后面的空格只是结束符，去掉；两边都有空格的（N \\in S）和后面接运算符的（\\rho = 1）留着。"""
    name, trail = m.groups()
    if name not in SYMBOLS:
        return m.group(0)
    lead, rest = m.string[:m.start()][-1:], m.string[m.end():]
    command = re.match(r"\\([A-Za-z]+)", rest)
    joins = SYMBOLS.get(command.group(1), "a")[0].isalpha() if command else rest[:1].isalnum() or rest[:1] in ("(", "[")
    return SYMBOLS[name] + (trail if lead.isspace() or not joins else "")


def unwrap(t):
    """从最里层的花括号往外剥。"""
    t = re.sub(r"(\\[A-Za-z]+)\{\}", r"\1", t)                       # \ours{} → \ours
    for _ in range(30):
        before = t
        t = re.sub(rf"\\(?:{words(FONTS)})\*?\s*\{{(?:\s*\\(?:{words(SWITCHES)})\b\s*)*([^{{}}]*)\}}", r"\1", t)     # 也管 \textbf{\em …}
        t = re.sub(rf"\\textcolor\s*\{{[^{{}}]*\}}\s*{GROUP}", r"\1", t)
        t = re.sub(rf"\{{\s*((?:\\(?:{words(SWITCHES)})\b\s*)+)([^{{}}]*)\}}", r"\2", t)
        t = re.sub(rf"\\(?:{words(SWITCHES)})\s*{GROUP}", r"\1", t)
        t = re.sub(rf"\\textsuperscript\s*{GROUP}", lambda m: "".join(SUPER.get(c, c) for c in m.group(1)), t)
        t = re.sub(r"\\ding\s*\{(\d+)\}", ding, t)
        t = re.sub(rf"\\href\s*{GROUP}\s*{GROUP}", lambda m: m.group(1) if m.group(2).strip() in ("", m.group(1)) else f"{m.group(2).strip()} ({m.group(1)})", t)
        t = re.sub(rf"\\href\s*{GROUP}(?!\s*\{{)", r"\1", t)                  # 少写了第二个参数
        t = re.sub(rf"\s*\\footnote\s*{GROUP}", r" (\1)", t)
        if t == before:
            return t
    return t


def math(t):
    """一段公式；有命令不认识就返回 None，由调用方保留原文。"""
    t = re.sub(r"\\\\(?=[A-Za-z])", r"\\", t)                        # 多转义了一层的 \\times
    t = re.sub(r"\\_(?=\{)", "_", t)
    for _ in range(30):
        before = t
        t = re.sub(r"\\([,;:!> ])", lambda m: "" if m.group(1) == "!" else " ", t)
        t = re.sub(rf"\\(?:{words(SPACING)})(?![A-Za-z])\s?", "", t)
        t = re.sub(r"\\q?quad(?![A-Za-z])", " ", t)
        t = re.sub(r"\\\|", "‖", t)
        t = re.sub(r"\\not\s*\\(in|subseteq|subset|equiv)(?![A-Za-z])", lambda m: {"in": "∉", "subseteq": "⊈", "subset": "⊄", "equiv": "≢"}[m.group(1)], t)
        t = re.sub(r"\\([A-Za-z]+)( ?)", symbol, t)
        t = re.sub(r"\\([&_#])", r"\1", t)
        t = re.sub(rf"\\(?:math[a-z]+|boldsymbol|bm)\s+([A-Za-z])(?![A-Za-z])", r"\1", t)     # \mathcal O
        t = re.sub(rf"(?<=[A-Za-z0-9)])\\({words(FUNCTIONS)})(?![A-Za-z])", r" \1", t)
        t = re.sub(rf"\\({words(FUNCTIONS)})(?![A-Za-z])", r"\1", t)
        t = unwrap(t)
        t = re.sub(rf"\\({words(MATH_ACCENTS)})\s*(?:{GROUP}|([^\W\d_]))", lambda m: unicodedata.normalize("NFC", (m.group(2) or m.group(3))[:1] + MATH_ACCENTS[m.group(1)] + (m.group(2) or "")[1:]), t)
        t = re.sub(rf"\^\s*(?:{GROUP}|([^\s{{}}\\^_(]))", script(SUPER, "^"), t)
        t = re.sub(rf"_\s*(?:{GROUP}|([^\s{{}}\\^_(]))", script(SUB, "_"), t)
        t = re.sub(rf"\\sqrt\s*(?:{GROUP}|([A-Za-z0-9]))", lambda m: "√" + (m.group(2) or wrap(m.group(1))), t)
        t = re.sub(rf"\\[td]?frac\s*{GROUP}\s*{GROUP}", fraction, t)
        t = re.sub(rf"(?<![A-Za-z^_\\]){GROUP}", r"\1", t)              # {=}、{,} 这种只管间距的花括号
        if t == before:
            break
    t = re.sub(GROUP, r"\1", t)
    return None if re.search(r"[\\{}]", t) else re.sub(r"(?<=\d) ×$", "×", re.sub(r"\s+", " ", t).strip())


def is_math(t):
    """$5 and $10 里的钱不是公式。"""
    if "\\" in t:
        return True
    if re.match(r"\s*\d", t) and re.search(r"[a-z]{3,}\s+[a-z]", t):       # 两个金额之间夹着的正文
        return False
    if re.search(r"[\^_=<>{}|]", t) or t in ("+", "-", "±", "×"):
        return True
    if re.match(r"[\d+±-]", t):                                          # $1.18--1.45$、$54/60$、$30k$、$15.1\\% $
        return bool(re.fullmatch(rf"(?:[\d.,+±×/()*–{PERCENT} -]|[A-Za-z](?![A-Za-z]))+", t)) and (t[-1].isalnum() or t[-1] == ")" or t.strip()[-1] == PERCENT)
    return t == t.strip() and len(t) <= 24 and not re.search(r"[a-z]{4,}\s", t)


def plain(s):
    s = s or ""
    for _ in range(3):                                                 # ICLR 的数据有转义过两遍的
        s, old = html.unescape(s), s
        if s == old:
            break
    # 从 PDF 复制带进来的控制字符：at\x02tacks。\x02 是行末连字符，多数是断行，少数是真的连字符（audio\x02visual），分不出来，一律连写
    s = re.sub(r"[\x00-\x08\x0e-\x1b\x7f\u200b]", "", s)
    s = re.sub(rf"\\\\(?=(?:{words(FONTS)})\s*\{{)", r"\\", s)          # 多转义了一层的 \\textit{
    s = re.sub(r"\\\\(?=[%&_#$])", r"\\", s)
    s = s.replace("\\$", DOLLAR).replace("\\{", OPEN).replace("\\}", CLOSE).replace("\\%", PERCENT)
    # 括注的引用删掉；引用本身是句子成分的（by \citet{…} show）留个占位，否则句子缺主语
    noun = lambda m: m.group(1).startswith("t") or re.search(r"(?:^|[.!?]|\b(?:by|of|in|from|to|with|than|as|and))$", m.string[:m.start()])
    s = re.sub(r"[\s~]*\\[Cc]ite([a-zA-Z]*)\*?(?:\[[^\]]*\])*\{[^{}]*\}", lambda m: " [citation]" if noun(m) else "", s)
    s = re.sub(r"\\\((.+?)\\\)", r"$\1$", s)
    s = re.sub(r"\\\[(.+?)\\\]", r"$$\1$$", s)
    s = re.sub(rf"\$(\\(?:{words(FONTS)})\{{[^${{}}]*)\$([^$]*)\$([^${{}}]*\}})\$", r"$\1\2\3$", s)     # $\textbf{1.45$\times$}$
    s = re.sub(r"\\url\s*\{([^{}\s]+)(?=\s|$)", r"\1", s)              # 没写右括号的 \url{
    s = re.sub(r"(?<=\d)\{,\}(?=\d)", ",", s)
    # LaTeX 的不断行空格（Opus~4.7、vs.~60.5%）；「~5%」「2x~4x」是「约」和「到」，不动
    s = re.sub(r"~(?=\$)|(?<=[A-Za-z.,)])~(?=[A-Za-z(\\\[])|(?<=[A-Za-z.,)])(?<!\d[A-Za-z])~(?=\d)", " ", s)
    raw = []

    def keep(m):
        """能转就转；转不了的公式整段收起来，免得后面几步只改掉其中一半。"""
        # 第二条：数字开头、后面又紧跟数字的是两个金额（>$100 to <$5），不是公式
        if not is_math(m.group(1)) or re.match(r"\s*\d", m.group(1)) and m.string[m.end():m.end() + 1].isdigit():
            return m.group(0)
        done = math(m.group(1))
        if done is None:
            raw.append(m.group(0))
            return f"\ue010{len(raw) - 1}\ue011"
        return done
    s = re.sub(r"\$\$([^$]+)\$\$", keep, s)
    s = re.sub(r"\$([^$]+)\$", keep, s)                                 # 紧挨着的两段 $a$$b$ 也各转各的
    s = re.sub(r"(?<=\d)~(?=[A-Za-z])", " ", s)                         # 15~FPS、$0.031$~MB：公式转完再看
    s = re.sub(rf"\\({words(LETTERS)})\{{\}}", lambda m: LETTERS[m.group(1)], s)     # \L{}ojasiewicz
    s = unwrap(s.replace("\\\\", " "))
    accent = lambda m: unicodedata.normalize("NFC", (m.group(2) or m.group(3)) + ACCENTS[m.group(1)])
    s = re.sub(r"""(?<=[A-Za-z])\\(['`"^~=.])\s*(?:\{([A-Za-z])\}|([A-Za-z]))""", accent, s)
    s = re.sub(r"""(?<![A-Za-z0-9])\\(['`"^])\s*(?:\{([A-Z])\}|([A-Z]))(?=[a-z])""", accent, s)
    s = re.sub(r"\\([cvHurk])\{([A-Za-z])\}()", accent, s)
    s = re.sub(rf"\\({words(LETTERS)})(?![A-Za-z])\s?", lambda m: LETTERS[m.group(1)], s)
    s = re.sub(r"\\([A-Za-z]+)(?![A-Za-z{])", lambda m: SYMBOLS.get(m.group(1), m.group(0)), s)
    s = re.sub(r"\\([&_#@])", r"\1", s)
    s = re.sub(r"\\[ ,;:~]|\\q?quad(?![A-Za-z])", " ", s)
    s = re.sub(r"\\!", "", s)
    s = re.sub(r"``([^`]+?)(?:''|\")", r"“\1”", s)
    s = re.sub(r"\*\*(?=\S)((?:(?!\*\*).)+?)(?<=\S)\*\*", r"\1", s)     # OpenReview 摘要里的 markdown 粗体
    s = re.sub(r"(?<=[\w)%])---(?=[\w(])|(?<=\s)---(?=\s)", "—", s)
    s = re.sub(r"(?<=\s)--(?=\s)", "–", s)
    s = re.sub(r"(?<=[\w)%×\ue003])--(?=[\w(~≈×])", "–", s)
    s = re.sub(r"\ue010(\d+)\ue011", lambda m: raw[int(m.group(1))], s)
    s = s.replace(DOLLAR, "$").replace(OPEN, "{").replace(CLOSE, "}").replace(PERCENT, "%")
    return re.sub(r"\s+", " ", s).strip()


CASES = [
    (r"4.2$\times$ faster on \textbf{FooBench} (88.1\%)", "4.2× faster on FooBench (88.1%)"),
    (r"R\&D in Schr\"odinger, Fr\'echet and R\'enyi", "R&D in Schrödinger, Fréchet and Rényi"),
    (r"IC50 of 14.19\~nM", "IC50 of 14.19 nM"),
    (r"costs $5 and $10 per run", "costs $5 and $10 per run"),
    (r"on Qwen2 within \$5090", "on Qwen2 within $5090"),
    (r"$\widetilde{O}(\frac{n + n^2\sigma^2}{\varepsilon^2})$ bound", "Õ((n + n²σ²)/ε²) bound"),
    (r"$\mathcal{K}_G \leq \frac{\pi}{2\log(1+\sqrt{2})} - 10^{-17}$", "K_G ≤ π/(2 log(1+√2)) - 10⁻¹⁷"),
    (r"360$^\circ$ search, $p^\star$, $n=6{,}000$", "360° search, p*, n=6,000"),
    (r"We propose \method{} (\emph{ours}), TMax \citep{a2026}.", r"We propose \method (ours), TMax."),
    (r"$\foo^0$ and $\tau^2$-Bench in $\AC^0$", r"$\foo^0$ and τ²-Bench in AC⁰"),
    (r"{\bf \em dSpark} gets {\bf 10.12$\times$}", "dSpark gets 10.12×"),
    (r"HAD\textsuperscript{2}RL, \underline{\emph{\textbf{\ding{182}Monitor}}}", "HAD²RL, ❶Monitor"),
    (r"about ~5% and a ``practice phase'' over **2.5×**", "about ~5% and a “practice phase” over 2.5×"),
    (r"$L(\mathrm{data}\mid\mathrm{model})$, $L_\infty$, $T^{2/3-\epsilon}$, $\mathcal O(\sqrt n)$", "L(data|model), L_∞, T^(2/3-ε), O(√n)"),
    (r"by $\textbf{1.18--1.45$\times$}$ and $19.9 \\times$, 6--9 points, $54/60$, $4.5\\%$; Align $\&$ Invert", "by 1.18–1.45× and 19.9×, 6–9 points, 54/60, 4.5%; Align & Invert"),
    (r"$\rho = 0.5$, $\lambda \cdot L(x)$, $\sim 10{,}000$, $f_{\hat{\rho}}$", "ρ = 0.5, λ · L(x), ~10,000, f_ρ̂"),
    (r"$y=F\wedge M$, $(1-q)A_{\rm own}$, $\Delta x$, $N \in \{4, 8\}$, 1{,}000 pairs", "y=F∧M, (1-q)A_own, Δx, N ∈ {4, 8}, 1,000 pairs"),
    (r"from $1.17 to $0.78 per task; $B_{\rm{rel}}$; run --fast", "from $1.17 to $0.78 per task; B_rel; run --fast"),
    (r"$\frac{p-1}{p}$, $\sqrt{1-x}$, $U(Q)\geq \frac{1}{2}U(O)$, $\log\frac{1}{\epsilon}$, $O((d+1)^{2L})$, AP$_{3D}$", "(p-1)/p, √(1-x), U(Q)≥(1/2)U(O), log(1/ε), O((d+1)^(2L)), AP_(3D)"),
    (r"Opus~4.7, vs.~60.5\%, 15~FPS, $0.031$~MB; by 2x~4x, about ~5%", "Opus 4.7, vs. 60.5%, 15 FPS, 0.031 MB; by 2x~4x, about ~5%"),
    (r"only $\sim$$0.01$% of params, cut from >$100 to <$5, US$5=€4.6, US$10=€9.2", "only ~0.01% of params, cut from >$100 to <$5, US$5=€4.6, US$10=€9.2"),
    (r"Findings by \citet{a} show X \citep{b}. The \[x^2\] and \L{}ojasiewicz \textbf{\em case}", "Findings by [citation] show X. The x² and Łojasiewicz case"),
    ("before at\x02tacks", "before attacks"),
    ("Pierluca D&#x27;Oro &amp;amp; Zhangyang &quot;Atlas&quot; Wang", "Pierluca D'Oro & Zhangyang \"Atlas\" Wang"),
]

if __name__ == "__main__":
    bad = [(a, plain(a), b) for a, b in CASES if plain(a) != b]
    for a, got, want in bad:
        print(f"✗ {a}\n    得到 {got}\n    应为 {want}")
    print(f"{len(CASES) - len(bad)}/{len(CASES)} 通过")
    sys.exit(bool(bad))
