# paper-reading — 给 Claude Code 的项目说明

公开的论文合集网页，纯静态托管在 GitHub Pages。
线上：https://yunbolyu.github.io/paper-reading/

## 目录关系（重要）

这个仓库和原作者的数据来源是**两个独立的 git 仓库，同级目录，不要嵌套**：

```
~/Desktop/
├── Obsidian Vault/   → yunbo-notes 仓库。私人笔记与研究资料，cs.SE 旧链路的抓取脚本在这里。
└── paper-reading/    → 本仓库。只放可公开的数据与页面。
```

**绝不要把 vault 的内容加进这个仓库**，也不要从 vault 目录部署 Pages——那边有未公开的研究资料。

**2026-11 起仓库换了维护者，没有那个 vault。** cs.SE 改走和 cs.CR 一样的仓库自足链路
（`fetch_arxiv.py` → `annotate_collection.py` → `fetch_institutions.py` → `build_collection.py`，
`annotate_collection.py` 的 `TAXONOMY["cs.SE"]` 是对照已发布 783 篇归纳的）。`tools/build_site.py` 只作存档，
2026-09 / 10 两个月 cs.SE 的逐篇标注源在 vault 里、仓库只有公开数据，标注提示里的分数校准会直接从公开数据现算。

## 合集

| 目录 | 内容 | 评价口径 |
|---|---|---|
| `collections/arxiv-se-<YYYY-MM>/` | arXiv cs.SE 日榜，按公告日分榜，每月一个合集（2026-09 起） | 证据强度 / 新颖性 / 贡献类型 |
| `collections/arxiv-cr-<YYYY-MM>/` | arXiv cs.CR 日榜，同上结构 | 同上 |
| `collections/se-venues/` | ICSE·FSE·ASE·ISSTA 2026 研究轨道 1,005 篇 | 无评分，只有主题体系与中译 |
| `collections/sec-venues/` | IEEE S&P·USENIX Security·CCS·NDSS 2026 全部录用论文 | 同 se-venues：主题树（`tools/sec_taxonomy.py`）+ 中译，无评分 |
| `collections/ai-venues/` | ICLR·ICML·NeurIPS 十一届（NeurIPS 2023 – ICLR 2027）55,026 篇 | T1–T5 分级 / A1–A13 原型 |

**sec-venues 页面是生成的，不要手改。** 模板是 `collections/se-venues/index.html`，`tools/make_sec_venues_page.py`
做带命中次数校验的替换（和 make_cr_page 一个做法）。数据链路见 README「安全四大会合集」；
会议官网在云端环境里是拦住的，录用列表是在桌面端浏览器里抓的，NDSS / USENIX 官网带摘要，
S&P / CCS 只有标题作者，摘要按标题从 arXiv 补（`tools/match_arxiv.py`，约三成能补到），补不到的只有标题。

**ai-venues 的前九届是迁入的原始数据，不要动；从 NeurIPS 2026 起走仓库里的链路**（2026-12-25 用户要求加新两届）：
`tools/fetch_ai_venues.py`（元数据）→ `annotations/ai-venues/<届次>.json`（逐篇标注）→ `tools/build_ai_venues.py`（合并、重算占比，幂等）。
周期、届次、暂定状态都写在数据里，加新届不用改页面。覆盖范围和归类规则写在 build 脚本开头，相关度 / 评级 / 翻译怎么判怎么写见 `annotations/ai-venues/RUBRIC.md`，
都是从前九届反推、逐条核对过的。最容易踩的一条：子领域在官方 topic 能唯一对应时（2025/26 三届 113 个 topic 里有 82 个）**按 topic 映射，不看内容**，别拿模型去重判。
**ICLR 2027 是暂定状态**（2026-12-16 刚出录用结果，数据来自公开的 OpenReview 快照）：没有作者、Oral / Spotlight、官方 topic，子领域靠内容判断，
所以不计入领域占比——ICLR 2026 抽 400 篇实测，改按内容判断后智能体类从 11 篇变成 42 篇，混在一起是假趋势。iclr.cc 放出论文页面后重跑 fetch + build：
作者、荣誉、归类自动补上，build 会停下来列出要补评级的 Oral / Spotlight 和新论文（`.cache/ai-venues/iclr-2027.todo.json`），补完再跑一次。

**除 `arxiv-se-2026-09` 外的 arXiv 合集页都是生成的，不要手改。** 模板是
`collections/arxiv-se-2026-09/index.html`：cs.CR 9 月页由 `tools/make_cr_page.py` 生成（16 处替换，
每处必须恰好命中一次），其他月份的两个页由 `tools/make_month_page.py --month YYYY-MM` 生成。
改页面只改模板，然后重跑生成器（每个已有月份都跑一次）。分别手改一定会漂移——已经发生过一次。

