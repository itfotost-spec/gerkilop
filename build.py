from datetime import datetime, timezone, timedelta

def is_published(row):
    pub = str(row.get("publish_date", "")).strip()
    if not pub:
        return True
    try:
        msk_now = datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d")
        return pub <= msk_now
    except Exception:
        return True


import re as _re_art
def _fix_article_final(html_str, arts):
    def _rep(m):
        idx = int(m.group(1)) - 1
        if 0 <= idx < len(arts):
            return f'<a href="{arts[idx]["slug"]}.html">{m.group(2)}</a>'
        return m.group(2)
    html_str = _re_art.sub(r'\[\[статья:(\d+)\|([^\]]+)\]\]', _rep, html_str)
    fix_css = '<style>.gk-promo-btn, .gk-lead-btn, a.gk-promo-btn, a.gk-lead-btn { color: #ffffff !important; text-decoration: none !important; }</style>'
    return html_str.replace("</head>", fix_css + "</head>")

import re as _re_l
def _linkify_articles(txt, arts):
    def _r(m):
        i = int(m.group(1)) - 1
        if 0 <= i < len(arts):
            return f'<a href="{arts[i]["slug"]}.html">{m.group(2)}</a>'
        return m.group(2)
    return _re_l.sub(r'\[\[статья:(\d+)\|([^\]]+)\]\]', _r, txt)

import os, re, csv, json, urllib.request

PRODUCTS_CSV = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSA3hA_lbmdANWQKuumEJKpm8oI9EQfKQ6aZDCSKTdPy-EuTob_jofP3tqkyrS6JB1xRoD-fweE5R_m/pub?gid=1&single=true&output=csv"
ARTICLES_CSV = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSA3hA_lbmdANWQKuumEJKpm8oI9EQfKQ6aZDCSKTdPy-EuTob_jofP3tqkyrS6JB1xRoD-fweE5R_m/pub?gid=3&single=true&output=csv"

try:
    import optimize_images
    optimize_images.optimize_all()
except Exception:
    pass

def fetch_csv(url):
    import io, time, subprocess, urllib.request
    last_err = None
    for attempt in range(2):
        try:
            res = subprocess.run(
                ["curl", "-sSL", "--fail", "--connect-timeout", "10", "--max-time", "25", "-A", "Mozilla/5.0", url],
                capture_output=True
            )
            if res.returncode == 0 and res.stdout:
                text = res.stdout.decode("utf-8-sig", errors="replace")
                if not text.lstrip().startswith("<!DOCTYPE html"):
                    return list(csv.DictReader(io.StringIO(text)))
            err_msg = res.stderr.decode("utf-8", errors="replace").strip()
            last_err = RuntimeError(f"curl code={res.returncode}: {err_msg or 'empty/html'}")
        except Exception as e:
            last_err = e
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                text = resp.read().decode("utf-8-sig", errors="replace")
            if text and not text.lstrip().startswith("<!DOCTYPE html"):
                return list(csv.DictReader(io.StringIO(text)))
        except Exception as e:
            last_err = RuntimeError(f"{last_err}; urllib={e}")
        time.sleep(2)
    raise last_err

def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

raw_products = fetch_csv(PRODUCTS_CSV)
products = []
for row in raw_products:
    slug = (row.get("slug") or "").strip()
    title = (row.get("title") or "").strip()
    if not slug or not title or not is_published(row):
        continue
    imgs = [x for x in [(row.get(f"img_{i}") or "").strip() for i in range(1, 5)] if x] or ["assets/images/streets.webp"]
    aud = " ".join([x.strip() for x in (row.get("audience") or "").split(",") if x.strip()])
    top = " ".join([x.strip() for x in (row.get("topic") or "").split(",") if x.strip()])
    col = " ".join([x.strip() for x in (row.get("color") or "").split(",") if x.strip()])
    price_clean = re.sub(r"[^0-9]", "", row.get("price") or "290") or "290"
    products.append({
        "slug": slug, "title": title, "price": price_clean,
        "badge": (row.get("badge") or "PDF А4/А3").strip(),
        "audience": aud, "topic": top, "color": col,
        "difficulty": (row.get("difficulty") or "Средняя").strip(),
        "pages": (row.get("pages") or "PDF А4/А3").strip(),
        "short_desc": (row.get("short_desc") or "").strip(),
        "full_desc": (row.get("full_desc") or "").strip(),
        "images": imgs,
        "buy_url": (row.get("buy_url") or "instruktciya.html").strip()
    })

with open("products.js", "w", encoding="utf-8") as f:
    f.write("window.GK_PRODUCTS = " + json.dumps(products, ensure_ascii=False, indent=2) + ";\n")

prod_map = {p['slug']: p for p in products}

with open("index.html", "r", encoding="utf-8") as f:
    idx = f.read()

head_base = idx.split("<body")[0]
header_end = idx.find("</header>") + 9
body_start = idx.find("<body")
header_base = idx[body_start:header_end] if header_end > 9 else "<body>"
footer_start = idx.rfind("<footer")
footer_base = idx[footer_start:] if footer_start != -1 else "</body></html>"

def fix_rel_paths(html_chunk, prefix="../"):
    def repl(m):
        attr, val = m.group(1), m.group(2)
        if val.startswith(("http", "//", "#", "data:", "mailto:", "tel:", prefix)):
            return m.group(0)
        return f'{attr}="{prefix}{val}"'
    return re.sub(r'(href|src)="([^"]+)"', repl, html_chunk)

