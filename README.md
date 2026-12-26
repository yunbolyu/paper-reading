# paper-reading

论文合集网页：以**日榜**为主视图——arXiv 每个公告日一批论文，按证据强度 + 新颖性排序；
每篇配中文标题与摘要，以及**只依据论文自身内容**的客观评价。
纯静态，托管在 GitHub Pages，没有后端。

线上： https://yunbolyu.github.io/paper-reading/

## 这个仓库放什么

```
index.html                              合集总入口
assets/icon.svg                         站点图标（书签、标签页），每个页面都链接它
collections/
  arxiv-se-<YYYY-MM>/                   arXiv cs.SE 日榜，每月一个合集（2026-09 起）
    index.html                          合集页面（2026-09 这份是所有 arXiv 合集页的模板）
    data/papers.json                    论文数据（脚本生成，勿手改）
    data/meta.json                      统计与筛选项
  arxiv-cr-<YYYY-MM>/                   arXiv cs.CR（密码学与安全）日榜，结构同上
  se-venues/                            ICSE/FSE/ASE/ISSTA 2026 研究轨道 1,005 篇
    index.html                          页面（自 Conference Paper Atlas artifact 迁入；也是 sec-venues 页面的模板）
    data/ledger.js                      数据 3.4MB，外置
    data/order.js                       官网录用列表和日程的顺序（页面上的「官网列表 / 官网日程」），由 tools/fetch_se_order.py 生成
  sec-venues/                           IEEE S&P / USENIX Security / CCS / NDSS 2026 全部录用论文
    index.html                          页面（tools/make_sec_venues_page.py 从 se-venues 页面生成，勿手改）
    data/ledger.js                      数据，外置，结构与 se-venues 相同
  ai-venues/                            ICLR/ICML/NeurIPS 十一届主会（NeurIPS 2023 – ICLR 2027）55,026 篇
    index.html                          页面（自 AI Venue Ledger artifact 迁入）
    data/ledger.js                      数据 27.8MB，外置以便浏览器单独缓存；NeurIPS 2026 起的行由 tools/build_ai_venues.py 写入
    data/meta.json                      统计
  <以后的合集>/                          同样结构
annotations/
  arxiv-cr-<YYYY-MM>/                   cs.CR 逐篇标注的源文件（进仓库，可复核、可增量）
  arxiv-se-<YYYY-MM>/                   cs.SE 逐篇标注（2026-12 起；更早月份的标注在原作者的 vault 里，没进仓库）
  sec-venues/                           安全四大会：_papers.json 原始数据 + 逐篇翻译与归类
  ai-venues/<届次>.json                 AI 三大会新届次的逐篇标注（NeurIPS 2026 起；前九届的标注只在 ledger.js 里），规程在同目录 RUBRIC.md
  days/<slug>.json                      每个公告日的完整成员名单（换机器也能还原日榜归属）
  institutions/<slug>.json              一作机构（另抓论文首页标的，不来自 vault）
tools/build_site.py                     从本地 Obsidian vault 导出公开数据（cs.SE 2026-09 / 10 用过的旧链路，仅存档）
tools/fetch_arxiv.py                    抓 arXiv 某分类 recent 列表 + abs 页（增量），标公告日
tools/annotate_collection.py            新论文的中文翻译（sonnet）+ 客观评价（opus）+ 对照原文复核（opus），写 annotations/
tools/fetch_institutions.py             抓论文首页作者块，模型抽一作机构，写 annotations/institutions/
tools/build_collection.py               原始抓取 + 标注源 → 公开数据（不依赖本地 vault）
tools/make_cr_page.py                   从 cs.SE 页面模板生成 cs.CR 合集页（2026-09）
tools/make_month_page.py                生成新月份的 cs.SE / cs.CR 合集页（同一份模板）
tools/build_se_venues.py                从 Atlas 原始数据导出 SE 四大会公开数据（挡掉个人相关度字段）
tools/fetch_se_order.py                 抓 SE 四大会官网的录用列表顺序和日程 → se-venues/data/order.js（对不上就报错）
tools/sec_taxonomy.py                   安全四大会的主题树（11 主题 / 56 子题）与标签
tools/fetch_sec_venues.py               把浏览器里抓的四个会官网录用列表清洗合并成 annotations/sec-venues/_papers.json
tools/match_arxiv.py                    按标题在 arXiv 搜预印本补摘要（S&P / CCS 官网没有摘要）
tools/annotate_sec_venues.py            安全四大会的中译（sonnet）+ 主题归类（opus）+ 复核（opus）
tools/build_sec_venues.py               原始数据 + 标注 → collections/sec-venues/data/
tools/make_sec_venues_page.py           从 se-venues 页面生成 sec-venues 页面
tools/fetch_ai_venues.py                抓 ICLR / ICML / NeurIPS 某一届主会的录用论文（会议官网；官网没出时用公开的 OpenReview 快照）
tools/build_ai_venues.py                元数据 + 标注 → 合并进 collections/ai-venues/data/（幂等，不动已有届次）
tools/latex_text.py                     英文标题 / 摘要里的 LaTeX 转成纯文本（build_ai_venues 用；直接运行会跑自带的用例）
.github/workflows/deploy.yml            只负责部署
```