**站点图标是 `assets/icon.svg`**（台灯，2026-12-26 用户选的），每个页面的 `<head>` 里有一行链接，新加手写页面也要带上。
会议页的 `<title>` 写在 `<body>` 里，图标链接不能跟着放那儿：Chrome 不认 `<body>` 里的图标。

**按月发布（2026-10-01 用户定的）**：arXiv 日榜从 2026-09 起每月一个合集，更早的月份不发。
换月步骤见 README「换月」。上个月最后几天要先按上个月跑完再切。

**只跟 recent，不回头补（2026-11-05 用户定的）**：2026-10 只收到 10-01、10-02 两个公告日，之后停更一个月，
决定不用 `--catchup` 补 10 月，首页 `ARXIV_NOTES` 给 10 月标了「不完整」。以后再断更也照此办理：
`fetch_arxiv.py --ignore-other-months` 跳过窗口里没收齐的旧月。
例外：**2026-12 按用户 2026-12-25 的要求从 12-01 起收全**（`--catchup` 补了滚出窗口的 14 个公告日），两个分类都要；11 月没有收。

**se-venues 的「官网列表 / 官网日程」两种顺序**（2026-12-26 用户要求加）来自 `data/order.js`：`tools/fetch_se_order.py` 抓 conf.researchr.org 四个研究轨道页生成，
录用列表和 ledger 对不上就报错、不写文件。它和 `ledger.js` 分开存，因为后者的源文件不在仓库里，重导出会把塞进去的字段冲掉。
sec-venues 没有这份数据，生成器会去掉载入它的那行，页面就不显示「顺序」按钮。

**会议页每篇可标「未读 / 已读 / 精读」**（2026-12-26 用户要求加），只存在读者浏览器的 localStorage：`paper-reading:se-venues`，安全四大会是 `paper-reading:sec-venues`。
标记按论文 `id` 存，所以重新导出 ledger 时已有论文的 id 不能变，否则读者的标记会错位。

**se-venues 的源数据带个人相关度字段。** 它来自 Conference Paper Atlas（SE 四大会 + AI 三会合在一起
的那个 artifact），每篇有 `rel` / `rn`——按个人研究方向打的相关度与理由。`tools/build_se_venues.py`
用白名单把它们挡在外面，SE 这半的 `rel` 还恒为 `core`，本来也没有信息量。
注意 **ai-venues 的 `rel` / `rn` 是另一回事**：那是「这篇 AI 论文对软工这个领域的相关度」，
是有意发布的标注，总览页上也写明了，不要顺手把它一起删掉。

**三套口径不要强行统一。** cs.SE 那套在 `Scripts/arxiv_objective.py`（vault 里）；
AI 合集的 T1–T5 定义内嵌在它自己的数据里，是独立构建的一套体系，合并会毁掉它；
se-venues 干脆没有评分维度，只有主题归类与翻译，也不要给它硬加一套。

## 评价必须客观（硬要求）

站上所有评分**只依据论文自身内容**，不依据任何特定读者的研究方向：

- 证据强度 = 样本与数据规模、有无 baseline 与对照、有无统计检验、是否多设置复现
- 新颖性 = 相对已有工作
- 另有适用边界、局限、artifact 是否公开

提示词里明确禁止「值得读」「必读」「对读者重要」这类措辞。
**不要把个人相关度打分引入公开站**——vault 那套流水线里有一个按个人研究方向打的
`relevance` / `why`，那是私人视图专用的，导出时被白名单挡掉。

## 隐私防线（两道，别拆）

1. `tools/build_site.py` 用字段白名单导出，并显式拦截
   `relevance` / `why` / `headline` / `overview_cn` / `picks` / `skip`，命中就直接退出。
2. `.github/workflows/deploy.yml` 部署前再查一遍，泄漏就让构建失败。

读者的阅读进度只存在读者浏览器 localStorage，或（可选）读者自己账号下的 private gist。
**本站没有后端，不收集任何数据**，不要引入需要服务端的方案。

## 日常更新

抓取和 AI 标注在本地跑（不往 GitHub 放 API key），推上来后 Actions 自动部署。
cs.SE 与 cs.CR 都在本仓库（README「日常更新」）：`fetch_arxiv.py` → `annotate_collection.py` →
`fetch_institutions.py` → `build_collection.py`，`--category` 换一下即可。
标注的 `venue` 字段（comment 里写明的录用或投稿去向，只是投稿的带「（投稿）」）从 2026-11 起由评级段顺手抽出来，可以为空；旧标注没有这个键。

