---
module: generate_wiki_index.py.md
category: 流水线编排
depends_on: []
updated: 2026-10-31
---

# generate_wiki_index.py

## 概述

扫描 `research-wiki/` 下所有 `.md` 文件，生成 **多页静态站点**：
- `research-wiki/index.html` — 首页（**能力圈** / AI软件 / 感悟 / 本地 / 疯狂的里海 / 知识库 / 跟踪 共 7 个 tab + 分类内卡片 + 搜索）；能力圈 = research/ 下五个具体组容器合并，按五个具体组名分节；跟踪 = `report/` 下的跟踪型报告（见下节）
- `research-wiki/view/**` — 标的/案例组页、知识库整组页、每篇文章的独立 HTML 阅读页

纯静态、无服务端依赖；`.github/workflows/deploy.yml` 推送时把整个 `research-wiki/` 原样部署到 GitHub Pages。
**生成产物（index.html + view/）必须随源码一起提交**，否则线上首页卡片会指向不存在的 view 页面。

## 页面结构约定

```
view/stocks/<标的>/index.html       标的组页：文件夹 Tab（跟踪/经营/…/概览/原始资料），
                                   点击标签就地切换面板，不跳转
view/stocks/<标的>/<目录…>/<文章>.html   独立文章阅读页
view/cases/<专题>/…                 投资案例专题（组页同标的结构，标记「作者案例」）
view/knowledge/index.html           知识库整组页（目录 = 顶栏 tab，就地切换）
view/knowledge/<书籍|巴芒|基金经理|文章>/<文章>.html   目录内文章（文章/ 下保留原 concepts|entities|papers|synthesis 子目录）
view/tracking/<报告>.html               跟踪报告阅读页（report/ 下 md 正文预渲染进站内页）
```

- 标的/专题元数据（行业、展示名）维护在脚本顶部 `stock_info`、`page_labels` 等字典及各 `.md` frontmatter
- 正文阅读页 = **base64 内嵌原文 + 浏览器端 marked.js CDN 渲染**，可离线解码阅读
- 首页检索为轻量前端过滤（按 名称 + 行业 + 文章标题），正文检索在各阅读页 Ctrl+F

## 生成前自检（2026-10-31 起）

扫描后、生成前执行，任一项不过即 `sys.exit(1)`，不留半成品站点：

1. **收录唯一性**（`validate_scan`）：磁盘上 `research/*/**`、`raw/research/*/**` 的 md 清单 vs 实际收录清单，报「遗漏 / 重复 / 多收」
2. **通用目录不得成标的**（`validate_scan`）：`RAW_GENERAL_DIRS` 键的首段不得出现在 `groups`/`cases`
3. **分类合法**（`validate_scan`）：知识库每篇的 `category` 必须在 `GENERAL_CATEGORY_ORDER` 内
4. **输出路径唯一**（`validate_layout`，在 `layout_all()` 之后）：`_out` 冲突时报出两个源文件

> 由来：2026-10-31 同一天踩两坑且都是静默失败——`投资/` 被当成标的组（标的虚增 1 个、文章 189→194）、`投资框架-*` 两篇同名 md 扁平化后互相覆盖（59→57）。

## 首页 HTML 结构（用户确认的标准，后续保持此版式）

首页 = **一级分类 tab + 分类内卡片**。2026-11-18 起共 **6 个 tab**：能力圈 / AI软件 / 感悟 / 本地 / 疯狂的里海 / 知识库；**2026-11-22 起追加第 7 个 tab「跟踪」**（见下节）。

| tab | 卡片 | 来源 |
|-----|------|------|
| 能力圈（27） | 每个标的一张卡片，**按五个具体组名分节**（`.circlegroup` → `.section-title` + 一个 `.secgrid`）：消费 / 医疗 / 周期 / 制造 / 科技；详见下节 | `research/` 下五组容器（21 个 wiki 标的）+ 仅有原始资料的 5 个组，2026-11-19 起五组目录与 `raw/research` 对齐 |
| AI软件 | 每个标的一张卡片，**按行业分行**（行业一个 `.secgrid`）；AI软件 是具体行业，按用户要求保持不变 | 对应容器目录 |
| 学股 | 组内每个标签（广州 / 深圳 / 跟踪 / AI软件）一张卡片 | 点击直达组页对应标签 `view/cases/本地/index.html#dir=<标签>` |
| 疯狂的里海 | 组内每个标签（案例 / 方法论 / 时间线 / 概览 / 原始资料）一张卡片 | 同上 |
| 知识库 | 每个**目录**一张卡片（书籍 / 巴芒 / 基金经理 / 文章），与 `raw/research/{书籍,投资/巴芒,投资/基金经理,articles}` 一一对应；原「多学科主题」（芒格·格栅理论 / 复杂经济学 / 生物学 / 心理学 / 书籍摘要）降级为卡片上的 `.pill.topic` 小标签 | `view/knowledge/index.html#dir=<目录>` |
| 跟踪（1） | 一份报告一张卡片（当前为「可转债 · 三券收益率汇总」），点名称直达阅读页；卡片 `.grp` 参与首页搜索过滤 | `view/tracking/<报告>.html`（源 `report/可转债/转债-三券收益率汇总.md`） |

