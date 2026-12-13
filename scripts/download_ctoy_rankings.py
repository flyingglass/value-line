# -*- coding: utf-8 -*-
"""下载中外玩具网按月发布的抖音玩具&潮玩榜文章（正文 + 图片）。

用法: .venv/Scripts/python.exe scripts/download_ctoy_rankings.py
输出到 data/tmp/潮玩/ctoy-douyin-top10/<YYYY-MM>/article.md + images/
"""
import os
import re
import time
import json
import urllib.request
import http.cookiejar
from bs4 import BeautifulSoup, NavigableString

BASE = 'https://www.ctoy.com.cn'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'data', 'tmp', '潮玩', 'ctoy-douyin-top10')

# (期号, 文章ID, 标题)  —— 只收「按月发布」的抖音玩具/潮玩榜，排除周榜/季榜/618专题/单品报道
ARTICLES = [
    ('2024-10', 'd42108', '抖音热卖玩具潮玩TOP20（24.10）'),
    ('2024-11', 'd42182', '抖音热卖玩具&潮玩榜（2024.11）'),
    ('2024-12', 'd42302', '抖音热卖玩具&潮玩榜TOP20（2024.12）'),
    ('2025-01', 'd42394', '抖音热卖玩具&潮玩榜TOP10（2025.01）'),
    ('2025-03', 'd42763', '抖音热卖玩具&潮玩榜TOP10（25.03）'),
    ('2025-04', 'd42835', '抖音玩具&潮玩热卖榜TOP10（25.04）'),
    ('2025-05', 'd42874', '抖音玩具&潮玩热销榜TOP10（25.05）'),
    ('2025-06', 'd43009', '抖音玩具&潮玩热卖榜TOP10（25.06）'),
    ('2025-07', 'd43099', '抖音玩具&潮玩热销榜TOP10（25.07）'),
    ('2025-08', 'd43324', '抖音玩具&潮玩热销榜TOP10（25.08）'),
    ('2025-09', 'd43540', '抖音9月玩具&潮玩热销榜TOP10'),
    ('2025-11', 'd44802', '抖音潮玩热销榜TOP10（25.11）'),
    ('2025-12', 'd45181', '【抖音】潮玩热卖榜TOP10（25.12）'),
    ('2026-01', 'd45067', '抖音1月潮玩热卖榜TOP10'),
    ('2026-02', 'd45312', '抖音2月潮玩热卖榜TOP10'),
    ('2026-03', 'd45739', '抖音3月潮玩热卖榜TOP10'),
    ('2026-04', 'd45855', '抖音4月潮玩热卖榜TOP10'),
    ('2026-05', 'd46095', '抖音5月潮玩热卖榜TOP10'),
    ('2026-06', 'd46288', '抖音6月潮玩热卖榜TOP10'),
    ('2026-07', 'd46567', '抖音7月潮玩热卖榜TOP10'),
    ('2026-08', 'd46783', '抖音8月潮玩热卖榜TOP10'),
    ('2026-09', 'd46871', '抖音9月潮玩热销榜TOP10'),
    ('2026-10', 'd47077', '抖音10月潮玩热销榜TOP10'),
]

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [('User-Agent', UA)]


def get_html(url, tries=8):
    for _ in range(tries):
        try:
            h = op.open(url, timeout=30).read().decode('utf-8', 'ignore')
            if 'setTimeout' in h[:200] or len(h) < 500:
                time.sleep(0.15)
                continue
            return h
        except Exception:
            time.sleep(0.3)
    return ''


def download_img(url, path, tries=4):
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': BASE + '/'})
            data = urllib.request.urlopen(req, timeout=30).read()
            if len(data) > 1000:
                with open(path, 'wb') as f:
                    f.write(data)
                return len(data)
        except Exception:
            time.sleep(0.4)
    return 0


BLOCK = {'p', 'div', 'section', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'tr', 'ul', 'ol'}