- `fetch_arxiv.py` 是**增量**的：本机没有 `.cache/fetch/<slug>.raw.json` 时从已发布的 `papers.json` 还原，
  不要删了 raw 重抓——recent 只有最近 5 个公告日，覆盖写会把更早的论文整批丢掉。只收 `--month` 当月的公告日。
- `annotate_collection.py`：翻译用 sonnet、分类评级用 opus（用户定的分工），之后再过一道 opus **复核**
  （对照英文原文挑错，只改有问题的字段）。**复核别关**：2026-10-01 抽查不复核的 45 篇，42 篇有问题——
  评语里编造原文没有的事实（「首次」、没测过的防御）、术语误译（harness→测试框架、open-weight→开源）、
  倍数说错（1.32x increase→增加了 1.32 倍）。术语表在 `TAXONOMY[...]["terms"]`，硬规则在 `FACT_RULES`。
  评级提示里带着从已发布标注（同分类所有月份）现算的分数分布与样例，新标注对齐同一把尺子。
  改了口径要回头补：`--review-existing --days ...` 只对已有标注重新复核。
- **脚本的单次复核不够，每次更新后要再做一轮 agent 逐篇复核**（2026-10-04 起的做法）：
  每个 agent 约 12 篇，对照英文原文直接改标注文件；改完另派一个 agent 只读抽查量残余率。
  实测：复核前 cs.CR 144 篇里 83 篇、SE 55 篇里 35 篇有实质问题；复核后抽查 cs.CR 0/15、SE 1/10。
  代价约每 12 篇 20 万 token。标注每篇一个文件（`annotations/<slug>/<id>.json`），别让多个 agent 同时改同一个文件。
  topic 的边界口径写在脚本的 `TAXONOMY` 里，是对照已发布 323 篇归纳的，改之前先看已发布的怎么归。
- **没有 `claude` 命令行的机器**（2026-12 就是）：用 workflow 子代理跑 `annotate_collection.py` 里的同一套提示词，翻译 sonnet、评级与复核强模型，
  每批约 10 篇，字段校验过了再写进 `annotations/`。2,026 篇的实测：通篇复核改了 cs.SE 59% / cs.CR 57% 的论文，短字段专项
  （只查排他、否定、数字条件、说重这四类，见 `annotations/ai-venues/RUBRIC.md`「复核」）又改了 12% / 13%；之后抽查 120 篇，实质错误 0 篇。
  盲评 120 篇已发布论文量漂移：cs.CR 证据 +0.05、新颖性 +0.08、主题一致 97%；cs.SE 证据 −0.10、新颖性 −0.18、主题一致 70%。
- 术语口径按合集走，别统一：cs.SE 保留英文 agent，cs.CR 和 ai-venues 译「智能体」。
- cs.SE 与 cs.CR 的抓取都打 arxiv.org，别同时跑。

本地预览：`python3 -m http.server 8000`

## 一作机构（2026-09-22 起）

`annotations/institutions/<slug>.json`，由 `tools/fetch_institutions.py` 标，
`build_collection.py` 合并进公开数据（cs.SE 2026-09 / 10 用的是旧链路 `build_site.py`），只发 high/medium。

- **不要去 arXiv API / OpenAlex / Semantic Scholar 找机构**，那三家都是空的（实测 50 篇：1 / 0 / 0）。
  机构只在论文首页上：HTML 版作者块优先，没有就 PDF 首页 `pdftotext -f 1 -l 1`。
- 抽取要用模型。正则在这批样本上只对 9/22，而且错得很安静（输出 `Affiliation:`、把作者名当机构）。
- 覆盖：2026-09 的 cs.SE 从 09-22 起（更早的日榜没标，要补就去掉 `--since`，约 360 篇），其余 arXiv 合集全部日榜。
- **HTML 版会丢掉作者后面的编号**，合作者的机构就可能顶到一作头上。2026-12 的两千篇里，一作和机构的对应关系在 HTML 文本里不明确的有 193 篇，
  对着 PDF 首页重看，3 篇挂错了；只列了一个机构的 168 篇、一作名下自带机构的抽样 40 篇都没错。提示词现在让看不出对应关系的按 `absent` 处理，
  下一次运行会自动改看 PDF，所以新论文要跑两次。2026-09 / 10 的机构是改之前标的，没有这样查过。
