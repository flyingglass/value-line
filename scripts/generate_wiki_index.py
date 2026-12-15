"""
generate_wiki_index.py — 生成「投研 Wiki」多页静态站点

页面结构与交互：
    index.html                               首页（一级分类 tab + 搜索）
                                              白马 21 + 消费 6 两个容器合并为单一「能力圈」tab（27 个标的），
                                              圈内按五个具体组名分节：消费 / 医疗 / 周期 / 制造 / 科技；
                                              申万二级行业作卡片小标签
                                              其余 tab（AI软件 / 感悟 / 本地 / 疯狂的里海 / 知识库）保持原结构，
                                              末尾追加「跟踪」tab 挂 report/ 下的跟踪型报告
    view/stocks/<标的>/index.html            标的组页：文件夹标签(跟踪/经营/…/概览/原始资料)，
                                             点击标签在当前页切换面板，不跳转
    view/stocks/<标的>/<目录…>/<文章>.html    独立文章阅读页
    view/cases/<案例专题>/…                  投资案例专题（组页同上，如 案例/方法论/时间线）
    view/knowledge/index.html                知识库整组页（目录=顶栏 tab，就地切换）
    view/knowledge/<分类>/<文章>.html        知识库文章阅读页
    view/tracking/<报告>.html                跟踪报告阅读页（report/ 下 md 正文预渲染进站内页）

规则：
    · 组根散落的 md 收进「概览」标签（不叫「其他文档」、不单独铺卡片）
    · 组内子目录/主题点击 = 当前页 Tab 切换，不再生成子目录独立页
    · 每篇 md 仍生成独立阅读页，正文在生成期用 markdown-it-py 预渲染为 HTML 内嵌
      （正文文字不依赖联网，离线双击即看），[[页面名]] 解析为站内链接
    · 文章配图：raw 中「![...](assets/...)」紧跟「> 原图：<CDN 链接>」时，
      HTML 用原图 CDN 链接；本地 assets 原图仍保留在磁盘作离线备份、不入库，
      原图链接失效时可在 HTML 中把 src 换回 raw 里的本地相对路径
    · raw/research/articles/ 的文章只保留正文 + 图片引用，不做原图识别/数值转写，
      也不写配图说明、校验注、附录等入库注记
    · 知识库整组页与标的/案例组页同构：目录 当 tab，首页只保留标题+篇数 chip
    · 跟踪 tab 与 wiki md 命名空间解耦：来源为 report/ 下的 md 清单（TRACK_REPORTS），
      只生成站内阅读页，不参与 scan_wiki / validate_scan，避免被误判为标的
    · 首页一级分类与 research/ 下一级目录对齐（白马/消费/AI软件/感悟/本地/疯狂的里海/知识库），
      通用的内部分类与 raw/research 下 书籍 / 投资 / articles 一一对应，
      tab 点击就地切换面板；搜索跨 tab 过滤并自动跳到第一个有命中的分类
    · 白马 / 消费 合并为单一「能力圈」tab，圈内按五个具体组名（消费/医疗/周期/制造/科技）分节，
      见 CIRCLE_TAB_NAME / CIRCLE_TABS / CIRCLE_GROUPS / STOCK_CIRCLE_GROUP；
      申万二级行业作卡片小标签，AI软件 及非标的 tab 不参与

运行：
    .venv\\Scripts\\python scripts\\generate_wiki_index.py
"""
import os, re, yaml, sys
from datetime import date, datetime as dt
from urllib.parse import quote
from markdown_it import MarkdownIt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI_DIR = os.path.join(BASE, "research-wiki")
OUT_HOME = os.path.join(WIKI_DIR, "index.html")
VIEW_DIR = os.path.join(WIKI_DIR, "view")
# 目录名与一级 tab（知识库）对齐；父级沿用 stocks / cases 的英文习惯
GENERAL_VIEW_DIR = os.path.join(VIEW_DIR, "knowledge")
GENERAL_IDX = os.path.join(GENERAL_VIEW_DIR, "index.html")

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ---------------------------------------------------------------------------
# 分组元数据
# ---------------------------------------------------------------------------
stock_info = {
    'TCL中环': '光伏', 'TCL科技': '面板', '云铝股份': '金属与矿业',
    '京东方': '面板', '人福医药': '制药', '宁德时代': '能源',
    '安琪酵母': '化工', '建滔积层板': '工业', '建滔集团': '工业',
    '时代天使': '医疗健康', '泡泡玛特': '消费', '贵州茅台': '消费', '润泽科技': '互联网',
    '阿里巴巴': '互联网', '拼多多': '互联网',
    '神火股份': '金属与矿业', '紫金矿业': '金属与矿业', '腾讯控股': '互联网',
    'AMZN': '互联网', 'GOOGL': '互联网', 'MSFT': '互联网',
    'TME': '互联网', '心动': '互联网',
    '名创优品': '消费',
    '中海油': '能源',
}

# 纯代码目录 → 站点显示名：目录名是交易所代码（如 raw/research/AMZN/）而非常用中文名时，
# 首页卡片与组标题用这里的中文名展示；未登记则原样显示目录名。按需增补。
# 2026-10-24：名创优品 raw 目录已改名为中文名，本表暂空（机制保留）。
CODE_DISPLAY = {}

# 行业标签配色（浅底 + 深字），同类行业在首页/目录页用同色区分
INDUSTRY_STYLE = {
    '互联网': 'background:#dbeafe;color:#1e40af',
    '消费': 'background:#fce7f3;color:#be185d',
    '光伏': 'background:#fef3c7;color:#b45309',
    '面板': 'background:#e0f2fe;color:#0369a1',
    '金属与矿业': 'background:#e2e8f0;color:#57534e',
    '制药': 'background:#ccfbf1;color:#0f766e',
    '能源': 'background:#d9f99d;color:#3f6212',
    '化工': 'background:#ede9fe;color:#6d28d9',
    '工业': 'background:#cffafe;color:#0e7490',
    '医疗健康': 'background:#ffe4e6;color:#be123c',
}
INDUSTRY_STYLE_DEFAULT = 'background:#eef0f3;color:#555'

page_labels = {
    'overview': '数据目录', 'thesis': '投资 Thesis',
    'industry-chain': '产业链全景', 'operating-metrics': '运营指标',
    'research-reports': '研报索引',
    '数据目录': '数据目录', '投资论点': '投资 Thesis',
    '产业链': '产业链全景', '运营指标': '运营指标',
    '渠道改革': '渠道改革', '销量与吨价': '销量与吨价',
    '券商研报': '研报索引',
}

# 专题目录（research/ 下的子目录名 → 组显示名；非标的目录，无四件套要求）
CASE_GROUP_NAMES = {
    '疯狂的里海': '里海 · 作者案例专题',
    '本地': '本地 · 广深',
    '感悟': '感悟 · 投资思考',
    '可转债': '可转债 · 规则与条款',  # 2026-11-26：规则地图专题目录
}
# 2026-11-23：SaaS软件/ 已迁入 科技/ 容器下，切勿登记进 CASE_GROUP_NAMES——
# 容器下钻（下方 `code not in CASE_GROUP_NAMES`）会跳过已登记的子目录，导致两页不进站点；
# 按普通子目录收集即可，wiki_lint 侧由 NON_STOCK_DIRS 豁免四件套检查。

# raw/research 下的通用原始资料目录（非标的）：raw 子目录 → general 输出分类
# 2026-10-30：articles 按主题拆分，书籍 / 投资（含 巴芒、基金经理）各自成目录
RAW_GENERAL_DIRS = {
    'articles': '文章',
    '书籍': '书籍',
    # 2026-11-28：庶人哑士 AI 软件系列 5 篇由 软件开发/ 并入 科技/SaaS软件/（标的组）
    # 投资/ 下两个子目录语义不同，各自成 tab（2026-10-31：原先二级目录不单独成 tab）
    '投资/巴芒': '巴芒',
    '投资/基金经理': '基金经理',
}

# 知识库（非标的）：一级 tab 名 + 内部分类顺序
# 2026-10-31：tab 名由「多学科」改为「知识库」（用户定名）；
#             分类由关键词主题（芒格/复杂经济学/生物学…）改为「目录」，
#             与 raw/research/{书籍,投资,articles} 及 research/articles 一一对应；
#             原主题仍保留为卡片上的 topic 标签，不再作为 tab。
GENERAL_TAB_NAME = '知识库'
GENERAL_CATEGORY_ORDER = ['书籍', '巴芒', '基金经理', '文章']

# 跟踪 tab（2026-11-22）：挂「非标的、需要持续盯证伪点」的跟踪型报告。
# 源文件在 report/<主题目录>/ 下，不属于 wiki 的 md 命名空间；生成时把正文预渲染进
# research-wiki/view/tracking/，保证 GitHub Pages 只部署 research-wiki/ 也能打开。
# 新增跟踪报告：往 TRACK_REPORTS 加一行（相对 report/ 的 md 路径, 显示名, 卡片标签）即可。
TRACK_TAB_NAME = '跟踪'
TRACK_VIEW_DIR = os.path.join(VIEW_DIR, 'tracking')
TRACK_REPORTS = [
    ('可转债/转债-三券收益率汇总.md', '可转债 · 三券收益率汇总', '可转债'),
]

# 标的容器根下散落的 md（名单池）→ 归入「<容器>·名单池」组
# 例：research/AI软件/AI软件名单-待选池.md → 组 id「AI软件·名单池」
LIST_SUFFIX = '·名单池'
LIST_LABEL = ' · 名单池'

# 标的容器目录：其下一级才是标的目录。
# 2026-11-19：research/ 下标的目录按五组重排，与 raw/research 对齐（用户决议）。
# 五组 + AI软件（具体行业，不动）都是容器；容器对最终站点透明：
# 组键、view 输出目录、链接解析仍按 <code> 处理。
CIRCLE_GROUPS = ('消费', '医疗', '周期', '制造', '科技')
CONTAINER_DIRS = CIRCLE_GROUPS + ('AI软件',)

# raw/research 同样按五组归档，解析时跳过行业层，组 id 仍为 <code>，view/ 输出结构不变。
RAW_INDUSTRY_DIRS = ('消费', '周期', '医疗', '制造', '科技')

# ---------------------------------------------------------------------------
# 能力圈分组（2026-11-18 决议 + 2026-11-19 目录对齐）
# 「白马 21 / 消费 6 这两个为能力圈，然后能力圈再去按丘栋荣的划分进行分类」
# 层级只有两层：能力圈（单一 tab）→ 五个具体组名（消费/医疗/周期/制造/科技）。
# 2026-11-19：research/ 标的目录也按五组重排，与 raw/research 对齐；
# 分组标题一律用具体组名本身，不加笼统前缀；申万二级行业只作卡片小标签。
# AI软件 是具体行业，不动；感悟 / 本地 / 疯狂的里海 / 知识库 等非标的 tab 一律不动。
# ---------------------------------------------------------------------------

CIRCLE_TAB_NAME = '能力圈'
# 能力圈 = research/ 下五个具体组容器（2026-11-19 起），合并为同一个 tab
CIRCLE_TABS = CIRCLE_GROUPS

