---
name: report-generate
description: |
  封装 Value Line 单页报告 8+1 步流水线（scripts/build.py）：按 <code> 拉取/更新财务与行情数据、
  下载年报 PDF、提取 MD&A、计算指标并生成 report_data.json 与 report/<name>.html。
  同时是 data/db/<code>.db 与 data/pdfs/<中文名>/ 的上游维护者——下游框架缺年报、缺 DB 数据时由本 skill 补齐。
  只封装调用与前/后置检查，不修改 build.py / engine.py / report/ 的流程、输出格式与估值方法（项目宪法）。
  触发场景：「生成/更新 XX 的 VL 报告」「补齐 XX 的年报和 DB 数据」「跑一遍流水线」，
  以及 wanghuiwen-business-lens 等下游 skill 按资料供给顺序判断确需调用时。
agent_created: true
---

# VL 单页报告生成（8+1 步流水线封装）

## 一、职责与边界

- 唯一入口 `scripts/build.py`（在项目根运行）。流水线 `build.py → engine.py → report/`，
  8+1 步强制，任一步失败即阻断，不存在 `--force`。
- **本 skill 只封装调用**：不改入口、不改 8 步、不改输出格式、不改估值方法（项目宪法）。
  不手改 `report_data.json`，不手写报告 HTML，不为绕过阻断改流水线代码。
- 本 skill 同时是资料上游：Step 1 写 `data/db/<code>.db`（三大报表／指标／分红／行情／营收拆分），
  Step 2 下载 `data/pdfs/<中文名>/` 年报 PDF，Step 3 提取 MD&A。
  下游框架取用的年报与 DB 数据即由此维护。
- 产物清单：

| 产物 | 位置 | 产生步骤 |
|---|---|---|
| 财务与行情数据 | `data/db/<code>.db` | Step 1 `fetcher.py` |
| 年报／中报／季报 PDF | `data/pdfs/<中文名>/<code>_<年>_<期>.pdf` | Step 2 `pdf_downloader.py` |
| MD&A 文本 | DB | Step 3 `extract_mda.py` |
| 营收拆分 | DB `revenue_structure` 表 | Step 4 `insert_revenue.py` |
| 指标计算结果 | 项目根 `report_data.json` | Step 6 `engine.py` |
| 单页报告 | `report/<name>.html` | Step 7 `generate_report.py` |

HTML 报告自带估值结论；下游框架（如 `wanghuiwen-business-lens`）只取其中的资料，不引用其估值。

## 二、是否调用（显式判断，不无条件跑）

本 skill 有网络、文件与 git 副作用，调用前先判断：

- **不调用**：外部已提供该标的资料；或 `data/db/<code>.db` 已覆盖所需报告期且行情新鲜、
  年报 PDF 齐全、逐字稿／调研足以填格。直接用既有资料，不重跑流水线。
- **才调用**：标的未进 `scripts/config.py`；DB 缺报告期／行情过期；年报 PDF 缺年份；
  或所需资料在仓库确实不存在。
- **默认不加** `--fetch`（无条件全量重拉，最慢）与 `--publish`（git commit + push →
  GitHub Pages）。仅在用户明确要求或新鲜度检测判定需要时加。
- 由下游 skill 触发时，在其《待补资料清单》里写明「需调用 report-generate 补齐」及原因。

## 三、前置检查

1. `scripts/config.py` 的 `STOCKS` 含该 `<code>`，`name_en` 必填（Step 0）。
2. `scripts/<code>/insert_revenue.py` 存在（Step 4 手动步骤；缺则 `revenue_structure` 空 → 阻断）。
3. `scripts/<code>/business_commentary.py`：Step 4.5 自动生成，已存在则跳过、失败不阻断；
   宪法要求新增标的必须有该文件，定义 `build()` 返回 `{"business": "...", "commentary": [5 段]}`，
   数据引自 `metrics`／`revenue_structure`／`cagr`／`spot`，不硬编码。
4. `.venv\Scripts\python.exe` 可用；AKShare / HKEX 网络可达（Step 1、2）。
5. 确认页始终出现；非 TTY 环境交互输入自动用默认值（CF 15.0 / PB 1.0），不会卡住。