- 脚本自己限速 3.5s/请求，404（没有 HTML 版）立刻退到 PDF，不重试。
- 模型认的一作和 arXiv 元数据第一作者对不上时，自动降为 low（不发布）。
- **没有 `claude` 和 `pdftotext` 的机器**（2026-12 就是）：`fetch_institutions.py` 只会缓存有 HTML 版的首页文本，抽不出机构，最后报错退出。
  2026-12 是这样标的：作者块照旧先用它的 `header_from_html()` 取；没有 HTML 版的、以及 HTML 里没找到一作机构的，用它的 `get()`（自带限速）下载 PDF，
  拿 macOS 自带的 PDFKit 读第一页，照 `header_from_pdf()` 截到 Abstract 之前（机构写在首页脚注里的，再带上页尾那一段）：
  `osascript -l JavaScript -e 'ObjC.import("Quartz"); function run(a) { return $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0])).pageAtIndex(0).string.js }' x.pdf`。
  每批 8 篇，用它的 `prompt()`（每篇带上 `_src`、`_hdr`）交给子代理，结果按 `work()` / `commit()` 里的规则写进 `annotations/institutions/<slug>.json`：
  邮箱只留域名；一作对不上、或有机构而 `evidence` 是 `absent` 的记 low；`source`、`attempts` 要写，看过第二次的 `attempts` 记 2。

## 已知坑

- **arXiv 限流**：`export.arxiv.org` 的 API 会按 IP 封配额（响应体 `Rate exceeded.`），
  惩罚是分钟级，重试十几分钟无效。抓取脚本已做全局限速（3.5~4s/请求，状态跨进程持久化）、
  撞 429 记 30 分钟冷却、元数据永久缓存、API 不通自动改走 `arxiv.org/abs/` 页面。
  `python3 Scripts/arxiv_se_web.py --status` 看状态。**不要把间隔调小。**
- **macOS Python 根证书**：`http()` 优先用 certifi，否则每个请求都 `CERTIFICATE_VERIFY_FAILED`。
- **美东夏令时**：api 后端推导公告日用的美东偏移按日期自动判（`fetch_arxiv.eastern`），不用再手改 -4/-5。
- **大批补抓走 OAI-PMH，别逐页抓**：`https://oaipmh.arxiv.org/oai?verb=ListRecords&metadataPrefix=arXiv&set=cs:cs:CR&from=YYYY-MM-DD`
  是 arXiv 官方的批量元数据接口，一次约 1,300 条，有 `resumptionToken` 就接着翻。`from` 按记录的更新时间算，会带出大量旧论文，只留名单里的 id。
  公告日还是只能从 listing / catchup 页拿：`fetch_arxiv.py --catchup …` 抓满 25 篇 abs 就会把 `annotations/days/<slug>.json` 名单落盘，这时停掉它，
  把 OAI 记录转成 `.cache/fetch/<slug>.raw.json` 的格式（id 不带版本号，主分类取 categories 第一个，摘要里的网址原样保留、只有 comment 里的换成 abs 页的 `this https URL`），再重跑它补公告日。
  2026-12 拿 797 篇和 abs 页对照过：标题全部一致，摘要 780 篇一致、17 篇只差 LaTeX 或重音的写法。
  `created` 是最后一版的日期，不是提交日：有多个版本的论文（abs 页解析不出 `published` 的也是这些）一律用 `metadataPrefix=arXivRaw` 里 v1 的时间。
- **标注批大小 `BATCH=6`**：12 篇时一个坏转义会让整批 JSON 解析失败。
  `extract_json` 整批失败会逐个抢救顶层对象，`annotate_batch` 按字段完整性重问缺的那几篇。
- **cs.SE 合集有 60 篇没有公告日**：月初批量归档进来的，arXiv 不保留历史公告日，
  所以只出现在「全月」视图、不进日榜。**不要拿 `published` 去凑公告日**，那是错的数据。
- **`ai-venues/data/ledger.js` 27.8MB**（gzip 后约 10.7MB，加新两届前是 15.2 / 5.8MB）：刻意外置，别再内联回 HTML。
  中译只覆盖与软工相关的论文（55,026 篇里 4,579 篇），分级 8,736 篇，这是口径不是缺漏。
  迁入的前九届还夹着 75 篇 Position（ICML 2024）、151 篇期刊轨道论文（九届都有）、18 篇重复行（ICML 2026 15 篇、ICLR 2025 3 篇）和 1 条 workshop 日程
  （ICML 2026 的 Oral Presentations），是原始状态；新届次只收主会轨道，一篇一行。
  再加届次前先想好体积：GitHub 单文件上限 100MB，手机首屏要下完整个文件。
