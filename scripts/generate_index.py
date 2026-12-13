# -*- coding: utf-8 -*-
"""
generate_index.py — 从 config.py 自动生成 report/index.html
统一入口: 每只股票展示 VL 图表 + 阅读报告 双入口
"""
import os, sys, json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

from config import STOCKS

# ============================================================
# 精选标的 (在首页顶部展示，不改变原行业分组)
# ============================================================
FEATURED_CODES = [
    "09988",  # 阿里巴巴
    "000786", # 北新建材
    "002027", # 分众传媒
    "03606",  # 福耀玻璃
    "600519", # 贵州茅台
    "000333", # 美的集团
    "300750", # 宁德时代
    "09633",  # 农夫山泉
    "09992",  # 泡泡玛特
    "000933", # 神火股份
    "06699",  # 时代天使
    "00700",  # 腾讯控股
    "01698",  # 腾讯音乐
    "02400",  # 心动公司
    "000807", # 云铝股份
    "00883",  # 中国海洋石油
    "00696",  # 中国民航信息网络
    "000100", # TCL科技
    "000725", # 京东方
    "01088",  # 中国神华
    "02899",  # 紫金矿业
    "002129", # TCL中环
]

# ============================================================
# 自定义分组 (在标签页展示，不改变原行业分组)
# 格式: (tab_id, 中文名, [代码])
# ============================================================
CUSTOM_GROUPS = [
    ("guangshen", "广深", [
        "000429",  # 粤高速A
        "000893",  # 亚钾国际
        "603882",  # 金域医学
    ]),
    ("baima", "白马", [
        "600519",  # 贵州茅台
        "00700",   # 腾讯控股
        "09992",   # 泡泡玛特
        "002027",  # 分众传媒
    ]),
]

# 行业中文名
INDUSTRY_CN = {
    "Consumer": "消费",
    "Consumer Staples": "消费",
    "Technology": "互联网",
    "Energy": "能源",
    "Metals & Mining": "金属与矿业",
    "Media": "传媒",
    "Packaging": "包装",
    "Automotive": "汽车",
    "Healthcare": "医疗健康",
    "Home Appliances": "家电",
    "Pharmaceuticals": "制药",
    "Building Materials": "建材",
    "Utilities": "公用事业",
    "Insurance": "保险",
    "Financial Services": "金融服务",
    "Semiconductor": "半导体",
}

# 市场标签
MARKET_LABEL = {"hk": "港股", "cn": "A股", "us": "美股"}
MARKET_CLASS = {"hk": "hk", "cn": "cn", "us": "us"}

# 行业展示顺序 (含中文行业, 新增行业追加于此)
INDUSTRY_ORDER = [
    "Consumer",
    "Technology",
    "Semiconductor",
    "Energy",
    "Metals & Mining",
    "面板",       # 京东方 / TCL科技
    "光伏",       # TCL中环
    "Media", "Packaging",
    "Automotive",
    "Healthcare", "Pharmaceuticals",
    "Home Appliances",
    "Building Materials",
    "Utilities",
    "Insurance",
    "Financial Services",
    "半导体",     # 台积电
]


def group_by_industry():
    """按行业分组，Consumer Staples 合并到 Consumer"""
    groups = {}
    for code, stock in STOCKS.items():
        ind = stock.get("industry", "Other")
        # 合并必需消费 → 消费
        if ind == "Consumer Staples":
            ind = "Consumer"
        if ind not in groups:
            groups[ind] = []
        groups[ind].append((code, stock))

    # 按 INDUSTRY_ORDER 排序
    ordered = {}
    for ind in INDUSTRY_ORDER:
        if ind in groups:
            ordered[ind] = groups[ind]
    # 剩余未分类
    for ind, items in groups.items():
        if ind not in ordered:
            ordered[ind] = items
    return ordered


def _card_html(code, stock):
    """生成单张卡片 HTML（标的名一律只显示中文）"""
    name = stock["name"]
    market = stock.get("market", "hk")
    # B股: market 仍为 cn (复用A股财务口径), 但展示标签需区分
    if stock.get("share_class") == "B":
        mkt_label, mkt_class = "B股", "b"
    else:
        mkt_label = MARKET_LABEL.get(market, market)
        mkt_class = MARKET_CLASS.get(market, "hk")
    # 命名过渡期：新规范 VL.html / reading.html 优先，未迁移的标的回退旧名
    stock_dir = os.path.join(BASE_DIR, "report", name)
    vl_file = "VL.html" if os.path.exists(os.path.join(stock_dir, "VL.html")) else f"{name}.html"
    rd_file = "reading.html" if os.path.exists(os.path.join(stock_dir, "reading.html")) else f"{code}.html"

    return f'''      <div class="card">
        <div class="card-title">{name}</div>
        <div class="card-meta">
          <span class="code">{code}</span>
          <span class="badge badge-{mkt_class}">{mkt_label}</span>
        </div>
        <div class="card-links">
          <a href="{name}/{vl_file}" class="pill pill-blue">价值线</a>
          <a href="{name}/{rd_file}" class="pill pill-green">阅读报告</a>
        </div>
      </div>'''


