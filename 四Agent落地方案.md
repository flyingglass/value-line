# value-line 四 Agent 落地方案（v1.0）

> 2027-01-01 · 存放于 value-line 仓库根：`四Agent落地方案.md`。状态：方案已定，仓库尚未按此改造。
> 组织范式取自 `C:/LY/Repo/gitlab/mdd-transcode-ops-agent`（单 Agent = 一个 Git 共享记忆仓：AGENTS.md + docs/decisions/specs/issues/test-reports/handovers + experts）

---

## 0. 一页总览

| # | Agent ID | 中文名 | 一句话使命 | 写边界（唯一可写） |
|---|---|---|---|---|
| 1 | `data-room` | 数据和资料室 | 让任何 Agent 要的数据与原文**找得到、说得清出处、看得出新旧** | `data/**`、`research-wiki/raw/**`、取数与抽取脚本（`config.py`、`pdf_downloader.py`、`fetcher.py`、`fetch_*.py`、`extract_*.py`） |
| 2 | `research` | 产业与公司研究 | **先链后公司**，产出带出处的判断（行业页/公司页/一页纸/命题） | `research-wiki/research/industries/**`、五组/AI软件/本地/可转债目录、`research-wiki/research/articles/synthesis/**`、`scripts/<code>/business_commentary.py` |
| 3 | `method` | 方法论框架 | 把书/文章/实战炼成**多视角的尺子**（检查单 + 评分锚点 + 适用边界） | `research-wiki/research/articles/{concepts,entities,papers}/**`、`research-wiki/research/疯狂的里海/**`、`research-wiki/frameworks/**` |
| 4 | `output` | 发布与心得 | 把研究变成**可交付物**（VL/阅读页/专题/公众号）+ 定期复盘心得 | `report/**`、`publishing/**`、`research-wiki/view/**`、`research-wiki/research/感悟/**`、`research-wiki/ledger/**`、`research-wiki/vl/**` |

**拓扑**：一个 value-line 仓，四个 Agent 家目录：

```
C:/LY/Repo/llm/value-line/
├── AGENTS.md                    # 总则 + 总路由表（取代两份分叉宪法）
├── README.md
├── agents/
│   ├── ROUTING.md               # 4 Agent 路由表（唯一跨 Agent 路由）
│   ├── data-room/               # 每个 Agent 一个自包含家目录（见 §4）
│   ├── research/
│   ├── method/
│   └── output/
├── data/  research-wiki/  report/  publishing/  scripts/   # 资产原地不动
```

- 家目录**自包含**：将来要拆成独立仓/独立专家包，整目录 lift 即可；
- 共享资产不搬家（`data/`、`research-wiki/`、`report/`、`publishing/`），只按 §2 写边界分主；
- 每个家目录里 `experts/` 放「专家卡」，**现在 1 张（自己）**；将来拆多个专家只加卡 + 加路由行，结构不动。

---

## 1. 五遍检查：每次改了什么

| 遍 | 最初想法       | 发现的问题                                         | 修正                                                                    |
| - | ---------- | --------------------------------------------- | --------------------------------------------------------------------- |
| 1 | 按你 4 条一人一块 | 三处归属重叠：一页纸算研究还是发布？`synthesis` 算研究还是方法？新文章谁入库？ | 定口径：**判断归研究、包装归发布、原文归资料室、概念/尺子归方法**                                   |
| 2 | 4 个独立仓     | 共享资产（data/report/wiki）会双写、4 处 sync            | 改**一仓四家目录**；将来 lift 仓                                                 |
| 3 | 路由 = 4 选 1 | 现在 4 个没歧义，将来一拆专家就乱                            | 路由两段查表：**意图→Agent**（根）+ **子意图→专家**（各 Agent §8），拆专家不改结构                |
| 4 | 只说职责       | 没回答「按 Agent 方式怎么组织」                           | 统一 9 件套骨架 + 每个 Agent 的 `docs/decisions/issues/test-reports` 具体放什么（§4） |
| 5 | 想照搬命题卡/六道门 | 你说先简单、别复杂；且现在动不了那么多                           | 砍到只留**写边界 + 路由 + 资料台账**；命题/评分锚点作为各 Agent 的 docs 内容，不立新制度              |

覆盖检查：你的 5 条目标 → ①资料室=A1；②链→公司=A2；③框架=A3；④感悟=A4（台账+复盘）；⑤产出=A4（渲染/发布）+A2（一页纸/判断）。**无遗漏、无重叠。**

---

## 2. 四个 Agent 的职责与边界

