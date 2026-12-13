# 投研系统 — 宪法

## 项目
投资研究系统，A/港/美股。AI agent 驱动 ingest ↔ query 循环持续积累投研知识。
VL 单页报告（`build.py` 8 步流水线）是其中一个子功能。

### Wiki 双轨架构
```
research-wiki/
├── raw/                       原始资料，只进不改
│   ├── vl/                    VL 项目内部
│   │   ├── articles/          VL 项目通用文章
│   │   ├── akshare-reference/ 数据源参考
│   │   ├── tdx-reference/
│   │   ├── karpathy-reference/
│   │   └── vl-reference/
│   └── research/              投研原始资料
│       ├── articles/          通用文章
│       └── <code>/            按标的的原始资料
├── vl/                      VL 项目内部 wiki
│   ├── index.md              索引
│   ├── overview.md           概述
│   ├── log.md                操作日志
│   ├── concepts/             核心概念
│   ├── modules/              代码模块
│   └── entities/             实体（数据源/工具）
└── research/                  投研 wiki
    ├── index.md              索引（按标的 + 按主题）
    ├── overview.md           概述
    ├── log.md                操作日志
    ├── 消费/ 医疗/ 周期/ 制造/ 科技/   标的目录（五组容器，2026-11-19 起与 raw/research 对齐）
    │   └── <code>/           标的
    │       ├── overview.md   数据目录
    │       ├── thesis.md     投资 Thesis
    │       ├── industry-chain.md 产业链全景
    │       ├── operating-metrics.md 运营指标
    │       └── research-reports.md  券商研报索引
    ├── AI软件/               具体行业容器（不动）
    ├── 本地/                 广深名单池
    ├── 感悟/                 投资感悟
    ├── 疯狂的里海/           作者案例专题
    └── articles/             通用投研文章（与 vl/ 同构）
        ├── concepts/         投资概念与框架
        ├── entities/         人物/机构
        ├── papers/           论文与参考书目
        └── synthesis/        综合分析
```

### 🔴 命名空间规则

