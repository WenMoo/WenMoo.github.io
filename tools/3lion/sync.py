#!/usr/bin/env python3
"""Regenerate the Hexo 3lion catalog from a sibling read-only collection (Pillow with WebP)."""
import argparse
from collections import Counter
from html import escape as h
import json
from pathlib import Path
import re
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
BLOG = HERE.parent.parent
OUT = BLOG / "source" / "3lion"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--archive", type=Path, default=BLOG.parent / "3lion-chronicle")
args = parser.parse_args()
archive = args.archive.resolve()
events = json.loads((HERE / "events.json").read_text(encoding="utf-8"))
years = list(dict.fromkeys(e["year"] for e in events))
counts = Counter(e["year"] for e in events)
def yid(year):
    return "y-" + (year if year.isdecimal() else "undated")
def write(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    if not file.exists() or file.read_bytes() != data:
        file.write_bytes(data)
def webp(original, target, bound, quality):
    from io import BytesIO
    with Image.open(original) as source:
        im = ImageOps.exif_transpose(source).convert("RGBA")
        im.thumbnail((bound, bound), Image.Resampling.LANCZOS)
        paper = Image.new("RGB", im.size, "white")
        paper.paste(im, mask=im.getchannel("A"))
        buf = BytesIO()
        paper.save(buf, format="WEBP", quality=quality, method=5)
        write(target, buf.getvalue())
        return paper.size
def page(title, body, base="./"):
    # Hexo's plain HTML renderer honors front matter and the native Chic page layout.
    return ('---\nlayout: page\ntitle: ' + json.dumps(title, ensure_ascii=False)
            + '\n---\n<link rel="stylesheet" href="' + base + 'catalog.css">\n<div class="lc">' + body + '</div>\n')
def yearnav(year):
    return f'<a href="#{yid(year)}">{h(year)}<small>{counts[year]:02d}</small></a>'
def card(e):
    slug = e['slug']
    keys = ' '.join([e['year'], e['kind'], e['title'], e['summary'], *e['items']])
    return f'''<article class="lc-card" data-search="{h(keys)}">
<a href="./{slug}/" class="lc-card-link"><div class="lc-thumb"><img src="./images/{e['thumb_file']}" alt="" width="{e['thumb_w']}" height="{e['thumb_h']}" loading="lazy" decoding="async"></div>
<div class="lc-card-text"><div class="lc-meta"><span>{h(e['kind'])}</span> <span>{h(e['date'])}</span></div>
<h3>{h(e['title'])}</h3><p>{h(e['summary'])}</p><span class="lc-go" aria-hidden="true">查看图版 ↗</span></div></a></article>'''
def detail(e, i):
    slug = e['slug']
    items = []
    for item in e['items']:
        label, desc = item.split('｜', 1)
        items.append(f'<div><dt>{h(label)}</dt><dd>{h(desc)}</dd></div>')
    sheets = []
    for n, (name, width, height) in enumerate(e['sheets'], 1):
        src = f'../images/{slug}-{n:02d}.webp'
        sheets.append(f'''<figure><a href="{src}" aria-label="放大图版：{h(name)}"><img src="{src}" width="{width}" height="{height}" alt="{h(name)}" loading="lazy" decoding="async"></a><figcaption>图 {n:02d}　{h(name)} · <a href="{src}">查看大图</a></figcaption></figure>''')
    links = ''.join(f'<li><a href="{h(url)}" rel="noopener noreferrer" target="_blank">{h(label)} ↗</a></li>' for label, url in e['sources'])
    prev = f'<a href="../{events[i-1]["slug"]}/">← {h(events[i-1]["title"])}</a>' if i else ''
    nxt = f'<a href="../{events[i+1]["slug"]}/">{h(events[i+1]["title"])} →</a>' if i+1 < len(events) else ''
    body = f'''<div class="lc-detail">
<a class="lc-back" href="../#{yid(e['year'])}">← 图鉴目录 / {h(e['year'])}</a>
<div class="lc-overline">{h(e['kind'])}　/　记录 {i+1:02d}</div>
<h1>{h(e['title'])}</h1><div class="lc-date">{h(e['year'])}{' · '+h(e['date']) if e['year'].isdecimal() else ''}</div>
<p class="lc-dek">{h(e['summary'])}</p>
<section aria-label="周边与特典"><h2>周边与特典</h2><dl class="lc-items">{''.join(items)}</dl></section>
<aside class="lc-note"><strong>归档说明</strong><p>{h(e['note'])}</p></aside>
<section><h2>资料图版 <small>{len(sheets):02d}</small></h2>{''.join(sheets)}</section>
<section><h2>出处</h2><ul class="lc-sources">{links}</ul></section>
<nav class="lc-pager" aria-label="相邻记录">{prev}{nxt}</nav></div>'''
    return page(e['title'] + ' · 三月的狮子周边图鉴', body, '../')

expected = {(e['year'], e['folder']) for e in events}
found = {(f.parent.name, f.name) for y in archive.iterdir() if y.is_dir() and not y.name.startswith('.') for f in y.iterdir() if f.is_dir() and not f.name.startswith('.')}
if expected - found:
    raise ValueError(f"归档中缺少已发布的记录：{sorted(expected-found)}")
if found - expected:
    # The local archive can contain research-only events that have not been edited for the site.
    print(f"仅存本地、未加入网页编辑清单的活动：{sorted(found-expected)}")
slugs = [e['slug'] for e in events]
if len(set(slugs)) != len(slugs) or not all(re.fullmatch('[a-z0-9-]+', s) for s in slugs):
    raise ValueError('记录的 slug 须为唯一标识')
for e in events:
    folder = archive / e['year'] / e['folder']
    originals = folder / '原始资源图'
    e['sheets_src'] = sorted(f for f in (folder / '优化后的资源图').iterdir() if f.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'})
    texts = '\n'.join(f.read_text(encoding='utf-8-sig') for f in folder.glob('*.txt'))
    if not e['sheets_src'] or not (originals / e['cover']).is_file():
        raise FileNotFoundError('缺少图版或封面：' + str(folder))
    if 'promo_cover' in e:
        name = e['promo_cover']
        if (not name or Path(name).name != name or Path(name).suffix.lower() not in {'.jpg', '.jpeg', '.png', '.webp'}
                or not (folder / '宣传图' / name).is_file()):
            raise FileNotFoundError(f"缺少已选宣传封面：{folder} / {name}")
    for _, url in e['sources']:
        if not url.startswith('https://') or url not in texts:
            raise ValueError(f'归档说明中未找到来源：{url}')
for e in events:
    slug = e['slug']
    folder = archive / e['year'] / e['folder']
    e['w'], e['h'] = webp(folder/'原始资源图'/e['cover'], OUT/'images'/f'{slug}-cover.webp', 880 if slug=='shaft-ten-anniversary' else 512, 82)
    e['thumb_file'] = f'{slug}-cover.webp'
    e['thumb_w'], e['thumb_h'] = e['w'], e['h']
    if 'promo_cover' in e:
        e['thumb_file'] = f'{slug}-promo.webp'
        e['thumb_w'], e['thumb_h'] = webp(
            folder / '宣传图' / e['promo_cover'], OUT / 'images' / e['thumb_file'], 640, 85
        )
    e['sheets'] = []
    for n, src in enumerate(e['sheets_src'], 1):
        w, height = webp(src, OUT/'images'/f'{slug}-{n:02d}.webp', 2400, 90)
        e['sheets'].append((src.stem, w, height))
for i,e in enumerate(events):
    write(OUT / e['slug'] / 'index.html', detail(e, i).encode())
hero = next(e for e in events if e['slug']=='shaft-ten-anniversary')
numsheets = sum(len(e['sheets']) for e in events)
sections = []
for year in years:
    cards = ''.join(card(e) for e in events if e['year'] == year)
    sections.append(f'''<section id="{yid(year)}" class="lc-year"><div class="lc-year-head"><h2>{h(year)}</h2><span>{counts[year]:02d} 组记录</span></div><div class="lc-grid">{cards}</div></section>''')
body = f'''<header class="lc-hero">
<div class="lc-intro"><div class="lc-overline">收藏手记　/　作品周边</div><h1>三月的狮子<br><span>周边图鉴</span></h1><p>沿着年份，翻看这部作品留下的杯垫、明信片、立牌与日常小物。以活动和发售系列为单位，保留图样，也记下每一件的出处。</p><div class="lc-counts"><span><b>{len(events)}</b> 组记录</span><span><b>{numsheets}</b> 张图版</span></div></div>
<a class="lc-feature" href="./{hero['slug']}/"><img src="./images/{hero['slug']}-cover.webp" width="{hero['w']}" height="{hero['h']}" alt="草地上，手中托着川本三姐妹与猫咪的亚克力立牌" decoding="async" fetchpriority="high"><span>图选 / 动画十周年 · 川本三姐妹与猫咪 ↗</span></a></header>
<div class="lc-index"><div class="lc-overline">目录　/　按年份浏览</div><nav class="lc-years" aria-label="跳转到年份">{''.join(yearnav(y) for y in years)}</nav>
<form class="lc-filter" role="search" hidden><label for="lc-query">在图鉴中查找</label><input type="search" id="lc-query" placeholder="例如：明信片、Animate" autocomplete="off"><output aria-live="polite" id="lc-result"></output></form></div>
<div id="lc-records">{''.join(sections)}</div><p hidden id="lc-empty">没有找到匹配的记录。可以换一个商品名、活动名，或清空搜索。</p>
<p class="lc-colophon">本图鉴仅收录已整理的资料，不代表作品全部周边。各组注明日期所指；首发年份未核实的记录单列。图片及角色版权归原权利方所有。</p>
<script src="./filter.js" defer></script>'''
write(OUT/'index.html', page('三月的狮子周边图鉴', body).encode())
print(f'{len(events)} 组记录 / {numsheets} 张图版 / {OUT}')
