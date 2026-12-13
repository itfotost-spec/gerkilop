import os, re, csv, json, urllib.request

PRODUCTS_CSV = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSA3hA_lbmdANWQKuumEJKpm8oI9EQfKQ6aZDCSKTdPy-EuTob_jofP3tqkyrS6JB1xRoD-fweE5R_m/pub?gid=1&single=true&output=csv"
ARTICLES_CSV = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSA3hA_lbmdANWQKuumEJKpm8oI9EQfKQ6aZDCSKTdPy-EuTob_jofP3tqkyrS6JB1xRoD-fweE5R_m/pub?gid=3&single=true&output=csv"

try:
    import optimize_images
    optimize_images.optimize_all()
except Exception as e:
    print("Note optimizer:", e)

def fetch_csv(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        lines = r.read().decode("utf-8-sig").splitlines()
    return list(csv.DictReader(lines))

def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

print("1. Загружаем товары и статьи из Google Таблицы...")
raw_products = fetch_csv(PRODUCTS_CSV)
products = []
for row in raw_products:
    slug = (row.get("slug") or "").strip()
    title = (row.get("title") or "").strip()
    if not slug or not title:
        continue
    imgs = [(row.get(f"img_{i}") or "").strip() for i in range(1, 5)]
    imgs = [x for x in imgs if x]
    if not imgs:
        imgs = ["assets/images/streets.webp"]
    aud = " ".join([x.strip() for x in (row.get("audience") or "").split(",") if x.strip()])
    top = " ".join([x.strip() for x in (row.get("topic") or "").split(",") if x.strip()])
    col = " ".join([x.strip() for x in (row.get("color") or "").split(",") if x.strip()])
    price_clean = re.sub(r"[^0-9]", "", row.get("price") or "290") or "290"
    products.append({
        "slug": slug,
        "title": title,
        "price": price_clean,
        "badge": (row.get("badge") or "PDF А4/А3").strip(),
        "audience": aud,
        "topic": top,
        "color": col,
        "difficulty": (row.get("difficulty") or "Средняя").strip(),
        "pages": (row.get("pages") or "PDF А4/А3").strip(),
        "short_desc": (row.get("short_desc") or "").strip(),
        "full_desc": (row.get("full_desc") or "").strip(),
        "images": imgs,
        "buy_url": (row.get("buy_url") or "bonus.html").strip()
    })

with open("products.js", "w", encoding="utf-8") as f:
    f.write("window.GK_PRODUCTS = " + json.dumps(products, ensure_ascii=False, indent=2) + ";\n")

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

os.makedirs("products", exist_ok=True)
prod_map = {p["slug"]: p for p in products}

for p in products:
    p_head = fix_rel_paths(head_base).replace("<title>", f"<title>{esc(p['title'])} — ")
    p_header = fix_rel_paths(header_base)
    p_footer = fix_rel_paths(footer_base)
    main_img = p["images"][0] if p["images"][0].startswith("http") else "../" + p["images"][0]
    thumbs_html = ""
    if len(p["images"]) > 1:
        thumbs = []
        for idx_i, im in enumerate(p["images"]):
            src_u = im if im.startswith("http") else "../" + im
            act = " active" if idx_i == 0 else ""
            thumbs.append(f'<img src="{esc(src_u)}" class="gk-thumb-btn{act}" onclick="setMainImg(this, \'{esc(src_u)}\')" alt="Лист {idx_i+1}">')
        thumbs_html = '<div class="gk-thumbs">' + "".join(thumbs) + '</div>'
    buy_link = p["buy_url"] if p["buy_url"].startswith(("http", "#")) else "../" + p["buy_url"]
    schema = json.dumps({
        "@context": "https://schema.org/",
        "@type": "Product",
        "name": p["title"],
        "description": p["full_desc"] or p["short_desc"],
        "image": main_img,
        "offers": {"@type": "Offer", "priceCurrency": "RUB", "price": p["price"], "availability": "https://schema.org/InStock"}
    }, ensure_ascii=False)
    page_html = f"""{p_head}
<script type="application/ld+json">{schema}</script>
<style>
  .gk-p-wrap {{ max-width: 1120px; margin: 120px auto 80px; padding: 0 20px; }}
  .gk-p-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 40px; align-items: start; }}
  @media(max-width: 768px) {{ .gk-p-grid {{ grid-template-columns: 1fr; gap: 24px; }} .gk-p-wrap {{ margin-top: 96px; }} }}
  .gk-main-box {{ background: #fff; border-radius: 22px; overflow: hidden; border: 1px solid rgba(0,0,0,0.08); cursor: zoom-in; }}
  .gk-main-box img {{ width: 100%; display: block; aspect-ratio: 4/5; object-fit: cover; }}
  .gk-thumbs {{ display: flex; gap: 10px; margin-top: 12px; flex-wrap: wrap; }}
  .gk-thumb-btn {{ width: 72px; height: 90px; object-fit: cover; border-radius: 12px; cursor: pointer; border: 2px solid transparent; opacity: 0.7; }}
  .gk-thumb-btn.active {{ border-color: #2c4a3e; opacity: 1; }}
  .gk-p-info h1 {{ font-size: clamp(26px, 3.5vw, 38px); margin: 10px 0 14px; color: #23201E; }}
  .gk-p-badge {{ display: inline-block; background: #e8efe9; color: #2c4a3e; padding: 5px 12px; border-radius: 99px; font-size: 13px; font-weight: 600; }}
  .gk-p-price {{ font-size: 28px; font-weight: 700; color: #2c4a3e; margin: 18px 0; }}
  .gk-p-meta {{ background: #fff; border-radius: 16px; padding: 16px 20px; margin: 20px 0; border: 1px solid rgba(0,0,0,0.07); font-size: 14px; line-height: 1.7; }}
  .gk-p-buy {{ display: inline-block; background: #2c4a3e; color: #fff !important; text-decoration: none; padding: 14px 32px; border-radius: 50px; font-weight: 700; font-size: 16px; }}
  .gk-modal {{ display:none; position:fixed; inset:0; background:rgba(0,0,0,0.85); z-index:9999; align-items:center; justify-content:center; padding:20px; }}
  .gk-modal img {{ max-width:95%; max-height:92vh; border-radius:12px; }}
</style>
{p_header}
<main class="gk-p-wrap">
  <p style="margin-bottom:18px;"><a href="../catalog.html" style="color:#626d64;text-decoration:none;">← Вернуться в каталог</a></p>
  <div class="gk-p-grid">
    <div>
      <div class="gk-main-box" onclick="openZoom()"><img id="gk-main-img" src="{esc(main_img)}" alt="{esc(p['title'])}"></div>
      {thumbs_html}
    </div>
    <div class="gk-p-info">
      <span class="gk-p-badge">{esc(p['badge'])}</span>
      <h1>{esc(p['title'])}</h1>
      <p style="font-size:16px;line-height:1.6;color:#4a524c;">{esc(p['full_desc'] or p['short_desc'])}</p>
      <div class="gk-p-price">{esc(p['price'])} ₽ <span style="font-size:14px;font-weight:400;color:#626d64;">• Цифровой PDF</span></div>
      <a href="{esc(buy_link)}" class="gk-p-buy">Купить и скачать PDF</a>
      <div class="gk-p-meta">
        <div><strong>Сложность:</strong> {esc(p['difficulty'])}</div>
        <div><strong>Состав файла:</strong> {esc(p['pages'])}</div>
        <div><strong>Формат печати:</strong> А4 (подходит для любого домашнего принтера)</div>
        <div><strong>Доставка:</strong> Мгновенно на email сразу после оплаты</div>
      </div>
    </div>
  </div>
</main>
<div class="gk-modal" id="gk-zoom" onclick="this.style.display='none'"><img id="gk-zoom-img" src=""></div>
<script>
function setMainImg(el, src) {{
  document.getElementById('gk-main-img').src = src;
  document.querySelectorAll('.gk-thumb-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
}}
function openZoom() {{
  document.getElementById('gk-zoom-img').src = document.getElementById('gk-main-img').src;
  document.getElementById('gk-zoom').style.display = 'flex';
}}
</script>
{p_footer}"""
    with open(f"products/{p['slug']}.html", "w", encoding="utf-8") as f:
        f.write(page_html)

cat_head = head_base.replace("<title>", "<title>Каталог картин по номерам PDF — ")
cat_html = f"""{cat_head}
<style>
  .gk-cat-wrap {{ max-width: 1180px; margin: 120px auto 80px; padding: 0 20px; }}
  @media(max-width:768px) {{ .gk-cat-wrap {{ margin-top: 96px; }} }}
  .gk-search-row {{ display: flex; gap: 10px; max-width: 640px; margin: 0 auto 20px; }}
  .gk-search-inp {{ flex: 1; padding: 12px 18px; border-radius: 50px; border: 1px solid rgba(0,0,0,0.15); font-size: 15px; background: #fff; }}
  .gk-mob-toggle {{ display: none; width: 100%; padding: 12px 18px; border-radius: 14px; border: 1px solid rgba(0,0,0,0.12); background: #fff; font-weight: 600; justify-content: space-between; align-items: center; margin-bottom: 12px; cursor: pointer; }}
  .gk-filters-box {{ background: #fff; border-radius: 20px; padding: 20px; border: 1px solid rgba(0,0,0,0.07); margin-bottom: 24px; display: flex; flex-direction: column; gap: 12px; }}
  @media(max-width:768px) {{
    .gk-mob-toggle {{ display: flex; }}
    .gk-filters-box {{ display: none; }}
    .gk-filters-box.open {{ display: flex; }}
  }}
  .gk-frow {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
  .gk-pill {{ border: 1px solid rgba(0,0,0,0.14); background: #f8faf8; padding: 6px 14px; border-radius: 99px; font-size: 13px; cursor: pointer; }}
  .gk-pill.active {{ background: #2c4a3e; color: #fff; border-color: #2c4a3e; }}
  .gk-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 24px; }}
  .gk-card {{ background: #fff; border-radius: 20px; overflow: hidden; border: 1px solid rgba(0,0,0,0.07); display: flex; flex-direction: column; }}
  .gk-card-img {{ position: relative; aspect-ratio: 4/5; background: #f2f5f1; }}
  .gk-card-img img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .gk-card-badge {{ position: absolute; top: 12px; left: 12px; background: rgba(255,255,255,0.92); padding: 4px 10px; border-radius: 99px; font-size: 11px; font-weight: 700; color: #2c4a3e; }}
  .gk-card-body {{ padding: 18px; display: flex; flex-direction: column; flex-grow: 1; }}
  .gk-card-body h3 {{ margin: 0 0 8px; font-size: 18px; }}
  .gk-card-body p {{ margin: 0 0 16px; font-size: 13px; color: #626d64; flex-grow: 1; }}
  .gk-card-foot {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; padding-top: 12px; border-top: 1px solid rgba(0,0,0,0.06); }}
  .gk-btn-more {{ border: 1px solid #2c4a3e; color: #2c4a3e !important; text-decoration: none; padding: 7px 12px; border-radius: 50px; font-size: 12px; font-weight: 600; }}
  .gk-btn-buy {{ background: #2c4a3e; color: #fff !important; text-decoration: none; padding: 8px 14px; border-radius: 50px; font-size: 12px; font-weight: 600; }}
  .gk-load-more-wrap {{ text-align: center; margin-top: 36px; }}
  .gk-load-btn {{ background: #fff; border: 2px solid #2c4a3e; color: #2c4a3e; padding: 12px 28px; border-radius: 50px; font-weight: 700; font-size: 15px; cursor: pointer; }}
</style>
{header_base}
<main class="gk-cat-wrap">
  <div style="text-align:center;max-width:680px;margin:0 auto 28px;">
    <h1 id="cat-h1" style="font-size:clamp(28px,4vw,40px);color:#2c4a3e;margin-bottom:10px;">Каталог картин по номерам PDF</h1>
    <p style="color:#626d64;">Скачайте готовый макет и печатайте дома на А4. Новые наборы добавляются каждую неделю.</p>
  </div>
  <div class="gk-search-row">
    <input type="text" id="gk-search" class="gk-search-inp" placeholder="Поиск по названию или сюжету (кот, космос, цветы...)">
  </div>
  <button class="gk-mob-toggle" onclick="document.getElementById('gk-fbox').classList.toggle('open')">
    <span>Фильтры и подборки</span><span>▾</span>
  </button>
  <div class="gk-filters-box" id="gk-fbox">
    <div class="gk-frow"><strong style="font-size:13px;min-width:85px;">Подборка:</strong>
      <button class="gk-pill active" data-g="audience" data-v="all" data-t="Каталог картин по номерам PDF">Все</button>
      <button class="gk-pill" data-g="audience" data-v="antistress" data-t="Картины Антистресс PDF">Антистресс</button>
      <button class="gk-pill" data-g="audience" data-v="girls" data-t="Картины для девочек PDF">Для девочек</button>
      <button class="gk-pill" data-g="audience" data-v="boys" data-t="Картины для мальчиков PDF">Для мальчиков</button>
      <button class="gk-pill" data-g="audience" data-v="interior" data-t="Интерьерные картины PDF">В интерьер</button>
    </div>
    <div class="gk-frow"><strong style="font-size:13px;min-width:85px;">Сюжет:</strong>
      <button class="gk-pill active" data-g="topic" data-v="all">Любой</button>
      <button class="gk-pill" data-g="topic" data-v="city">Города</button>
      <button class="gk-pill" data-g="topic" data-v="nature">Природа и море</button>
      <button class="gk-pill" data-g="topic" data-v="flowers">Цветы</button>
      <button class="gk-pill" data-g="topic" data-v="animals">Животные</button>
      <button class="gk-pill" data-g="topic" data-v="kids">Сказка и космос</button>
    </div>
    <div class="gk-frow"><strong style="font-size:13px;min-width:85px;">Палитра:</strong>
      <button class="gk-pill active" data-g="color" data-v="all">Все цвета</button>
      <button class="gk-pill" data-g="color" data-v="warm">Теплые</button>
      <button class="gk-pill" data-g="color" data-v="pastel">Пастельные</button>
      <button class="gk-pill" data-g="color" data-v="cool">Морские</button>
      <button class="gk-pill" data-g="color" data-v="bright">Яркие</button>
    </div>
  </div>
  <div style="display:flex;justify-content:space-between;margin-bottom:16px;font-size:14px;color:#626d64;">
    <span>Найдено наборов: <strong id="gk-total">0</strong></span>
    <button id="gk-reset" style="display:none;background:none;border:none;text-decoration:underline;cursor:pointer;color:#2c4a3e;">Сбросить фильтры</button>
  </div>
  <div class="gk-grid" id="gk-grid"></div>
  <div class="gk-load-more-wrap" id="gk-more-wrap" style="display:none;">
    <button class="gk-load-btn" id="gk-more-btn">Показать ещё</button>
  </div>
</main>
<script src="products.js"></script>
<script>
const ITEMS_PER_PAGE = 12;
let visibleLimit = ITEMS_PER_PAGE;
const st = {{ audience: 'all', topic: 'all', color: 'all', q: '' }};
const grid = document.getElementById('gk-grid');
const moreWrap = document.getElementById('gk-more-wrap');
const moreBtn = document.getElementById('gk-more-btn');

function renderCatalog() {{
  const filtered = (window.GK_PRODUCTS || []).filter(p => {{
    const okA = st.audience === 'all' || (p.audience || '').includes(st.audience);
    const okT = st.topic === 'all' || (p.topic || '').includes(st.topic);
    const okC = st.color === 'all' || (p.color || '').includes(st.color);
    const q = st.q.toLowerCase();
    const okQ = !q || (p.title + ' ' + p.short_desc + ' ' + p.badge).toLowerCase().includes(q);
    return okA && okT && okC && okQ;
  }});
  document.getElementById('gk-total').textContent = filtered.length;
  const slice = filtered.slice(0, visibleLimit);
  grid.innerHTML = slice.map(p => `
    <article class="gk-card">
      <a href="products/${{p.slug}}.html" class="gk-card-img">
        <span class="gk-card-badge">${{p.badge}}</span>
        <img src="${{p.images[0]}}" alt="${{p.title}}" loading="lazy">
      </a>
      <div class="gk-card-body">
        <h3><a href="products/${{p.slug}}.html" style="text-decoration:none;color:inherit;">${{p.title}}</a></h3>
        <p>${{p.short_desc}}</p>
        <div class="gk-card-foot">
          <strong style="font-size:17px;color:#2c4a3e;">${{p.price}} ₽</strong>
          <div style="display:flex;gap:6px;">
            <a href="products/${{p.slug}}.html" class="gk-btn-more">Подробнее</a>
            <a href="${{p.buy_url}}" class="gk-btn-buy">Купить</a>
          </div>
        </div>
      </div>
    </article>
  `).join('');
  const rem = filtered.length - slice.length;
  if (rem > 0) {{
    moreWrap.style.display = 'block';
    moreBtn.textContent = `Показать ещё (осталось ${{rem}})`;
  }} else {{
    moreWrap.style.display = 'none';
  }}
  const isF = st.audience !== 'all' || st.topic !== 'all' || st.color !== 'all' || st.q !== '';
  document.getElementById('gk-reset').style.display = isF ? 'inline-block' : 'none';
}}

moreBtn.addEventListener('click', () => {{ visibleLimit += ITEMS_PER_PAGE; renderCatalog(); }});
document.getElementById('gk-search').addEventListener('input', e => {{ st.q = e.target.value.trim(); visibleLimit = ITEMS_PER_PAGE; renderCatalog(); }});
document.querySelectorAll('.gk-pill').forEach(b => b.addEventListener('click', () => {{
  const g = b.dataset.g;
  document.querySelectorAll(`.gk-pill[data-g="${{g}}"]`).forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  st[g] = b.dataset.v;
  if (g === 'audience' && b.dataset.t) document.getElementById('cat-h1').textContent = b.dataset.t;
  visibleLimit = ITEMS_PER_PAGE;
  renderCatalog();
}}));
document.getElementById('gk-reset').addEventListener('click', () => {{
  st.audience = st.topic = st.color = 'all'; st.q = '';
  document.getElementById('gk-search').value = '';
  document.getElementById('cat-h1').textContent = 'Каталог картин по номерам PDF';
  document.querySelectorAll('.gk-pill').forEach(x => x.classList.toggle('active', x.dataset.v === 'all'));
  visibleLimit = ITEMS_PER_PAGE;
  renderCatalog();
}});
renderCatalog();
</script>
{footer_base}"""
with open("catalog.html", "w", encoding="utf-8") as f:
    f.write(cat_html)

print("2. Загружаем статьи из Google Таблицы...")
raw_articles = fetch_csv(ARTICLES_CSV)
articles = []
for row in raw_articles:
    slug = (row.get("slug") or "").strip()
    title = (row.get("title") or "").strip()
    if not slug or not title:
        continue
    rel_slugs = [x.strip() for x in (row.get("related_slug") or "").split(",") if x.strip()]
    articles.append({
        "slug": slug,
        "title": title,
        "category": (row.get("category") or "Советы").strip(),
        "read_time": (row.get("read_time") or "4 мин").strip(),
        "cover_img": (row.get("cover_img") or "assets/images/paint.webp").strip(),
        "short_desc": (row.get("short_desc") or "").strip(),
        "content": (row.get("content") or "").strip(),
        "related_slugs": rel_slugs
    })

def render_article_body(text):
    out = []
    in_list = False
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if s.startswith("## "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h2>{esc(s[3:])}</h2>")
        elif s.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{esc(s[2:])}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{esc(s)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)

os.makedirs("articles", exist_ok=True)
for a in articles:
    a_head = fix_rel_paths(head_base).replace("<title>", f"<title>{esc(a['title'])} — ")
    a_header = fix_rel_paths(header_base)
    a_footer = fix_rel_paths(footer_base)
    cov = a["cover_img"] if a["cover_img"].startswith("http") else "../" + a["cover_img"]
    body_html = render_article_body(a["content"])
    rel_cards = ""
    matched_prods = [prod_map[s] for s in a["related_slugs"] if s in prod_map]
    if matched_prods:
        cards_list = []
        for mp in matched_prods:
            m_img = mp["images"][0] if mp["images"][0].startswith("http") else "../" + mp["images"][0]
            card_item = (
                '<div style="background:#fff;border-radius:16px;overflow:hidden;border:1px solid rgba(0,0,0,0.08);display:flex;flex-direction:column;">'
                f'<img src="{esc(m_img)}" alt="{esc(mp["title"])}" style="width:100%;aspect-ratio:4/5;object-fit:cover;">'
                '<div style="padding:14px;display:flex;flex-direction:column;flex:1;">'
                f'<strong style="font-size:16px;margin-bottom:6px;">{esc(mp["title"])}</strong>'
                f'<span style="font-size:13px;color:#626d64;margin-bottom:12px;flex:1;">{esc(mp["short_desc"])}</span>'
                '<div style="display:flex;justify-content:space-between;align-items:center;">'
                f'<strong style="color:#2c4a3e;">{esc(mp["price"])} ₽</strong>'
                f'<a href="../products/{esc(mp["slug"])}.html" style="background:#2c4a3e;color:#fff;text-decoration:none;padding:7px 14px;border-radius:50px;font-size:12px;font-weight:600;">Смотреть набор</a>'
                '</div></div></div>'
            )
            cards_list.append(card_item)
        rel_cards = (
            '<section style="margin-top:48px;padding-top:32px;border-top:1px solid rgba(0,0,0,0.1);">'
            '<h3 style="font-size:22px;color:#2c4a3e;margin-bottom:18px;">Подходящие наборы для раскрашивания</h3>'
            '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:20px;">'
            + "".join(cards_list)
            + '</div></section>'
        )

    art_page = f"""{a_head}
<style>
  .gk-art-wrap {{ max-width: 820px; margin: 120px auto 80px; padding: 0 20px; }}
  @media(max-width:768px) {{ .gk-art-wrap {{ margin-top: 96px; }} }}
  .gk-art-meta {{ display: flex; gap: 12px; align-items: center; font-size: 13px; color: #626d64; margin-bottom: 12px; }}
  .gk-art-cat {{ background: #e8efe9; color: #2c4a3e; padding: 4px 12px; border-radius: 99px; font-weight: 600; }}
  .gk-art-wrap h1 {{ font-size: clamp(26px, 4vw, 38px); color: #23201E; line-height: 1.25; margin-bottom: 20px; }}
  .gk-art-cover {{ width: 100%; max-height: 440px; object-fit: cover; border-radius: 22px; margin-bottom: 28px; }}
  .gk-art-body {{ font-size: 17px; line-height: 1.75; color: #2b332d; }}
  .gk-art-body h2 {{ font-size: 23px; color: #2c4a3e; margin: 28px 0 12px; }}
  .gk-art-body p {{ margin-bottom: 16px; }}
  .gk-art-body ul {{ margin: 0 0 20px 22px; }}
  .gk-art-body li {{ margin-bottom: 8px; }}
</style>
{a_header}
<article class="gk-art-wrap">
  <p style="margin-bottom:18px;"><a href="../articles.html" style="color:#626d64;text-decoration:none;">← Все статьи блога</a></p>
  <div class="gk-art-meta"><span class="gk-art-cat">{esc(a['category'])}</span><span>Время чтения: {esc(a['read_time'])}</span></div>
  <h1>{esc(a['title'])}</h1>
  <img src="{esc(cov)}" alt="{esc(a['title'])}" class="gk-art-cover">
  <div class="gk-art-body">{body_html}</div>
  {rel_cards}
</article>
{a_footer}"""
    with open(f"articles/{a['slug']}.html", "w", encoding="utf-8") as f:
        f.write(art_page)

with open("articles_data.js", "w", encoding="utf-8") as f:
    f.write("window.GK_ARTICLES = " + json.dumps(articles, ensure_ascii=False, indent=2) + ";\n")

art_list_head = head_base.replace("<title>", "<title>Статьи и советы по рисованию — ")
art_list_html = f"""{art_list_head}
<style>
  .gk-blog-wrap {{ max-width: 1140px; margin: 120px auto 80px; padding: 0 20px; }}
  @media(max-width:768px) {{ .gk-blog-wrap {{ margin-top: 96px; }} }}
  .gk-blog-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 26px; }}
  .gk-bcard {{ background: #fff; border-radius: 20px; overflow: hidden; border: 1px solid rgba(0,0,0,0.07); display: flex; flex-direction: column; }}
  .gk-bcard img {{ width: 100%; aspect-ratio: 16/10; object-fit: cover; display: block; }}
  .gk-bcard-body {{ padding: 20px; display: flex; flex-direction: column; flex: 1; }}
  .gk-bcard-meta {{ font-size: 12px; color: #626d64; margin-bottom: 8px; }}
  .gk-bcard-body h2 {{ font-size: 20px; margin: 0 0 10px; line-height: 1.35; }}
  .gk-bcard-body p {{ font-size: 14px; color: #626d64; line-height: 1.55; margin: 0 0 18px; flex: 1; }}
  .gk-bcard-link {{ color: #2c4a3e; font-weight: 700; text-decoration: none; font-size: 14px; }}
  .gk-load-more-wrap {{ text-align: center; margin-top: 36px; }}
  .gk-load-btn {{ background: #fff; border: 2px solid #2c4a3e; color: #2c4a3e; padding: 12px 28px; border-radius: 50px; font-weight: 700; font-size: 15px; cursor: pointer; }}
</style>
{header_base}
<main class="gk-blog-wrap">
  <div style="text-align:center;max-width:660px;margin:0 auto 36px;">
    <h1 style="font-size:clamp(28px,4vw,40px);color:#2c4a3e;margin-bottom:10px;">Журнал АртСтудии Gerkilop</h1>
    <p style="color:#626d64;">Полезные советы по печати, выбору красок, идеям для отдыха и творческим занятиям с детьми.</p>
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
const bGrid = document.getElementById('gk-blog-grid');
const aWrap = document.getElementById('gk-art-more-wrap');
const aBtn = document.getElementById('gk-art-more-btn');

function renderArticles() {{
  const all = window.GK_ARTICLES || [];
  const slice = all.slice(0, artLimit);
  bGrid.innerHTML = slice.map(a => `
    <article class="gk-bcard">
      <a href="articles/${{a.slug}}.html"><img src="${{a.cover_img}}" alt="${{a.title}}" loading="lazy"></a>
      <div class="gk-bcard-body">
        <div class="gk-bcard-meta">${{a.category}} • ${{a.read_time}}</div>
        <h2><a href="articles/${{a.slug}}.html" style="text-decoration:none;color:inherit;">${{a.title}}</a></h2>
        <p>${{a.short_desc}}</p>
        <a href="articles/${{a.slug}}.html" class="gk-bcard-link">Читать статью →</a>
      </div>
    </article>
  `).join('');
  const rem = all.length - slice.length;
  if (rem > 0) {{
    aWrap.style.display = 'block';
    aBtn.textContent = `Загрузить ещё статьи (осталось ${{rem}})`;
  }} else {{
    aWrap.style.display = 'none';
  }}
}}
aBtn.addEventListener('click', () => {{ artLimit += ART_PER_PAGE; renderArticles(); }});
renderArticles();
</script>
{footer_base}"""
with open("articles.html", "w", encoding="utf-8") as f:
    f.write(art_list_html)

base_url = "https://gerkilop.ru/test"
urls = [f"{base_url}/", f"{base_url}/catalog.html", f"{base_url}/articles.html", f"{base_url}/bonus.html"]
for p in products:
    urls.append(f"{base_url}/products/{p['slug']}.html")
for a in articles:
    urls.append(f"{base_url}/articles/{a['slug']}.html")

sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
for u in urls:
    sitemap += f"  <url><loc>{u}</loc></url>\n"
sitemap += "</urlset>\n"
with open("sitemap.xml", "w", encoding="utf-8") as f:
    f.write(sitemap)

print(f"ГОТОВО: загружено {len(products)} товаров и {len(articles)} статей из Google Таблицы!")