**vl/** — VL 项目内部文档：
- 模块代码、流水线概念、数据源实体等
- 结构与 `research/` 并行，两者交叉链接互通

**research/** — 投研 wiki：
- 标的专项 → `research/<五组>/<code>/`（消费 / 医疗 / 周期 / 制造 / 科技；overview / thesis / industry-chain 等）
- 具体行业 → `research/AI软件/<code>/`（不动）
- 专题 → `research/本地/`、`research/感悟/`、`research/疯狂的里海/`
- 通用知识 → `research/articles/concepts|entities|papers|synthesis/`
- 必须有 `index.md`、`overview.md`、`log.md`
- 🔴 新增标的的 wiki 页面一律建在 `research/<对应五组>/<code>/` 下，与 `raw/research/<同组>/<code>/` 对齐

**raw/** — 原始资料，只进不改：
- VL 项目相关 → `raw/vl/articles/`
- 投研通用话题/文章 → `raw/research/articles/`
- 标的专项 → `raw/research/<五组>/<code>/`（消费 / 医疗 / 周期 / 制造 / 科技）
- 数据源/工具参考 → `raw/vl/<source>-reference/`

两个 wiki 通过交叉链接互通，共享 `data/` 数据层。

### 🔴 md 源层与两条发布链路（不可违背）

**核心分层：内部收录与电脑查看以 md 为主；对外发布有两条独立渠道，各自渲染。** 分层靠部署边界落地，不靠继续加目录层级。

| | 渠道 A：github.io 网站 | 渠道 B：公众号 |
|---|---|---|
| 输入 | `research-wiki/` 与 `report/` 的 md 源层 | `publishing/wechat/<文章名>/` 的源稿 md（frontmatter `title` **必填**；`cover` 可选，不配封面图时不写该字段） |
| 工具 | `generate_reading.py`、`generate_wiki_index.py` 服务端预渲染 | `wenyan-cli`（wechat-publisher skill）：`wenyan publish -f article.md` |
| 产物 | `report/**/*.html`、`research-wiki/index.html` + `view/**` → 进 `_deploy/` | 微信草稿箱（不在本仓库、不走 Pages） |
| html 的角色 | **真正的发布物** | `*-preview.html` 是 wenyan 渲染的**预览副产物**，本地查看用 |

**md 源层（内部，收录 / 查看 / wiki 溯源，不对外发布 html 之外的原始稿）**：
- `research-wiki/raw/`（原始资料，只进不改）、`research-wiki/research/`、`research-wiki/vl/`
- `report/可转债/转债-三券收益率汇总.md`（wiki「跟踪」tab 数据源）、`report/名创优品/09896-结构画像.md`（手工结构化分析）
- `publishing/wechat/<文章名>/*.md`（渠道 B 的发布输入）

**`report/` 按公司名组织**（目录名取 `config.STOCKS[code]['name']`，110 个无重名；不可用 `pdf_name()`，B 股会撞车）：
```
report/<公司名>/
├── VL.html          value-line 单页
├── reading.html     阅读报告（站点版）
└── analysis/        专题分析页，数量多才建；平铺、文件名不带公司名前缀
```

- 🔴 **流水线的 Markdown 中间产物不落盘**：`generate_reading.py` 的 `build_reading_report()` 产出仅在内存中作 `build_reading_html()` 输入，只写 `reading.html`。原 `report/reading/<code>.md` 属总结性过程产物、无投研出处价值，已删；wiki 的数据出处一律指向 `data/db/<code>.db` / 年报 PDF 原文 / raw 原始资料，不得引用自动生成的评论段落当来源。

- 🔴 **内部 md 不上站**：`.github/workflows/deploy.yml` 用 `rsync --exclude='*.md' --exclude='*.miora'` 且只拷 `research-wiki/index.html` + `view/`；`publishing/` 整个不参与 Pages 部署。新增顶层产物必须同步 `paths` 与站点导航（`report/index.html` 由 `scripts/generate_index.py` 生成，须改脚本后重建，不手改）。
- 🔴 公众号物料一律建在 `publishing/wechat/<文章名>/`，源稿、封面（如有）、`.miora`、预览同放一处，不得分家；渠道 A 的页面**不得链接到** `publishing/` 下的 preview，应链到 `research-wiki/view/` 中的对应站点页。
- 🔴 **渠道 B（公众号）不带内部标注**：wiki 溯源用的 🟢/🟡/🔴 证据强度标记、`（🟢 2019 演讲）` 一类出处括注，以及「标注：🟢 原文/披露值可直引…」「证据强度标注」「以下为 🟡 我的推断」这类说明段，只属于 md 源层（内部核查用）；生成公众号源稿与 `*-preview.html` 时一律剥离，不对外露出标记。数字仍须准确、出处仍在内部 md 保留，只是不在渠道 B 的正文里出现。
- 🔴 **内部修订史不进渠道 B**：「被推翻的旧观点（存证，不删）」「理解偏离的存证」「本篇的边界」「待补资料」「参见」等内部存证与注记段同样不进公众号源稿与 `*-preview.html`——读者不共享 wiki 的修订过程，出现即无意义。宪法「被覆盖/推翻的旧版页不删、留原处加横幅」约束的是**页面文件**，不要求把存证文字带进发布物。
- 🔴 **跨稿/站内导航指针不进渠道 B**：`[[wiki 链接]]`、`展开见 X`、`见 X 与主篇 §六`、表格里的「披露值，见 X」等，微信正文不支持站内链接，剥成纯文字后读者点不到也搜不到，一律删页面名指针（保留论证）；**篇内 § 编号可留**，因本文有对应 H2/H3 可定位。
- 渠道 B 工具落在 `.codebuddy/skills/wechat-publisher/`（2026-12-13 从 WorkBuddy skills-marketplace 装回，已清除第三方硬编码路径、凭证源改为项目 `.env`）。`wenyan` 需 `npm install -g @wenyan-md/cli`，不随仓库分发；`WECHAT_APP_ID`/`WECHAT_APP_SECRET` 一律放 `.env`（.gitignore），并把公网 IP 加入公众号白名单。
- 🔴 被覆盖/推翻的旧版页不删，留在原处，但**页首必须加横幅**写明被哪版取代、链接到新版；索引页标「历史版本」。wiki 沉淀页的 sources 引用路径随之更新。
- 例外：非标的的**主题型报告**按主题建目录（如 `report/可转债/`），不按公司名。其中 `report/可转债/转债-三券收益率汇总.md/.html` 是 `scripts/generate_wiki_index.py` 的 `TRACK_REPORTS` 硬编码的 wiki「跟踪」tab 数据源，属活文件；移动时须同步脚本路径与 `.workbuddy/md2html_report.py` 的 SRC/DST。
- 过渡期：`scripts/generate_index.py` 的卡片链接做兼容探测（`VL.html`/`reading.html` 优先、回退旧名）；106 个标的改名完成后删该分支。

> 2026-12-13：泡泡玛特 4 个专题页与公众号物料原先散在 `report/`，线上是孤儿页（HTTP 200 但无导航入口）；先归位到 `analysis/` 与 `publishing/`，再按公司名重组 `report/`、以部署边界落地 md/html 分层。不可再犯。

### 共享数据（AI 可在 ingest/query 中读取）
| 资产 | 位置 | 内容 |
|------|------|------|
| 财务数据库 | `data/db/<code>.db` | 9 表：三大报表 + 指标 + 分红 + 行情 + 营收拆分 |
| 年报 PDF | `data/pdfs/<中文名>/` | 500+ PDF 年报/中报/季报（目录按中文公司名，如 `data/pdfs/山东赫达/`；目录内文件名仍为 `<code>_<年>_<期>.pdf`，`pdf_downloader` 靠文件名做「已存在则跳过」） |
| 券商研报 | `ak.stock_research_report_em(symbol)` | 东方财富-个股研报列表（机构/评级/日期/盈利预测），PDF 不可直链下载 |
| 汇率 | `data/db/fx_rates.db` | HKD/CNY 每日汇率 |
| 标的配置 | `config.py` | 42 只标的的基本信息 |

### 工作流
1. **Ingest**：原文全文 → `raw/` → 读取 → 创建 wiki 页面（不可跳过任何一步）
2. **Query**：从 wiki 提取观点，结合 DB/PDF 数据验证
3. **Wiki**：结果写回，更新 index + log

## 🔴 入库规范（不可违背）
**raw/ 入库必须保留来源链接。** 原始资料标注了来源（微信公众号 / 网页 / PDF / 播客等）的，链接必须一并保存到 raw 文件头部元数据，格式 `> 原文链接：<url>`。
- 禁止只记来源名称不记链接（如"微信公众号「XX」"但无 `mp.weixin.qq.com/s/...` URL）
- Ingest 时原始资料自带链接 → 完整保留，不得丢弃
- 缺失 → 主动向用户索要或 web_search 搜索补齐；确实找不到则标注"原文链接待补"
- 转载链接（雪球/虎扑等）可作过渡，找到公众号原文后替换

> 2026-08-20：《本汤普森_2026_BenThompson播客-AI融资与科技巨头护城河.md》只有来源名「我有充足的时间」无链接，已列为规范，不可再犯。

### 🔴 raw 入库结构模板（不可违背）
**raw 文件按"头部元数据 → 摘要 → 正文"三段式入库**，统一模板见 `research-ingest` skill（`.codebuddy/skills/research-ingest/`）：

```markdown
# <标题>（<资料类型>）

> 来源：<平台>「<公众号/账号名>」\
> 原文链接：<url>\
> 作者：<作者/整理者>\
> 发布时间：YYYY-MM-DD HH:MM（修改于…）\
> 会议信息：<公司> <类型>，YYYY-MM-DD，约N分钟\
> 参会管理层：<姓名（职务）>\
> 原始来源：<材料来源>

---

## 摘要

> 核心话题：<话题A> · <话题B> · <话题C>

**一句话核心**：<最关键信息，核心结论加粗>

**关键数据**：

- <指标> **<数值>**（<同比>）
- <指标> **<数值>**（<同比>）

**核心矛盾**：

1. <矛盾1>
2. <矛盾2>

**跟踪要点**：

1. <要点1>
2. <要点2>

## 正文

一、管理层陈述

**发言人**：<原话>

二、问答环节

**Q1 <主题>（<机构>）**

**提问人（机构）**：<问题原话>

**发言人**：<回答原话>
```

- 头部元数据：来源 / 链接 / 时间 / 人物齐全，可追溯（链接强制保留，见上）
- 头部元数据**每行末尾加 `\`**（Markdown 硬换行）：连续 `> ` 行属软换行会被渲染器合并成一段，导致"来源/链接/作者/时间"挤成一行；行尾双空格会被编辑器自动 trim，故统一用 `\`
- 摘要：结构化分点 + **关键数据与核心结论加粗**，3 分钟读完核心（一句话核心、关键数据、核心矛盾、跟踪要点）
- 正文：**发言人加粗**；问答环节按 `Q1 主题（机构）` 编号小标题，便于定位；原文完整保留不丢失

> 2026-08-22：《泡泡玛特/2026-08-20-中期业绩发布会完整逐字稿.md》确立三段式模板 + 突出重点格式。不可再犯（只有标题无元数据 / 无摘要 / 丢原文 / 大段平铺无加粗无分点）。
> 2026-09-11：元数据行加行尾 `\` 硬换行纳入规范，全库 47 个 raw 文件已统一。不可再犯（元数据多行被渲染成一段）。

### VL 流水线（不可修改其流程）
`build.py` → `engine.py` → `report/`。入口、8 步、输出格式、估值方法均不动。

### 🔴 新增标的必须创建 `business_commentary.py`
每个标的在 `scripts/<code>/` 下**必须**有 `business_commentary.py`，定义 `build()` 函数返回 `{"business": "...", "commentary": ["p1","p2","p3","p4","p5"]}`。
- business：1 段公司概述 + 最新年核心数据
- commentary：5 段 AI 评论（经营分析 / 现金流与资本配置 / 盈利质量与护城河 / 估值分析 / 催化剂）
- 所有数据引用 `metrics`、`revenue_structure`、`cagr`、`spot` 参数，不硬编码
- 不含可比公司 PE 中枢、行业规模等 DB 中不存在的数字，此类数据必须引用年报或外部来源

## 🔴 安全（不可违背）
**严禁硬编码任何密钥 / Token / 密码。** 凭证一律 `.env` + `os.getenv()`。
- 写新模块：确认凭证从 `.env` 读
- `git commit` 前：`git diff --staged` 无真实 token
- 发现硬编码：`git filter-branch` 清历史 + force push

> 2026-06-13：`tdx_client.py` 泄露 Bearer Token，已修复。不可再犯。

## 🔴 投研数据（不可违背）
**严禁编造任何数据。** 所有投研输出中的数字必须准确，且注明出处。
- 数据来源优先级：年报 PDF 原文 > `data/db/<code>.db` > `report_data.json` > IMA 知识库原始资料
- 无出处 = 不可用。标注"未知/待查"优于凭空估算
- 市场份额、行业规模、单价区间等不可从 DB 直接得出的数字，必须引用外部原文
- 引用格式：`（来源：<文件名/API/IMA kb 名称>）`

> 2026-06-19：宇通客车分析中编造市场保有量/份额/单价数据，已纠正。不可再犯。

## 🔴 研报拉取（不可违背）
**研报拉取优先级：用户手动传入 > web_search 搜索 > AKShare 列表参考。**

1. **AKShare 拉列表**：`ak.stock_research_report_em(symbol)` → 获取研报列表（机构、评级、日期、盈利预测），**PDF 直链不可直接下载（东方财富反爬），仅作索引参考**
2. **web_search 搜内容**：根据研报标题 + 机构名搜索转载/摘要，web_fetch 获取全文
3. **用户手动传入（最高优先）**：若检测到用户通过对话粘贴研报原文，直接使用，跳过步骤 1-2
4. **禁止**：手动从东方财富/同花顺网页逐条翻找复制；在 PDF 直链下载上反复尝试（已验证不可行）

> 2026-06-23：TCL中环尝试 playwright 下载 PDF 反复失败（反爬 + embed 渲染），此后放弃 PDF 直链下载路线。AKShare 列表 + web_search 转载文章为务实路径。

## 🔴 AI 行为准则（不可违背）
**AI 辅助投研对话中，严禁编造任何信息。**
- **严禁编造名人引语**：任何带引号的芒格/巴菲特/其他人物的引语，必须先查证，查不到出处就说"未找到出处"。不得为了论证效果而编造。
- **不确定的就说不知道**：不为了解释的完整性而填充自己不确定的内容。区分"有证据的"和"推测的"，标注清楚。
- **禁止先画靶再找证据**：不做 presentation，做研究。论证链条断了就承认断了，不强行凑齐。
- **概念区分要准确**：不同物种（三丽鸥模式 vs 日本动漫模式）不可混为一谈。混淆概念比不知道更危险。

> 2026-08-04：对话中多次编造芒格引语、混淆三丽鸥与日本动漫模式、编造"汉字培养视觉模因敏感度"假说。此后加入 AI 行为准则，不可再犯。

## 环境
Python `.venv\Scripts\python.exe`，依赖 `requirements.txt`，凭证 `.env`（.gitignore）。