# 标的 → 具体组名。覆盖白马 21 + 消费 6 = 27 个标的；
# 未登记者归入「未分组」，避免新增标的静默漏卡片。
# 归属依据：2026-11-16 用户拍板决议（见 research/log.md 该日条目）+ 本次 2 处补拟。
STOCK_CIRCLE_GROUP = {
    # --- 白马 tab（21）---
    '腾讯控股': '科技', '拼多多': '科技', '阿里巴巴': '科技', 'TME': '科技',
    '润泽科技': '科技', 'AMZN': '科技', 'GOOGL': '科技', 'MSFT': '科技', '心动': '科技',
    '云铝股份': '周期', '神火股份': '周期', '紫金矿业': '周期',
    '山东赫达': '周期', '建滔积层板': '周期', '建滔集团': '周期',
    'TCL中环': '制造', 'TCL科技': '制造', '京东方': '制造',
    '宁德时代': '制造', '中芯国际': '制造',
    '人福医药': '医疗',
    # --- 消费 tab（6）---
    # 既有决议：贵州茅台 / 泡泡玛特 / 名创优品 → 消费；安琪酵母 → 周期（用户拍板）
    '贵州茅台': '消费', '泡泡玛特': '消费', '名创优品': '消费',
    '安琪酵母': '周期',
    # 本次补拟（2026-11-18，按业务属性，非用户拍板，可调）：
    # 时代天使 = 隐形正畸（医疗器械/服务）→ 医疗；分众传媒 = 生活圈广告、下游为消费品牌 → 消费
    '时代天使': '医疗', '分众传媒': '消费',
    '中海油': '周期',
}

# 标的 → 申万《行业分类标准 2021 版》二级行业名（卡片小标签，不再单独成层）。
# 出处（均已落地本地，可复核）：
#   data/sw_industry/StockClassifyUse_stock_2026-11-11.xls  官方个股行业分类变动历史（按「计入日期」取最新一条）
#   data/sw_industry/SwClassCode_2021.xls                   官方 6 位分类代码 → 一/二/三级行业名称对照
# 二级行业码 = 三级码前 4 位 + '00'（例 630501 → 630500 光伏设备）。
# A+H 双重上市标的用其 A 股代码查询；纯港股/美股不在该 A 股表覆盖范围内
# （该表 5937 只全为 6 位 A 股代码），故留空 → 卡片不显示申万标签，不臆造行业名。
STOCK_SW2 = {
    'TCL中环': '光伏设备',     # 002129 → 630501
    'TCL科技': '光学光电子',   # 000100 → 270301
    '京东方': '光学光电子',     # 000725 → 270301
    '人福医药': '化学制药',     # 600079 → 370102
    '宁德时代': '电池',         # 300750 → 630701
    '山东赫达': '化学制品',     # 002810 → 220309
    '云铝股份': '工业金属',     # 000807 → 240301
    '神火股份': '工业金属',     # 000933 → 240301
    '紫金矿业': '工业金属',     # 601899 → 240302（A 股代码）
    '中芯国际': '半导体',       # 688981 → 270106（A 股代码）
    '润泽科技': '通信服务',     # 300442 → 730104
    # --- 消费 tab（3 个 A 股；港股 泡泡玛特/名创优品/时代天使 无 A 股分类）---
    '贵州茅台': '白酒Ⅱ',       # 600519 → 340501
    '安琪酵母': '调味发酵品Ⅱ', # 600298 → 340901
    '分众传媒': '广告营销',     # 002027 → 720502
}

# 组顶层文件夹（标签）的展示顺序；未列出的按名称字典序；概览 紧随其后；原始资料始终垫底
GROUP_DIR_ORDER = {
    '泡泡玛特': ['跟踪', '经营', '需求', '业绩'],
    '疯狂的里海': ['案例', '方法论', '时间线'],
    '本地': ['广州', '深圳'],
}

RAW_DIR_NAMES = ('原始资料', '原始资料·源')

topic_rules = [
    ('生物学', ['道金斯', '戴蒙德', '里德利', '格里宾', '自私', '枪炮', '基因组', '冰河期', '生物进化']),
    ('复杂经济学', ['复杂经济', '阿瑟', '收益递增', '技术自创生', '技术本质', '技术革命', '组合进化']),
    ('书籍摘要', ['艾德勒', '阅读法', '四级阅读']),
    ('心理学', ['西奥迪尼', '影响力', '卡尼曼', '思考快与慢']),
    ('芒格·格栅理论', ['芒格', '穷查理', '格栅', '哈格斯特朗', '伯克希尔', '巴芒', '迪士尼', '竞争性毁灭', '倾覆力矩', '临界质量', 'ESS', '进化', '商业基因']),
]

synthesis_stock_map = {
    'popmart': '泡泡玛特', 'maotai': '贵州茅台',
    'dahang': '贵州茅台', 'disney': '迪士尼',
    'sanrio': '泡泡玛特', 'generational': '泡泡玛特',
    '国企激励机制': '贵州茅台',
    '京东方': '京东方',
}

topic_order = ['芒格·格栅理论', '复杂经济学', '生物学', '心理学', '书籍摘要', '其他']
topic_icons = {
    '芒格·格栅理论': '🧠', '复杂经济学': '🔄', '生物学': '🧬',
    '心理学': '🧩', '书籍摘要': '📚', '其他': '📌',
}

# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def parse_frontmatter(text):
    if not text.startswith('---'):
        return {}, text
    parts = text.split('---', 2)
    if len(parts) < 3:
        return {}, text
    try:
        meta = yaml.safe_load(parts[1]) or {}
    except Exception:
        meta = {}
    return meta, parts[2].strip()