- 卡片规格（`.grp`）：两行居中布局——第一行 = 名称链接 `.name`（全名、**允许换行、不截断**），第二行 = 标签；**不带**「进入 →」链接，名称本身即链接。
  - 标的卡片：浅蓝底 `#f2f7ff` + 描边 `#b7cdea`，标签为行业色 `.pill.industry`
  - 专题卡片（`.casegrid`）：淡紫底 `#fbf6fe` + 描边 `#e2c9f0`，标签为「N 篇」`.pill.topic`
  - 知识库卡片：同标的卡片底色
- **行业标签配色**：每个行业一种「浅底 + 深字」固定色，色表集中在脚本顶部 `INDUSTRY_STYLE` 字典；新增行业在此补色，同类行业颜色全站一致（首页卡片与标的组页头部同一套）。

### 能力圈 → 五个具体组名（2026-11-18 决议 + 11-19 目录对齐，最终版）

用户最终决议：「白马 21 / 消费 6 这两个为能力圈，然后能力圈再去按丘栋荣的划分进行分类」；「能力圈 → 丘栋荣的具体划分，不要叫丘栋荣划分呀」；随后指出「这两个 tab 也没有合并为能力圈呀？」——即**白马与消费要合并成一个「能力圈」tab**，不是各自内部分组。

**层级只有两层**：能力圈（单一 tab，27 个标的）→ 五个具体组名 **消费 / 医疗 / 周期 / 制造 / 科技**。分组标题直接用具体组名本身，不加任何笼统前缀；申万二级行业**不再单独成层**，只作卡片小标签。

首页共 **6 个 tab**（2026-11-18 当时）：能力圈 27 / AI软件 4 / 感悟 1 / 本地 3 / 疯狂的里海 5 / 知识库 5。「AI软件不要动哈，这是具体的行业」；感悟、疯狂的里海等非标的 tab 也均不动。2026-11-22 追加的「跟踪」tab 为旁路数据源，不改动以上 6 个 tab 的生成逻辑。

| 项 | 脚本常量 / 函数 |
|---|---|
| 合并后的 tab 名 | `CIRCLE_TAB_NAME = '能力圈'` |
| 合并来源容器 | `CIRCLE_TABS = CIRCLE_GROUPS`（五组）：`('消费','医疗','周期','制造','科技')` |
| 五个具体组名与顺序 | `CIRCLE_GROUPS` |
| 标的 → 具体组名（27 个） | `STOCK_CIRCLE_GROUP` |
| 卡片上的申万二级行业小标签 | `STOCK_SW2` → `.pill.sw2` |
| 渲染 | `home_section_circle()`；`home_section_blocks(..., sw2_map)` |

- `build_home()` 先合并 `CIRCLE_TABS` 五组容器的组 + `raw_only`，一次性生成「能力圈」panel；`AI软件` 仍走 `home_section_container()`（按行业分行）。
- **2026-11-19 目录对齐**：`research/` 下标的目录由 `research/白马/`、`research/消费/` 重排为 `research/<五组>/<code>/`，与 `raw/research/<五组>/<code>/` 对齐；`CONTAINER_DIRS = CIRCLE_GROUPS + ('AI软件',)`，`wiki_lint.py` 的 `STOCK_CONTAINER_DIRS` 与四件套豁免键同步更新；21 个标的的 md 内路径引用（60+ 文件）与 `[[wiki链接]]` 批量改写。两边共有 8 个标的组归属零不一致。
- 合并后 5 节：消费 4 / 医疗 2 / 周期 7 / 制造 5 / 科技 9 = 27；一节一个 `.secgrid`，卡片直接铺开。
- **申万行业名出处**（本地可复核）：`data/sw_industry/StockClassifyUse_stock_2026-11-11.xls`（申万官方个股行业分类变动历史，按「计入日期」取最新一条）+ `data/sw_industry/SwClassCode_2021.xls`（官方 6 位分类代码 → 一/二/三级行业名称）；二级行业码 = 三级码前 4 位 + `00`。
- **港股/中概股缺口**：申万官方 A 股个股表 5937 只全为 6 位 A 股代码，不覆盖港股通/中概股明细（官方港股通分类需付费接口）。13 个标的无申万分类，卡片上就不显示申万标签，**不臆造行业名**；A+H 双重上市的紫金矿业（601899）、中芯国际（688981）用 A 股代码取到真实分类。共 14 个标的带申万小标签。
- 归属：既有决议 贵州茅台 / 泡泡玛特 / 名创优品 → 消费、安琪酵母 → 周期；补拟（非用户拍板，可调）时代天使 → 医疗（隐形正畸）、分众传媒 → 消费（生活圈广告下游为消费品牌）。
- **两套口径独立**：安琪酵母按 2026-11-16 用户拍板归「周期」组，卡片申万标签是「调味发酵品Ⅱ」（食品饮料），并列展示、不强行对齐。
- 仅原始资料的 5 个组并入能力圈，节标题上注明「其中 N 个仅有原始资料」；未登记标的落「未分组」垫底。
- 搜索联动：`HOME_JS` 在无命中时隐藏空 `.secgrid` → 空 `.circlegroup`，不留空标题。