# 1. Страницы товаров
os.makedirs("products", exist_ok=True)
for p in products:
    p_head = fix_rel_paths(head_base).replace("<title>", f"<title>{esc(p['title'])} — Картина по номерам PDF | ")
    p_head = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(p["short_desc"] or p["title"])}">', p_head, count=1)
    p_header = fix_rel_paths(header_base)
    p_footer = fix_rel_paths(footer_base)
    main_img = p["images"][0] if p["images"][0].startswith("http") else "../" + p["images"][0]
    thumbs_html = ""
    if len(p["images"]) > 1:
        thumbs = [f'<img src="{esc(im if im.startswith("http") else "../"+im)}" class="gk-thumb-btn{" active" if i==0 else ""}" onclick="setMainImg(this, this.src)" alt="Лист {i+1}">' for i, im in enumerate(p["images"])]
        thumbs_html = '<div class="gk-thumbs">' + "".join(thumbs) + '</div>'
    buy_link = p["buy_url"] if p["buy_url"].startswith(("http", "#")) else "../" + p["buy_url"]
    page_html = f"""{p_head}
<style>
  
  .gk-p-media {{ max-width: 370px; margin: 0 auto; }}
  @media(max-width:768px) {{ .gk-p-media {{ max-width: 270px; }} }}
  .gk-main-box {{ position: relative; touch-action: pan-y; }}
  .gk-nav-arr {{ position: absolute; top: 50%; transform: translateY(-50%); width: 30px; height: 30px; border-radius: 50%; border: none; background: rgba(255,255,255,0.48); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); color: rgba(35,31,29,0.72); font-size: 18px; line-height: 1; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.2s ease; z-index: 3; }} .gk-nav-arr:hover {{ background: rgba(255,255,255,0.85); }} .gk-nav-arr:hover {{ background: rgba(255,255,255,0.85); }}
  .gk-nav-prev {{ left: 8px; }}
  .gk-nav-next {{ right: 8px; }}
  .gk-modal-arr {{ position: fixed; top: 50%; transform: translateY(-50%); width: 38px; height: 38px; border-radius: 50%; border: none; background: rgba(255,255,255,0.38); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); color: rgba(35,31,29,0.85); font-size: 22px; line-height: 1; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.2s ease; z-index: 10001; }} .gk-modal-arr:hover {{ background: rgba(255,255,255,0.82); }} .gk-modal-close {{ position: fixed; top: 18px; right: 18px; width: 38px; height: 38px; border-radius: 50%; border: none; background: rgba(255,255,255,0.38); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); color: rgba(35,31,29,0.85); font-size: 20px; line-height: 1; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.2s ease; z-index: 10002; }} .gk-modal-close:hover {{ background: rgba(255,255,255,0.82); }} .gk-modal-arr:hover {{ background: rgba(255,255,255,0.82); }} .gk-modal-close {{ position: fixed; top: 18px; right: 18px; width: 38px; height: 38px; border-radius: 50%; border: none; background: rgba(255,255,255,0.42); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); color: rgba(35,31,29,0.85); font-size: 20px; line-height: 1; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.2s ease; z-index: 10002; }} .gk-modal-close:hover {{ background: rgba(255,255,255,0.82); }}
  .gk-modal-cnt {{ position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); color: #fff; background: rgba(0,0,0,0.65); padding: 6px 14px; border-radius: 20px; font-size: 14px; z-index: 10001; }}
  .gk-p-wrap {{ max-width: 1120px; margin: 120px auto 80px; padding: 0 20px; }}
  .gk-p-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 40px; align-items: start; }}
  @media(max-width: 768px) {{ .gk-p-grid {{ grid-template-columns: 1fr; gap: 24px; }} .gk-p-wrap {{ margin-top: 96px; }} }}
  .gk-main-box {{ background: #fff; border-radius: 22px; overflow: hidden; border: 1px solid rgba(0,0,0,0.08); cursor: zoom-in; }}
  .gk-main-box img {{ width: 100%; display: block; aspect-ratio: 4/5; object-fit: cover; }}
  .gk-thumbs {{ display: flex; gap: 10px; margin-top: 12px; flex-wrap: wrap; }}
  .gk-thumb-btn {{ width: 72px; height: 90px; object-fit: cover; border-radius: 12px; cursor: pointer; border: 2px solid transparent; opacity: 0.7; }}
  .gk-thumb-btn.active {{ border-color: #c86d51; opacity: 1; }}
  .gk-p-info h1 {{ font-family: 'Playfair Display', Georgia, serif; font-size: clamp(26px, 3.5vw, 38px); margin: 10px 0 14px; color: #23201E; }}
  .gk-p-badge {{ display: inline-block; background: #f4ebe4; color: #b85d43; padding: 5px 12px; border-radius: 99px; font-size: 13px; font-weight: 600; }}
  .gk-p-price {{ font-size: 28px; font-weight: 700; color: #23201E; margin: 18px 0; }}
  .gk-p-meta {{ background: #fff; border-radius: 16px; padding: 16px 20px; margin: 20px 0; border: 1px solid rgba(0,0,0,0.07); font-size: 14px; line-height: 1.7; }}
  .gk-p-buy {{ display: inline-block; background: #c86d51; color: #fff !important; text-decoration: none; padding: 14px 32px; border-radius: 50px; font-weight: 700; font-size: 16px; }}
  .gk-modal {{ display:none; position:fixed; inset:0; background:rgba(0,0,0,0.85); z-index:9999; align-items:center; justify-content:center; padding:20px; }}
  .gk-modal img {{ max-width:95%; max-height:92vh; border-radius:12px; }}

.gk-art-photo {{ margin: 28px 0; text-align: center; }}
.gk-art-photo img {{ width: 100%; border-radius: 18px !important; box-shadow: 0 8px 24px rgba(44,42,41,0.08); display: block; object-fit: cover; }}
.gk-art-photo figcaption {{ font-size: 13px; color: #8C7A6B; margin-top: 10px; font-style: italic; }}
.gk-art-body p a, .gk-art-body li a {{ color: #B86B4B !important; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }}
.gk-art-body p a:hover, .gk-art-body li a:hover {{ color: #8E4D32 !important; }}

</style>
{p_header}
<main class="gk-p-wrap">
  <p style="margin-bottom:18px;"><a href="../catalog.html" style="color:#786f68;text-decoration:none;">← Вернуться в каталог</a></p>
  <div class="gk-p-grid">
    <div class="gk-p-media">
      <div class="gk-main-box" id="gk-main-box" onclick="openZoom()">
        <button type="button" class="gk-nav-arr gk-nav-prev" onclick="event.stopPropagation();stepImg(-1)" aria-label="Предыдущее фото">‹</button>
        <img id="gk-main-img" src="{esc(main_img)}" alt="{esc(p['title'])}">
        <button type="button" class="gk-nav-arr gk-nav-next" onclick="event.stopPropagation();stepImg(1)" aria-label="Следующее фото">›</button>
      </div>
      {thumbs_html}
    </div>
    <div class="gk-p-info">
      <span class="gk-p-badge">{esc(p['badge'])}</span>
      <h1>{esc(p['title'])}</h1>
      <p style="font-size:16px;line-height:1.65;color:#4a443f;">{esc(p['full_desc'] or p['short_desc'])}</p>
      <div class="gk-p-price">{esc(p['price'])} ₽ <span style="font-size:14px;font-weight:400;color:#786f68;">• Цифровой PDF</span></div>
      <a href="{esc(buy_link)}" class="gk-p-buy">Купить и скачать PDF</a>
      <div class="gk-p-meta" style="display:grid;grid-template-columns:repeat(2,1fr);gap:12px;background:#FAF7F2;border:1px solid #EAE2D7;">
        <div><span style="display:block;font-size:12px;color:#8A817A;">Сложность</span><strong>{esc(p['difficulty'])}</strong></div>
        <div><span style="display:block;font-size:12px;color:#8A817A;">Состав комплекта</span><strong>{esc(p['pages'])}</strong></div>
        <div><span style="display:block;font-size:12px;color:#8A817A;">Формат листов</span><strong>А4 и А3 (2×А4)</strong></div>
        <div><span style="display:block;font-size:12px;color:#8A817A;">Получение файла</span><strong>На email за 1 минуту</strong></div>
      </div>
      <div style="margin-top:16px;padding:14px 16px;background:#fff;border-radius:14px;border:1px solid #EAE2D7;font-size:13.5px;line-height:1.55;color:#5C544D;">
        <strong style="color:#231F1D;display:block;margin-bottom:4px;">Что внутри PDF-файла:</strong>
        Схемы с чёткими серыми контурами, таблица оттенков с номерами и контрольный цветной лист-подсказка. Рекомендуем печатать на плотной бумаге 160–200 г/м².
      </div>
    </div>
  </div>
</main>
<div class="gk-modal" id="gk-zoom" onclick="if(event.target===this)this.style.display='none'">
  <button type="button" class="gk-modal-close" onclick="document.getElementById('gk-zoom').style.display='none'" aria-label="Закрыть">✕</button>
  <button type="button" class="gk-modal-arr" style="left:16px;" onclick="stepImg(-1)" aria-label="Назад">‹</button>
  <img id="gk-zoom-img" src="">
  <button type="button" class="gk-modal-arr" style="right:16px;" onclick="stepImg(1)" aria-label="Вперёд">›</button>
  <div class="gk-modal-cnt" id="gk-zoom-cnt"></div>
</div>
<script>
let curIdx = 0;
function getThumbs() {{ return Array.from(document.querySelectorAll('.gk-thumb-btn')); }}
function showIdx(i) {{
  const ts = getThumbs();
  if (!ts.length) return;
  curIdx = (i + ts.length) % ts.length;
  const src = ts[curIdx].src;
  document.getElementById('gk-main-img').src = src;
  document.getElementById('gk-zoom-img').src = src;
  document.getElementById('gk-zoom-cnt').textContent = (curIdx + 1) + ' / ' + ts.length;
  ts.forEach((b, k) => b.classList.toggle('active', k === curIdx));
}}
function setMainImg(el, src) {{ const ts = getThumbs(); showIdx(Math.max(0, ts.indexOf(el))); }}
function stepImg(d) {{ showIdx(curIdx + d); }}
function openZoom() {{
  const ts = getThumbs();
  document.getElementById('gk-zoom-img').src = document.getElementById('gk-main-img').src;
  document.getElementById('gk-zoom-cnt').textContent = ts.length ? ((curIdx + 1) + ' / ' + ts.length) : '';
  document.getElementById('gk-zoom').style.display = 'flex';
}}
document.addEventListener('keydown', e => {{
  if (document.getElementById('gk-zoom').style.display !== 'flex') return;
  if (e.key === 'ArrowLeft') stepImg(-1);
  if (e.key === 'ArrowRight') stepImg(1);
  if (e.key === 'Escape') document.getElementById('gk-zoom').style.display = 'none';
}});
function bindSwipe(el) {{
  if (!el) return;
  let sx = 0;
  el.addEventListener('touchstart', e => {{ sx = e.changedTouches[0].screenX; }}, {{passive:true}});
  el.addEventListener('touchend', e => {{ const dx = e.changedTouches[0].screenX - sx; if (Math.abs(dx) > 35) stepImg(dx < 0 ? 1 : -1); }}, {{passive:true}});
}}
bindSwipe(document.getElementById('gk-main-box'));
bindSwipe(document.getElementById('gk-zoom'));
</script>
{p_footer}"""
    with open(f"products/{p['slug']}.html", "w", encoding="utf-8") as f:
        f.write(page_html)

# 2. Красивые статьи с буквицей, шрифтом Playfair и продажей в середине статьи

_RU_MONTHS = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}
def format_ru_date(val):
    raw = str(val or "").strip()
    if not raw:
        return ""
    parts = raw.split("-")
    if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit() and parts[2].isdigit():
        y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
        if 1 <= m <= 12 and 1 <= d <= 31:
            return f"{d} {_RU_MONTHS[m]} {y}"
    return raw


def gk_parse_faq(raw_faq):
    import re
    text = str(raw_faq or '').replace(chr(13) + chr(10), chr(10)).replace(chr(13), chr(10)).strip()
    if not text:
        return []
    items = []
    for line in text.split(chr(10)):
        line = line.strip()
        if not line or '::' not in line:
            continue
        q, a = line.split('::', 1)
        q = re.sub(r'\s+', ' ', q).strip()
        a = re.sub(r'\s+', ' ', a).strip()
        if q and a:
            items.append((q, a))
    return items

def gk_render_faq_block(raw_faq):
    import html, json
    items = gk_parse_faq(raw_faq)
    if not items:
        return ''
    rows = []
    schema_items = []
    for q, a in items:
        qe = html.escape(q, quote=True)
        ae = html.escape(a, quote=True)
        rows.append(
            '<details style="border-top:1px solid rgba(35,31,29,.12);padding:12px 0;">'
            '<summary style="cursor:pointer;font-weight:600;color:#231F1D;">' + qe + '</summary>'
            '<p style="margin:8px 0 0;color:#4A433F;line-height:1.6;">' + ae + '</p>'
            '</details>'
        )
        schema_items.append({
            '@type': 'Question',
            'name': q,
            'acceptedAnswer': {'@type': 'Answer', 'text': a},
        })
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': schema_items}, ensure_ascii=False)
    return (
        '<section class="gk-faq" style="margin:36px 0 12px;padding:22px 24px;background:#F7F5F0;border-radius:14px;">'
        '<h2 style="margin:0 0 10px;font-size:22px;color:#231F1D;">Частые вопросы</h2>'
        + ''.join(rows)
        + '</section>'
        + '<script type="application/ld+json">' + ld + '</script>'
    )