| 维度    | `data-room` 资料室                 | `research` 研究                                          | `method` 方法              | `output` 发布与心得                         |
| ----- | ------------------------------- | ------------------------------------------------------ | ------------------------ | -------------------------------------- |
| 回答的问题 | 有什么？新不新？出自哪？                    | 这条链/这家公司怎么回事？值多少？                                      | 该用哪把尺子问？这把尺子什么时候不灵？      | 怎么让人看懂？这一步错在哪？                         |
| 输入    | 外部源（AKShare/公告/PDF/公众号/书/纪要/雪球） | A1 数据包 + A3 视角卡 + 用户问题                                 | A1 原文 + A2 的实战反馈         | A2 结论包 + A3 规则                         |
| 输出    | db / PDF / raw / 资料台账 / 别名表     | 行业页 · 公司页 · 命题 · 一页纸 · synthesis · business_commentary | 框架卡（含适用/不适用/反例）、概念页、评分锚点 | VL · reading · 专题页 · 公众号 · 感悟 · 季度复盘台账 |
| 不做    | 不下结论、不写公司页                      | 不碰 data/、不写框架页、不改发布格式                                  | 不给买卖结论、不改数据              | 不改数字、不改判断、不碰 data/ 与 raw               |
| 写     | 见 §0                            | 见 §0                                                   | 见 §0                     | 见 §0                                   |
| 只读    | 全部                              | data/db、raw、frameworks、report                          | data/db、raw、公司页          | data/db、公司页、frameworks                 |

**交叉灰区已明确**（防止双写）：

- 一页纸（判断版）→ **A2**；VL 单页（数据版）+ reading → **A4**（A4 只渲染不改数字）
- `articles/synthesis` → **A2**；`concepts/papers/entities/疯狂的里海` → **A3**
- 新文章/书/纪要 → **A1 入库（raw 三段式）**；**A3** 再读、出概念/框架；如涉某链/公司，A2 回链
- `research/感悟/` 与 `ledger/` → **A4**；`frameworks/` → **A3**；`synthesis` → **A2**
- `scripts/<code>/` 内：采集脚本（`fetcher/pdf_downloader/extract_*`）归 **A1**；`business_commentary.py`（业务评论）归 **A2**

---

## 3. 资料室（A1）要管理什么：资料盘点

> 按 2027-01-01 仓库实盘点（脚本可重生成，落地时写进 `agents/data-room/docs/data-map.md`）

| #  | 资料           | 位置                                                      | 现有量                                                                                            | 现状/问题                                                             | 管理要求                                     |
| -- | ------------ | ------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------- |
| 1  | 标的配置         | `scripts/config.py` STOCKS                              | **107** 只（cn 70 / hk 33 / us 4）                                                                | CODEBUDDY 还写 42 只（过期）                                             | 别名表：代码↔中文名↔英文名↔pdf_code（如 200596→000596） |
| 2  | 财务数据库        | `data/db/*.db` + `fx_rates.db`                          | **108** 个；每库 9 表：meta/spot/kline/income/balance/cashflow/indicators/dividend/revenue_structure | **93/107 未到当前应披露期**（cn 67/70 未到 2026Q3；hk 22/33 未到 2026H1；us 4/4） | 要一张台账：每标的 `as-of` 报告期、缺失表、下次应补时点         |
| 3  | 年报/中报/季报 PDF | `data/pdfs/<公司名>/`                                      | **106** 个非空目录（200596 共用 000596；共 500+ PDF）                                                     | 本地 7.8G，`.gitignore` 不入库                                          | 文件名 `<code>_<年>_<期>.pdf`；缺失登记在台账         |
| 4  | 公告/披露 JSON   | `data/disclosure/*.json`                                | **24** 份                                                                                       | 主要集中在 22 只「未产 VL 的跟踪池」（18 重叠）                                     | 只作核查底稿，不冒充年报                             |
| 5  | 行业分类         | `data/sw_industry/`                                     | 7 个文件（申万 2021 分类，快照 2026-11-11）                                                                | 目前没人引用（无行业页）                                                      | 供 A2 建 `industries/` 时做初稿                |
| 6  | 原始文章/书籍/访谈   | `research-wiki/raw/research/**`                         | 138 个 md（含 vl 38）                                                                              | 19 个公司目录；命名与 config 不一致（中海油/中芯国际/TME/GOOGL…）                      | 三段式模板 + 链接强制；**只进不改**                    |
| 7  | raw 配图       | `data/assets/**`                                        | 已入库（PNG/JPG）                                                                                   | —                                                                 | 路径与 raw 配对引用                             |
| 8  | 雪球/临时        | `data/xueqiu/`、`data/xq_*`、`data/tmp/`                  | 少量                                                                                             | 草稿性质                                                              | 归 tmp，定清理规则                              |
| 9  | 待建台账         | `data/ledger.json`（新）                                   | 无                                                                                              | **现在看不出谁过期**                                                      | as-of / 缺表 / 缺 PDF / 下次应补 / 来源快照         |
| 10 | 研究产物（非 A1）   | `research-wiki/research/**`、`report/**`、`publishing/**` | —                                                                                              | —                                                                 | 归 A2/A3/A4，A1 只读                         |