> 演进记录：本节曾先后采用「白马单 tab 两级」「白马+消费各自两级（具体组名 → 申万二级行业）」「白马+消费各自单层但未合并 tab」，均已被上面的最终版取代；历史条目见 `research/log.md` 同日各条。

### 跟踪 tab（2026-11-22）

用户指令：「库里面生成了可转债的东西，你新建一个 tab 叫跟踪，然后放在这个 tab 下面」。可转债成果 = `report/转债-三券收益率汇总.md` + 同名 `.html`（commit `1d83d63b`）。

- **数据源解耦**：`TRACK_REPORTS`（md 文件名 / 显示名 / 卡片标签）指向 `report/` 下的报告，由 `scan_track_reports()` 单独读取，**不进入** `scan_wiki()` / `validate_scan()` / `validate_layout()`，因此不会被误判为标的，也不改动 `research/` 五组容器结构与既有 6 个 tab。
- **产物**：`generate_track()` → `view/tracking/<报告>.html`，复用 `render_md()` 把正文服务端预渲染内嵌（离线 / GitHub Pages 只部署 `research-wiki/` 时也能打开）。报告原件留在 `report/` 不动；阅读页不生成指向 `report/` 的「原文文件」外链，只在元信息标来源路径。
- **首页**：`build_home()` 在「知识库」之后追加 `TRACK_TAB_NAME` panel（第 7 个 tab）；`home_section_track()` 一份报告一张 `.grp` 卡片，点名称直达阅读页。卡片沿用 `.casegrid` 专题样式与 `HOME_JS` 的搜索过滤；阅读页顶栏与「← 返回 跟踪」通过 `index.html#dir=跟踪` 回首页并自动激活该 tab。
- **新增报告**：往 `TRACK_REPORTS` 加一行后重跑脚本即可，无需在 `research/` 下新建 md 页面。

### 交互（`HOME_JS`）
- tab 点击 / `#dir=<分类>` hash 就地切换面板，不跳转；tab 上的数字 = 该分类下的卡片数。
- 搜索框实时过滤**全部 tab** 内的卡片，同步刷新每个 tab 的命中数；当前 tab 命中为 0 而别处有命中时**自动切到第一个有命中的分类**；全部无命中才显示「没有匹配的内容」。
- 某行业整个 `.secgrid` 无匹配时整行隐藏（不留白）。
- 响应式：iPad / iPhone 自适应，移动端网格降为单列。

## 数据流

```
扫描 research-wiki/ 下的 .md
  → 解析 YAML frontmatter（标题/日期/分类/tags）
  → 按来源归类：research/<五组>/<code>/（标的；容器目录对站点透明，组键仍为 <code>）、research/ 专题、
     research/articles/（通用多学科）、raw/**（原始资料，pdf 不入库）
  → 输出多页 HTML：首页 + view/ 组页 + 每文阅读页（base64 内嵌正文）
```

## 运行

```bash
.venv\Scripts\python scripts/generate_wiki_index.py
```

输出：`research-wiki/index.html` + `research-wiki/view/`（全量重建）。

## 依赖

- Python: `yaml`（其余 os/re/base64 均为标准库）
- 前端 CDN: `marked.js`（正文渲染）

## 参见

- [[generate_report.py]] — VL 单页报告生成
- [[generate_index.py]] — Value Line 索引页生成
- `research-wiki/research/log.md` — wiki 每次重建/改版的操作日志
[[vl/index.md]]