def iter_md(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fname in sorted(filenames):
            if not fname.endswith('.md'):
                continue
            full = os.path.join(dirpath, fname)
            yield os.path.relpath(full, root).replace('\\', '/'), full

def extract_summary(body, max_len=120):
    lines = body.strip().split('\n')
    summary = ''
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped == '---' or stripped.startswith('#') or stripped.startswith('>') or stripped.startswith('|') or stripped.startswith('- ') or stripped.startswith('* '):
            if summary:
                break
            continue
        cleaned = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', stripped)
        cleaned = re.sub(r'\[\[([^\]]+)\]\]', r'\1', cleaned)
        cleaned = re.sub(r'\*\*([^*]+)\*\*', r'\1', cleaned)
        summary += cleaned + ' '
        if len(summary) > max_len:
            break
    return summary.strip()[:max_len] + ('...' if len(summary) > max_len else '')

def core_text(art):
    """取 md 摘要段的完整「一句话核心」：不截断、去 markdown 标记与前缀。

    仅用于知识库「基金经理」双栏人物页；卡片列表仍用 extract_summary() 的短摘要。
    """
    m = re.search(r'\*\*一句话核心\*\*\s*[：:]\s*(.+)', art.get('body', ''))
    s = m.group(1) if m else art.get('summary', '')
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
    s = re.sub(r'\[\[([^\]]+)\]\]', r'\1', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'\1', s)
    s = re.sub(r'^\s*一句话核心\s*[：:]\s*', '', s)
    return s.strip()

def esc(s):
    s = str(s)
    return (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
             .replace('"', '&quot;'))

def posix_rel(from_file_abs, to_file_abs):
    r = os.path.relpath(to_file_abs, os.path.dirname(from_file_abs))
    return r.replace('\\', '/')

def safe_stem(stem):
    if stem.lower() == 'index':
        return stem + '-页'
    return stem

def page_title(meta, stem):
    label = page_labels.get(stem, stem)
    # title 优先于 topic：带 frontmatter title 的文章应显示具体标题，
    # topic（如"案例×体系映射"）只是分类标签，不该顶替标题
    return meta.get('title') or meta.get('entity') or meta.get('topic') or label

def classify_topic(record):
    hay = record['title'] + ' ' + record['path'] + ' ' + record['body'][:300]
    for topic, kws in topic_rules:
        for kw in kws:
            if kw in hay:
                return topic
    return '其他'

def is_raw_dir(name):
    return name in RAW_DIR_NAMES

# ---------------------------------------------------------------------------
# 扫描 md，返回 groups / cases / general
# ---------------------------------------------------------------------------

def read_article(fpath, relwiki):
    with open(fpath, 'r', encoding='utf-8') as f:
        text = f.read()
    meta, body = parse_frontmatter(text)
    stem = os.path.splitext(os.path.basename(fpath))[0]
    date_ = meta.get('created') or meta.get('updated') or meta.get('date') or ''
    if isinstance(date_, (date, dt)):
        date_ = date_.isoformat()[:10]
    return {
        'title': page_title(meta, stem),
        'kind': 'wiki',
        'path': relwiki,
        # 真实磁盘路径（标的可能位于容器目录，如 research/白马/<code>/…，
        # 此时 path 仍是逻辑视角 research/<code>/…，供分组/布局使用）
        'real_path': os.path.relpath(fpath, WIKI_DIR).replace(os.sep, '/'),
        'date': str(date_),
        'summary': extract_summary(body),
        'body': body,
    }

def scan_wiki():
    groups = {}
    cases = {}

    def add_article(gid, gname, industry, art):
        art['kind'] = 'wiki' if art['path'].startswith('research/') else 'raw'
        if gid not in groups:
            groups[gid] = {'name': gname, 'industry': industry, 'articles': []}
        groups[gid]['articles'].append(art)

    def add_case(gid, gname, art):
        art['kind'] = 'wiki' if art['path'].startswith('research/') else 'raw'
        if gid not in cases:
            cases[gid] = {'name': gname, 'articles': []}
        cases[gid]['articles'].append(art)

    # research/<code>/ 与 research/<容器>/<code>/
    research_dir = os.path.join(WIKI_DIR, "research")
    if os.path.isdir(research_dir):
        stock_dirs = []          # (gid, gname, industry, is_case, 磁盘目录)
        for sub in sorted(os.listdir(research_dir)):
            subpath = os.path.join(research_dir, sub)
            if not os.path.isdir(subpath) or sub == 'articles':
                continue
            if sub in CONTAINER_DIRS:
                # 容器根下直接散落的 md（名单池：AI软件名单-*.md 等）→ 单独成组
                root_mds = [(rel, fpath) for rel, fpath in iter_md(subpath)
                            if '/' not in rel]
                if root_mds:
                    lst_gid = sub + LIST_SUFFIX
                    for rel, fpath in root_mds:
                        art = read_article(fpath, f"research/{sub}/{rel}")
                        add_article(lst_gid, sub + LIST_LABEL, '名单池', art)
                    groups[lst_gid]['container'] = sub
                    groups[lst_gid]['is_list'] = True
                for code in sorted(os.listdir(subpath)):
                    cpath = os.path.join(subpath, code)
                    if os.path.isdir(cpath) and code not in CASE_GROUP_NAMES:
                        stock_dirs.append((code, CODE_DISPLAY.get(code, code),
                                           stock_info.get(code, '其他'),
                                           False, cpath))
                continue
            stock_dirs.append((sub, CASE_GROUP_NAMES.get(sub, sub),
                               stock_info.get(sub, '其他'),
                               sub in CASE_GROUP_NAMES, subpath))
        for gid, gname, industry, is_case, dpath in stock_dirs:
            for rel, fpath in iter_md(dpath):
                art = read_article(fpath, f"research/{gid}/{rel}")
                if is_case:
                    add_case(gid, gname, art)
                else:
                    add_article(gid, gname, industry, art)

    # raw/research/<code>/
    raw_dir = os.path.join(WIKI_DIR, "raw", "research")
    if os.path.isdir(raw_dir):
        for sub in sorted(os.listdir(raw_dir)):
            subpath = os.path.join(raw_dir, sub)
            # 该目录（或它的某个子目录）已被 RAW_GENERAL_DIRS 收编 → 不当作标的
            if (not os.path.isdir(subpath) or sub in RAW_GENERAL_DIRS
                    or any(k.startswith(sub + '/') for k in RAW_GENERAL_DIRS)):
                continue
            # 2026-11-16 行业容器：raw/research/<行业>/<code>/，逐个 <code> 建标的组，不建行业组
            if sub in RAW_INDUSTRY_DIRS:
                for code in sorted(os.listdir(subpath)):
                    codepath = os.path.join(subpath, code)
                    if not os.path.isdir(codepath):
                        continue
                    gname = CODE_DISPLAY.get(code, code)
                    industry = stock_info.get(code, sub)
                    for rel, fpath in iter_md(codepath):
                        art = read_article(fpath, f"raw/research/{sub}/{code}/{rel}")
                        art['group_path'] = f"raw/research/{code}/{rel}"
                        add_article(code, gname, industry, art)
                continue
            is_case = sub in CASE_GROUP_NAMES
            for rel, fpath in iter_md(subpath):
                gname = CASE_GROUP_NAMES.get(sub, CODE_DISPLAY.get(sub, sub))
                industry = stock_info.get(sub, '其他')
                art = read_article(fpath, f"raw/research/{sub}/{rel}")
                art['group_path'] = f"raw/research/{sub}/{rel}"
                if is_case:
                    add_case(sub, gname, art)
                else:
                    add_article(sub, gname, industry, art)

    # 知识库文章（非标的）
    general = []
    general_dir = os.path.join(WIKI_DIR, "research", "articles")
    if os.path.isdir(general_dir):
        for cat in sorted(os.listdir(general_dir)):
            catpath = os.path.join(general_dir, cat)
            if not os.path.isdir(catpath):
                continue
            for rel, fpath in iter_md(catpath):
                art = read_article(fpath, f"research/articles/{cat}/{rel}")
                art['category'] = '文章'   # 一级分类统一归到「文章」，原 concepts/entities/… 记入 subdir
                art['subdir'] = cat
                # 输出仍保留原一级子目录，避免 concepts/ 与 papers/ 下的同名文件互相覆盖
                art['catdir'] = os.path.join('文章', cat)
                general.append(art)

    # raw/research 下的通用原始资料（非标的）：articles / 书籍 / 投资（含 投资/巴菲特与芒格、投资/基金经理）
    for sub, catname in RAW_GENERAL_DIRS.items():
        raw_gen_dir = os.path.join(WIKI_DIR, "raw", "research", *sub.split('/'))
        if not os.path.isdir(raw_gen_dir):
            continue
        for rel, fpath in iter_md(raw_gen_dir):
            art = read_article(fpath, f"raw/research/{sub}/{rel}")
            art['category'] = catname
            art['catdir'] = catname
            general.append(art)

    # synthesis 中命中标的的 → 归入标的组；未命中 → general
    # 注：一级分类已是「文章」，此处按原子的子目录 subdir 判断
    for art in list(general):
        if art.get('subdir') != 'synthesis':
            continue
        fn = os.path.basename(art['path']).lower()
        matched = None
        for kw, sname in synthesis_stock_map.items():
            if kw in fn:
                matched = sname
                break
        if matched:
            general.remove(art)
            if matched not in stock_info:
                stock_info[matched] = '其他'
            add_article(matched, matched, stock_info.get(matched, '其他'), art)

    # general 主题聚类
    for art in general:
        art['topic'] = classify_topic(art)

    return groups, cases, general

def scan_track_reports():
    """跟踪 tab：读取 report/ 下的跟踪报告 md（不纳入 wiki md 扫描/自检）。"""
    arts = []
    for fname, display, label in TRACK_REPORTS:
        src = os.path.join(BASE, 'report', fname)
        if not os.path.isfile(src):
            print(f"  [{TRACK_TAB_NAME}] 跳过（源文件不存在）: {src}")
            continue
        with open(src, 'r', encoding='utf-8') as f:
            text = f.read()
        meta, body = parse_frontmatter(text)
        date_ = meta.get('created') or meta.get('updated') or meta.get('date') or ''
        if isinstance(date_, (date, dt)):
            date_ = date_.isoformat()[:10]
        rel = 'report/' + fname
        arts.append({
            'title': meta.get('title') or display,
            'label': label,
            'kind': 'track',
            'path': rel,
            'real_path': rel,
            'date': str(date_),
            'summary': extract_summary(body),
            'body': body,
            'src_md': src,
            '_out': os.path.join(TRACK_VIEW_DIR,
                                 safe_stem(os.path.splitext(os.path.basename(fname))[0]) + '.html'),
        })
    return arts

# ---------------------------------------------------------------------------
# 页面树（把每组文章按其物理目录组织成文件夹结构）
# ---------------------------------------------------------------------------

class Folder:
    __slots__ = ('name', 'subs', 'files')
    def __init__(self, name=''):
        self.name = name      # '' 表示组根
        self.subs = {}        # name -> Folder
        self.files = []       # article list

    def insert(self, parts, article):
        if len(parts) == 1:
            self.files.append(article)
        else:
            n = parts[0]
            if n not in self.subs:
                self.subs[n] = Folder(n)
            self.subs[n].insert(parts[1:], article)

    def md_count(self):
        return len(self.files) + sum(s.md_count() for s in self.subs.values())

def raw_top_name(gid, articles):
    """该组 raw 文章在组树/输出目录里使用的顶层文件夹名"""
    if any(a['path'].startswith('research/' + gid + '/' + RAW_DIR_NAMES[0] + '/') for a in articles):
        return RAW_DIR_NAMES[1]   # 真实 wiki 目录恰好叫「原始资料」时才退避
    return RAW_DIR_NAMES[0]

def build_group_tree(articles, gid):
    root = Folder('')
    raw_name = raw_top_name(gid, articles)
    raw_folder = None
    for art in articles:
        p = art.get('group_path', art['path'])
        if p.startswith(f"research/{gid}/"):
            parts = p[len(f"research/{gid}/"):].split('/')
            root.insert(parts, art)
        elif p.startswith(f"raw/research/{gid}/"):
            if raw_folder is None:
                raw_folder = Folder(raw_name)
                root.subs[raw_name] = raw_folder
            parts = p[len(f"raw/research/{gid}/"):].split('/')
            raw_folder.insert(parts, art)
        else:  # synthesis 等映射进组的文章 → 组根
            root.files.append(art)
    # 排序：顶层目录按配置/字典序；文件按名称
    def sort_folder(f, is_top):
        if f.subs:
            names = list(f.subs.keys())
            if is_top and gid in GROUP_DIR_ORDER:
                prio = {n: i for i, n in enumerate(GROUP_DIR_ORDER[gid])}
                names.sort(key=lambda n: (prio.get(n, 100), n))
            else:
                names.sort()
            f.subs = {n: f.subs[n] for n in names}
        f.files.sort(key=lambda a: os.path.basename(a['path']))
        for sf in f.subs.values():
            sort_folder(sf, False)
    sort_folder(root, True)
    # 原始资料强制垫底
    if raw_name in root.subs:
        rf = root.subs.pop(raw_name)
        root.subs[raw_name] = rf
    return root

def ordered_tabs(gid, root):
    """带 gid 顺序的组页标签列表：配置目录优先 → 其余字典序 → 概览 → 原始资料。返回 [(name, count)]"""
    wiki_names = [n for n in root.subs if not is_raw_dir(n)]
    prio = GROUP_DIR_ORDER.get(gid, [])
    order = [n for n in prio if n in wiki_names] + \
            [n for n in sorted(wiki_names) if n not in prio]
    tabs = [(n, root.subs[n].md_count()) for n in order]
    if root.files:
        tabs.append(('概览', len(root.files)))
    for n in root.subs:
        if is_raw_dir(n):
            tabs.append((n, root.subs[n].md_count()))
    return tabs

# ---------------------------------------------------------------------------
# HTML 片段
# ---------------------------------------------------------------------------

CSS = """\
:root{--bg:#f6f7f9;--text:#1a1a1a;--blue:#2563eb;--border:#e0e0e0}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--text);line-height:1.6;-webkit-font-smoothing:antialiased}
.topbar{background:#16181d;color:#fff;padding:9px 20px;position:sticky;top:0;z-index:200;display:flex;justify-content:space-between;align-items:center;gap:12px}
.topbar .logo{color:#fff;text-decoration:none;font-size:16px;font-weight:600;white-space:nowrap}
.topbar .logo b{color:#3b82f6}
.topbar .crumb{color:#9aa0a6;font-size:12px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.topbar .crumb a{color:#c0c4cc;text-decoration:none;margin:0 2px}
.topbar .crumb a:hover{color:#fff;text-decoration:underline}
.topbar .topnav a{color:#c0c4cc;text-decoration:none;font-size:12px;padding:5px 12px;border:1px solid #4a4f5a;border-radius:6px;margin-left:8px;white-space:nowrap}
.topbar .topnav a:hover{color:#fff;border-color:#8a8f9a;background:#262a33}
.wrap{max-width:1040px;margin:0 auto;padding:18px 20px 70px}
.filters{display:flex;gap:8px;padding:2px 0 12px;flex-wrap:wrap}
.filters input{flex:1;min-width:200px;padding:8px 12px;border:1px solid #d6d9e0;border-radius:8px;font-size:14px;outline:none}
.filters input:focus{border-color:#3b82f6;box-shadow:0 0 0 3px rgba(59,130,246,.12)}
.section-title{font-size:15px;font-weight:700;color:#333;margin:24px 0 12px;padding-bottom:8px;border-bottom:2px solid #3b82f6;display:flex;align-items:center;gap:8px}
.section-title .count{font-size:12px;color:#9aa0a6;font-weight:400}
/* 白马 / 消费（能力圈）：五个具体组名分节，搜索时整块隐藏空组 */
.circlegroup .section-title{margin:18px 0 10px}
.circlegroup:first-child .section-title{margin-top:2px}
.pillrow{display:flex;gap:4px;justify-content:center;flex-wrap:wrap;align-self:center}
.pill.sw2{background:#eef2f7;color:#475569;font-size:10px}
.grp{background:#fff;border:1px solid var(--border);border-radius:12px;padding:14px 16px;margin-bottom:14px;box-shadow:0 1px 2px rgba(0,0,0,.03)}
/* 首页标的区：网格排布，一行 4-5 个（无文件夹 chip）；案例/多学科整宽条 */
.secstocks{display:flex;flex-direction:column;gap:18px}
.secstocks .secgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(188px,1fr));gap:10px;align-items:stretch}
.secstocks .grp{margin-bottom:0;min-width:0;background:#f2f7ff;border:1px solid #b7cdea;box-shadow:0 1px 2px rgba(30,60,120,.06)}
.secstocks .grp-hd{margin-bottom:0;flex-direction:column;align-items:stretch;gap:6px}
.secstocks .grp-hd a.name{display:block;text-align:center;white-space:normal;overflow:visible}
.secstocks .grp-hd .pill{align-self:center}
#sec-general{display:grid;grid-template-columns:repeat(auto-fill,minmax(188px,1fr));gap:10px;align-items:stretch}
#sec-general .grp{margin-bottom:0;min-width:0;background:#f2f7ff;border:1px solid #b7cdea;box-shadow:0 1px 2px rgba(30,60,120,.06)}
#sec-general .grp-hd{margin-bottom:0;flex-direction:column;align-items:stretch;gap:6px}
#sec-general .grp-hd a.name{display:block;text-align:center;white-space:normal;overflow:visible}
#sec-general .grp-hd .pill{align-self:center}
.pill.topic{background:#ede9fe;color:#6d28d9}
#sec-cases{display:grid;grid-template-columns:repeat(auto-fill,minmax(188px,1fr));gap:10px;align-items:stretch}
#sec-cases .grp{margin-bottom:0;min-width:0;background:#fbf6fe;border:1px solid #e2c9f0;box-shadow:0 1px 2px rgba(120,40,160,.06)}
#sec-cases .grp-hd{margin-bottom:0;flex-direction:column;align-items:stretch;gap:6px}
#sec-cases .grp-hd a.name{display:block;text-align:center;white-space:normal;overflow:visible}
#sec-cases .grp-hd .pill{align-self:center}
.grp-hd{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.grp-hd h2{font-size:16px;font-weight:700}
.grp-hd a.name{font-size:16px;font-weight:700;color:inherit;text-decoration:none}
.grp-hd a.name:hover{color:var(--blue)}
.grp-hd .go{margin-left:auto;font-size:12px;color:var(--blue);text-decoration:none;font-weight:500}
.grp-hd .go:hover{text-decoration:underline}
.pill{font-size:11px;padding:2px 9px;border-radius:10px;background:#eef2ff;color:#4338ca;font-weight:500;white-space:nowrap}
.pill.industry{background:#eef0f3;color:#555}
.pill.case{background:#f6ecf9;color:#8e24aa}
.dirchips{display:flex;gap:8px;flex-wrap:wrap}
.chip{display:inline-flex;align-items:center;gap:6px;text-decoration:none;border:1px solid #e0e2e8;background:#fafbfc;border-radius:9px;padding:6px 13px;font-size:13px;color:#333;transition:all .15s}
.chip:hover{border-color:#3b82f6;color:var(--blue);background:#f3f7ff}
.chip b{color:var(--blue);font-weight:600;font-size:12px}
.chip.raw{border-style:dashed}
.page-hd{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:4px 0 4px}
.page-hd h1{font-size:24px;font-weight:800;letter-spacing:.3px}
.meta-line{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0 12px;color:#888;font-size:13px;border-bottom:1px solid #eee;padding-bottom:10px}
.tabbar{display:flex;gap:2px;flex-wrap:wrap;margin:0 0 16px}
.tabbtn{border:1px solid transparent;background:transparent;padding:8px 16px;font-size:14px;color:#555;cursor:pointer;border-radius:8px 8px 0 0;white-space:nowrap;transition:all .12s;font-weight:500}
.tabbtn:hover{color:var(--blue);background:#eef4ff}
.tabbtn.active{color:var(--blue);background:#fff;border-color:#d0d5e0;border-bottom-color:#fff;font-weight:700;box-shadow:0 -1px 4px rgba(0,0,0,.04)}
.tabbtn .n{opacity:.6;font-size:11px;margin-left:5px;font-weight:600}
.panel{display:none}
.panel.active{display:block;background:#fff;border:1px solid #e6e8ee;border-radius:0 12px 12px 12px;padding:16px}
.panel .subhead{font-size:13px;font-weight:700;color:#555;margin:6px 0 10px;display:flex;align-items:center;gap:8px}
.panel .subhead:first-child{margin-top:0}
.panel .subhead .count{font-size:12px;color:#9aa0a6;font-weight:400}
.subhead{border-bottom:1px dashed #eceff4;padding-bottom:4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:9px}
.card{display:block;background:#fbfcfe;border:1px solid #e7eaf0;border-radius:10px;padding:11px 13px;text-decoration:none;color:var(--text);transition:box-shadow .15s,border-color .15s,transform .1s}
.card:hover{box-shadow:0 3px 12px rgba(30,60,120,.1);border-color:#b9cdf5;transform:translateY(-1px)}
.card .t{font-size:13.5px;font-weight:600;line-height:1.4;color:#1f2937}
.card:hover .t{color:var(--blue)}
.card .meta{display:flex;gap:6px;align-items:center;margin-top:7px;flex-wrap:wrap}
.card .sum{font-size:12px;color:#8a909a;margin-top:6px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.tag{font-size:10px;padding:1px 7px;border-radius:4px;font-weight:600;white-space:nowrap}
.tag-wiki{background:#e7f6ec;color:#1f8a4c}
.tag-raw{background:#fdf0e2;color:#d97706}
.tag-concept{background:#e3f0fd;color:#1d6fd0}
.tag-entity{background:#fde8ee;color:#d6336c}
.tag-synthesis{background:#f4e9fb;color:#9333ea}
.tag-paper{background:#e1f4f3;color:#0f766e}
.date{font-size:11px;color:#a4a9b1}
.page-title{font-size:24px;margin:4px 0 8px;font-weight:800;line-height:1.35}
.md{font-size:15px;color:#20242c}
.md h1{font-size:21px;margin:24px 0 10px;line-height:1.4}
.md h2{font-size:17px;margin:22px 0 10px;padding-bottom:4px;border-bottom:1px solid #eef0f4;line-height:1.4}
.md h3{font-size:15px;margin:18px 0 8px}
.md h4,.md h5{font-size:14px;margin:14px 0 6px}
.md p{margin:10px 0}
.md blockquote{border-left:3px solid #3b82f6;padding:6px 14px;margin:12px 0;background:#f6f8fc;color:#4b5563;border-radius:0 6px 6px 0}
.md ul,.md ol{padding-left:26px;margin:10px 0}
.md li{margin:4px 0}
.md table{border-collapse:collapse;width:100%;margin:14px 0;font-size:13px;display:block;overflow-x:auto}
.md th,.md td{border:1px solid #dde0e6;padding:6px 10px;text-align:left}
.md th{background:#f4f5f7;font-weight:600}
.md code{background:#f0f1f4;padding:1px 5px;border-radius:3px;font-size:13px}
.md pre{background:#f4f5f8;padding:14px;border-radius:8px;overflow-x:auto;font-size:13px;margin:14px 0}
.md pre code{background:none;padding:0}
.md a{color:#1d6fd0}
.md .wl-miss{color:#9aa0a6;border-bottom:1px dashed #c7ccd4;cursor:help}
.md img{max-width:100%;border-radius:6px;cursor:zoom-in}
#lb{position:fixed;inset:0;background:rgba(15,18,24,.93);z-index:9999;display:none;overflow:auto;cursor:zoom-out;text-align:center;padding:26px 18px}
#lb.on{display:block}
#lb img{max-width:none;width:auto;height:auto;background:#fff;box-shadow:0 10px 44px rgba(0,0,0,.55)}
#lb em{position:fixed;top:14px;right:18px;font-style:normal;font-size:12.5px;color:#cbd3e0;background:rgba(0,0,0,.45);padding:4px 11px;border-radius:14px}
.md hr{border:none;border-top:1px solid #e8eaef;margin:18px 0}
.backrow{display:flex;gap:16px;flex-wrap:wrap;margin-top:30px;padding-top:14px;border-top:1px solid #e6e8ee}
.backrow a{color:#555;text-decoration:none;font-size:13px}
.backrow a:hover{color:var(--blue)}
.no-results{display:none;text-align:center;padding:50px 20px;color:#9aa0a6}
.empty{color:#9aa0a6;font-size:13px;padding:24px 8px}
/* 首页一级分类 tab（白马 / 学股 / 疯狂的里海 / 多学科） */
.casegrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(188px,1fr));gap:10px;align-items:stretch}
.casegrid .grp{margin-bottom:0;min-width:0;background:#fbf6fe;border:1px solid #e2c9f0;box-shadow:0 1px 2px rgba(120,40,160,.06)}
.casegrid .grp-hd{margin-bottom:0;flex-direction:column;align-items:stretch;gap:6px}
.casegrid .grp-hd a.name{display:block;text-align:center;white-space:normal;overflow:visible}
.casegrid .grp-hd .pill{align-self:center}
@media (max-width:768px){.wrap{padding:12px}.grid{grid-template-columns:1fr}.secstocks{gap:14px}.secgrid,#sec-general,#sec-cases,.casegrid{grid-template-columns:1fr}.md table{display:block}.topbar .crumb{display:none}.tabbar{overflow-x:auto;flex-wrap:nowrap}.tabbtn{padding:7px 12px;font-size:13px}}
"""

# 正文图片点击放大（灯箱）：md 内任意 img 点击后全屏显示原图，点任意处 / Esc 关闭
# 仅当正文确实有 <img> 时才注入（历史 bug：无条件注入 + 未包 <script> + el 未定义，
# 导致每个页面底部都可见这段裸文本并抛 ReferenceError）
LIGHTBOX_JS = (
    'var el=document.getElementById("md");'
    'var lb=document.createElement("div");lb.id="lb";'
    'lb.innerHTML="<em>点击任意处关闭（Esc）</em><img>";'
    'document.body.appendChild(lb);'
    'var lbImg=lb.querySelector("img");'
    'el.addEventListener("click",function(e){'
    'if(e.target.tagName==="IMG"){lbImg.src=e.target.getAttribute("src");lb.classList.add("on");}'
    '});'
    'lb.addEventListener("click",function(){lb.classList.remove("on");lbImg.removeAttribute("src");});'
    'document.addEventListener("keydown",function(e){if(e.key==="Escape")lb.classList.remove("on");});'
)


def lightbox_html(body_html):
    """正文有图片才返回带 <script> 包裹的灯箱，否则返回空串"""
    if '<img' not in body_html:
        return ''
    return '<script>' + LIGHTBOX_JS + '</script>'

def kind_tag(kind):
    m = {'wiki': 'tag-wiki', 'raw': 'tag-raw', 'concept': 'tag-concept',
         'entity': 'tag-entity', 'synthesis': 'tag-synthesis', 'paper': 'tag-paper',
         'track': 'tag-concept'}
    label = {'wiki': 'Wiki', 'raw': '原始', 'concept': '概念', 'entity': '人物',
             'synthesis': '综合', 'paper': '参考', 'track': '跟踪'}.get(kind, kind)
    return '<span class="tag ' + m.get(kind, 'tag-wiki') + '">' + label + '</span>'

def card_html(art, from_file):
    href = posix_rel(from_file, art['_out'])
    s = ('<a class="card" href="' + esc(href) + '">'
         '<div class="t">' + esc(art['title']) + '</div>'
         '<div class="meta">' + kind_tag(art['kind']))
    # 通用区卡片带主题小标签（芒格·格栅理论/复杂经济学/…），分类已由 tab 表达
    if art.get('category') and art.get('topic') and art['topic'] != '其他':
        s += '<span class="pill topic">' + esc(art['topic']) + '</span>'
    if art.get('date'):
        s += '<span class="date">' + esc(art['date']) + '</span>'
    s += '</div>'
    if art.get('summary'):
        s += '<div class="sum">' + esc(art['summary']) + '</div>'
    s += '</a>'
    return s

def duo_article_html(art, from_file):
    """双栏文章卡片：标题 + 一句话核心摘要。"""
    href = posix_rel(from_file, art['_out'])
    core = core_text(art)
    s = '<a class="it" href="' + esc(href) + '">'
    if art.get('date'):
        s += '<div class="dt">' + esc(art['date']) + '</div>'
    s += '<div class="tt">' + esc(art['title']) + '</div>'
    s += ('<div class="cr' + ('' if core else ' empty') + '">' +
          esc(core or '（该篇无一句话核心摘要）') + '</div>')
    s += '</a>'
    return s

def chip_html(text, n, href, raw=False):
    cls = 'chip raw' if raw else 'chip'
    return ('<a class="' + cls + '" href="' + esc(href) + '">' + esc(text) +
            ' <b>' + str(n) + '</b></a>')

def topbar_html(from_file, crumbs):
    """crumbs: (label, target) 或 (label, target, fragment)。fragment 不带 '#'，如 'dir=主题'。"""
    home = posix_rel(from_file, OUT_HOME)
    crumb = '<a href="' + esc(home) + '">投研 Wiki</a>'
    for c in crumbs:
        url = posix_rel(from_file, c[1])
        if len(c) > 2 and c[2]:
            url += '#' + c[2]
        crumb += ' › <a href="' + esc(url) + '">' + esc(c[0]) + '</a>'
    return ('<div class="topbar"><a class="logo" href="' + esc(home) + '">投研<b>Wiki</b></a>'
            '<div class="crumb">' + crumb + '</div>'
            '<div class="topnav"><a href="' + esc(posix_rel(from_file, os.path.join(BASE, 'report', 'index.html'))) + '">📊 Value Line</a></div></div>')

# 仅知识库总页使用：四个 tab 统一的双栏样式（左侧分组索引 + 右侧文章）
# 2026-11-28：弃用「分组外框 + 2 列卡片」，改为无框双栏，放大字号、完整摘要。
DUO_CSS = """\
.panel.duo-tab{padding:22px 0 0;border:none;background:transparent;border-radius:0;box-shadow:none}
.duo-tab .duo{display:grid;grid-template-columns:210px 1fr;gap:46px}
.duo-tab .side{position:sticky;top:60px;align-self:start;max-height:calc(100vh - 80px);overflow-y:auto;scrollbar-width:thin}
.duo-tab .side .side-hint{font-size:11px;letter-spacing:2px;color:#9aa0a6;padding:0 0 8px 12px}
.duo-tab .side .pitem{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 12px;font-size:14.5px;line-height:1.35;color:#374151;border-radius:8px;cursor:pointer;transition:background .12s,color .12s}
.duo-tab .side .pitem:hover{background:#f3f4f6}
.duo-tab .side .pitem.on{background:#111827;color:#fff;font-weight:700}
.duo-tab .side .pitem small{font-size:12px;opacity:.6;font-weight:500;white-space:nowrap}
.duo-tab .duo-pane{display:none}
.duo-tab .duo-pane.on{display:block}
.duo-tab .pn{font-size:32px;font-weight:800;letter-spacing:.5px;border-bottom:2px solid #111827;padding-bottom:12px;margin-bottom:2px}
.duo-tab .pn small{font-size:14px;font-weight:500;color:#6b7280;margin-left:14px;letter-spacing:0}
.duo-tab .articles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;align-items:start;margin-top:18px}
.duo-tab .it{display:block;background:#fff;border:1px solid #93b4f5;border-radius:10px;padding:16px 18px;color:inherit;text-decoration:none;box-shadow:0 1px 2px rgba(15,23,42,.04);transition:border-color .15s,box-shadow .15s,transform .15s;overflow:hidden}
.duo-tab .it:hover{border-color:#93b4f5;box-shadow:0 5px 16px rgba(30,60,120,.09);transform:translateY(-2px)}
.duo-tab .it:hover .tt{color:var(--blue)}
.duo-tab .it .dt{font-size:12.5px;color:#6b7280;letter-spacing:.3px}
.duo-tab .it .tt{font-size:17px;font-weight:700;line-height:1.5;margin-top:5px;color:#1f2937;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.duo-tab .it .cr{font-size:14px;color:#4b5563;line-height:1.7;margin-top:9px;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.duo-tab .it .cr.empty{color:#9aa0a6;font-size:13px}
@media(max-width:768px){.duo-tab .duo{grid-template-columns:1fr;gap:20px}.duo-tab .side{position:static;max-height:none;display:flex;overflow-x:auto;gap:4px;padding-bottom:8px}.duo-tab .side .side-hint{display:none}.duo-tab .side .pitem{flex:0 0 auto;white-space:nowrap}.duo-tab .pn{font-size:26px}.duo-tab .articles{grid-template-columns:1fr}}
"""


def head_html(title, extra_css=''):
    return ('<!DOCTYPE html><html lang="zh"><head><meta charset="UTF-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            '<title>' + esc(title) + '</title>'
            '<style>' + CSS + extra_css + '</style></head><body>')

# ---------------------------------------------------------------------------
# 生成：组页（标的 / 投资案例，单页 Tab 切换）+ 每篇文章的阅读页
# ---------------------------------------------------------------------------

def article_layout(art, gid, raw_name):
    """返回 (tab名, 相对组根的目录链 seg)。seg 也决定文章 HTML 的物理输出位置。"""
    p = art.get('group_path', art['path'])
    if p.startswith('research/' + gid + '/'):
        d = os.path.dirname(p[len('research/' + gid + '/'):])
        seg = [x for x in d.split('/') if x]
        return (seg[0] if seg else '概览'), seg
    if p.startswith('raw/research/' + gid + '/'):
        d = os.path.dirname(p[len('raw/research/' + gid + '/'):])
        inner = [x for x in d.split('/') if x]
        seg = [raw_name] + inner
        return raw_name, seg
    return '概览', []

IMG_RX = re.compile(r'(!\[[^\]]*\]\()([^)\s]+)(\))')

# 配图后面紧跟「> 原图：<CDN 链接>」时，HTML 改用原图链接；
# 本地 assets 文件不删、不入库，仅作原图失效时的离线备份。
ORIGIN_IMG_RX = re.compile(
    r'!\[[^\]]*\]\(([^)\s]+)\)[ \t]*\n(?:[ \t]*\n)?[ \t]*>[ \t]*原图[：:][ \t]*(https?://[^\s)]+)'
)


def origin_image_map(body):
    return {os.path.normpath(src).replace(os.sep, '/'): url
            for src, url in ORIGIN_IMG_RX.findall(body)}


def rewrite_md_assets(body, md_dir, out):
    out_dir = os.path.dirname(out)
    origins = origin_image_map(body)

    def rep(m):
        src = m.group(2)
        if src.startswith(('http://', 'https://', 'data:', '//', '#', '/')):
            return m.group(0)
        key = os.path.normpath(src).replace(os.sep, '/')
        if key in origins:
            return m.group(1) + origins[key] + m.group(3)
        p = os.path.normpath(os.path.join(md_dir, src))
        rel = os.path.relpath(p, out_dir).replace(os.sep, '/')
        return m.group(1) + rel + m.group(3)

    return IMG_RX.sub(rep, body)


# ---------------------------------------------------------------------------
# Markdown 渲染：服务端预渲染（离线可用，不依赖 CDN）+ [[wiki 链接]] 解析
# ---------------------------------------------------------------------------
_MDIT = MarkdownIt('gfm-like').disable('linkify').enable('table')

LINK_MAP = {}   # 归一化页面名 -> 该页输出 html 绝对路径


def _link_keys(name):
    """页面名的可命中键（按优先级：原样 → 去空格 → 去分隔符）"""
    n = (name or '').strip()
    if not n:
        return []
    keys = []
    for k in (n, n.replace(' ', ''), re.sub(r'[\s·・\-—–_/]+', '', n)):
        if k and k not in keys:
            keys.append(k)
    return keys


def register_link(art):
    """登记「标题 / 文件名 / wiki 内相对路径」三种叫法，供 [[...]] 解析"""
    rel = art['path'].replace(os.sep, '/')
    names = [art.get('title', ''), os.path.splitext(os.path.basename(art['path']))[0]]
    # 逻辑路径（research/<code>/…）与真实路径（含容器目录，research/白马/<code>/…）都登记
    for cand in dict.fromkeys([rel, art.get('real_path', rel)]):
        for pref in ('research/', 'raw/research/'):
            if cand.startswith(pref):
                short = cand[len(pref):]
                names += [short, os.path.splitext(short)[0]]
    for nm in names:
        for k in _link_keys(nm):
            LINK_MAP[k] = art['_out']


def layout_all(groups, cases, general):
    """第一遍：只算输出路径并登记链接映射（渲染必须在全部路径确定之后）"""
    for scope, coll in (('stocks', groups), ('cases', cases)):
        for gid, info in coll.items():
            group_out_dir = os.path.join(VIEW_DIR, scope, gid)
            raw_name = raw_top_name(gid, info['articles'])
            for art in info['articles']:
                _tab, seg = article_layout(art, gid, raw_name)
                stem = safe_stem(os.path.splitext(os.path.basename(art['path']))[0])
                art['_out'] = os.path.join(group_out_dir, *seg, stem + '.html')
                register_link(art)
    for art in general:
        cat = art.get('catdir') or art.get('category', 'other')
        art['_out'] = os.path.join(GENERAL_VIEW_DIR, cat,
                                   safe_stem(os.path.splitext(os.path.basename(art['path']))[0]) + '.html')
        register_link(art)


WIKI_RX = re.compile(r'\[\[([^\[\]]+?)\]\]')


def convert_wikilinks(body, out):
    """[[页面名]] → 站内链接；[[xx.md]] → 源文件链接；未命中 → 灰色标记（不再裸显双括号）"""

    def rep(m):
        raw = m.group(1).strip()
        name, label = (raw.split('|', 1) + [raw])[:2]   # [[目标|显示名]]
        name, label = name.strip(), label.strip()
        if name.lower().endswith('.md'):
            src = os.path.join(WIKI_DIR, name.replace('/', os.sep))
            return '[' + label + '](' + posix_rel(out, src) + ')'
        # 允许带目录前缀（本地/广州/xxx、../案例/xxx），按末段匹配
        cands = [name, name.replace('\\', '/').split('/')[-1]]
        target = None
        for cand in cands:
            for k in _link_keys(cand):
                if k in LINK_MAP:
                    target = LINK_MAP[k]
                    break
            if target:
                break
        if not target:
            # 退而求其次：项目内真实存在的文件（如 ../report/reading/xxxx）
            for base_dir in (WIKI_DIR, BASE):
                p = os.path.normpath(os.path.join(base_dir, name))
                if os.path.exists(p):
                    return '[' + label + '](' + posix_rel(out, p) + ')'
            return '<span class="wl-miss" title="未找到同名页面">' + esc(label) + '</span>'
        return '[' + label + '](' + posix_rel(out, target) + ')'

    return WIKI_RX.sub(rep, body)


_CDN_IMG_RX = re.compile(r'<img src="(https?://[^"]+)"')


def no_referrer(html):
    """微信图床 mmbiz.qpic.cn 有 Referer 防盗链：带 Referer 会返回 2KB 占位图。
    HTML 用原图 CDN 链接时禁止发送 Referer，浏览器才会拿到真图。"""
    return _CDN_IMG_RX.sub(r'<img referrerpolicy="no-referrer" src="\1"', html)


def render_md(body, md_dir, out):
    """md 正文 → HTML（图片路径重写 + wiki 链接解析 + 服务端渲染）"""
    text = rewrite_md_assets(body, md_dir, out)
    text = convert_wikilinks(text, out)
    return no_referrer(_MDIT.render(text))


def group_article_page(art, seg, out, display_name, group_idx):
    md_file = os.path.join(WIKI_DIR, art.get('real_path', art['path']).replace('/', os.sep))
    body_html = render_md(art['body'], os.path.dirname(md_file), out)
    tab = seg[0] if seg else '概览'
    back_target = posix_rel(out, group_idx) + '#dir=' + quote(tab)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    html = head_html(art['title'])
    html += topbar_html(out, [(display_name, group_idx), (art['title'], out)])
    html += '<div class="wrap">'
    html += '<h1 class="page-title">' + esc(art['title']) + '</h1>'
    html += '<div class="meta-line">' + kind_tag(art['kind'])
    if art.get('date'):
        html += '<span class="date">' + esc(art['date']) + '</span>'
    html += '<span style="margin-left:auto;color:#b0b5bd">' + esc(os.path.dirname(art['path'])) + '</span></div>'
    html += '<div class="md" id="md">' + body_html + '</div>'
    html += '<div class="backrow"><a href="' + esc(back_target) + '">← 返回 ' + esc(tab) + '</a>'
    html += '<a href="' + esc(posix_rel(out, group_idx)) + '">目录</a>'
    html += '<a href="' + esc(posix_rel(out, OUT_HOME)) + '">首页</a>'
    html += '<a href="' + esc(posix_rel(out, md_file)) + '" style="margin-left:auto">原文文件 ↗</a></div>'
    html += '</div>'
    html += lightbox_html(body_html) + '</body></html>'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)