# === GK_ARTICLE_EXTRAS_START ===
def gk_extract_video_info(raw_url):
    import html as _gk_html
    import re as _gk_re
    url = str(raw_url or '').strip()
    if not url:
        return None
    m_src = _gk_re.search(r'src=["\']([^"\']+)["\']', url, _gk_re.I)
    if m_src:
        url = _gk_html.unescape(m_src.group(1)).strip()
    m_ext = _gk_re.search(r'video_ext\.php\?([^\s<>"\']+)', url, _gk_re.I)
    if m_ext:
        qs = m_ext.group(1)
        embed = 'https://vk.com/video_ext.php?' + qs
        if 'autoplay=' not in qs:
            embed += '&autoplay=1'
        m_oid = _gk_re.search(r'oid=(-?\d+)', qs)
        m_id = _gk_re.search(r'(?:^|&)id=(\d+)', qs)
        open_url = ('https://vk.com/video' + m_oid.group(1) + '_' + m_id.group(1)) if (m_oid and m_id) else url
        return {'provider': 'vk', 'embed': embed, 'open_url': open_url, 'label': 'Открыть во ВКонтакте'}
    m_vk = _gk_re.search(r'(?:vk\.com|vk\.ru|vkvideo\.ru)/(?:[^?#]*/)?(video|clip)(-?\d+)_(\d+)', url, _gk_re.I)
    if m_vk:
        oid, vid = m_vk.group(2), m_vk.group(3)
        m_hash = _gk_re.search(r'[?&]hash=([a-zA-Z0-9_-]+)', url)
        embed = 'https://vk.com/video_ext.php?oid=' + oid + '&id=' + vid + '&hd=2&autoplay=1'
        if m_hash:
            embed += '&hash=' + m_hash.group(1)
        open_url = 'https://vk.com/' + m_vk.group(1).lower() + oid + '_' + vid
        return {'provider': 'vk', 'embed': embed, 'open_url': open_url, 'label': 'Открыть во ВКонтакте'}
    m_yt = _gk_re.search(r'(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})', url)
    if m_yt:
        yid = m_yt.group(1)
        embed = 'https://www.youtube-nocookie.com/embed/' + yid + '?autoplay=1&rel=0'
        open_url = 'https://youtu.be/' + yid
        return {'provider': 'youtube', 'embed': embed, 'open_url': open_url, 'label': 'Открыть на YouTube'}
    return None

def gk_render_video_block(raw_url):
    import html as _gk_html
    info = gk_extract_video_info(raw_url)
    if not info:
        return ''
    emb = _gk_html.escape(info['embed'], quote=True)
    opn = _gk_html.escape(info['open_url'], quote=True)
    lbl = _gk_html.escape(info['label'])
    js = (
        "var b=this.parentNode;"
        "var f=document.createElement('iframe');"
        "f.src=this.getAttribute('data-embed');"
        "f.setAttribute('allow','autoplay; encrypted-media; fullscreen; picture-in-picture; screen-wake-lock');"
        "f.setAttribute('allowfullscreen','');"
        "f.style.cssText='width:100%;aspect-ratio:16/9;border:0;border-radius:12px;display:block;background:#161615;';"
        "b.replaceChild(f,this);"
    )
    js_attr = _gk_html.escape(js, quote=True)
    return (
        '<section class="gk-article-video" style="margin:28px 0;padding:18px;border:1px solid #e6dfd5;border-radius:14px;background:#faf7f2;">'
        '<div style="font-weight:600;margin-bottom:10px;color:#231f1d;">Видео по теме</div>'
        '<button type="button" data-embed="' + emb + '" onclick="' + js_attr + '" '
        'style="width:100%;aspect-ratio:16/9;border:0;border-radius:12px;background:#231f1d;color:#f6f3ed;font-size:16px;font-weight:600;cursor:pointer;">'
        '▶ Смотреть видео</button>'
        '<div style="margin-top:8px;font-size:13px;"><a href="' + opn + '" target="_blank" rel="noopener noreferrer" style="color:#6b5e54;">' + lbl + '</a></div>'
        '</section>'
    )

def gk_render_share_block(page_url, title):
    import html as _gk_html
    from urllib.parse import quote as _gk_quote
    u = _gk_quote(str(page_url or ''), safe='')
    t = _gk_quote(str(title or ''), safe='')
    raw_u = _gk_html.escape(str(page_url or ''), quote=True)
    vk_base = ''.join(['https', '://', 'vk.com', '/share.php?url='])
    ok_base = ''.join(['https', '://', 'connect.ok.ru', '/offer?url='])
    copy_js = (
        "var b=this,u=b.getAttribute('data-url'),s=b.parentNode.querySelector('.gk-share-ok');"
        "var done=function(){if(s){s.textContent='Скопировано';setTimeout(function(){s.textContent='';},1800);}};"
        "if(navigator.clipboard&&navigator.clipboard.writeText){"
        "navigator.clipboard.writeText(u).then(done);"
        "}else{window.prompt('Скопируйте ссылку:',u);done();}"
    )
    copy_attr = _gk_html.escape(copy_js, quote=True)
    btn_base = (
        'display:inline-flex;align-items:center;justify-content:center;'
        'width:36px;height:36px;border-radius:8px;border:0;padding:0;'
        'color:#fff;text-decoration:none;cursor:pointer;flex:0 0 36px;'
    )
    vk_svg = (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M13.16 18.2c-6.08 0-9.55-4.17-9.7-11.1h3.05c.1 5.09 2.34 7.24 4.12 7.68V7.1h2.87v4.38'
        'c1.75-.19 3.6-2.19 4.22-4.38h2.87c-.48 2.7-2.48 4.7-3.9 5.52 1.42.67 3.7 2.41 4.57 5.58h-3.16'
        'c-.68-2.11-2.37-3.74-4.6-3.96v3.96h-.34z"/></svg>'
    )
    ok_svg = (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M12 11.4a3.7 3.7 0 1 0 0-7.4 3.7 3.7 0 0 0 0 7.4zm0-5.2a1.5 1.5 0 1 1 0 3 '
        '1.5 1.5 0 0 1 0-3zm4.86 7.05c-.76.62-1.85 1.07-3.13 1.24l2.92 2.92a1.1 1.1 0 1 1-1.56 1.56'
        'L12 15.88l-3.09 3.09a1.1 1.1 0 1 1-1.56-1.56l2.92-2.92c-1.28-.17-2.37-.62-3.13-1.24'
        'a1.1 1.1 0 1 1 1.38-1.71c.97.78 2.27 1.16 3.48 1.16s2.51-.38 3.48-1.16a1.1 1.1 0 1 1 1.38 1.71z"/></svg>'
    )
    link_svg = (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>'
        '<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>'
    )
    return (
        '<section class="gk-article-share" style="margin:22px 0;padding:0;display:flex;'
        'align-items:center;gap:8px;flex-wrap:nowrap;">'
        '<span style="font-size:14px;color:#5c534a;margin-right:4px;">Поделиться:</span>'
        '<a href="' + vk_base + u + '&title=' + t + '" target="_blank" rel="noopener noreferrer" '
        'aria-label="Поделиться ВКонтакте" title="ВКонтакте" style="' + btn_base + 'background:#4c75a3;">' + vk_svg + '</a>'
        '<a href="' + ok_base + u + '&title=' + t + '" target="_blank" rel="noopener noreferrer" '
        'aria-label="Поделиться в Одноклассниках" title="Одноклассники" style="' + btn_base + 'background:#ee8208;">' + ok_svg + '</a>'
        '<button type="button" data-url="' + raw_u + '" onclick="' + copy_attr + '" '
        'aria-label="Скопировать ссылку" title="Скопировать ссылку" style="' + btn_base + 'background:#6b5e54;">' + link_svg + '</button>'
        '<span class="gk-share-ok" style="font-size:12px;color:#5c534a;"></span>'
        '</section>'
    )

def gk_render_related_block(current_article, all_articles):
    import html as _gk_html
    cur_slug = str((current_article or {}).get('slug', '')).strip()
    cur_cat = str((current_article or {}).get('category', '')).strip().lower()
    same, other = [], []
    for item in (all_articles or []):
        sl = str(item.get('slug', '')).strip()
        if not sl or sl == cur_slug:
            continue
        if cur_cat and str(item.get('category', '')).strip().lower() == cur_cat:
            same.append(item)
        else:
            other.append(item)
    picks = (same + other)[:3]
    if not picks:
        return ''
    cards = []
    for item in picks:
        sl = _gk_html.escape(str(item.get('slug', '')).strip(), quote=True)
        ti = _gk_html.escape(str(item.get('title', '')).strip())
        cards.append(
            '<a href="./' + sl + '.html" style="display:block;padding:14px;border:1px solid #e6dfd5;border-radius:12px;background:#fff;color:#231f1d;text-decoration:none;font-weight:500;">' + ti + '</a>'
        )
    return (
        '<section class="gk-article-related" style="margin:28px 0;">'
        '<h2 style="font-size:20px;margin:0 0 12px;color:#231f1d;">Читайте также</h2>'
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;">'
        + ''.join(cards) + '</div></section>'
    )