## 客观评价怎么来的

每篇论文除翻译外，还有六项**只看论文内容**的标注：

| 字段 | 含义 |
|---|---|
| `contribution_type` | 新方法 / 新工具 / 基准数据集 / 实证研究 / 综述 / 立场 / 理论 / 复现 |
| `evidence_strength` 1–5 | 只看样本与数据规模、有无 baseline 与对照、有无统计检验、是否多设置复现 |
| `evidence_note` | 打这个分的具体依据（写出规模、baseline、检验等事实） |
| `novelty` 1–5 | 相对已有工作的新颖程度 |
| `novelty_note` | 新在哪里，或为何不新 |
| `scope` | 结论在什么语言 / 数据集 / 模型 / 规模下成立 |
| `limitations` | 最主要的局限 |
| `artifact` | 代码或数据是否公开 |

评分**不代表「值不值得读」**——那取决于读者在做什么。提示词里明确禁止使用
「值得读」「必读」这类面向特定读者的措辞。

## 一作机构

arXiv 的元数据里**没有**机构字段（提交时可选，几乎没人填），OpenAlex / Semantic Scholar
继承的也是空的——实测 50 篇里分别只有 1 篇、0 篇有一作机构。所以机构只能从论文首页取：

优先抓 `arxiv.org/html/<id>` 的作者块，没有 HTML 版就退回 PDF 首页（`pdftotext -f 1 -l 1`），
再由模型定位**第一作者**的那一条。纯正则做不了这件事——同一个作者会挂系/大学/邮编三个
并列条目，实验室和大学之间可能没有分隔符，上标 `34` 是 3 和 4 不是 34，
`N Corresponding author.` 长得和编号机构条目一模一样，邮箱域名还会指向别的作者。
HTML 版有时会丢掉作者后面的编号：看不出一作对应哪个机构时不按顺序猜，下一次运行改看 PDF 首页。

结果按篇存在 `annotations/institutions/<slug>.json`，含原始机构串与置信度，可复核。
**只发 high / medium，低置信度留空**：机构挂错是对论文作者的错误归属，比空着严重。
机构只在卡片上作事实展示，**不参与排序，也不做筛选项**——它是论文的属性，不是质量信号。

## 日常更新

抓取和 AI 标注在本地跑（不需要往 GitHub 放任何 API key），推上来后 Actions 自动部署。
cs.SE 与 cs.CR 自 2026-12 起走同一条仓库自足的链路（cs.SE 更早的月份用的是原作者 vault 里的脚本，见 CLAUDE.md）：

```bash
# 1. 增量抓 recent 窗口里的新论文（已抓的不重抓；本机没有原始缓存时从已发布数据还原）
#    只跟 recent、不回头补旧月时加 --ignore-other-months（窗口里别的月份没收齐只警告不报错）
python3 tools/fetch_arxiv.py --category cs.SE --month 2026-12 --ignore-other-months
python3 tools/fetch_arxiv.py --category cs.CR --month 2026-12 --ignore-other-months

# 2. 新论文的翻译（sonnet）+ 分类评级（opus）+ 复核（opus），只做日榜上还没标的；断了重跑只补缺的
python3 tools/annotate_collection.py --category cs.SE --month 2026-12
python3 tools/annotate_collection.py --category cs.CR --month 2026-12

# 3. 一作机构（跑两次：HTML 版里没找到的，第二次改看 PDF 首页；都看过了会直接结束）
python3 tools/fetch_institutions.py --slug arxiv-se-2026-12
python3 tools/fetch_institutions.py --slug arxiv-cr-2026-12

# 4. 合成公开数据（某个公告日全部标完，这个日榜才会出现），推上去
python3 tools/build_collection.py --category cs.SE --month 2026-12
python3 tools/build_collection.py --category cs.CR --month 2026-12
git add -A && git commit -m "update 2026-12" && git push
```