def panel_sections(folder_or_rootfiles):
    """把某标签下的文章整理为 [(小节标题或'', [articles]), …]，按目录层级展示。"""
    items = []

    def walk(folder, heading):
        if folder.files:
            items.append((heading, folder.files))
        for name, sub in folder.subs.items():
            walk(sub, name if not heading else heading + ' / ' + name)

    if isinstance(folder_or_rootfiles, Folder):
        walk(folder_or_rootfiles, '')
    else:
        if folder_or_rootfiles:
            items.append(('', folder_or_rootfiles))
    return items

TAB_JS = """\
<script>(function(){
var btns=[].slice.call(document.querySelectorAll('.tabbtn'));
var panels=[].slice.call(document.querySelectorAll('.panel'));
function first(){return btns.length?btns[0].getAttribute('data-dir'):'';}
function activate(dir){
  if(!dir){dir=first();}
  btns.forEach(function(b){b.classList.toggle('active',b.getAttribute('data-dir')===dir);});
  panels.forEach(function(p){var isActive=p.getAttribute('data-dir')===dir; p.classList.toggle('active',isActive); p.style.display=isActive?'block':'none';});
}
function fromHash(){
  var h=(location.hash||'').replace(/^#/,'');
  try{h=decodeURIComponent(h);}catch(e){}
  var m=h.match(/(?:^|&)dir=([^&]*)/);
  return m?m[1]:'';
}
btns.forEach(function(b){b.addEventListener('click',function(e){e.preventDefault();activate(this.getAttribute('data-dir'));});});
window.addEventListener('hashchange',function(){var d=fromHash();if(d)activate(d);});
activate(fromHash());
})();</script>"""

