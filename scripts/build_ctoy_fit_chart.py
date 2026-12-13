# -*- coding: utf-8 -*-
"""泡泡玛特抖音榜单可视化（重构版）——三张图各自只讲一件事。

图1 逐月席位数（纯观测，主图）
图2 销售额档位区间（仅榜单口径，不与财报混画）
图3 销量×单价反推（2026-04 起，🟡推算，显式标注误差）
财报数据改用表格呈现，不再画成"月均插值"假折线。

输出：report/泡泡玛特/analysis/泡泡玛特抖音榜单拟合.html
"""
import os, re, json, difflib

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'data', 'tmp', '潮玩', 'ctoy-douyin-top10')


def norm(s):
    s = re.sub(r'[\s×xX\-—–（）()·、,，\[\]]', '', str(s)).lower()
    # 「线上拆盒-」是销售形式前缀，不是产品名差异，去掉后才能与常规款同款匹配
    for w in ['线上拆盒', '系列', '盲盒', '搪胶毛绒挂件', '搪胶毛绒', '毛绒挂件', '搪胶脸', '挂件', '公仔', '手办']:
        s = s.replace(w, '')
    return s


def price(s):
    m = re.match(r'^(\d+(?:\.\d+)?)', str(s).strip())
    return float(m.group(1)) if m else None


def vol(s, exact_unit=False):
    """档位 -> (下限万件, 上限万件)；exact_unit=True 时纯数值按「万件」精确值处理（2025-01 表头为万件/套）。"""
    t = str(s).lower().replace('w', '').replace(' ', '').replace('~', '-').replace('—', '-')
    m = re.match(r'^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\+?$', t)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.match(r'^(\d+(?:\.\d+)?)\+?$', t)
    if m:
        v = float(m.group(1))
        return (v, v) if exact_unit else (v, None)
    return None


def band(s, exact=False):
    if not s or 'unclear' in str(s).lower():
        return None
    t = str(s).strip().lower().replace(' ', '').replace('—', '-').replace('~', '-')
    t = t.replace('w', '').replace('万', '')
    m = re.match(r'^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\+?$', t)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.match(r'^(\d+(?:\.\d+)?)\+?$', t)
    if m:
        v = float(m.group(1))
        return (v, v) if exact else (v, None)
    return None


def load_data():
    data = {}
    for fn in ('extracted_2024_2025.json', 'extracted_2025_2026.json'):
        p = os.path.join(ROOT, fn)
        if os.path.exists(p):
            for k, v in json.load(open(p, encoding='utf-8')).items():
                if re.match(r'^20\d\d-\d\d$', k):
                    data[k] = v
    return dict(sorted(data.items()))


def build_rows(data):
    rows = []
    for period, v in data.items():
        sales, volume = v.get('sales') or [], v.get('volume') or []
        exact = period in ('2024-12', '2025-01')
        bs = [band(x.get('amount', ''), exact) for x in sales]
        bs = [b for b in bs if b]
        closed = [b for b in bs if b[1] is not None]
        lo = sum(b[0] for b in bs)
        hi = sum(b[1] for b in closed)
        no_amount = not bs

        # 反推：2025-04 起销量列统一为「10w-25w」档位，可反推。
        # 2025-01 虽有万件数值，但本身已有精确销售额（无需反推）、且仅 2 款同款匹配会误导；
        # 2025-03 未发布销量榜；2024 年销量单位是「件」不是「万件」——均排除
        est_lo = est_hi = est_open = 0
        matched = 0
        if period < '2025-04':
            rows.append({
                'p': period, 'n': len(sales) if sales else (v.get('volume_seats') or 0),
                'vn': len(volume) or (v.get('volume_seats') or 0),
                'lo': None if no_amount else round(lo),
                'hi': None if no_amount else (round(hi) if closed else None),
                'mid': None if no_amount else (round((lo + hi) / 2) if closed else None),
                'open': len(bs) - len(closed), 'no_amount': no_amount,
                'est_lo': None, 'est_hi': None, 'est_open': None, 'matched': 0,
                'products': [x.get('product', '') for x in sales], 'note': v.get('note', ''),
            })
            continue
        for s in sales:
            a, p = norm(s.get('product', '')), price(s.get('price', ''))
            if not p:
                continue
            best, bs_sim = None, 0
            for q in volume:
                if price(q.get('price', '')) != p:
                    continue
                r = difflib.SequenceMatcher(None, a, norm(q.get('product', ''))).ratio()
                if r > bs_sim:
                    bs_sim, best = r, q
            if not (best and bs_sim >= 0.62):
                continue
            vv = vol(best.get('volume', ''), exact_unit=(period == '2025-01'))
            if not vv:
                continue
            matched += 1
            if vv[1] is None:
                est_open += p * vv[0]
            else:
                est_lo += p * vv[0]
                est_hi += p * vv[1]

        rows.append({
            'p': period,
            'n': len(sales) if sales else (v.get('volume_seats') or 0),
            'vn': len(volume) or (v.get('volume_seats') or 0),
            'lo': None if no_amount else round(lo),
            'hi': None if no_amount else (round(hi) if closed else None),
            'mid': None if no_amount else (round((lo + hi) / 2) if closed else None),
            'open': len(bs) - len(closed),
            'no_amount': no_amount,
            'est_lo': round(est_lo), 'est_hi': round(est_hi),
            'est_open': round(est_open), 'matched': matched,
            'products': [x.get('product', '') for x in sales],
            'note': v.get('note', ''),
        })
    return rows