两个分类的抓取都会打 arxiv.org，**不要同时跑**（各自限速 3.5s/请求，并发就翻倍了）。

### 安全四大会合集（sec-venues）

会议官网的录用列表在云端环境里抓不到（出口策略拦），是在浏览器里抓下来存到 `.cache/sec-venues/` 的
（格式见 `tools/fetch_sec_venues.py` 开头）。之后：

```bash
python3 tools/match_arxiv.py --titles .cache/sec-venues/sp2026.titles.txt --out .cache/sec-venues/sp2026.arxiv.json
python3 tools/match_arxiv.py --titles .cache/sec-venues/ccs2026.titles.txt --out .cache/sec-venues/ccs2026.arxiv.json
python3 tools/fetch_sec_venues.py          # → annotations/sec-venues/_papers.json
python3 tools/annotate_sec_venues.py       # 中译 + 归类 + 复核，逐篇写 annotations/sec-venues/
python3 tools/build_sec_venues.py          # → collections/sec-venues/data/
python3 tools/make_sec_venues_page.py      # 页面从 se-venues 模板生成（改页面改模板）
```

### AI 三大会合集（ai-venues）

加一届（或在官网数据更新后刷新一届）：

```bash
python3 tools/fetch_ai_venues.py --edition "ICLR 2027"    # → .cache/ai-venues/iclr-2027.papers.json
# 逐篇标注写进 annotations/ai-venues/iclr-2027.json，键是 OpenReview forum id
python3 tools/build_ai_venues.py --edition "ICLR 2027"    # → collections/ai-venues/data/，页面不用改
```

只收主会轨道，一篇论文一行。标注的覆盖范围和前九届一致：相关度每篇都有；翻译、要点、与软工的关系只做判定为相关的论文；
评级覆盖相关论文与全部 Oral / Spotlight。子领域先按会议官方 topic 映射，映射不唯一或没有 topic 的才按内容判断。
怎么判、怎么写见 `annotations/ai-venues/RUBRIC.md`。标注不齐时 build 不写文件，把缺的列在 `.cache/ai-venues/<届次>.todo.json`。

**ICLR 2027 目前是暂定状态**：录用结果 2026-12-16 刚出，iclr.cc 还没有论文数据，作者（双盲未解除）、Oral / Spotlight、官方 topic 都是空的，
子领域全靠内容判断，所以不计入领域占比。iclr.cc 放出论文页面后重跑上面两条命令：作者、荣誉、归类自动补上；
新评为 Oral / Spotlight 而又与软工无关的论文要补评级，新出现的论文要标注，build 会列出来，补完再跑一次；改过标题或摘要的也会列出来，等文件写出来之后再复核。

### 换月

每个月第一个公告日出来时（如 10-01）：

```bash
python3 tools/make_month_page.py --month 2026-10     # 生成两个合集页，并把月份加进首页 ARXIV_MONTHS
```

之后日常命令里的 `--month` / `--slug` 换成新月份。recent 窗口会同时含上个月最后几天和本月头几天：
**上个月的先按上个月跑完**（`fetch_arxiv.py` 发现窗口里别的月份没收齐会报错提醒；已滚出窗口的用 `--catchup` 补；
决定不补了就加 `--ignore-other-months`，并在首页 `ARXIV_NOTES` 里给那个月标「不完整」——2026-10 就是这样处理的）。

本地预览：

```bash
python3 -m http.server 8000
# 打开 http://localhost:8000/
```

## 隐私

- **读者的阅读进度默认只存在自己浏览器的 localStorage 里。** 本站没有后端、没有数据库、不做统计。
- 想跨设备的读者可以在合集页点「同步」，贴一个自己的 GitHub fine-grained token
  （只需 `Gists: Read and write`），进度写进**读者自己账号下的一个 private gist**。
  token 只存在读者本机，只发往 `api.github.com`，随时可在 GitHub 吊销。
- arXiv 日榜从 **2026-09 起按月发布**（每月一个合集），更早的月份不发。导出脚本用字段白名单，
  并且显式拦截 `relevance` / `why` / 每日每周综述等带个人视角的字段；
  部署流程里还有一道同样的检查，泄漏就直接让构建失败。

## 免责

翻译和评价由模型生成，可能有误或过时，请以论文原文为准。
数据来自 [arXiv cs.SE](https://arxiv.org/list/cs.SE/recent) 与 [arXiv cs.CR](https://arxiv.org/list/cs.CR/recent)，版权归原作者所有。