# 仅知识库总页使用：各 tab 内双栏索引切换（与 TAB_JS 的目录切换互不干扰）
# 每个 tab 独立管理自己的索引/面板，避免同名分组跨 tab 串台；g 参数兼容旧的 person 参数。
DUO_JS = """\
<script>(function(){
function fromGroup(){
  var h=(location.hash||'').replace(/^#/,'');
  try{h=decodeURIComponent(h);}catch(e){}
  var m=h.match(/(?:^|&)(?:g|person)=([^&]*)/);
  return m?m[1]:'';
}
[].slice.call(document.querySelectorAll('.duo-tab')).forEach(function(tab){
  var nav=[].slice.call(tab.querySelectorAll('.side .pitem'));
  var panes=[].slice.call(tab.querySelectorAll('.duo-pane'));
  if(!nav.length)return;
  function activate(name){
    var ok=panes.some(function(p){return p.getAttribute('data-g')===name;});
    if(!ok){name=nav[0].getAttribute('data-g');}
    nav.forEach(function(b){b.classList.toggle('on',b.getAttribute('data-g')===name);});
    panes.forEach(function(p){var on=p.getAttribute('data-g')===name;p.classList.toggle('on',on);p.style.display=on?'block':'none';});
  }
  nav.forEach(function(b){b.addEventListener('click',function(){
    var name=this.getAttribute('data-g');activate(name);
    try{if(history.replaceState){history.replaceState(null,'','#dir='+encodeURIComponent(tab.getAttribute('data-dir'))+'&g='+encodeURIComponent(name));}}catch(e){}
  });});
  window.addEventListener('hashchange',function(){var g=fromGroup();if(g)activate(g);});
  activate(fromGroup());
});
})();</script>"""