def _group_html(codes, groups):
    """按行业分组渲染指定代码集合（与「全部」同排版）"""
    code_set = set(codes)
    html = ""
    for ind, items in groups.items():
        selected = [(c, s) for c, s in items if c in code_set]
        if not selected:
            continue
        ind_cn = INDUSTRY_CN.get(ind, ind)
        html += f'    <h3 class="section-title">🎯 {ind_cn}</h3>\n'
        html += '    <div class="grid">\n'
        for code, stock in selected:
            html += _card_html(code, stock)
        html += '    </div>\n'
    return html


def build_index_html():
    """生成 index.html"""
    groups = group_by_industry()
    total = sum(len(v) for v in groups.values())
    featured_count = len([c for c in FEATURED_CODES if c in STOCKS])

    # --- 精选区域（按行业分组，与全部同排版） ---
    featured_html = _group_html(FEATURED_CODES, groups)

    # --- 自定义分组 ---
    custom_html = ""
    tabs = [("all", "全部", total), ("featured", "精选", featured_count)]
    for gid, label, codes in CUSTOM_GROUPS:
        cnt = len([c for c in codes if c in STOCKS])
        tabs.append((gid, label, cnt))
        custom_html += f'  <div id="tab-{gid}" class="tab-content">\n{_group_html(codes, groups)}  </div>\n'

    # --- 标签栏 ---
    tabs_html = ""
    for i, (gid, label, cnt) in enumerate(tabs):
        active = " active" if i == 0 else ""
        tabs_html += f'    <button class="tab-btn{active}" onclick="switchTab(\'{gid}\')">{label}<span class="count">({cnt})</span></button>\n'

    # --- 行业分组（全部） ---
    cards_html = ""
    for ind, items in groups.items():
        ind_cn = INDUSTRY_CN.get(ind, ind)
        cards_html += f'    <h3 class="section-title">🎯 {ind_cn}</h3>\n'
        cards_html += '    <div class="grid">\n'

        for code, stock in items:
            cards_html += _card_html(code, stock)

        cards_html += '    </div>\n'

    now = datetime.now().strftime("%Y-%m-%d")

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>价值线+阅读报告 · Value Line Research</title>
<style>
  :root {{
    --bg: #f8f9fa;
    --card-bg: #ffffff;
    --text: #1a1a2e;
    --text-muted: #6c757d;
    --border: #e9ecef;
    --blue: #2563eb;
    --green: #059669;
    --hk: #e03131;
    --cn: #e8590c;
    --us: #2f9e44;
    --b: #7048e8;
    --radius: 12px;
    --shadow: 0 1px 3px rgba(0,0,0,.06), 0 1px 2px rgba(0,0,0,.04);
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans SC", sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.6;
    -webkit-font-smoothing: antialiased;
  }}
  .container {{ max-width: 960px; margin: 0 auto; padding: 16px 20px 40px; }}
  header {{ background: #1a1a1a; color: #fff; padding: 14px 20px; position: sticky; top: 0; z-index: 100; display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }}
  header h1 {{ font-size: 17px; font-weight: 600; }}
  header h1 span {{ color: var(--blue); }}
  header p {{ display: none; }}
  .stats {{ display: flex; gap: 16px; font-size: 12px; color: #999; }}
  .stats strong {{ color: #ccc; }}

  /* ===== 标签栏 ===== */
  .tabs {{
    display: flex; justify-content: center; gap: 0; margin: 0 0 32px;
    border-bottom: 2px solid var(--border);
  }}
  .tab-btn {{
    padding: 8px 28px; font-size: 14px; font-weight: 500;
    border: none; background: none; color: var(--text-muted);
    cursor: pointer; transition: all 0.2s;
    border-bottom: 2px solid transparent; margin-bottom: -2px;
    position: relative;
  }}
  .tab-btn:hover {{ color: var(--text); }}
  .tab-btn.active {{
    color: var(--blue); font-weight: 600;
    border-bottom-color: var(--blue);
  }}
  .tab-btn .count {{
    font-size: 11px; color: var(--text-muted); margin-left: 4px;
  }}
  .tab-btn.active .count {{ color: var(--blue); }}
  .tab-content {{ display: none; }}
  .tab-content.active {{ display: block; }}

  .section-title {{
    font-size: 16px; font-weight: 600; margin: 36px 0 12px;
    padding-bottom: 8px; border-bottom: 1px solid var(--border);
  }}
  .tab-content:first-of-type .section-title:first-child {{
    margin-top: 0;
  }}
  .tab-content .section-title:first-child {{
    margin-top: 0;
  }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; }}

  .card {{
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 18px;
    box-shadow: var(--shadow);
    transition: box-shadow 0.15s;
  }}
  .card:hover {{ box-shadow: 0 4px 12px rgba(0,0,0,.08); }}
  .card-title {{ font-size: 14px; font-weight: 600; margin-bottom: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .card-meta {{ display: flex; gap: 6px; align-items: center; margin-bottom: 10px; }}
  .code {{ font-family: "SF Mono", "Consolas", monospace; font-size: 12px; color: var(--text-muted); }}
  .badge {{ font-size: 10px; font-weight: 600; padding: 1px 6px; border-radius: 4px; color: #fff; }}
  .badge-hk {{ background: var(--hk); }}
  .badge-cn {{ background: var(--cn); }}
  .badge-us {{ background: var(--us); }}
  .badge-b {{ background: var(--b); }}

  .card-links {{ display: flex; gap: 6px; }}
  .pill {{
    display: inline-block; font-size: 11px; font-weight: 500;
    padding: 3px 10px; border-radius: 20px; text-decoration: none;
    transition: opacity 0.15s;
  }}
  .pill:hover {{ opacity: 0.85; }}
  .pill-blue {{ background: #dbeafe; color: #1e40af; }}
  .pill-green {{ background: #d1fae5; color: #065f46; }}

  footer {{
    text-align: center; padding: 40px 0 20px; color: var(--text-muted);
    font-size: 12px;
  }}

  @media (max-width: 640px) {{
    .container {{ padding: 20px 12px 60px; }}
    header h1 {{ font-size: 22px; }}
    .grid {{ grid-template-columns: 1fr; }}
    .tab-btn {{ padding: 8px 16px; font-size: 13px; }}
  }}
</style>
</head>
<body>
<header>
  <h1><span>价值线+</span>阅读报告</h1>
  <div style="display:flex;align-items:center;gap:16px">
    <div class="stats">
      <span>共 <strong>{total}</strong> 只标的</span>
      <span>·</span>
      <span>{len(groups)} 个行业</span>
      <span>·</span>
      <span>更新: {now}</span>
    </div>
    <a href="泡泡玛特/analysis/index.html" style="color:#ccc;text-decoration:none;font-size:13px;padding:6px 14px;border:1px solid #555;border-radius:6px;transition:all .2s" onmouseover="this.style.color='#fff';this.style.borderColor='#888';this.style.background='#333'" onmouseout="this.style.color='#ccc';this.style.borderColor='#555';this.style.background='transparent'">📄 专题分析</a>
    <a href="../research-wiki/index.html" style="color:#ccc;text-decoration:none;font-size:13px;padding:6px 14px;border:1px solid #555;border-radius:6px;transition:all .2s" onmouseover="this.style.color='#fff';this.style.borderColor='#888';this.style.background='#333'" onmouseout="this.style.color='#ccc';this.style.borderColor='#555';this.style.background='transparent'">📚 投研 Wiki</a>
  </div>
</header>
<div class="container">
  <div class="tabs">
{tabs_html}  </div>

  <div id="tab-all" class="tab-content active">
{cards_html}  </div>

  <div id="tab-featured" class="tab-content">
{featured_html}  </div>
{custom_html}
  <script>
    function switchTab(tab) {{
      document.querySelectorAll('.tab-btn').forEach(function(b) {{ b.classList.remove('active'); }});
      document.querySelectorAll('.tab-content').forEach(function(c) {{ c.classList.remove('active'); }});
      document.querySelector('.tab-btn[onclick*="' + tab + '"]').classList.add('active');
      document.getElementById('tab-' + tab).classList.add('active');
      // 更新 URL hash
      window.location.hash = tab === 'all' ? '' : '#' + tab;
    }}
    // 页面加载时根据 URL hash 切换
    (function() {{
      var h = decodeURIComponent(window.location.hash.replace('#', ''));
      if (h === '精选' || h === 'featured') {{ switchTab('featured'); return; }}
      if (h && document.getElementById('tab-' + h)) switchTab(h);
    }})();
  </script>

  <footer>
    Value Line Research · 不构成投资建议
  </footer>
</div>
</body>
</html>'''


if __name__ == "__main__":
    html = build_index_html()
    out_path = os.path.join(BASE_DIR, "report", "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[OK] index.html generated: {out_path}")
    print(f"     Stocks: {len(STOCKS)} | Industries: {len(group_by_industry())}")