def walk(node, out):
    for child in node.children:
        if isinstance(child, NavigableString):
            t = str(child).strip()
            if t:
                out.append(('T', t))
        elif child.name == 'img':
            url = child.get('original') or child.get('src')
            if url and url.startswith('http'):
                out.append(('I', url))
        elif child.name in BLOCK:
            out.append(('B', None))
            walk(child, out)
            out.append(('B', None))
        else:
            walk(child, out)


def to_markdown(content, img_dir, rel_img_dir):
    flat = []
    walk(content, flat)
    lines, buf = [], []

    def flush():
        if buf:
            lines.append(' '.join(buf))
            buf.clear()

    for kind, val in flat:
        if kind == 'T':
            buf.append(val)
        elif kind == 'B':
            flush()
        elif kind == 'I':
            flush()
            lines.append(('IMG', val))
    flush()

    # 合并多余空行 + 下载图片
    result, seen_empty = [], False
    img_count = 0
    for item in lines:
        if isinstance(item, str):
            if not item.strip():
                if not seen_empty:
                    result.append('')
                    seen_empty = True
                continue
            seen_empty = False
            result.append(item)
        else:
            seen_empty = False
            img_count += 1
            ext = os.path.splitext(item[1].split('?')[0])[1].lower()
            if ext not in ('.jpg', '.jpeg', '.png', '.webp', '.gif'):
                ext = '.jpg'
            fname = f'{img_count:02d}{ext}'
            size = download_img(item[1], os.path.join(img_dir, fname))
            result.append(f'\n![{fname}]({rel_img_dir}/{fname})\n' if size else f'\n[图片下载失败: {item[1]}]\n')
    return '\n'.join(result), img_count


def main():
    get_html(BASE + '/')  # 种 cookie
    os.makedirs(OUT, exist_ok=True)
    index_lines = [
        '# 中外玩具网 · 抖音玩具/潮玩月度榜（2024–2026）', '',
        '> 来源：中外玩具网 ctoy.com.cn，按月发布的抖音玩具/潮玩销售额·销量 TOP10 榜单（2024 年部分为 TOP20）。', '',
        '| 期号 | 标题 | 发布日期 | 图片数 | 原文 |',
        '|---|---|---|---|---|',
    ]
    for period, code, title in ARTICLES:
        d = os.path.join(OUT, period)
        img_dir = os.path.join(d, 'images')
        os.makedirs(img_dir, exist_ok=True)
        url = f'{BASE}/n/{code}.html'
        html = get_html(url)
        if not html:
            print(f'FAIL fetch {period} {code}', flush=True)
            continue
        soup = BeautifulSoup(html, 'html.parser')
        h1 = soup.select_one('.article-title')
        title = h1.get_text(' ', strip=True) if h1 else title
        date_el = soup.select_one('.article-info .date')
        pub = date_el.get_text(strip=True) if date_el else ''
        summary_el = soup.select_one('.article-summary')
        summary = summary_el.get_text(' ', strip=True) if summary_el else ''
        content = soup.select_one('.article-content')
        if not content:
            print(f'FAIL content {period} {code}', flush=True)
            continue
        md, nimg = to_markdown(content, img_dir, 'images')
        header = (
            f'# {title}\n\n'
            f'> 期号：{period}  \n'
            f'> 发布日期：{pub}  \n'
            f'> 原文链接：{url}\n\n'
            f'## 摘要\n\n{summary}\n\n## 正文\n\n'
        )
        with open(os.path.join(d, 'article.md'), 'w', encoding='utf-8') as f:
            f.write(header + md + '\n')
        index_lines.append(f'| {period} | {title} | {pub} | {nimg} | [原文]({url}) |')
        print(f'OK {period} {code} imgs={nimg} bytes={len(html)}', flush=True)

    with open(os.path.join(OUT, 'index.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(index_lines) + '\n')
    print('DONE', len(ARTICLES), flush=True)


if __name__ == '__main__':
    main()