def gk_inject_article_extras(html_text, current_article, all_articles, video_url=''):
    out = str(html_text or '')
    video_html = gk_render_video_block(video_url)
    if video_html and 'gk-article-video' not in out:
        p_hits = [m.end() for m in __import__('re').finditer(r'</p>', out, __import__('re').I)]
        if len(p_hits) >= 2:
            pos = p_hits[1]
            out = out[:pos] + video_html + out[pos:]
        elif '</main>' in out:
            out = out.replace('</main>', video_html + '</main>', 1)
    slug = str((current_article or {}).get('slug', '')).strip()
    title = str((current_article or {}).get('title', '')).strip()
    page_url = 'https://gerkilop.ru/articles/' + slug + '.html'
    tail = ''
    if 'gk-article-share' not in out:
        tail += gk_render_share_block(page_url, title)
    if 'gk-article-related' not in out:
        tail += gk_render_related_block(current_article, all_articles)
    if tail:
        if '</main>' in out:
            out = out.replace('</main>', tail + '</main>', 1)
        else:
            out += tail
    return out
# === GK_ARTICLE_EXTRAS_END ===

raw_articles = fetch_csv(ARTICLES_CSV)
# === GK_VIDEO_MAP_START ===
_gk_video_map = {}
for _r in (raw_articles or []):
    if isinstance(_r, dict):
        _sl = str(_r.get('slug', '')).strip()
        _vu = str(_r.get('video_url') or _r.get('VIDEO_URL') or _r.get('video') or '').strip()
        if _sl and _vu:
            _gk_video_map[_sl] = _vu
# === GK_VIDEO_MAP_END ===

_gk_faq_map = {}
for _gk_row in raw_articles:
    _gk_s = str(_gk_row.get('slug') or '').strip()
    _gk_f = str(_gk_row.get('faq') or _gk_row.get('FAQ') or '').strip()
    if _gk_s and _gk_f:
        _gk_faq_map[_gk_s] = _gk_f

articles = []
for row in raw_articles:
    slug = (row.get("slug") or "").strip()
    title = (row.get("title") or "").strip()
    if not slug or not title or not is_published(row):
        continue
    rel_slugs = [x.strip() for x in (row.get("related_slug") or "").split(",") if x.strip()]
    articles.append({
        "slug": slug, "title": title,
        "category": (row.get("category") or "Советы").strip(),
        "read_time": (row.get("read_time") or "4 мин").strip(),
        "publish_date": (row.get("publish_date") or "").strip(),
        "date_label": format_ru_date(row.get("publish_date")),
        "cover_img": (row.get("cover_img") or "assets/images/paint.webp").strip(),
        "short_desc": (row.get("short_desc") or "").strip(),
        "content": (row.get("content") or "").strip(),
        "related_slugs": rel_slugs
    })


def build_article_meta_html(a):
    pub = (a.get("publish_date") or "").strip()
    label = (a.get("date_label") or "").strip()
    rt = esc(a.get("read_time") or "4 мин")
    if pub and label:
        date_part = f'<time datetime="{esc(pub)}">{esc(label)}</time> • '
    else:
        date_part = ""
    return f'<div class="gk-art-meta" style="font-size:13.5px;color:#786F68;margin:8px 0 18px;">{date_part}{rt}</div>'

def build_article_head_seo(a):
    pub = (a.get("publish_date") or "").strip()
    if not pub:
        return ""
    iso = f"{pub}T08:00:00+03:00"
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": a["title"][:110],
        "datePublished": iso,
        "image": "https://gerkilop.ru" + a["cover_img"].lstrip("/"),
        "isAccessibleForFree": True,
        "author": {"@type": "Organization", "name": "АртСтудия Gerkilop", "url": "https://gerkilop.ru"},
    }, ensure_ascii=False)
    return f'<meta property="article:published_time" content="{esc(iso)}"><script type="application/ld+json">{ld}</script>'

def build_inline_product_box(mp):
    img = mp["images"][0] if mp["images"][0].startswith("http") else "../" + mp["images"][0]
    prod_url = f"../products/{esc(mp['slug'])}.html"
    raw_buy = (mp.get("buy_url") or "").strip()
    if raw_buy.startswith("http"):
        buy_href = esc(raw_buy)
    elif raw_buy.startswith("#"):
        buy_href = prod_url + esc(raw_buy)
    elif raw_buy:
        buy_href = "../" + esc(raw_buy)
    else:
        buy_href = prod_url

    return f'''<div class="gk-inline-product">
  <a href="{prod_url}" class="gk-inline-img-link" aria-label="{esc(mp['title'])}">
    <img src="{esc(img)}" alt="{esc(mp['title'])}">
  </a>
  <div class="gk-inline-info">
    <span class="gk-inline-badge">Набор из этой статьи • {esc(mp.get('badge') or 'Цифровой PDF')}</span>
    <h3><a href="{prod_url}">{esc(mp['title'])}</a></h3>
    <p>{esc(mp['short_desc'])}</p>
    <div class="gk-inline-actions">
      <a href="{prod_url}" class="gk-btn-primary">Подробнее о наборе</a>
      <a href="{prod_url}" class="gk-btn-outline gk-btn-buy">Купить за {esc(mp['price'])} ₽</a>
    </div>
  </div>
</div>'''

def build_inline_lead_box():
    return """
    <div class="gk-inline-lead">
      <h4>Нарисуйте свою первую картину за вечер — даже если не держали кисть со школы</h4>
      <p>Распечатайте 3 готовых шаблона на обычном принтере и просто раскрасьте по шагам. Бесплатно и без сложных правил.</p>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0;">
        <a href="../instruktciya.html" style="display:block;text-decoration:none;color:inherit;text-align:center;">
          <img src="../assets/images/gift-dvorik.jpg" alt="Уютный дворик — схема А4" loading="lazy" style="width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:12px;border:1px solid rgba(35,31,29,0.08);display:block;">
          <span style="display:block;margin-top:6px;font-size:13px;color:#5A534E;">Уютный дворик</span>
        </a>
        <a href="../instruktciya.html" style="display:block;text-decoration:none;color:inherit;text-align:center;">
          <img src="../assets/images/gift-mayak.jpg" alt="Морской маяк — схема А4" loading="lazy" style="width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:12px;border:1px solid rgba(35,31,29,0.08);display:block;">
          <span style="display:block;margin-top:6px;font-size:13px;color:#5A534E;">Морской маяк</span>
        </a>
        <a href="../instruktciya.html" style="display:block;text-decoration:none;color:inherit;text-align:center;">
          <img src="../assets/images/gift-buket.jpg" alt="Цветочный букет — схема А4" loading="lazy" style="width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:12px;border:1px solid rgba(35,31,29,0.08);display:block;">
          <span style="display:block;margin-top:6px;font-size:13px;color:#5A534E;">Цветочный букет</span>
        </a>
      </div>
      <div class="gk-inline-actions" style="margin-top:16px;">
        <a href="../instruktciya.html" class="gk-terracotta-btn" style="display:block;width:100%;box-sizing:border-box;text-align:center;text-decoration:none;">Забрать шаблоны и начать →</a>
      </div>
    </div>"""