**资料室的三条规矩**：① 原文只进不改，派生态要标出处；② 一物一主（写边界表），别名只能通过别名表；③ 台账必须机器可读（`data/ledger.json`）+ 人工可读（`docs/data-map.md`）。

---

## 4. 每个 Agent 按「Agent 的方式」组织：9 件套骨架

每个 Agent 家目录 `agents/<id>/` 统一：

```
agents/<id>/
├── AGENTS.md        # 唯一规矩源，8 节：①覆盖范围与基线 ②怎么做（SOP/命令） ③写操作分级 L1-L4+红线
│                    #   ④本家目录约定（谁写/何时写） ⑤任务完成五件套 ⑥维护协议（事件→更新哪）
│                    #   ⑦验收清单（6-8 条） ⑧入口路由（子意图→专家/文档）
├── README.md        # 纯导航，不复制规矩；提交方式（add/commit/push）
├── docs/            # 本 Agent 的领域知识（人工可读）
├── decisions/       # ADR：选了什么 + **放弃了哪些方案及原因**
├── specs/           # 本 Agent 能力范围与验收
├── issues/
│   ├── runbook.md      # 排错 SOP + 案例区（append-only）
│   └── risk-register.md # 待确认项 / 已知缺口
├── test-reports/    # 怎么验证的、结果
├── handovers/       # 已完成/遗留/下一步
├── experts/         # 专家卡（现在 1 张=自己；以后拆分只加卡）
└── data/ scripts/   # 仅本 Agent 私有（共享资产在仓根，不复制）
```

**每个 Agent 的初始目录内容（展开记录）**

| Agent            | docs/ 初始写什么                                                                                                | decisions/ 初始 ADR                                      | issues/ 初始内容                                                          | specs/                 |
| ---------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ | --------------------------------------------------------------------- | ---------------------- |
| **A1 data-room** | `data-map.md`（§3 盘点）、`refresh-guide.md`（每类怎么更、as-of 口径、接口坑）、`alias-table.md`（代码↔名↔pdf_code）                | ①pdf/ disclosure 不入 git ②别名表机制 ③raw 三段式与链接强制 ④原始 vs 派生 | runbook：AKShare 字段/接口坑、PDF 下载失败、左栏「—」追到哪个表；risk：93 只过期清单、缺 PDF 200596 | 资料室能力范围（覆盖哪些源/更新频率/验收） |
| **A2 research**  | `research-sop.md`（先链后公司 N 步）、`industry-index.md`（链→公司清单）、`one-pager-spec.md`（≤3 变量/来源/反证）                  | ①行业链为一级节点 ②公司页只写自己在链上的位置 ③一页纸归研究 ④先问后查（来自 A3 的视角卡）     | runbook：估值/证据核对、数字回查（db/PDF）；risk：22 只无 VL、81 家无 wiki、12-30 横比未落盘     | 研究能力范围（输入/输出/验收）       |
| **A3 method**    | `framework-index.md`（视角→框架卡→用在哪条链）、`how-to-make-a-card.md`（原文→概念→卡→实战 4 步）、`score-anchors.md`（1/3/5 分是什么样） | ①框架≠概念 ②无出处不成卡 ③分维度打分不汇总 ④未实战的只算候选                     | runbook：怎么把 Combs 三条件/王慧文七讲/资本周期/2444 做成卡；risk：14 概念多无「适用/不适用」、零张框架卡  | 方法库能力范围（视角清单、卡质量门槛）    |
| **A4 output**    | `publish-map.md`（VL 8 步/reading/公众号 输入输出、剥离规则）、`reflection-sop.md`（月度到期命题→季度复盘→规则交 A3）                     | ①渠道 A/B 分层 ②一页纸与 VL 两件 ③内部标注不进公众号 ④感悟必须 links          | runbook：VL 左栏四项为空检查、公众号渲染失败；risk：53 只无 reading、9 篇感悟 0 links、无 ledger | 发布与复盘能力范围（渠道、验收）       |

**写操作分级（四 Agent 通用，研究版）**

| 级  | 内容                                                             | 行为            |
| -- | -------------------------------------------------------------- | ------------- |
| L1 | 读 db/raw/wiki/report、查数、给口头意见                                  | 直接做           |
| L2 | 写草稿/本 Agent 文档（公司页草稿、命题、框架卡草稿、要点）                              | 可做，汇报 diff    |
| L3 | 提交 git、改 `data/db`/config、生成并提交 VL/reading/view、改 AGENTS.md 规则 | **需确认**       |
| L4 | 公众号推送、删 raw、改 `data/pdfs`、force push                           | **禁止自动**，只给方案 |