def main():
    data = load_data()
    if not data:
        print('NO DATA')
        return
    rows = build_rows(data)
    payload = json.dumps(rows, ensure_ascii=False)
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       'report', '泡泡玛特', 'analysis', '泡泡玛特抖音榜单拟合.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(HTML_TEMPLATE.replace('__PAYLOAD__', payload))
    print('WROTE', out)
    for r in rows:
        print(f"{r['p']} 席位={r['n']}/{r['vn']} 档位={r['lo']}~{r['hi']} "
              f"反推={r['est_lo']}~{r['est_hi']}(开口≥{r['est_open']}, 匹配{r['matched']})")


HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>泡泡玛特 · 抖音潮玩榜逐月数据</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
<style>
body{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;margin:0;padding:24px;background:#f5f6f8;color:#222}
.wrap{max-width:1180px;margin:0 auto}
h1{font-size:23px;margin:0 0 6px}
.sub{color:#666;font-size:13px;margin-bottom:18px}
.card{background:#fff;border:1px solid #e3e5e8;border-radius:10px;padding:18px 20px;margin-bottom:16px}
.card h2{font-size:16px;margin:0 0 4px}
.howto{font-size:13px;color:#555;line-height:1.8;background:#f8f9fb;border-left:3px solid #5b8ff9;padding:9px 12px;margin:10px 0 14px}
.howto b{color:#1a1a1a}
.legend-note{font-size:12px;color:#888;line-height:1.7;margin-top:10px}
.warn{color:#b26a00}
.chart{height:380px;width:100%}
.chart-sm{height:330px;width:100%}
table{border-collapse:collapse;width:100%;font-size:12px}
th,td{border:1px solid #e0e2e6;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f4f6f8;font-weight:600}
td.num{text-align:right}
tr:nth-child(even) td{background:#fcfcfd}
.kpi{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.kpi div{flex:1;min-width:170px;background:#fff;border:1px solid #e3e5e8;border-radius:8px;padding:12px 14px}
.kpi .v{font-size:21px;font-weight:700;color:#1f5fd0}
.kpi .l{font-size:12px;color:#777;margin-top:2px;line-height:1.5}
.tag{display:inline-block;padding:1px 7px;border-radius:10px;font-size:11px;margin-right:4px}
.t-obs{background:#e6f4ea;color:#1e7e34}.t-est{background:#fff3e0;color:#b26a00}.t-na{background:#eee;color:#888}
</style></head><body><div class="wrap">
<h1>泡泡玛特 · 抖音潮玩榜逐月数据（2024-10 → 2026-10）</h1>
<div class="sub">来源：中外玩具网榜单表格（逐张读图）· 财报/季报：wiki + DB + 券商 + 公司公告四重确认</div>

<div class="card" style="border-left:4px solid #1f5fd0">
  <h2>结论：方向可信，量级不可用</h2>
  <div style="font-size:13px;line-height:1.95">
  ① <b>能用的</b>：每月「泡泡玛特占了几席」是纯计数、口径单一，可直接看趋势——
  2024-10 的 12 席 → 2025-04 的 9 席 → 2025-07 的 5 席 → 2026-08 的 4 席，单调下滑；
  与 2026Q3「中国线上 -45%~-50%」、高盛「9 月天猫+抖音 -44%」在同一时点同向。<br>
  ② <b>不能用的</b>：销售额档位是宽区间（跨度 2.5 倍）、且 2026-04 起退化为「100W+」开口档；
  榜单是 TOP10 单品 GMV 监测，财报是抖音全渠道确认收入，两者分子不同，<b>不能做逐月拟合</b>。<br>
  ③ <b>财报只有半年/年度数，没有月度数</b>——本页把财报改成表格对照，不再画成假装存在的月度折线。<br>
  ④ <b>2026-04 起仍有办法估算</b>：同期销量榜给了零售价 + 销量档位，可反推销售额区间（图3，🟡推算），但误差大，只能判量级。
  </div>
</div>

<div class="kpi">
  <div><div class="v">23 期</div><div class="l">覆盖 2024-10 ~ 2026-10<br>（2024 上半年、2025-02/10 未发布）</div></div>
  <div><div class="v">12 → 4</div><div class="l">销售额榜泡泡玛特席位数<br>2024-10 → 2026-08</div></div>
  <div><div class="v">+74.0%</div><div class="l">2026H1 财报抖音收入同比<br>9.764 亿元</div></div>
  <div><div class="v">-45~-50%</div><div class="l">2026Q3 中国线上收入同比<br>线下仅 -5~-10%</div></div>
</div>

<!-- 图1：主图，纯观测 -->
<div class="card">
  <h2>图 1 · 每月泡泡玛特上榜产品数（主图，纯计数）</h2>
  <div class="howto">
    <b>怎么读：</b>一根柱子 = 一个月的榜单，柱子越高说明当月 TOP10 里泡泡玛特占得越多。
    深蓝 = 销售额榜，浅蓝 = 销量榜。<b>本图只有「个数」，没有金额、没有双坐标轴</b>。
    底部红色竖线是财报事件时点（只标位置，不画数值）。
  </div>
  <div id="chart1" class="chart"></div>
  <div class="legend-note">
    口径分段（背景色）：TOP20 榜（2024-10~12）→ TOP10 含传统玩具（2025-01~09）→ 只统计潮玩且档位为区间（2025-11~2026-03）→ 销售额改「100W+」开口档（2026-04 起）。
    <span class="warn">分段之间席位数不可直接比较</span>；2026-03 正文称「两榜共 15 席」，与读图 8+7=15 吻合。
  </div>
</div>

<!-- 图2：榜单口径金额 -->
<div class="card">
  <h2>图 2 · 销售额档位区间（只画榜单自己的数，不与财报混）</h2>
  <div class="howto">
    <b>怎么读：</b>每根竖条 = 该月泡泡玛特 TOP10 销售额的<b>下限到上限</b>（单位：万元）。
    条越短说明档位越精确；<b>空白 = 该期没有可用的销售额数值</b>，不是 0。
    圆点 = 区间中值，仅供定位，不是真实销售额。
  </div>
  <div id="chart2" class="chart"></div>
  <div class="legend-note">
    空白原因：2024-10/11 原表<b>只有销量、没有销售额列</b>；2026-04 起销售额列全变「100W+」<b>开口档</b>（只有下限、没有上限），
    故不画区间条。<b>本图刻意不叠财报线</b>——两者口径不同，画在一起会让人误以为可以拟合。
  </div>
</div>

<!-- 图3：反推 -->
<div class="card">
  <h2>图 3 · 2025-04 起：用「零售价 × 销量档位」反推销售额 <span class="tag t-est">🟡 推算</span></h2>
  <div class="howto">
    <b>怎么读：</b>销售额榜虽在 2026-04 后全是「100W+」，但同期<b>销量榜一直给了零售价和销量档位</b>，可以相乘反推。
    每根柱子自下而上三段：<b>浅绿</b>=反推下限（保底）、<b>深绿</b>=区间宽度（加上它就到上限）、
    <b>橙色</b>=开口档部分（如 10W+，只知「≥」、没有上限）。
    <b>这是估算不是观测</b>，只用来判断量级。时间轴从 2025-04 起，因为此前口径不统一：
    <b>2025-01</b> 销量列是「万件/套」精确数值、且本身已有精确销售额（无需反推）；
    <b>2025-03</b> 未发布销量榜；2024 年销量单位是「件」（如 15540 件）。这三期数据都在下方明细表，只是不进反推图。<br>
    ⚠️ <b>「全橙」≠ 没数据</b>：2026-10 匹配的 3 款销量全是「10W+」开口档，只能给出 <b>≥3,270 万</b> 的保底值、
    没有上限，所以整根柱子只有橙色。同理 <b>2025-11/12 柱子短</b>不是销量低，是销售额榜与销量榜的<b>商品几乎不重合</b>
    （11 月 4 款销额榜只有 3 款进销量榜、12 月 4 款只有 1 款），可反推的样本少。
  </div>
  <div id="chart3" class="chart-sm"></div>

  <div style="border-top:1px dashed #d8dbe0;margin:18px 0 14px;padding-top:14px">
    <h2 style="font-size:15px;margin-bottom:4px">延伸：财报抖音渠道收入 <span class="tag t-obs">🟢 观测</span>（按真实半年粒度，不是月度插值）</h2>
    <div class="howto">
      <b>怎么读：</b>与上图<b>对齐同一时间跨度</b>（2025-04 ~ 2026-10）。财报只披露半年/全年数，这里按半年画成横跨对应月份的色块：
      深蓝=公司明确披露的半年度收入，浅蓝=由全年减半年推算的另半年。
      <b>色块是半年合计，柱高即该半年抖音收入</b>，不是月均。2026H2 财报尚未披露，故留空。
    </div>
    <div id="chart4" class="chart-sm"></div>
    <div class="legend-note">
      半年数值：2024H1 2.09 亿🟡 / 2024H2 3.92 亿🟡 / 2025H1 5.61 亿🟢 / 2025H2 10.29 亿🟡 / 2026H1 9.76 亿🟢。
      2026Q3 只披露增速（中国线上 -45%~-50%），无绝对额，图上不画。
      <b>与上图对照时请只看时间点与方向，不要拿柱高与反推值直接相减</b>——一个是全渠道确认收入，一个是 TOP10 单品 GMV 估算。
    </div>
  </div>

  <div class="legend-note warn">
    <b>四重误差</b>：① 零售价是标价（含「XX起」、券后价、整盒/单盒规格差），不等于成交均价；
    ② 销量档位本身是宽区间（2.5W~5W 跨 2 倍），还有 10W+ 开口档；
    ③ 两张榜商品不完全一一对应，仅保留<b>价格一致 + 名称相似度≥0.62</b> 的高置信同款，其余标🔴不可识别；
    ④ 反推仍是 GMV 监测口径，与财报确认收入不同。<b>因此本图结果不能用来拟合财报。</b>
  </div>
</div>

<!-- 财报对照：时间线图 + 表格 -->
<div class="card">
  <h2>中国线上渠道时间线（🟢 财报披露粒度：年度 / 半年 / 季度增速）</h2>
  <div class="howto">
    <b>怎么读：</b>每根柱 = 一个<b>披露期</b>的中国线上渠道收入，堆叠拆成四个子渠道，<b>抖音段用亮蓝色高亮</b>。
    <b>年度柱（深色边框）</b>与<b>半年柱（浅色底纹区）</b>不可直接比高低——2025A 是全年、2026H1 只有半年。
    最右侧 2026Q3 只有增速区间、<b>没有收入绝对额</b>，故该位置无柱子，季度增速见图表下方三张卡片。
  </div>
  <div id="chart5" class="chart"></div>
  <div style="display:flex;gap:10px;flex-wrap:wrap;margin:6px 0 14px">
    <div style="flex:1;min-width:180px;border:1px solid #8fa8c8;border-radius:6px;padding:9px 12px;background:#f4f7fb">
      <div style="font-size:12px;color:#3d5f8a;font-weight:700">2025Q1 · 公司公告 🟢</div>
      <div style="font-size:17px;font-weight:800;color:#2d5588;margin:2px 0">+140%~145%</div>
      <div style="font-size:11px;color:#7a8ba0">中国线上渠道同比 · Q2 无独立公告（中报覆盖）</div>
    </div>
    <div style="flex:1;min-width:180px;border:1px solid #e0a800;border-radius:6px;padding:9px 12px;background:#fff8e6">
      <div style="font-size:12px;color:#a06a00;font-weight:700">2025Q3 · 公司公告 🟢</div>
      <div style="font-size:17px;font-weight:800;color:#a06a00;margin:2px 0">+300%~305%</div>
      <div style="font-size:11px;color:#b58400">历史峰值 · Q4 无独立公告（年报覆盖）</div>
    </div>
    <div style="flex:1;min-width:180px;border:1px solid #d64545;border-radius:6px;padding:9px 12px;background:#fff2f0">
      <div style="font-size:12px;color:#b02a2a;font-weight:700">2026Q3 · 公司公告 🟢</div>
      <div style="font-size:17px;font-weight:800;color:#b02a2a;margin:2px 0">-45%~-50%</div>
      <div style="font-size:11px;color:#c05656">断崖 · 仅增速区间，无绝对额</div>
    </div>
  </div>
  <div class="legend-note">
    关键读数：抖音收入 2023 年 2.83 亿 → 2024 年 6.01 亿（+112%）→ 2025 年 15.90 亿（+164%）→ 2026H1 9.76 亿（+74%）。
    图表下方三张卡片是<b>季度公告的中国线上渠道增速轨迹</b>：<b>2025Q1 +140%~145%</b> → <b>2025Q3 +300%~305%</b>（峰值）→ <b>2026Q3 -45%~-50%</b>（断崖），
    均来自公司季度业务状况公告🟢。<b>2025Q2/Q4 无独立季度公告</b>（分别由中报/年报覆盖），但中报给了 2025H1 线上绝对额 29.37 亿、年报给了 2025A 85.22 亿，可倒算 H2=55.85 亿🟡。
    所有增速都是「全部线上渠道合计，非抖音单独」、无收入绝对额、无 7/8/9 月拆分。
  </div>

  <h2 style="margin-top:22px">明细表（不画成月度折线）</h2>
  <div class="howto"><b>为什么不给月度线：</b>泡泡玛特只披露半年/全年渠道收入和季度增速区间，
  没有月度抖音数据。任何"逐月财报线"都是人为插值，画出来会误导。</div>
  <table>
    <tr><th>期间</th><th>中国区抖音收入</th><th>同比</th><th>口径/来源</th><th>同期榜单表现（定性）</th></tr>
    <tr><td>2024A</td><td class="num">6.01 亿</td><td class="num">+112%</td><td>DB + 2025 年报重述口径</td><td>10/11/12 月 12/14/12 席，全年霸榜</td></tr>
    <tr><td>2025H1</td><td class="num">5.611 亿</td><td class="num">+168.6%</td><td>2026 中报比较列；中外玩具网自家报道「5.6 亿」</td><td>1–5 月 8/9/9/9→6 席，头部档位 1000w~2500w</td></tr>
    <tr><td>2025A</td><td class="num">15.90 亿</td><td class="num">+164.4%</td><td>2025 年报；光大证券/富途点评</td><td>2025Q3 中国线上 +300%~305% 为历史峰值</td></tr>
    <tr><td>2026H1</td><td class="num">9.764 亿</td><td class="num">+74.0%</td><td>2026 中报；wiki 运营指标.md</td><td>1–3 月 8/8/8 席但档位逐月下移，边际走弱</td></tr>
    <tr style="background:#eef4ff"><td><b>2026Q3 · 集团整体</b></td><td class="num">收入同比 <b>-45%~-50%</b></td><td class="num">—</td><td>Q3 未经审计业务状况（对比 2025Q3 历史最高单季）</td><td>7/8/9 月 5/4/5 席，8 月正文「跌至4款，无新品」</td></tr>
    <tr style="background:#f5f9ff"><td>　└ 中国</td><td class="num">-25%~-30%</td><td class="num">—</td><td>Q3 公告，跌幅最小区域</td><td>抖音潮玩榜泡泡玛特席位同步收缩</td></tr>
    <tr style="background:#f5f9ff"><td>　　├ 中国·线下</td><td class="num">-5%~-10%</td><td class="num">—</td><td>Q3 公告</td><td>—（榜单只覆盖线上）</td></tr>
    <tr style="background:#f5f9ff"><td>　　└ <b>中国·线上</b></td><td class="num"><b>-45%~-50%</b></td><td class="num">—</td><td>Q3 公告；线上跌幅是线下的 5~10 倍</td><td>7/8/9 月 5/4/5 席，与线上暴跌同向</td></tr>
    <tr style="background:#f5f9ff"><td>　├ 亚太</td><td class="num">-65%~-70%</td><td class="num">—</td><td>Q3 公告</td><td>—</td></tr>
    <tr style="background:#f5f9ff"><td>　├ 美洲</td><td class="num">-70%~-75%</td><td class="num">—</td><td>Q3 公告，跌幅最深</td><td>—</td></tr>
    <tr style="background:#f5f9ff"><td>　└ 欧洲及其他</td><td class="num">-50%~-55%</td><td class="num">—</td><td>Q3 公告</td><td>—</td></tr>
  </table>
  <div class="legend-note">
    <b>Q3 口径说明</b>：季报只给<b>同比区间</b>，无收入绝对额、无抖音单渠道数、无 7/8/9 月度拆分（🔴 不可识别）。
    中国线上 -45%~-50% 是「全部线上渠道」合计，<b>不是抖音单独</b>——高盛渠道跟踪显示 2026-09 天猫+抖音合计同比 -44%、Q3 整体线上约 -30%，可作旁证但不能等同。
    管理层原话：「平台电商流量侧部分承压」「抖音在线拆盒逆势双位数增长」。
    <br>外部佐证：中国经济新闻网 / 钛媒体 / 中国企业家 / 南方+ 均复述「线上 -45~-50% vs 线下 -5~-10%」剪刀差。
  </div>
</div>

<!-- 口径断点 -->
<div class="card">
  <h2>4 处口径变化 + 1 处同名异表陷阱</h2>
  <table>
    <tr><th>#</th><th>时点</th><th>变化</th><th>对数据的影响</th></tr>
    <tr><td>1</td><td>2024-10/11</td><td>只有销量 TOP20 榜</td><td>无销售额列，金额不可加总</td></tr>
    <tr><td>2</td><td>2024-12 / 2025-01</td><td>销售额是<b>精确万元数值</b>（带环比列）</td><td>可精确加总；2025-03 起才改区间档位</td></tr>
    <tr><td>3</td><td>2025-01</td><td>TOP20→TOP10，改统计标准（剔除信息不明确产品、同品不同链接叠加）</td><td>席位数跨此点不可比</td></tr>
    <tr><td>4</td><td>2025-11</td><td>只统计潮玩，不再并列传统玩具</td><td>头部集中度口径变化</td></tr>
    <tr><td>5</td><td>2026-04</td><td>销售额列整表退化为「100W+」开口档</td><td>上限消失；可用图3 反推但误差大</td></tr>
    <tr><td>⚠</td><td>2025-03</td><td>同期并存「当月榜 25.03」与「一季度累计榜 25.01-03」</td><td>误取累计榜金额高估约 6 倍；已统一用当月榜</td></tr>
  </table>
</div>

<div class="card">
  <h2>逐期明细</h2>
  <div id="tbl"></div>
</div>

<script>
const rows=__PAYLOAD__;
const P=rows.map(r=>r.p);
const AX={axisLabel:{rotate:45,fontSize:10,interval:0},axisTick:{alignWithLabel:true}};
const GRID={left:66,right:24,top:26,bottom:66};

/* ---------- 图1 席位数（单轴，纯计数） ---------- */
const c1=echarts.init(document.getElementById('chart1'));
c1.setOption({
  tooltip:{trigger:'axis',axisPointer:{type:'shadow'},formatter:ps=>{
    const i=ps[0].dataIndex,r=rows[i];
    return `<b>${r.p}</b><br>销售额榜 ${r.n} 席<br>销量榜 ${r.vn} 席`;
  }},
  legend:{data:['销售额榜席位','销量榜席位'],bottom:2,itemWidth:14,itemHeight:10},
  grid:GRID,
  xAxis:{type:'category',data:P,...AX},
  yAxis:{type:'value',name:'席位（个）',min:0,max:16,interval:2,nameTextStyle:{fontSize:11},axisLabel:{fontSize:11}},
  series:[
    {name:'销售额榜席位',type:'bar',data:rows.map(r=>r.n),barMaxWidth:22,itemStyle:{color:'#2f6fd0',borderRadius:[3,3,0,0]},
     markArea:{silent:true,itemStyle:{opacity:.055},data:[
       [{xAxis:'2024-10',itemStyle:{color:'#999'}},{xAxis:'2024-12'}],
       [{xAxis:'2025-01',itemStyle:{color:'#5b8ff9'}},{xAxis:'2025-09'}],
       [{xAxis:'2025-11',itemStyle:{color:'#61ddaa'}},{xAxis:'2026-03'}],
       [{xAxis:'2026-04',itemStyle:{color:'#f6bd16'}},{xAxis:'2026-10'}]]},
     markLine:{silent:true,symbol:'none',lineStyle:{type:'dashed',width:1.5,color:'#d64545'},
       label:{fontSize:10,color:'#b02a2a',position:'insideEndTop',rotate:0},
       data:[{xAxis:'2025-07',name:'2025Q3 线上 +300~305%'},
             {xAxis:'2026-07',name:'2026Q3 线上 -45~-50%'}]}},
    {name:'销量榜席位',type:'bar',data:rows.map(r=>r.vn),barMaxWidth:22,itemStyle:{color:'#a9c9f5',borderRadius:[3,3,0,0]}}
  ]
});

/* ---------- 图2 档位区间（custom 竖条，空值留白） ---------- */
const c2=echarts.init(document.getElementById('chart2'));
const bandData=rows.map((r,i)=>[i,r.lo,r.hi,r.mid,r.no_amount]);
c2.setOption({
  tooltip:{trigger:'item',formatter:p=>{
    if(p.seriesIndex!==0) return '';
    const r=rows[p.data[0]];
    if(r.no_amount||r.lo===null) return `<b>${r.p}</b><br>无销售额数值`;
    if(r.hi===null) return `<b>${r.p}</b><br>开口档：≥ ${r.lo} 万元（无上限）`;
    return `<b>${r.p}</b><br>下限 ${r.lo.toLocaleString()} 万元<br>上限 ${r.hi.toLocaleString()} 万元<br>中值 ${r.mid.toLocaleString()} 万元`;
  }},
  grid:{...GRID,left:76},
  xAxis:{type:'category',data:P,...AX},
  yAxis:{type:'value',name:'万元',min:0,max:34000,
         axisLabel:{fontSize:11,formatter:v=>v.toLocaleString()},
         splitLine:{lineStyle:{color:'#eef0f3'}}},
  series:[
    {type:'custom',renderItem:(params,api)=>{
      const i=api.value(0), lo=api.value(1), hi=api.value(2);
      if(lo===null||hi===null) return null;
      const a=api.coord([i,lo]), b=api.coord([i,hi]);
      return {type:'rect',shape:{x:a[0]-13,y:b[1],width:26,height:Math.max(3,a[1]-b[1])},
              style:{fill:'#4a7fe0',opacity:.85,stroke:'#1f5fd0',lineWidth:1}};
     },data:bandData,encode:{x:0,y:[1,2]},z:2},
    {type:'scatter',symbolSize:8,itemStyle:{color:'#0f3f9e',borderColor:'#fff',borderWidth:1},
     data:rows.map((r,i)=>r.mid===null?null:[i,r.mid]).filter(Boolean),z:3}
  ]
});

/* ---------- 图3 反推区间 ---------- */
const c3=echarts.init(document.getElementById('chart3'));
const r7=rows.filter(r=>r.p>='2025-04');
const P7=r7.map(r=>r.p);
c3.setOption({
  tooltip:{trigger:'axis',axisPointer:{type:'shadow'},formatter:ps=>{
    const i=ps[0].dataIndex,r=r7[i];
    let s=`<b>${r.p}</b><br>高置信同款 ${r.matched} 款<br>`;
    s+=r.est_hi>0?`闭区间部分 ${r.est_lo.toLocaleString()}~${r.est_hi.toLocaleString()} 万元`:'🔴 无闭区间可加总';
    if(r.est_open>0) s+=`<br><span style="color:#b26a00">开口档部分 ≥ ${r.est_open.toLocaleString()} 万元（无上限）</span>`;
    s+=`<br><span style="color:#888">🟡 推算，非观测值</span>`;
    return s;
  }},
  legend:{data:['下限（保底）','区间宽度（下限→上限）','开口档（仅知≥，无上限）'],bottom:2,itemWidth:14,itemHeight:10},
  grid:{...GRID,left:76},
  xAxis:{type:'category',data:P7,...AX},
  yAxis:{type:'value',name:'万元',min:0,max:24000,axisLabel:{fontSize:11,formatter:v=>v.toLocaleString()},splitLine:{lineStyle:{color:'#eef0f3'}}},
  series:[
    {name:'下限（保底）',type:'bar',stack:'est',data:r7.map(r=>r.est_lo),
     itemStyle:{color:'#bfe3d2'},barMaxWidth:26},
    {name:'区间宽度（下限→上限）',type:'bar',stack:'est',data:r7.map(r=>r.est_hi-r.est_lo),
     itemStyle:{color:'#3aa675',borderRadius:[3,3,0,0]},barMaxWidth:26},
    {name:'开口档（仅知≥，无上限）',type:'bar',stack:'est',data:r7.map(r=>r.est_open),
     itemStyle:{color:'#f0a04b',opacity:.9,borderRadius:[3,3,0,0]},barMaxWidth:26}
  ]
});

/* ---------- 图4 财报抖音收入（半年粒度，与图3共用时间轴） ---------- */
const c4=echarts.init(document.getElementById('chart4'));
// 每个半年度：覆盖的月份区间 + 收入(万元) + 是否公司明确披露
const halves=[
  {label:'2024H1',from:'2024-01',to:'2024-06',v:20900,disclosed:false},
  {label:'2024H2',from:'2024-07',to:'2024-12',v:39200,disclosed:false},
  {label:'2025H1',from:'2025-01',to:'2025-06',v:56110,disclosed:true},
  {label:'2025H2',from:'2025-07',to:'2025-12',v:102890,disclosed:false},
  {label:'2026H1',from:'2026-01',to:'2026-06',v:97640,disclosed:true}
];
// 用连续月度轴定位区间块
const mIdx=s=>{const [y,m]=s.split('-').map(Number);return (y-2024)*12+(m-1)};
const allMonths=[];for(let y=2024;y<=2026;y++)for(let m=1;m<=12;m++)allMonths.push(`${y}-${String(m).padStart(2,'0')}`);
const halfData=halves.map(h=>[mIdx(h.from),mIdx(h.to),h.v,h.disclosed,h.label]);
c4.setOption({
  tooltip:{trigger:'item',formatter:p=>{
    const d=p.data;
    return `<b>${d[4]}</b><br>抖音收入 ${d[2].toLocaleString()} 万元（${(d[2]/10000).toFixed(2)} 亿）<br>`+
      (d[3]?'🟢 公司明确披露':'🟡 由全年−半年推算')+`<br><span style="color:#888">半年合计，非月均；覆盖 ${allMonths[d[0]]} ~ ${allMonths[d[1]]}</span>`;
  }},
  legend:{show:false},
  grid:{...GRID,left:76},
  xAxis:{type:'category',data:allMonths,axisLabel:{show:false},axisTick:{show:false},axisLine:{lineStyle:{color:'#bbb'}}},
  yAxis:{type:'value',name:'万元（半年）',min:0,max:110000,
         axisLabel:{fontSize:11,formatter:v=>(v/10000)+'亿'},splitLine:{lineStyle:{color:'#eef0f3'}}},
  series:[
    {type:'custom',renderItem:(params,api)=>{
      const s=api.value(0),e=api.value(1),v=api.value(2),disc=api.value(3),label=api.value(4);
      const p1=api.coord([s,0]),p2=api.coord([e,v]),p0=api.coord([e,0]);
      return {type:'group',children:[
        {type:'rect',shape:{x:p1[0],y:p2[1],width:p0[0]-p1[0],height:p0[1]-p2[1]},
         style:{fill:disc?'#2f6fd0':'#a9c9f5',opacity:.78}},
        {type:'text',style:{text:`${label} ${(v/10000).toFixed(1)}亿`,x:(p1[0]+p0[0])/2,y:p2[1]-6,
         textAlign:'center',fill:disc?'#1a4b9e':'#6a8ab8',fontSize:11,fontWeight:'bold'}}
      ]};
    },data:halfData,encode:{x:[0,1],y:2},z:2}
  ]
});

/* ---------- 图5 中国线上渠道时间线（真实披露粒度） ---------- */
const c5=echarts.init(document.getElementById('chart5'));
const finPeriods=['2021A','2022A','2023A','2024A','2025A','2025H1','2026H1','2026Q3'];
// 百万元；null = 该期无此子渠道数据
const box={'2021A':[921,0,599,341],'2022A':[955,0,462,413],'2023A':[729,283,322,190],
           '2024A':[1114,601,628,429],'2025A':[3423,1590,1785,1724],
           '2025H1':[1125,561,658,593],'2026H1':[2063,976,901,838],'2026Q3':[null,null,null,null]};
const sBox=k=>finPeriods.map(p=>box[p][k]);
c5.setOption({
  tooltip:{trigger:'axis',axisPointer:{type:'shadow'},formatter:ps=>{
    const p=ps[0].axisValue;
    if(p==='2026Q3') return `<b>2026Q3</b><br>中国线上同比 -45%~-50%<br><span style="color:#888">仅增速区间，无收入绝对额（🔴 不可识别）</span>`;
    const b=box[p], total=b.reduce((a,c)=>a+(c||0),0);
    return `<b>${p}</b><br>线上合计 ${total.toLocaleString()} 百万元（${(total/100).toFixed(2)} 亿）<br>`+
      `抽盒机 ${b[0]}｜<b style="color:#2f9be0">抖音 ${b[1]}</b>｜天猫 ${b[2]}｜其他 ${b[3]}`+
      (p.includes('H1')?'<br><span style="color:#b26a00">半年口径，不可与年度柱直接比较</span>':'');
  }},
  legend:{data:['抽盒机','抖音','天猫','其他线上'],bottom:2,itemWidth:14,itemHeight:10},
  grid:{...GRID,left:76,top:34},
  xAxis:{type:'category',data:finPeriods,axisLabel:{fontSize:11,interval:0,
    formatter:v=>(['2025H1','2026H1','2026Q3'].includes(v)?'{half|'+v+'}':v),
    rich:{half:{color:'#b26a00',fontWeight:'bold'}}},axisTick:{alignWithLabel:true}},
  yAxis:{type:'value',name:'百万元',min:0,axisLabel:{fontSize:11,formatter:v=>v.toLocaleString()},splitLine:{lineStyle:{color:'#eef0f3'}}},
  series:[
    {name:'抽盒机',type:'bar',stack:'fin',data:sBox(0),barMaxWidth:42,itemStyle:{color:'#7b8394'}},
    {name:'抖音',type:'bar',stack:'fin',data:sBox(1),barMaxWidth:42,itemStyle:{color:'#2f9be0',borderColor:'#1668a8',borderWidth:1.5}},
    {name:'天猫',type:'bar',stack:'fin',data:sBox(2),barMaxWidth:42,itemStyle:{color:'#f0a04b'}},
    {name:'其他线上',type:'bar',stack:'fin',data:sBox(3),barMaxWidth:42,itemStyle:{color:'#c8cdd6'}}
  ],
});

/* ---------- 明细表 ---------- */
 let h='<table><tr><th>期号</th><th>销售额榜席位</th><th>销量榜席位</th><th>档位下限(万)</th><th>档位上限(万)</th><th>同款匹配数</th><th>反推下限(万)</th><th>反推上限(万)</th><th>开口档≥(万)</th><th>备注</th></tr>';
rows.forEach(r=>{const f=v=>(v===null||v===undefined)?'—':(typeof v==='number'?v.toLocaleString():v);
 h+=`<tr><td>${r.p}</td><td class="num">${r.n}</td><td class="num">${r.vn}</td><td class="num">${f(r.lo)}</td><td class="num">${f(r.hi)}</td>`+
     `<td class="num">${r.matched||'—'}</td><td class="num">${f(r.est_lo)}</td><td class="num">${f(r.est_hi)}</td><td class="num">${f(r.est_open)}</td>`+
     `<td>${r.no_amount?'无销售额列':(r.open?'开口档':'')}${r.p>='2025-04'?' · 反推为🟡估算':''}</td></tr>`});
h+='</table>';document.getElementById('tbl').innerHTML=h;
window.addEventListener('resize',()=>{c1.resize();c2.resize();c3.resize();c4.resize();c5.resize()});
</script></div></body></html>'''

if __name__ == '__main__':
    main()