def generate_group(scope, gid, info):
    group_out_dir = os.path.join(VIEW_DIR, scope, gid)
    group_idx = os.path.join(group_out_dir, 'index.html')
    # 标的组：目录名为纯代码（如 raw/research/09896/）时用 CODE_DISPLAY 的中文名，
    # 其余标的/名单池仍用 gid；路径与 URL 一律按 gid。
    display_name = info.get('name') or gid
    if scope == 'stocks' and not gid.isdigit():
        display_name = gid
    is_case = scope == 'cases'

    raw_name = raw_top_name(gid, info['articles'])
    # 每篇文章的 tab / 输出路径
    for art in info['articles']:
        art['_tab'], seg = article_layout(art, gid, raw_name)
        art['_seg'] = seg
        stem = safe_stem(os.path.splitext(os.path.basename(art['path']))[0])
        art['_out'] = os.path.join(group_out_dir, *seg, stem + '.html')

    root = build_group_tree(info['articles'], gid)
    tabs = ordered_tabs(gid, root)

    # 1) 文章阅读页
    written = []
    for art in info['articles']:
        group_article_page(art, art['_seg'], art['_out'], display_name, group_idx)
        written.append(art['_out'])

    # 2) 组页（单页 Tab）
    total = sum(c for _, c in tabs)
    html = head_html(display_name)
    html += topbar_html(group_idx, [(display_name, group_idx)])
    html += '<div class="wrap">'
    html += '<div class="page-hd"><h1>' + esc(display_name) + '</h1>'
    if is_case:
        html += '<span class="pill case">作者案例</span>'
    else:
        ind = info.get('industry', '其他')
        style = INDUSTRY_STYLE.get(ind, INDUSTRY_STYLE_DEFAULT)
        html += ('<span class="pill industry" style="' + style + '">' + esc(ind) + '</span>')
    html += '<span style="font-size:12px;color:#9aa0a6">' + str(total) + ' 篇</span></div>'
    html += '<div class="meta-line">文件夹标签点击即切换，无需跳转 · 点击文章进入阅读</div>'
    html += '<div class="tabbar">'
    for name, cnt in tabs:
        html += ('<button class="tabbtn" data-dir="' + esc(name) + '">' +
                 esc(name) + '<span class="n">' + str(cnt) + '</span></button>')
    html += '</div>'

    for name, cnt in tabs:
        panel = '<div class="panel" data-dir="' + esc(name) + '">'
        if name == '概览':
            sections = panel_sections(root.files)
        else:
            sections = panel_sections(root.subs[name])
        n_items = 0
        for heading, arts in sections:
            n_items += len(arts)
            if heading:
                panel += '<div class="subhead">' + esc(heading) + ' <span class="count">' + str(len(arts)) + ' 篇</span></div>'
            panel += '<div class="grid">'
            for art in arts:
                panel += card_html(art, group_idx)
            panel += '</div>'
        if not n_items:
            panel += '<div class="empty">（暂无内容）</div>'
        panel += '</div>'
        html += panel

    html += '</div>' + TAB_JS + '</body></html>'
    os.makedirs(group_out_dir, exist_ok=True)
    with open(group_idx, 'w', encoding='utf-8') as f:
        f.write(html)
    written.append(group_idx)
    return written

# ---------------------------------------------------------------------------
# 生成：知识库文章（书籍 / 巴芒 / 基金经理 / 文章）
# ---------------------------------------------------------------------------

def general_article_page(art, out):
    md_file = os.path.join(WIKI_DIR, art.get('real_path', art['path']).replace('/', os.sep))
    body_html = render_md(art['body'], os.path.dirname(md_file), out)
    topic = art.get('category', GENERAL_TAB_NAME)
    # 四个 tab 均为双栏：返回时定位回该篇所属分组，而不是默认第一个
    frag = 'dir=' + quote(topic) + '&g=' + quote(duo_group_of(art, topic))
    back_target = posix_rel(out, GENERAL_IDX) + '#' + frag
    html = head_html(art['title'])
    html += topbar_html(out, [(GENERAL_TAB_NAME, GENERAL_IDX), (topic, GENERAL_IDX, frag)])
    html += '<div class="wrap">'
    html += '<h1 class="page-title">' + esc(art['title']) + '</h1>'
    html += '<div class="meta-line">' + kind_tag(art['kind'])
    if art.get('date'):
        html += '<span class="date">' + esc(art['date']) + '</span>'
    html += '<span style="margin-left:auto;color:#b0b5bd">' + esc(os.path.dirname(art['path'])) + '</span></div>'
    html += '<div class="md" id="md">' + body_html + '</div>'
    html += '<div class="backrow"><a href="' + esc(back_target) + '">← 返回 ' + esc(topic) + '</a>'
    html += '<a href="' + esc(posix_rel(out, GENERAL_IDX)) + '">目录</a>'
    html += '<a href="' + esc(posix_rel(out, OUT_HOME)) + '">首页</a>'
    html += '<a href="' + esc(posix_rel(out, md_file)) + '" style="margin-left:auto">原文文件 ↗</a></div>'
    html += '</div>'
    html += lightbox_html(body_html) + '</body></html>'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)

def general_topic_order(general):
    """按 GENERAL_CATEGORY_ORDER 优先、其余字典序，返回出现过的目录分类（书籍/投资/文章）。"""
    grouped = {}
    for art in general:
        grouped.setdefault(art.get('category', '其他'), []).append(art)
    ordered = []
    for t in GENERAL_CATEGORY_ORDER:
        if t in grouped:
            ordered.append(t)
    for t in sorted(grouped):
        if t not in ordered:
            ordered.append(t)
    return grouped, ordered

def person_of_general(art):
    """基金经理类文章按人物分组：取文件名日期后的作者段，统一别名后返回。"""
    stem = os.path.splitext(os.path.basename(art.get('real_path', art['path'])))[0]
    name = stem.split('-', 3)[3] if len(stem.split('-', 3)) > 3 else stem
    aliases = {
        '戴斌（MA200）': '戴斌', '戴斌访谈': '戴斌', '聪明投资者访谈戴斌': '戴斌',
        'ljm94': '達人知命', '塞斯卡拉曼访谈': '塞斯卡拉曼', '丘栋荣TriValue路演': '丘栋荣',
        '管清友对话王文': '王文 · 管清友', '聪明投资者': '丘栋荣 · 戴斌 · 王文',
        '逸修1': '逸修1', '曼巴投资': '曼巴投资', '徐新': '徐新',
        '霍华德马克斯': '霍华德·马克斯',
    }
    for key, label in aliases.items():
        if key in name:
            return label
    return name

# 知识库四个 tab 统一为双栏样式后，各 tab 左侧索引的分组维度（2026-11-28）
ARTICLE_SUBDIR_LABELS = {
    'concepts': '概念', 'entities': '人物', 'papers': '参考', 'synthesis': '综合',
}
DUO_SIDE_HINT = {
    '基金经理': '人物', '书籍': '作者', '巴芒': '资料', '文章': '分类',
}

def duo_group_of(art, category):
    """双栏左侧索引的分组键：基金经理按人物，其余按各自最自然的维度。"""
    stem = os.path.splitext(os.path.basename(art.get('real_path', art['path'])))[0]
    if category == '基金经理':
        return person_of_general(art)
    if category == '书籍':
        parts = stem.split('_')
        if len(parts) >= 2 and re.fullmatch(r'\d{4}', parts[1]):
            return parts[0]              # 作者_年份_书名
        if '艾德勒阅读法' in stem:
            return '艾德勒阅读法'          # 阅读法系列笔记，无单一作者
        return '其他'
    if category == '巴芒':
        return '艾德勒阅读法' if '艾德勒阅读法' in stem else '股东大会资料'
    if category == '文章':
        # raw/research/articles/ 下的散篇无 subdir，归「原始文章」而非笼统的「其他」
        return ARTICLE_SUBDIR_LABELS.get(art.get('subdir')) or '原始文章'
    return '其他'