def render_rich_article(text, matched_prods):
    raw = text.strip()
    if "<p>" in raw or "<h2>" in raw or "<ul>" in raw or "<blockquote>" in raw:
        blocks = [b.strip() for b in raw.split("</p>") if b.strip()]
        if len(blocks) > 1:
            blocks = [b + "</p>" if not b.endswith(">") else b for b in blocks]
    else:
        # Авто-разбивка, если вставлен обычный текст без тегов
        paras = [p.strip() for p in raw.splitlines() if p.strip()]
        blocks = [f"<p>{esc(p)}</p>" for p in paras]
        if blocks:
            blocks[0] = blocks[0].replace("<p>", '<p class="gk-dropcap">', 1)

    mid = max(1, len(blocks) // 2)
    if matched_prods:
        blocks.insert(mid, build_inline_product_box(matched_prods[0]))
    if len(matched_prods) > 1:
        blocks.append(build_inline_product_box(matched_prods[1]))
    blocks.append(build_inline_lead_box())
    return chr(10).join(blocks)

os.makedirs("articles", exist_ok=True)
for idx_a, a in enumerate(articles):
    a_head = fix_rel_paths(head_base).replace("<title>", f"<title>{esc(a['title'])} — ")
    a_header = fix_rel_paths(header_base)
    a_footer = fix_rel_paths(footer_base)
    cov = a["cover_img"] if a["cover_img"].startswith("http") else "../" + a["cover_img"]
    matched_prods = [prod_map[s] for s in a["related_slugs"] if s in prod_map]
    body_html = render_rich_article(a["content"], matched_prods)

    others = [x for j, x in enumerate(articles) if j != idx_a][:2]
    read_more_html = ""
    if others:
        o_cards = []
        for o in others:
            ocov = o["cover_img"] if o["cover_img"].startswith("http") else "../" + o["cover_img"]
            o_cards.append(f"""
            <a href="{esc(o['slug'])}.html" class="gk-also-card">
              <img src="{esc(ocov)}" alt="{esc(o['title'])}">
              <div class="gk-also-body">
                <span>{esc(o['category'])}</span>
                <h5>{esc(o['title'])}</h5>
                <p>{esc(o['short_desc'])}</p>
              </div>
            </a>""")
        read_more_html = f"""
        <section class="gk-also-band">
          <div class="gk-also-inner">
            <h3>Читайте также</h3>
            <div class="gk-also-grid">{''.join(o_cards)}</div>
          </div>
        </section>"""

    art_page = f"""{a_head}
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">
<style>
  body {{ background: #FAF7F2; color: #2D2926; }}
  .gk-art-wrap {{ max-width: 740px; margin: 118px auto 64px; padding: 0 20px; }}
  @media(max-width:768px) {{ .gk-art-wrap {{ margin-top: 94px; }} }}
  .gk-crumbs {{ font-size: 13px; color: #8A817A; margin-bottom: 14px; }}
  .gk-crumbs a {{ color: #8A817A; text-decoration: none; }}
  .gk-art-wrap h1 {{ font-family: 'Playfair Display', Georgia, serif; font-size: clamp(28px, 4.2vw, 42px); font-weight: 600; line-height: 1.2; color: #231F1D; margin: 0 0 22px; }}
  .gk-art-cover {{ width: 100%; aspect-ratio: 16/10; object-fit: cover; border-radius: 20px; margin-bottom: 32px; box-shadow: 0 12px 30px rgba(45,41,38,0.08); }}
  .gk-art-body {{ font-weight: 400; font-size: 17px; line-height: 1.78; color: #36312D; }}
  .gk-art-body p {{ margin-bottom: 18px; }}
  .gk-dropcap::first-letter {{ font-family: 'Playfair Display', Georgia, serif; float: left; font-size: 3.6rem; line-height: 0.85; padding-right: 12px; padding-top: 4px; color: #C86D51; font-weight: 700; }}
  .gk-art-body h2 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 25px; font-weight: 600; color: #231F1D; margin: 34px 0 14px; }}
  .gk-art-body blockquote {{ border-left: 3px solid #C86D51; padding: 6px 0 6px 18px; margin: 26px 0; font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 19px; color: #4A433D; }}
  .gk-art-body ul {{ margin: 0 0 22px 0; padding-left: 20px; }}
  .gk-art-body li {{ margin-bottom: 10px; }}
  .gk-art-body li::marker {{ color: #C86D51; }}
  /* Продажа в середине статьи */
  .gk-inline-sale {{ background: #FFFFFF; border: 1px solid #EAE2D7; border-radius: 18px; padding: 18px; margin: 32px 0; display: flex; gap: 18px; align-items: center; box-shadow: 0 6px 20px rgba(0,0,0,0.03); }}
  .gk-inline-sale img {{ width: 96px; height: 116px; object-fit: cover; border-radius: 12px; flex-shrink: 0; }}
  .gk-inline-label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; color: #C86D51; font-weight: 700; }}
  .gk-inline-sale-info h4 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 19px; margin: 4px 0 6px; color: #231F1D; }}
  .gk-inline-sale-info p {{ font-size: 13px; color: #6E665F; margin: 0 0 12px; line-height: 1.45; }}
  .gk-terracotta-btn {{ display: inline-block; background: #C86D51; color: #FFFFFF !important; text-decoration: none; padding: 10px 22px; border-radius: 99px; font-size: 13px; font-weight: 600; border: none; cursor: pointer; transition: background 0.2s; }}
  .gk-terracotta-btn:hover {{ background: #B35B40; }}
  @media(max-width:540px) {{ .gk-inline-sale {{ flex-direction: column; align-items: flex-start; }} .gk-inline-sale img {{ width: 100%; height: 180px; }} }}
  /* Лид-форма внутри статьи */
  .gk-inline-lead {{ background: #FFFFFF; border: 1px solid #EAE2D7; border-radius: 18px; padding: 24px; margin: 32px 0 10px; }}
  .gk-inline-lead h4 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 20px; margin: 0 0 8px; color: #231F1D; }}
  .gk-inline-lead p {{ font-size: 14px; color: #6E665F; margin: 0 0 16px; }}
  .gk-lead-form {{ display: flex; flex-direction: column; gap: 10px; }}
  .gk-lead-form input {{ padding: 12px 16px; border-radius: 12px; border: 1px solid #DCD3C6; font-size: 14px; background: #FAF7F2; }}
  .gk-lead-form button {{ width: 100%; padding: 13px; font-size: 14px; }}
  /* Блок Читайте также */
  .gk-also-band {{ background: #F2ECE3; padding: 52px 20px 68px; border-top: 1px solid #E5DDD0; }}
  .gk-also-inner {{ max-width: 740px; margin: 0 auto; }}
  .gk-also-inner h3 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 24px; margin: 0 0 22px; color: #231F1D; }}
  .gk-also-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 22px; }}
  .gk-also-card {{ background: #FFFFFF; border-radius: 16px; overflow: hidden; text-decoration: none; color: inherit; border: 1px solid #E8E0D4; display: flex; flex-direction: column; }}
  .gk-also-card img {{ width: 100%; aspect-ratio: 16/10; object-fit: cover; }}
  .gk-also-body {{ padding: 16px; }}
  .gk-also-body span {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; color: #C86D51; font-weight: 700; }}
  .gk-also-body h5 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 18px; margin: 6px 0 8px; color: #231F1D; }}
  .gk-also-body p {{ font-size: 13px; color: #6E665F; margin: 0; line-height: 1.45; }}

.gk-art-photo {{ margin: 28px 0; text-align: center; }}
.gk-art-photo img {{ width: 100%; border-radius: 18px !important; box-shadow: 0 8px 24px rgba(44,42,41,0.08); display: block; object-fit: cover; }}
.gk-art-photo figcaption {{ font-size: 13px; color: #8C7A6B; margin-top: 10px; font-style: italic; }}
.gk-art-body p a, .gk-art-body li a {{ color: #B86B4B !important; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }}
.gk-art-body p a:hover, .gk-art-body li a:hover {{ color: #8E4D32 !important; }}

</style>
{a_header}
<article class="gk-art-wrap">
  <div class="gk-crumbs"><a href="../index.html">Главная</a> / <a href="../articles.html">{esc(a['category'])}</a></div>
  <h1>{esc(a['title'])}</h1>
  {build_article_meta_html(a)}
  <img src="{esc(cov)}" alt="{esc(a['title'])}" class="gk-art-cover">
  <div class="gk-art-body">{body_html}</div>
</article>
{read_more_html}
{a_footer}"""
    _gk_faq_html = gk_render_faq_block(_gk_faq_map.get(str(a.get('slug', '')).strip(), ''))
    _gk_page_html = _fix_article_final(art_page, articles)
    if _gk_faq_html:
        if '</main>' in _gk_page_html:
            _gk_page_html = _gk_page_html.replace('</main>', _gk_faq_html + '\n' + '</main>', 1)
        elif '</article>' in _gk_page_html:
            _gk_page_html = _gk_page_html.replace('</article>', _gk_faq_html + '\n' + '</article>', 1)
        elif '</body>' in _gk_page_html:
            _gk_page_html = _gk_page_html.replace('</body>', _gk_faq_html + '\n' + '</body>', 1)
    with open(f"articles/{a['slug']}.html", "w", encoding="utf-8") as f:
        f.write(_gk_page_html)

# 3. Список статей в том же стиле журнала + кнопка Показать ещё
with open("articles_data.js", "w", encoding="utf-8") as f:
    f.write("window.GK_ARTICLES = " + json.dumps(articles, ensure_ascii=False, indent=2) + ";\n")

art_list_head = head_base.replace("<title>", "<title>Статьи и советы по рисованию — ")
art_list_html = f"""{art_list_head}
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&display=swap" rel="stylesheet">
<style>
  body {{ background: #FAF7F2; color: #2D2926; }}
  .gk-blog-wrap {{ max-width: 1140px; margin: 120px auto 80px; padding: 0 20px; }}
  @media(max-width:768px) {{ .gk-blog-wrap {{ margin-top: 96px; }} }}
  .gk-blog-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 310px), 1fr)); gap: 28px; }}
  .gk-bcard {{ background: #fff; border-radius: 20px; overflow: hidden; border: 1px solid #EAE2D7; display: flex; flex-direction: column; min-width: 0; max-width: 100%; transition: transform 0.2s; }}
  .gk-bcard:hover {{ transform: translateY(-4px); }}
  .gk-bcard img {{ width: 100%; aspect-ratio: 16/10; object-fit: cover; display: block; }}
  .gk-bcard-body {{ padding: 22px; display: flex; flex-direction: column; flex: 1; min-width: 0; overflow-wrap: break-word; }}
  .gk-bcard-cat {{ font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #C86D51; font-weight: 700; margin-bottom: 8px; }}
  .gk-bcard-body h2 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 22px; margin: 0 0 10px; line-height: 1.3; color: #231F1D; }}
  .gk-bcard-body p {{ font-size: 14px; color: #6E665F; line-height: 1.55; margin: 0 0 18px; flex: 1; }}
  .gk-bcard-link {{ color: #C86D51; font-weight: 700; text-decoration: none; font-size: 14px; }}
  .gk-load-more-wrap {{ text-align: center; margin-top: 38px; }}
  .gk-load-btn {{ background: #fff; border: 2px solid #C86D51; color: #C86D51; padding: 12px 30px; border-radius: 50px; font-weight: 700; font-size: 15px; cursor: pointer; }}

.gk-art-photo {{ margin: 28px 0; text-align: center; }}
.gk-art-photo img {{ width: 100%; border-radius: 18px !important; box-shadow: 0 8px 24px rgba(44,42,41,0.08); display: block; object-fit: cover; }}
.gk-art-photo figcaption {{ font-size: 13px; color: #8C7A6B; margin-top: 10px; font-style: italic; }}
.gk-art-body p a, .gk-art-body li a {{ color: #B86B4B !important; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }}
.gk-art-body p a:hover, .gk-art-body li a:hover {{ color: #8E4D32 !important; }}

</style>
{header_base}
<main class="gk-blog-wrap">
  <div style="text-align:center;max-width:660px;margin:0 auto 40px;">
    <h1 style="font-family:'Playfair Display',Georgia,serif;font-size:clamp(30px,4vw,42px);color:#231F1D;margin-bottom:10px;">Журнал АртСтудии Gerkilop</h1>
    <p style="color:#6E665F;">Идеи для спокойного вечера, советы по печати и выбору красок, творческие занятия с детьми.</p>
  </div>
  <div id="gk-art-controls" style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:center;margin:0 auto 28px;max-width:1120px;">
    <select id="gk-art-cat-sel" aria-label="Категория статей" style="appearance:none;-webkit-appearance:none;-moz-appearance:none;background-color:#FFFFFF;background-image:url('data:image/svg+xml;utf8,<svg xmlns=%27http:https://w3.org%27 width=%2712%27 height=%278%27 viewBox=%270 0 12 8%27 fill=%27none%27><path d=%27M1 1.5L6 6.5L11 1.5%27 stroke=%27%235A534E%27 stroke-width=%271.7%27 stroke-linecap=%27round%27 stroke-linejoin=%27round%27/></svg>');background-repeat:no-repeat;background-position:right 14px center;background-size:12px 8px;border:1px solid #D8CFC3;border-radius:999px;padding:9px 38px 9px 16px;font-size:14px;font-weight:500;color:#231F1D;line-height:1.25;cursor:pointer;max-width:100%;box-sizing:border-box;">
      <option value="all">Все категории</option>
    </select>
    <select id="gk-art-sort" aria-label="Сортировка статей" style="appearance:none;-webkit-appearance:none;-moz-appearance:none;background-color:#FFFFFF;background-image:url('data:image/svg+xml;utf8,<svg xmlns=%27http:https://w3.org%27 width=%2712%27 height=%278%27 viewBox=%270 0 12 8%27 fill=%27none%27><path d=%27M1 1.5L6 6.5L11 1.5%27 stroke=%27%235A534E%27 stroke-width=%271.7%27 stroke-linecap=%27round%27 stroke-linejoin=%27round%27/></svg>');background-repeat:no-repeat;background-position:right 14px center;background-size:12px 8px;border:1px solid #D8CFC3;border-radius:999px;padding:9px 38px 9px 16px;font-size:14px;font-weight:500;color:#231F1D;line-height:1.25;cursor:pointer;max-width:100%;box-sizing:border-box;">
      <option value="newest">Сначала новые</option>
      <option value="oldest">Сначала ранние</option>
    </select>
  </div>
  <div class="gk-blog-grid" id="gk-blog-grid"></div>
  <div class="gk-load-more-wrap" id="gk-art-more-wrap" style="display:none;">
    <button class="gk-load-btn" id="gk-art-more-btn">Загрузить ещё статьи</button>
  </div>
</main>
<script src="articles_data.js"></script>
<script>
const ART_PER_PAGE = 6;
let artLimit = ART_PER_PAGE;
let currentArtCat = 'all';
let currentArtSort = 'newest';
const bGrid = document.getElementById('gk-blog-grid');

const catSel = document.getElementById('gk-art-cat-sel');
const sortSel = document.getElementById('gk-art-sort');
if (catSel) {{
  const uniqCats = [...new Set((window.GK_ARTICLES || []).map(x => x.category).filter(Boolean))];
  catSel.innerHTML = '<option value="all">Все категории</option>' +
    uniqCats.map(cat => `<option value="${{cat}}">${{cat}}</option>`).join('');
  catSel.value = currentArtCat;
  catSel.addEventListener('change', () => {{
    currentArtCat = catSel.value;
    artLimit = ART_PER_PAGE;
    renderArticles();
  }});
}}
if (sortSel) {{
  sortSel.addEventListener('change', () => {{
    currentArtSort = sortSel.value;
    artLimit = ART_PER_PAGE;
    renderArticles();
  }});
}}
const aWrap = document.getElementById('gk-art-more-wrap');
const aBtn = document.getElementById('gk-art-more-btn');
function renderArticles() {{
  const indexed = (window.GK_ARTICLES || []).map((item, idx) => ({{ item, idx }}));
  indexed.sort((x, y) => {{
    const dx = x.item.publish_date || '';
    const dy = y.item.publish_date || '';
    if (currentArtSort === 'newest') {{
      if (dx !== dy) return dy.localeCompare(dx);
      return y.idx - x.idx;
    }}
    if (dx && dy && dx !== dy) return dx.localeCompare(dy);
    if (dx && !dy) return 1;
    if (!dx && dy) return -1;
    return x.idx - y.idx;
  }});
  const rawAll = indexed.map(x => x.item);
  const all = currentArtCat === 'all' ? rawAll : rawAll.filter(x => x.category === currentArtCat);
  const slice = all.slice(0, artLimit);
  bGrid.innerHTML = slice.map(a => `
    <article class="gk-bcard">
      <a href="articles/${{a.slug}}.html"><img src="${{a.cover_img}}" alt="${{a.title}}" loading="lazy"></a>
      <div class="gk-bcard-body">
        <div class="gk-bcard-cat"><span class="gk-bc-part">${{a.category}}</span>${{a.date_label ? `<span class="gk-bc-sep"> • </span><span class="gk-bc-part">${{a.date_label}}</span>` : ''}}<span class="gk-bc-sep"> • </span><span class="gk-bc-part">${{a.read_time}}</span></div>
        <h2><a href="articles/${{a.slug}}.html" style="text-decoration:none;color:inherit;">${{a.title}}</a></h2>
        <p>${{a.short_desc}}</p>
        <a href="articles/${{a.slug}}.html" class="gk-bcard-link">Читать статью →</a>
      </div>
    </article>
  `).join('');
  const rem = all.length - slice.length;
  if (rem > 0) {{ aWrap.style.display = 'block'; aBtn.textContent = `Загрузить ещё статьи (осталось ${{rem}})`; }}
  else {{ aWrap.style.display = 'none'; }}
}}
aBtn.addEventListener('click', () => {{ artLimit += ART_PER_PAGE; 
document.querySelectorAll('.gk-af-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.gk-af-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentArtCat = btn.dataset.cat;
    artLimit = ART_PER_PAGE;
    
document.querySelectorAll('.gk-af-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.gk-af-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentArtCat = btn.dataset.cat;
    artLimit = ART_PER_PAGE;
    renderArticles();
  }});
}});
const sInput = document.getElementById('gk-art-search');
if (sInput) {{
  sInput.addEventListener('input', (e) => {{
    currentArtQuery = e.target.value.trim().toLowerCase();
    artLimit = ART_PER_PAGE;
    renderArticles();
  }});
}}
renderArticles();
  }});
}});

renderArticles(); }});

document.querySelectorAll('.gk-af-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.gk-af-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentArtCat = btn.dataset.cat;
    artLimit = ART_PER_PAGE;
    renderArticles();
  }});
}});

renderArticles();
</script>
{footer_base}"""
with open("articles.html", "w", encoding="utf-8") as f:
    f.write(art_list_html)

# === SYNC_INDEX_HOME ===
with open("index.html", "r", encoding="utf-8") as f:
    home_html = f.read()

target_slugs = [
    ("uyutnye-ulochki", "city", "Города и улочки"),
    ("mayak-na-skale", "nature", "Природа и море"),
    ("nezhnyy-buket-tsvetov", "flowers", "Цветы и ботаника"),
    ("puteshestvie-k-zvezdam", "kids", "Для детей")
]

rub = "\u20bd"
cards_html = []
for slug, kind_slug, kind_label in target_slugs:
    p = prod_map.get(slug)
    if not p:
        continue
    img_src = p["images"][0]
    if not img_src.startswith(("http", "./")):
        img_src = "./" + img_src
    prod_url = "./products/" + esc(p['slug']) + ".html"
    card = (
        '        <article class="product" id="p-' + esc(p['slug']) + '" data-kind="' + kind_slug + '">\n'
        '          <div class="cover">\n'
        '            <a class="cover-link" href="' + prod_url + '" aria-label="Посмотреть набор ' + esc(p["title"]) + '"><img src="' + esc(img_src) + '" width="750" height="1000" loading="lazy" alt="Обложка картины по номерам ' + esc(p["title"]) + '"></a>\n'
        '            <button type="button" class="save" data-save="' + esc(p['slug']) + '" aria-pressed="false" aria-label="Сохранить ' + esc(p["title"]) + '"><svg class="icon" aria-hidden="true"><use href="#i-heart"/></svg></button>\n'
        '          </div>\n'
        '          <p class="category">' + esc(kind_label) + '</p>\n'
        '          <h3><a href="' + prod_url + '" style="text-decoration:none;color:inherit;">' + esc(p["title"]) + '</a></h3>\n'
        '          <div class="product-meta"><span>' + esc(p["pages"]) + '</span><strong>' + esc(p["price"]) + ' ' + rub + '</strong></div>\n'
        '          <div class="product-actions">\n'
        '            <a class="button primary" href="' + prod_url + '">Купить PDF</a>\n'
        '            <a class="button outline" href="' + prod_url + '">Подробнее</a>\n'
        '          </div>\n'
        '        </article>'
    )
    cards_html.append(card)

total_real = str(len([p for p in products if p['slug'] != "tochno-proverit"]))
cards_joined = "\n".join(cards_html)

new_catalog_sec = """<!-- GK_HOME_BLOCKS_START -->
    <section id="catalog" class="wrap catalog section-space" data-filter-section aria-labelledby="catalog-title">
      <div class="section-head">
        <h2 id="catalog-title">Избранные наборы</h2>
        
      </div>
      <div class="product-grid" aria-live="polite">
""" + cards_joined + """
      </div>
      <div style="text-align:center;margin-top:28px;">
        <a class="button outline" href="./catalog.html" style="display:inline-flex;align-items:center;gap:8px;padding:13px 28px;">Смотреть весь каталог (""" + total_real + """ наборов) &rarr;</a>
      </div>
    </section>

    <style>
      .gk-home-band { margin-top: 56px; }
      .gk-hhead { margin-bottom: 24px; }
      .gk-hhead h2 { font-family: 'Playfair Display', Georgia, serif; font-size: clamp(24px, 3.2vw, 34px); color: #231F1D; margin: 0 0 8px; }
      .gk-hhead p { color: #6E665F; font-size: 15px; margin: 0; max-width: 620px; }
      .gk-inside-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
      .gk-inside-card { background: #FFFFFF; border: 1px solid #EAE2D7; border-radius: 18px; padding: 20px 18px; }
      .gk-inside-num { display: inline-flex; align-items: center; justify-content: center; width: 32px; height: 32px; border-radius: 10px; background: #F4EBE4; color: #C86D51; font-weight: 700; font-size: 14px; margin-bottom: 12px; }
      .gk-inside-card h3 { font-family: 'Playfair Display', Georgia, serif; font-size: 18px; margin: 0 0 8px; color: #231F1D; }
      .gk-inside-card p { font-size: 14px; line-height: 1.55; color: #6E665F; margin: 0; }
      .gk-quiz-box { background: #F5EFE6; border: 1px solid #E5DACB; border-radius: 24px; padding: 32px 28px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 24px; }
      .gk-quiz-text { max-width: 440px; }
      .gk-quiz-text h2 { font-family: 'Playfair Display', Georgia, serif; font-size: clamp(22px, 3vw, 30px); margin: 0 0 8px; color: #231F1D; }
      .gk-quiz-text p { font-size: 15px; color: #5C544D; margin: 0; line-height: 1.55; }
      .gk-quiz-btns { display: grid; grid-template-columns: repeat(2, minmax(210px, 1fr)); gap: 12px; flex: 1.2; }
      .gk-quiz-btn { background: #FFFFFF; border: 1.5px solid #D9CEC0; border-radius: 16px; padding: 14px 18px; text-decoration: none; color: #231F1D; font-weight: 600; font-size: 14px; transition: all .2s ease; display: flex; flex-direction: column; justify-content: center; gap: 4px; }
      .gk-quiz-btn span { font-size: 12px; font-weight: 400; color: #8A817A; }
      .gk-quiz-btn:hover { border-color: #C86D51; transform: translateY(-2px); }
      .gk-wall-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
      .gk-wall-card { background: #FFFFFF; border: 1px solid #EAE2D7; border-radius: 18px; overflow: hidden; }
      .gk-wall-card img { width: 100%; aspect-ratio: 4/3; object-fit: cover; display: block; }
      .gk-wall-cap { padding: 14px 16px; font-size: 13px; color: #5C544D; line-height: 1.5; }
      .gk-wall-cap strong { display: block; color: #231F1D; font-size: 15px; margin-bottom: 3px; }
      .gk-trial-banner { background: linear-gradient(135deg, #2D2622 0%, #433730 100%); color: #FAF7F2; border-radius: 24px; padding: 34px 32px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 24px; }
      .gk-trial-banner h2 { font-family: 'Playfair Display', Georgia, serif; font-size: clamp(23px, 3.2vw, 32px); margin: 0 0 10px; color: #FFFFFF; }
      .gk-trial-banner p { color: #E2D9CE; font-size: 15px; margin: 0; max-width: 540px; line-height: 1.6; }
      .gk-trial-cta { background: #C86D51; color: #FFFFFF !important; text-decoration: none; padding: 15px 28px; border-radius: 50px; font-weight: 700; font-size: 15px; white-space: nowrap; display: inline-block; }
      @media (max-width: 900px) {
        .gk-inside-grid { grid-template-columns: repeat(2, 1fr); }
        .gk-quiz-btns { justify-content: flex-start; }
      }
      @media (max-width: 640px) {
        .gk-inside-grid { grid-template-columns: 1fr; gap: 12px; }
        .gk-wall-grid { grid-template-columns: 1fr; gap: 14px; }
        .gk-quiz-box { padding: 24px 20px; }
        .gk-quiz-btns { grid-template-columns: 1fr; width: 100%; }
        .gk-trial-banner { padding: 26px 20px; }
        .gk-trial-cta { width: 100%; text-align: center; }
      }
    
.gk-inline-img-link { display: block; flex-shrink: 0; }
.gk-inline-info h3 a { color: inherit; text-decoration: none; }
.gk-inline-info h3 a:hover { color: #c86d51; }
.gk-inline-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; align-items: center; }
.gk-btn-primary { display: inline-block; background: #c86d51; color: #fff !important; text-decoration: none; padding: 11px 22px; border-radius: 50px; font-weight: 700; font-size: 14px; transition: background 0.2s; }
.gk-btn-primary:hover { background: #b55c40; }
.gk-btn-outline { display: inline-block; background: #fff; color: #23201e !important; border: 1.5px solid #dfd5c7; text-decoration: none; padding: 10px 20px; border-radius: 50px; font-weight: 600; font-size: 14px; transition: all 0.2s; }
.gk-btn-outline:hover { border-color: #c86d51; color: #c86d51 !important; }

</style>

    <section class="wrap gk-home-band" aria-labelledby="inside-title">
      <div class="gk-hhead">
        <h2 id="inside-title">Что входит в каждый PDF-набор</h2>
        <p>Вы получаете продуманный цифровой комплект, который легко распечатать на обычном домашнем принтере.</p>
      </div>
      <div class="gk-inside-grid">
        <div class="gk-inside-card">
          <div class="gk-inside-num">01</div>
          <h3>Листы формата А4</h3>
          <p>Чёткие серые контуры и читаемые цифры — удобно раскрашивать карандашами, маркерами или красками.</p>
        </div>
        <div class="gk-inside-card">
          <div class="gk-inside-num">02</div>
          <h3>Большой формат А3</h3>
          <p>Увеличенная версия на двух листах А4 со стыковкой — для большой работы в рамку на стену.</p>
        </div>
        <div class="gk-inside-card">
          <div class="gk-inside-num">03</div>
          <h3>Таблица оттенков</h3>
          <p>Удобная палитра с номерами и подсказками по тонам, чтобы не путаться в похожих цветах.</p>
        </div>
        <div class="gk-inside-card">
          <div class="gk-inside-num">04</div>
          <h3>Контрольный лист</h3>
          <p>Готовый цветной образец и схема-шпаргалка на случай, если случайно закрасили цифру.</p>
        </div>
      </div>
    </section>

    <section class="wrap gk-home-band" aria-labelledby="quiz-title">
      <div class="gk-quiz-box">
        <div class="gk-quiz-text">
          <h2 id="quiz-title">Не знаете, с чего начать?</h2>
          <p>Выберите цель на ближайший вечер — откроем подборку сюжетов подходящей сложности и палитры.</p>
        </div>
        <div class="gk-quiz-btns">
          <a href="./catalog.html?audience=antistress" class="gk-quiz-btn">Расслабиться после работы<span>Спокойные сюжеты • 18–24 цвета</span></a>
          <a href="./catalog.html?audience=interior" class="gk-quiz-btn">Украсить комнату в рамку<span>Пейзажи и цветы • формат А4/А3</span></a>
          <a href="./catalog.html?topic=kids" class="gk-quiz-btn">Занять ребёнка без экрана<span>Крупные контуры • 12–14 цветов</span></a>
          <a href="./catalog.html?topic=city" class="gk-quiz-btn">Прогуляться по уютным улочкам<span>Города и архитектура • 24–25 цветов</span></a>
        </div>
      </div>
    </section>

    <section class="wrap gk-home-band" aria-labelledby="wall-title">
      <div class="gk-hhead">
        <h2 id="wall-title">Как это выглядит на столе и на стене</h2>
        <p>Реальные сценарии использования наборов после домашней печати.</p>
      </div>
      <div class="gk-wall-grid">
        <div class="gk-wall-card">
          <img src="./assets/images/evening-relax.jpg" alt="Раскрашивание картины по номерам вечером за чашкой чая" loading="lazy">
          <div class="gk-wall-cap"><strong>Вечерний отдых без экрана</strong>Бумага 160 г/м², акварельные карандаши и 20 минут тишины.</div>
        </div>
        <div class="gk-wall-card">
          <img src="./assets/images/frame-decor.jpg" alt="Картины по номерам в деревянных рамках на стене" loading="lazy">
          <div class="gk-wall-cap"><strong>Готовый декор в рамке</strong>Лист А4 в раме 30×40 см с белым паспарту смотрится как галерейный постер.</div>
        </div>
        <div class="gk-wall-card">
          <img src="./assets/images/kids-evening.jpg" alt="Ребенок раскрашивает картину по номерам дома" loading="lazy">
          <div class="gk-wall-cap"><strong>Творчество с детьми</strong>Крупные секторы и понятные цифры — ребёнок справляется сам.</div>
        </div>
      </div>
    </section>

    <section class="wrap gk-home-band" aria-labelledby="trial-title">
      <div class="gk-trial-banner">
        <div>
          <h2 id="trial-title">Оцените качество контуров перед покупкой</h2>
          <p>Отправим 3 пробные страницы формата А4 на ваш email: уютный городской дворик, морской маяк и цветочный букет. Распечатайте и оцените качество контуров.</p>
        </div>
        <a href="./instruktciya.html" class="gk-trial-cta">Скачать 3 пробные схемы</a>
      </div>
    </section>
<!-- GK_HOME_BLOCKS_END -->"""

home_html = re.sub(
    r'(?:<!-- GK_HOME_BLOCKS_START -->.*?<!-- GK_HOME_BLOCKS_END -->|<section id="catalog"[^>]*>.*?</section>)',
    new_catalog_sec,
    home_html,
    count=1,
    flags=re.DOTALL
)

pop_articles = list(reversed(articles))[:3]
if pop_articles:
    story_cards = []
    for a in pop_articles:
        acov = a["cover_img"]
        if not acov.startswith(("http", "./")):
            acov = "./" + acov
        story_cards.append(
            '          <a class="story-card" href="./articles/' + esc(a['slug']) + '.html">\n'
            '            <div class="story-picture"><img src="' + esc(acov) + '" width="654" height="436" alt="' + esc(a["title"]) + '" loading="lazy"></div>\n'
            '            <p class="category">' + esc(a["category"]) + '</p><h3>' + esc(a["title"]) + '</h3>\n'
            '          </a>'
        )
    cards_art_joined = "\n".join(story_cards)
    new_popular_sec = """    <section class="popular section-space" aria-labelledby="popular-title">
      <div class="wrap">
        <div class="section-head"><h2 id="popular-title">Популярные статьи</h2><a class="text-link" href="./articles.html">Все статьи <svg class="icon arrow" aria-hidden="true"><use href="#i-right"/></svg></a></div>
        <div class="story-grid">
""" + cards_art_joined + """
        </div>
        <div style="text-align:center;margin-top:28px;">
          <a class="button outline" href="./articles.html" style="display:inline-flex;align-items:center;gap:8px;padding:13px 28px;">Смотреть все статьи (""" + str(len(articles)) + """ """ + ("статья" if len(articles)%10==1 and len(articles)%100!=11 else ("статьи" if 2<=len(articles)%10<=4 and not 12<=len(articles)%100<=14 else "статей")) + """) &rarr;</a>
        </div>
      </div>
    </section>"""
    home_html = re.sub(
        r'<section class="popular section-space"[^>]*>.*?</section>',
        new_popular_sec,
        home_html,
        count=1,
        flags=re.DOTALL
    )

with open("index.html", "w", encoding="utf-8") as f:
    f.write(home_html)


import glob
valid_p = {f"products/{p['slug']}.html" for p in products}
for old_p in glob.glob("products/*.html"):
    if old_p not in valid_p:
        os.remove(old_p)
        print("Удалён неактуальный товар:", old_p)

valid_a = {f"articles/{a['slug']}.html" for a in articles}
for old_a in glob.glob("articles/*.html"):
    if old_a not in valid_a:
        os.remove(old_a)
        print("Удалена неактуальная статья:", old_a)

base_url = "https://gerkilop.ru"
urls = [f"{base_url}/", f"{base_url}/catalog.html", f"{base_url}/articles.html"]
for p in products:
    urls.append(f"{base_url}/products/{p['slug']}.html")
for a in articles:
    urls.append(f"{base_url}/articles/{a['slug']}.html")
if 'https://gerkilop.ru/about.html' not in urls: urls.append('https://gerkilop.ru/about.html')
sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join([f"  <url><loc>{u}</loc></url>\n" for u in urls]) + "</urlset>\n"
with open("sitemap.xml", "w", encoding="utf-8") as f:
    f.write(sitemap)
print("OK: Красивые статьи с буквицей и продажей в середине собраны!")


# === GERKILOP_RSS_AUTO ===
def _gk_parse_pub_dt(raw):
    from datetime import datetime, timezone, timedelta
    msk = timezone(timedelta(hours=3))
    s = str(raw or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d.%m.%Y %H:%M", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=msk)
        except ValueError:
            continue
    return datetime.now(msk)

def _gk_format_article_html(raw_content, slug_by_num, site):
    import html as html_lib
    import re

    def repl_short(match):
        num = match.group(1).strip()
        label = html_lib.escape(match.group(2).strip())
        target_slug = slug_by_num.get(num, "")
        if not target_slug:
            return label
        href = site + "/articles/" + target_slug.strip("/") + ".html"
        return '<a href="' + href + '">' + label + "</a>"

    text = str(raw_content or "").strip()
    text = re.sub(r"\[\[статья:(\d+)\|([^\]]+)\]\]", repl_short, text)
    text = re.sub(r'(src|href)="\.\./', r'\1="' + site + '/', text)
    text = re.sub(r'(src|href)="\./', r'\1="' + site + '/', text)
    if "<p" in text or "<h2" in text or "<ul" in text:
        return text

    blocks = []
    list_buf = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if list_buf:
                blocks.append("<ul>" + "".join("<li>" + x + "</li>" for x in list_buf) + "</ul>")
                list_buf = []
            continue
        if s.startswith("* ") or s.startswith("- "):
            list_buf.append(s[2:].strip())
        else:
            if list_buf:
                blocks.append("<ul>" + "".join("<li>" + x + "</li>" for x in list_buf) + "</ul>")
                list_buf = []
            blocks.append("<p>" + s + "</p>")
    if list_buf:
        blocks.append("<ul>" + "".join("<li>" + x + "</li>" for x in list_buf) + "</ul>")
    return "\n".join(blocks)

def generate_rss_feed(rows=None, out_path="rss.xml"):
    import csv
    import io
    import urllib.request
    from pathlib import Path
    from email.utils import format_datetime
    from xml.sax.saxutils import escape

    site = "https://" + "gerkilop.ru"
    if rows is None:
        csv_url = globals().get("ARTICLES_CSV", "")
        if not csv_url:
            print("RSS: ARTICLES_CSV пустой")
            return
        with urllib.request.urlopen(csv_url, timeout=25) as resp:
            raw = resp.read().decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(raw)))

    slug_by_num = {}
    for idx, r in enumerate(rows, start=1):
        sl = str(r.get("slug") or "").strip()
        if sl:
            slug_by_num[str(idx)] = sl

    pub_fn = globals().get("is_published")
    items = []
    for row in rows:
        if callable(pub_fn) and not pub_fn(row):
            continue
        slug = str(row.get("slug") or "").strip()
        title = str(row.get("title") or "").strip()
        if not slug or not title:
            continue
        link = site + "/articles/" + slug.strip("/") + ".html"
        category = str(row.get("category") or "Творчество").strip()
        short_desc = str(row.get("short_desc") or "").strip()
        cover = str(row.get("cover_img") or "").strip()
        if cover and not cover.startswith("http"):
            cover = site + "/" + cover.lstrip("./")
        pub_dt = _gk_parse_pub_dt(row.get("publish_date", ""))
        body_html = _gk_format_article_html(row.get("content", ""), slug_by_num, site)
        cdata_body = (body_html or ("<p>" + escape(short_desc) + "</p>")).replace("]]>", "]]]]><![CDATA[>")

        media_block = ""
        if cover:
            low = cover.lower().split("?")[0]
            mime = "image/png" if low.endswith(".png") else ("image/webp" if low.endswith(".webp") else "image/jpeg")
            media_block = (
                '      <enclosure url="' + escape(cover) + '" type="' + mime + '" length="0" />\n'
                '      <media:content url="' + escape(cover) + '" medium="image" type="' + mime + '" />\n'
            )

        items.append(
            "    <item>\n"
            "      <title>" + escape(title) + "</title>\n"
            "      <link>" + escape(link) + "</link>\n"
            "      <pdalink>" + escape(link) + "</pdalink>\n"
            '      <guid isPermaLink="true">' + escape(link) + "</guid>\n"
            "      <pubDate>" + format_datetime(pub_dt) + "</pubDate>\n"
            "      <author>АртСтудия Gerkilop</author>\n"
            "      <category>" + escape(category) + "</category>\n"
            "      <description><![CDATA[" + short_desc + "]]></description>\n"
            "      <content:encoded><![CDATA[" + cdata_body + "]]></content:encoded>\n"
            + media_block
            + "    </item>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" '
        'xmlns:media="http://search.yahoo.com/mrss/" '
        'xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        "    <title>АртСтудия Gerkilop</title>\n"
        "    <link>" + site + "/</link>\n"
        '    <atom:link href="' + site + '/rss.xml" rel="self" type="application/rss+xml" />\n'
        "    <description>PDF-коллекции для печати, отдыха и творчества</description>\n"
        "    <language>ru</language>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )
    Path(out_path).write_text(xml, encoding="utf-8")
    from email.utils import parsedate_to_datetime as _gk_pdt
    import re as _gk_re_rss
    def _gk_rss_ts(el):
        m = _gk_re_rss.search(r'<pubDate>(.*?)</pubDate>', str(el))
        if not m:
            return 0.0
        s = m.group(1).strip()
        try:
            dt = _gk_pdt(s)
            is_midnight = (dt.hour == 0 and dt.minute == 0 and dt.second == 0)
            return (1 if is_midnight else 0, dt.timestamp())
        except Exception:
            return (0, 0.0)
    items.sort(key=_gk_rss_ts, reverse=True)
    _gk_xml_txt = Path(out_path).read_text(encoding='utf-8')
    _gk_found = _gk_re_rss.findall(r'    <item>.*?</item>', _gk_xml_txt, _gk_re_rss.S)
    if len(_gk_found) == len(items):
        _gk_head = _gk_xml_txt[:_gk_xml_txt.index('    <item>')]
        _gk_tail = _gk_xml_txt[_gk_xml_txt.rindex('</item>') + len('</item>'):]
        Path(out_path).write_text(_gk_head + '\n'.join(items) + _gk_tail, encoding='utf-8')
    print("RSS OK:", out_path, "items=", len(items))

if __name__ == "__main__":
    try:
        generate_rss_feed()
    except Exception as _err:
        print("RSS warning:", _err)

# === GK_FAQ_HELPERS_START ===


# === GK_FAQ_HELPERS_END ===