## 四、执行命令

```bash
.venv/Scripts/python.exe scripts/build.py 09992 --cf 15.0
.venv/Scripts/python.exe scripts/build.py 00388 --pb 0.8
.venv/Scripts/python.exe scripts/build.py 00700 --method cf --cf 10.0 --years 10
.venv/Scripts/python.exe scripts/build.py 09992 --fetch
```

| 参数 | 说明 |
|---|---|
| `codes` | 一个或多个股票代码，如 `09992 00700` |
| `--cf N` | CF 倍数（消费／科技／成长股），默认 15.0 |
| `--pb N` | PB 倍数（银行／保险／周期／资产型），默认 1.0，设置后自动切 PB 模式 |
| `--method cf\|pb` | 显式估值方法 |
| `--years N` | 最近 N 年数据，默认 ≤15，最小 3 |
| `--fetch` | 强制全量重拉财务／行情 |
| `--publish` | 生成后 git commit + push（默认不用） |

估值倍数优先级：`CLI --cf/--pb` > DB meta 已确认值 > 交互输入（附历史 PE/PB 参考）。
`_write_valuation_meta()` 在 `step_6_engine()` 之前把倍数写入 DB meta，
engine 作为子进程从 meta 读取；不要调整这个顺序。

## 五、8+1 步与跳过条件

| Step | 动作 | 脚本 | 跳过条件 |
|---|---|---|---|
| 0 | config 完整性检查 | — | — |
| 1 | 财务／行情拉取 | `fetcher.py` | 股价新鲜 + 财报期同步 |
| 2 | 年报 PDF 下载 | `pdf_downloader.py` | ≥3 份且去年 PDF 已存在 |
| 3 | MD&A 提取 | `extract_mda.py` | 已提取年份 ≥ 最新 PDF 年份 |
| 4 | 营收拆分入库 | `insert_revenue.py` | `revenue_structure` 已有数据 |
| 4.5 | 生成 `business_commentary.py` | `generate_business_commentary.py` | 已存在（失败不阻断） |
| 5 | config final 切回 | — | — |
| 6 | 指标计算 + 交叉验证 | `engine.py` | — |
| 7 | HTML 生成 | `generate_report.py` | — |
| 8 | 72 项完整性校验 | `build.py` | 失败降级 WARNING，报告仍生成 |

双轨新鲜度：股价按最近 5 自然日 K 线；财报按 Q1(4月)→H1(8月)→Q3(10月)→FY(次年4月)；
PDF 按最新年份 vs 当前年。子进程成功标记为 `FETCH_OK`（ASCII，避免 Windows 编码误判）。
Step 1/2 timeout 600s，Step 3/6 120s，Step 7 60s。

## 六、失败诊断

| 现象 | 定位 |
|---|---|
| BUILD FAILED Step 0 | 补 `scripts/config.py`（`name_en`） |
| Step 1 | AKShare 网络／`FETCH_OK` 标记 |
| Step 2 | PDF < 3 → HKEX 搜索参数 |
| Step 3 | `mda_text` 提取失败 |
| Step 4 | `revenue_structure` 空 → 手动 `insert_revenue.py` |
| Step 6 | engine 字段映射／`report_data.json` 未生成 |
| Step 8 WARNING | 记录 mismatches 缺口，不阻断，报告仍生成 |

## 七、相邻 skill 分工

| skill | 关系 |
|---|---|
| `wanghuiwen-business-lens` | 下游：按 §三 资料供给顺序判断确需调用时触发本 skill；只取资料，不引用估值结论 |
| `data-verify` | 并行：核 DB 与年报口径，本 skill 不自行裁定口径冲突 |
| `research-ingest` / `adler-reading` | 上游／旁路：资料入库与摘要，不替代本流水线 |
| `revenue-price-timeline` | 无关：单独生成营收 × 股价对照图 |

## 八、参照文档

- `research-wiki/vl/modules/build.py.md`
- `research-wiki/vl/concepts/8 步流水线.md`
- `scripts/build.py`（唯一入口，只读）