def general_group_page(general):
    """知识库整组页：view/knowledge/index.html，目录（书籍/巴芒/基金经理/文章）当顶栏 tab，就地切换。"""
    grouped, ordered = general_topic_order(general)
    total = len(general)
    html = head_html(GENERAL_TAB_NAME, DUO_CSS)
    html += topbar_html(GENERAL_IDX, [(GENERAL_TAB_NAME, GENERAL_IDX)])
    html += '<div class="wrap">'
    html += '<div class="page-hd"><h1>' + GENERAL_TAB_NAME + '</h1><span class="pill case">非标的 · 跨学科</span>'
    html += '<span style="font-size:12px;color:#9aa0a6">' + str(total) + ' 篇</span></div>'
    html += '<div class="meta-line">按目录分类：书籍 / 投资（巴芒·基金经理）/ 文章 · 顶部切换目录，左侧切换分组</div>'
    html += '<div class="tabbar">'
    for t in ordered:
        html += ('<button class="tabbtn" data-dir="' + esc(t) + '">' +
                 esc(t) + '<span class="n">' + str(len(grouped[t])) + '</span></button>')
    html += '</div>'
    for t in ordered:
        panel = '<div class="panel duo-tab" data-dir="' + esc(t) + '">'
        buckets = {}
        for art in grouped[t]:
            buckets.setdefault(duo_group_of(art, t), []).append(art)
        ordered_groups = sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        panel += ('<div class="duo"><aside class="side"><div class="side-hint">' +
                  esc(DUO_SIDE_HINT.get(t, '分组')) + '</div>')
        for i, (gname, arts) in enumerate(ordered_groups):
            panel += ('<div class="pitem' + (' on' if i == 0 else '') + '" data-g="' +
                      esc(gname) + '"><span>' + esc(gname) + '</span><small>' +
                      str(len(arts)) + '</small></div>')
        panel += '</aside><main class="people">'
        for i, (gname, arts) in enumerate(ordered_groups):
            arts = sorted(arts, key=lambda a: a.get('date', ''), reverse=True)
            panel += ('<div class="duo-pane' + (' on' if i == 0 else '') +
                      '" data-g="' + esc(gname) + '">')
            panel += ('<div class="pn">' + esc(gname) + '<small>' + str(len(arts)) +
                      ' 篇</small></div><div class="articles">')
            for art in arts:
                panel += duo_article_html(art, GENERAL_IDX)
            panel += '</div></div>'
        panel += '</main></div>'
        panel += '</div>'
        html += panel
    html += '</div>' + TAB_JS + DUO_JS + '</body></html>'
    os.makedirs(GENERAL_VIEW_DIR, exist_ok=True)
    with open(GENERAL_IDX, 'w', encoding='utf-8') as f:
        f.write(html)
    return GENERAL_IDX

def generate_general(general):
    written = []
    for art in general:
        cat = art.get('catdir') or art.get('category', 'other')
        out = os.path.join(GENERAL_VIEW_DIR, cat,
                           safe_stem(os.path.splitext(os.path.basename(art['path']))[0]) + '.html')
        art['_out'] = out
        general_article_page(art, out)
        written.append(out)
    written.append(general_group_page(general))
    return written

def track_article_page(art, out):
    """跟踪报告阅读页：正文服务端预渲染，离线 / GitHub Pages 均可直接打开。

    源文件在 report/（md 源层，deploy.yml 以 --exclude='*.md' 排除、不进 Pages），
    因此不生成「原文文件」外链，只在元信息里标注来源路径；正文已完整内嵌。
    """
    body_html = render_md(art['body'], os.path.dirname(art['src_md']), out)
    frag = 'dir=' + quote(TRACK_TAB_NAME)
    home = posix_rel(out, OUT_HOME)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    html = head_html(art['title'])
    html += topbar_html(out, [(TRACK_TAB_NAME, OUT_HOME, frag)])
    html += '<div class="wrap">'
    html += '<h1 class="page-title">' + esc(art['title']) + '</h1>'
    html += '<div class="meta-line">' + kind_tag(art['kind'])
    html += '<span class="pill topic">' + esc(art['label']) + '</span>'
    if art.get('date'):
        html += '<span class="date">' + esc(art['date']) + '</span>'
    html += ('<span style="margin-left:auto;color:#b0b5bd">来源：' +
             esc(art['path']) + '</span></div>')
    html += '<div class="md" id="md">' + body_html + '</div>'
    html += ('<div class="backrow"><a href="' + esc(home + '#' + frag) +
             '">← 返回 ' + esc(TRACK_TAB_NAME) + '</a>')
    html += '<a href="' + esc(home) + '">首页</a></div>'
    html += '</div>'
    html += lightbox_html(body_html) + '</body></html>'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)

def generate_track(track):
    written = []
    for art in track:
        track_article_page(art, art['_out'])
        written.append(art['_out'])
    return written

# ---------------------------------------------------------------------------
# 生成：首页
# ---------------------------------------------------------------------------

def home_section_blocks(pairs, from_file, scope, sw2_map=None):
    """pairs: [(gid, info)] 已排好序。scope 决定 stocks/cases 分组链接。
    首页块只保留 名称+标签（无"进入"、无文件夹 chip），一行可放 4-5 个标的。
    sw2_map: {gid: 申万二级行业名}，仅能力圈分组传入；有值时在卡片上追加一个小标签。
    其余 tab 不传，卡片渲染保持原样。"""
    html = ''
    for gid, info in pairs:
        group_idx = os.path.join(VIEW_DIR, scope, gid, 'index.html')
        sw2 = (sw2_map or {}).get(gid)
        data = (info.get('name', gid) + ' ' + info.get('industry', '') + ' ' + gid + ' ' +
                (sw2 or '') + ' ' + ' '.join(a['title'] for a in info['articles'])).lower()
        html += '<div class="grp" data-search="' + esc(data) + '">'
        html += '<div class="grp-hd"><a class="name" href="' + esc(posix_rel(from_file, group_idx)) + '">' + esc(info.get('name', gid)) + '</a>'
        if scope == 'cases':
            html += '<span class="pill case">作者案例</span>'
        else:
            ind = info.get('industry', '其他')
            style = INDUSTRY_STYLE.get(ind, INDUSTRY_STYLE_DEFAULT)
            ind_pill = ('<span class="pill industry" style="' + style + '">' +
                        esc(ind) + '</span>')
            if sw2:
                # 申万二级行业退居卡片小标签，与原行业标签并排一行
                html += ('<div class="pillrow">' + ind_pill +
                         '<span class="pill sw2" title="申万 2021 二级行业">' +
                         esc(sw2) + '</span></div>')
            else:
                html += ind_pill
        html += '</div>'
        html += '</div>'
    return html

def home_section_stock_blocks(groups, from_file):
    """按行业分组，同类标的连排成一行网格；不同行业用独立行隔开（类与类之间留空）。
    名单池组单独成一行垫底（名单是名单、标的是标的）。"""
    by_ind = {}
    for gid, info in groups.items():
        if info.get('is_list'):
            continue
        by_ind.setdefault(info.get('industry', '其他'), []).append((gid, info))
    html = ''
    for ind in sorted(by_ind):
        order = sorted(by_ind[ind], key=lambda x: x[0])
        html += '<div class="secgrid">' + home_section_blocks(order, from_file, 'stocks') + '</div>'
    lists = sorted((gid, info) for gid, info in groups.items() if info.get('is_list'))
    if lists:
        html += ('<div class="subhead">名单池 <span class="count">' +
                 str(len(lists)) + ' 个</span></div>')
        html += ('<div class="secgrid">' +
                 home_section_blocks(lists, from_file, 'stocks') + '</div>')
    return html

def folder_titles(folder):
    """递归收集文件夹下全部文章标题（供首页卡片搜索命中用）。"""
    out = [a['title'] for a in folder.files]
    for s in folder.subs.values():
        out += folder_titles(s)
    return out

def home_section_case_groups(gid, info, from_file):
    """专题 tab（学股 / 疯狂的里海）：按组内标签生成卡片，点击直达组页对应标签。"""
    group_idx = os.path.join(VIEW_DIR, 'cases', gid, 'index.html')
    idx_href = posix_rel(from_file, group_idx)
    root = build_group_tree(info['articles'], gid)
    html = ''
    for name, cnt in ordered_tabs(gid, root):
        href = idx_href + (('#dir=' + quote(name)) if name else '')
        titles = ([a['title'] for a in root.files] if name == '概览'
                  else folder_titles(root.subs[name]))
        data = (gid + ' ' + info.get('name', gid) + ' ' + name + ' ' +
                ' '.join(titles)).lower()
        html += '<div class="grp" data-search="' + esc(data) + '">'
        html += ('<div class="grp-hd"><a class="name" href="' + esc(href) + '">' +
                 esc(name) + '</a>')
        html += '<span class="pill topic">' + str(cnt) + ' 篇</span></div>'
        html += '</div>'
    return html

def split_home_groups(groups):
    """按标的容器目录（research/ 下五组 + AI软件）拆分：
    (各容器 → 组, 仅原始资料的组)。五组容器最终合并为能力圈 tab。"""
    by_container = {d: {} for d in CONTAINER_DIRS}
    raw_only = {}
    for gid, info in groups.items():
        hit = info.get('container')      # 名单池组自带容器归属
        for a in info['articles']:
            if hit:
                break
            rp = a.get('real_path', '')
            for d in CONTAINER_DIRS:
                if rp.startswith('research/' + d + '/'):
                    hit = d
                    break
        if not hit and info.get('industry') in CONTAINER_DIRS:
            # 只有原始资料、尚未建 wiki 页的组：行业与容器同名时归入对应容器 tab
            # （如 raw/research/09896/ 行业＝消费 → 消费 tab），不再垫底到首个 tab
            hit = info['industry']
        (by_container[hit] if hit else raw_only)[gid] = info
    return by_container, raw_only

def home_section_container(container_groups, raw_only, from_file):
    """标的容器 tab：容器内标的按行业分行；仅原始资料的组只在首个 tab 垫底一节。"""
    html = home_section_stock_blocks(container_groups, from_file)
    if raw_only:
        html += ('<div class="subhead">仅原始资料 <span class="count">' +
                 str(len(raw_only)) + ' 个</span></div>')
        html += ('<div class="secgrid">' +
                 home_section_blocks(sorted(raw_only.items()), from_file, 'stocks') +
                 '</div>')
    return html

def home_section_circle(container_groups, raw_only, from_file):
    """能力圈分组（2026-11-18）：tab 内只按五个具体组名分节，卡片直接在组名下铺开。

    用于 CIRCLE_TABS（白马 / 消费）；AI软件 及非标的 tab 仍走
    home_section_container 的原按行业分行逻辑，不受影响。

    层级只有两层：能力圈（tab）→ 具体组名（消费 / 医疗 / 周期 / 制造 / 科技）。
    申万二级行业不再单独成层，只作为卡片小标签（STOCK_SW2）。
    """
    pairs = list(container_groups.items())
    raw_gids = set(raw_only or {})
    if raw_only:
        pairs += list(raw_only.items())

    # 具体组名 -> [(gid, info)]
    buckets = {}
    for gid, info in pairs:
        if info.get('is_list'):
            continue
        grp = STOCK_CIRCLE_GROUP.get(gid, '未分组')
        buckets.setdefault(grp, []).append((gid, info))

    sw2_map = {gid: sw2 for gid, sw2 in STOCK_SW2.items()}
    grp_order = list(CIRCLE_GROUPS) + ['未分组']
    html = ''
    for grp in grp_order:
        arts = sorted(buckets.get(grp, []), key=lambda x: x[0])
        if not arts:
            continue
        n_raw = sum(1 for gid, _ in arts if gid in raw_gids)
        extra = (' <span class="count">（其中 ' + str(n_raw) + ' 个仅有原始资料）</span>') if n_raw else ''
        html += ('<div class="circlegroup"><div class="section-title">' + esc(grp) +
                 ' <span class="count">' + str(len(arts)) + ' 个标的</span>' + extra + '</div>')
        html += ('<div class="secgrid">' +
                 home_section_blocks(arts, from_file, 'stocks', sw2_map) + '</div>')
        html += '</div>'

    lists = sorted((gid, info) for gid, info in pairs if info.get('is_list'))
    if lists:
        html += ('<div class="subhead">名单池 <span class="count">' +
                 str(len(lists)) + ' 个</span></div>')
        html += ('<div class="secgrid">' +
                 home_section_blocks(lists, from_file, 'stocks') + '</div>')
    return html

def home_section_general(general, from_file):
    """通用区每个目录分类（书籍/投资/文章）单独一张卡片（不再整体显示大类 + 总篇数的大标题块）。"""
    if not general:
        return ''
    grouped, ordered = general_topic_order(general)
    idx_href = posix_rel(from_file, GENERAL_IDX)
    html = ''
    for cat in ordered:
        arts = grouped[cat]
        href = idx_href + '#dir=' + quote(cat)
        search_text = cat + ' ' + ' '.join(a['title'] for a in arts)
        html += '<div class="grp" data-search="' + esc(search_text).lower() + '">'
        html += '<div class="grp-hd"><a class="name" href="' + esc(href) + '">' + esc(cat) + '</a>'
        html += '<span class="pill topic">' + str(len(arts)) + ' 篇</span></div>'
        html += '</div>'
    return html