**证据标签（全仓库统一）**：`[db:09992.income]` `[pdf:泡泡玛特/2025/p42]` `[raw:文件]` `[wiki:页]` `[推断]`；现状 vs 计划分开。

**五件套 DoD（每个任务收尾）**：实现（产出/改动）· 决策（ADR，含放弃的方案）· 测试（验证记录）· 遗留（risk-register）· 交接（handover）。→ 对应 `agents/<id>/{docs,decisions,test-reports,issues,handovers}`。

---

## 5. 路由

### 5.1 第一段：意图 → Agent（根 `agents/ROUTING.md` + 根 `AGENTS.md` 引用）

| 用户说/要做的事                                       | 去哪                        | 备注                                           |
| ---------------------------------------------- | ------------------------- | -------------------------------------------- |
| 收文章/书/纪要/公众号；更新数据/年报/公告；"最新一期是什么时候""这只有没有 PDF" | **A1**                    | 唯一入库入口；回答带台账                                 |
| 研究一条链/一家公司；"行业怎么样"；"XX 的一页纸/论点/命题"             | **A2**                    | 先向 A1 取数、向 A3 取视角                            |
| "这个框架/方法怎么用"；"该用哪些视角看"；"这个概念哪来的"               | **A3**                    | 只给尺子，不下结论                                    |
| 出 VL/阅读页/专题页；发公众号；"写篇感悟/复盘一下"                  | **A4**                    | 只包装与复盘，不改判断                                  |
| 跨 Agent                                        | 按顺序：**A1 → A3 → A2 → A4** | 例：新文章入库(A1)→出概念(A3)→回链公司(A2)；例：研究(A2)→发布(A4) |

**判定 4 步**：①对象（数据/研究/方法/产出）→ ②是否要先备料（A1）→ ③是否要先取视角（A3）→ ④终点是谁（A2 结论 / A4 发布）。  
歧义只问一句，不猜；一句话多意图 → 拆单，按依赖排序。

### 5.2 交接物（最小契约）

| 从→到   | 交什么（文件路径即可）                                      | 要求          |
| ----- | ------------------------------------------------ | ----------- |
| A1→A2 | 数据包：`data/ledger.json` 的标的行 + 相关 db + raw/PDF 路径 | 带 as-of 与缺口 |
| A3→A2 | 视角卡 2–3 张（框架卡文件名 + 评分锚点）                         | 注明"不适用"     |
| A2→A4 | 结论包：一页纸 + 命题 + 依据链接                              | A4 不改数字     |
| A4→A3 | 复盘规则候选（从感悟/校准提炼）                                 | 一条一句，附案例    |
| 任意→A1 | 收录请求（原文 URL/文件 + 元数据）                            | A1 做三段式 raw |

### 5.3 第二段：Agent → 专家（现在不做，结构先留）

- 现在：每个 `agents/<id>/experts/` 只有一张 `self.md`（卡=自身），AGENTS.md §8 路由表只有一行。
- 将来拆：例 A2 → `industry-analyst`（链）/ `company-analyst`（公司）/ `valuation-analyst`；A4 → `vl-report` / `wechat-editor` / `reflection-editor`；A3 → `consumer-lens` / `capital-cycle` 等。
- 拆分动作 = **新增 `experts/<id>.md`（名字/覆盖/触发词/写边界/回传）+ 在本 Agent 的 AGENTS.md §8 加一行**；根路由表不动（仍是"意图→Agent"），**跨 Agent 路由不变**。
- 路由永远做两段：`根 ROUTING → Agent` → `Agent §8 → 专家/文档`；不设"路由 Agent"（避免多一层）。

---

## 6. 你 5 条目标 ↔ 四 Agent 对照

| 你的要求              | 主 Agent | 产物                                                          |
| ----------------- | ------- | ----------------------------------------------------------- |
| 1 数据和资料室（必须）      | A1      | `data/ledger.json`、db/pdf/raw、`docs/data-map.md`            |
| 2 行业/产业链 → 公司     | A2      | `research/industries/<链>/`、公司页、一页纸、`synthesis`              |
| 3 方法论框架来自 wiki 收录 | A3      | `frameworks/`、`concepts/papers/entities`、`score-anchors.md` |
| 4 定期感悟/心得         | A4      | `research/感悟/`、`ledger/`、季度复盘                               |
| 5 基本产出            | A4 + A2 | `report/`(VL/reading)、`publishing/`、A2 的一页纸                 |

---

## 7. 待你拍板（3 个）

1. 家目录名 `agents/{data-room,research,method,output}` 是否 OK（或换中文/其它 id）。
2. 根 `AGENTS.md` 合并两份旧宪法（推荐）——旧文件改薄壳，不再双写。
3. 一页纸归 **A2**（判断）还是 A4（报告）——推荐 A2。