def home_section_track(track, from_file):
    """跟踪 tab：一份报告一张卡片，点击直达站内阅读页（与其他 tab 卡片同构）。"""
    html = ''
    for art in track:
        href = posix_rel(from_file, art['_out'])
        data = (TRACK_TAB_NAME + ' ' + art['title'] + ' ' + art['label'] + ' ' +
                art['path'] + ' ' + art.get('summary', '')).lower()
        html += '<div class="grp" data-search="' + esc(data) + '">'
        html += ('<div class="grp-hd"><a class="name" href="' + esc(href) + '">' +
                 esc(art['title']) + '</a>')
        html += '<span class="pill topic">' + esc(art['label']) + '</span></div>'
        html += '</div>'
    return html

HOME_JS = """\
<script>(function(){
var btns=[].slice.call(document.querySelectorAll('.tabbtn'));
var panels=[].slice.call(document.querySelectorAll('.panel'));
function activate(dir){
  if(!dir){dir=btns.length?btns[0].getAttribute('data-dir'):'';}
  btns.forEach(function(b){b.classList.toggle('active',b.getAttribute('data-dir')===dir);});
  panels.forEach(function(p){var on=p.getAttribute('data-dir')===dir;p.classList.toggle('active',on);p.style.display=on?'block':'none';});
}
function fromHash(){
  var h=(location.hash||'').replace(/^#/,'');
  try{h=decodeURIComponent(h);}catch(e){}
  var m=h.match(/(?:^|&)dir=([^&]*)/);
  return m?m[1]:'';
}
btns.forEach(function(b){b.addEventListener('click',function(e){e.preventDefault();activate(this.getAttribute('data-dir'));});});
window.addEventListener('hashchange',function(){var d=fromHash();if(d)activate(d);});
activate(fromHash());
var input=document.getElementById('search');
function doSearch(){
  var q=(input.value||'').trim().toLowerCase();
  var counts={},order=[],total=0;
  panels.forEach(function(p){
    var n=0;
    p.querySelectorAll('.grp').forEach(function(g){
      var hit=!q||(g.getAttribute('data-search')||'').indexOf(q)>-1;
      g.style.display=hit?'':'none';
      if(hit)n++;
    });
    p.querySelectorAll('.secgrid').forEach(function(sg){
      var any=false;
      sg.querySelectorAll('.grp').forEach(function(c){if(c.style.display!=='none')any=true;});
      sg.style.display=any?'':'none';
    });
    p.querySelectorAll('.circlegroup').forEach(function(g){
      var any=false;
      g.querySelectorAll('.grp').forEach(function(c){if(c.style.display!=='none')any=true;});
      g.style.display=any?'':'none';
    });
    var dir=p.getAttribute('data-dir');
    counts[dir]=n;order.push(dir);total+=n;
    btns.forEach(function(b){if(b.getAttribute('data-dir')===dir){var c=b.querySelector('.n');if(c)c.textContent=n;}});
  });
  if(q&&total){
    var cur=document.querySelector('.tabbtn.active');
    var curDir=cur?cur.getAttribute('data-dir'):'';
    if(!counts[curDir]){for(var i=0;i<order.length;i++){if(counts[order[i]]){activate(order[i]);break;}}}
  }
  document.getElementById('noresults').style.display=total?'none':'block';
}
if(input){input.addEventListener('input',doSearch);input.addEventListener('keydown',function(e){if(e.key==='Escape'){this.value='';doSearch();}});}
})();</script>"""


def build_home(groups, cases, general, track):
    """首页：一级分类 tab（能力圈 / AI软件 / 各专题 / 知识库 / 跟踪）+ 分类内卡片。"""
    by_container, raw_only = split_home_groups(groups)

    panels = []      # [(tab 名, 卡片数, panel 内层 HTML)]
    # 白马 / 消费 两个容器合并为单一「能力圈」tab：27 个标的一起按五个具体组名分节，
    # 「仅原始资料」的组（AMZN/GOOGL/MSFT/中芯国际/心动）也并入此处。
    merged = {}
    for cdir in CIRCLE_TABS:
        merged.update(by_container.get(cdir, {}))
    section = home_section_circle(merged, raw_only, OUT_HOME)
    inner = '<div class="secstocks">' + section + '</div>'
    panels.append((CIRCLE_TAB_NAME, inner.count('class="grp"'), inner))
    # 其余容器（AI软件 是具体行业）保持原按行业分行逻辑，一行不动
    for cdir in CONTAINER_DIRS:
        if cdir in CIRCLE_TABS:
            continue
        section = home_section_container(by_container.get(cdir, {}), None, OUT_HOME)
        inner = '<div class="secstocks">' + section + '</div>'
        panels.append((cdir, inner.count('class="grp"'), inner))
    for gid, info in sorted(cases.items()):
        inner = ('<div class="casegrid">' +
                 home_section_case_groups(gid, info, OUT_HOME) + '</div>')
        panels.append((gid, inner.count('class="grp"'), inner))
    if general:
        inner = ('<div id="sec-general">' +
                 home_section_general(general, OUT_HOME) + '</div>')
        panels.append((GENERAL_TAB_NAME, inner.count('class="grp"'), inner))
    # 跟踪 tab 垫底（首页一级分类最后一个），一张卡片 = 一份 report/ 跟踪报告
    if track:
        inner = ('<div class="casegrid">' +
                 home_section_track(track, OUT_HOME) + '</div>')
        panels.append((TRACK_TAB_NAME, inner.count('class="grp"'), inner))

    body = head_html('投研 Wiki')
    body += topbar_html(OUT_HOME, [])
    body += '<div class="wrap">'
    body += '<div class="filters"><input type="text" id="search" placeholder="搜索标的 / 标签 / 文章标题…（正文检索请在打开文章后按 Ctrl+F）"></div>'
    body += '<div class="tabbar">'
    for name, cnt, _inner in panels:
        body += ('<button class="tabbtn" data-dir="' + esc(name) + '">' + esc(name) +
                 '<span class="n">' + str(cnt) + '</span></button>')
    body += '</div>'
    for i, (name, _cnt, inner) in enumerate(panels):
        cls = 'panel active' if i == 0 else 'panel'
        body += ('<div class="' + cls + '" data-dir="' + esc(name) + '">' +
                 inner + '</div>')
    body += '<div class="no-results" id="noresults">没有匹配的内容</div>'
    body += '</div>'
    body += HOME_JS
    body += '</body></html>'
    with open(OUT_HOME, 'w', encoding='utf-8') as f:
        f.write(body)

# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def validate_scan(groups, cases, general):
    """生成前自检：①磁盘上每个 md 恰好被收录一次 ②通用目录没被当成标的 ③知识库分类合法。

    2026-10-31 连踩两坑（`投资/` 被当成标的组、同名文件互相覆盖），都属「目录结构与
    分类映射不同步」。此处一次性兜住：任一项不过直接终止，不留半成品站点。
    """
    errors = []

    # ① 收录清单 vs 磁盘清单
    collected = []
    for coll in (groups, cases):
        for info in coll.values():
            collected += [a['real_path'] for a in info['articles']]
    collected += [a['real_path'] for a in general]

    expected = set()
    for root in (('research',), ('raw', 'research')):
        base = os.path.join(WIKI_DIR, *root)
        if not os.path.isdir(base):
            continue
        for sub in os.listdir(base):
            subpath = os.path.join(base, sub)
            if not os.path.isdir(subpath):
                continue      # 目录根散落的 index.md / log.md 之类不收录
            for _rel, fpath in iter_md(subpath):
                expected.add(os.path.relpath(fpath, WIKI_DIR).replace(os.sep, '/'))

    seen, dup = set(), []
    for p in collected:
        if p in seen:
            dup.append(p)
        seen.add(p)
    missing = sorted(expected - seen)
    extra = sorted(seen - expected)
    if missing:
        errors.append(f"{len(missing)} 个 md 未被收录，例如 {missing[:3]}")
    if dup:
        errors.append(f"{len(dup)} 个 md 被重复收录，例如 {dup[:3]}")
    if extra:
        errors.append(f"{len(extra)} 个收录项不在预期目录内，例如 {extra[:3]}")

    # ② 通用目录（或其子目录）不许出现在标的/专题里
    covered_top = {k.split('/')[0] for k in RAW_GENERAL_DIRS}
    for label, coll in (('标的', groups), ('专题', cases)):
        for gid in coll:
            if gid in covered_top:
                errors.append(f"{label}「{gid}」其实是 RAW_GENERAL_DIRS 收录的通用目录，"
                              f"不该被当成{label}（检查 RAW_GENERAL_DIRS 的键与跳过判断）")

    # ③ 知识库文章必须有合法分类
    bad_cat = [a['real_path'] for a in general if a.get('category') not in GENERAL_CATEGORY_ORDER]
    if bad_cat:
        errors.append(f"{len(bad_cat)} 篇知识库文章分类不在 {GENERAL_CATEGORY_ORDER} 内，"
                      f"例如 {bad_cat[:3]}（检查 RAW_GENERAL_DIRS 映射）")

    if errors:
        print("\n[自检失败]")
        for e in errors:
            print("  x " + e)
        print("已终止，未生成站点。")
        return False
    print(f"  自检通过: {len(seen)} 个 md 各归一处（标的/专题/{GENERAL_TAB_NAME}）")
    return True


def validate_layout(groups, cases, general):
    """第二遍自检：输出路径必须唯一。两篇同名 md 落到同一目录会互相覆盖（静默丢文章）。"""
    arts = [a for coll in (groups, cases) for info in coll.values() for a in info['articles']]
    arts += general
    owner = {}
    for art in arts:
        out = art.get('_out')
        if not out:
            print(f"\n[自检失败] 未计算输出路径: {art['real_path']}")
            return False
        prev = owner.get(out)
        if prev is not None and prev != art['real_path']:
            print(f"\n[自检失败] 输出路径冲突: {os.path.relpath(out, BASE)}")
            print(f"  <- {prev}")
            print(f"  <- {art['real_path']}")
            print("  两篇同名 md 会互相覆盖，需在输出目录上区分（或改文件名）。")
            return False
        owner[out] = art['real_path']
    return True


def main():
    print("扫描 research-wiki/ ...")
    groups, cases, general = scan_wiki()
    track = scan_track_reports()
    n_stock = sum(len(v['articles']) for v in groups.values())
    n_case = sum(len(v['articles']) for v in cases.values())
    print(f"  标的: {len(groups)} 个 ({n_stock} 篇) | 投资案例: {len(cases)} 个专题 ({n_case} 篇) | {GENERAL_TAB_NAME}: {len(general)} 篇 | {TRACK_TAB_NAME}: {len(track)} 篇")
    if not validate_scan(groups, cases, general):
        sys.exit(1)

    print("生成页面 ...")
    os.makedirs(VIEW_DIR, exist_ok=True)
    layout_all(groups, cases, general)   # 先定路径，供 [[wiki 链接]] 解析
    if not validate_layout(groups, cases, general):
        sys.exit(1)
    written = []
    for gid, info in groups.items():
        written += generate_group('stocks', gid, info)
    for gid, info in cases.items():
        written += generate_group('cases', gid, info)
    written += generate_general(general)
    written += generate_track(track)
    build_home(groups, cases, general, track)
    written.append(OUT_HOME)

    print(f"  共生成 {len(written)} 个页面")
    print(f"  首页: {OUT_HOME}")
    print(f"  页面目录: {VIEW_DIR}")

if __name__ == '__main__':
    main()
