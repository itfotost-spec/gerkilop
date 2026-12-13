import optimize_images
optimize_images.optimize_all()

import os, csv, json, urllib.request, io, ssl

CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSA3hA_lbmdANWQKuumEJKpm8oI9EQfKQ6aZDCSKTdPy-EuTob_jofP3tqkyrS6JB1xRoD-fweE5R_m/pub?gid=1&single=true&output=csv"

def fetch_csv(url):
    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
        return resp.read().decode("utf-8-sig")

print("Скачиваем свежие товары из Google Таблицы...")
raw_csv = fetch_csv(CSV_URL)
reader = csv.DictReader(io.StringIO(raw_csv))

topic_names = {"city": "Города", "nature": "Море и пейзажи", "flowers": "Цветы", "animals": "Животные", "kids": "Сказка и техника"}
color_names = {"warm": "Теплая гамма", "pastel": "Пастель", "cool": "Холодная гамма", "bright": "Яркие цвета"}

products = []
for row in reader:
    title = (row.get("title") or "").strip()
    slug = (row.get("slug") or "").strip()
    if not title or not slug:
        continue

    price_str = "".join(c for c in str(row.get("price") or "290") if c.isdigit())
    price = int(price_str) if price_str else 290

    aud_raw = (row.get("audience") or "").replace(",", " ").split()
    audience = [a.strip() for a in aud_raw if a.strip()]

    top_raw = (row.get("topic") or "").replace(",", " ").split()
    topic = top_raw[0].strip() if top_raw else "nature"

    color = (row.get("color") or "warm").strip()
    badge = (row.get("badge") or "PDF А4/А3").strip()
    difficulty = (row.get("difficulty") or "Средняя").strip()
    pages = (row.get("pages") or "PDF А4/А3").strip()
    short_desc = (row.get("short_desc") or "").strip()
    full_desc = (row.get("full_desc") or short_desc).strip()
    buy_url = (row.get("buy_url") or "bonus.html").strip()

    labels = ["Готовый результат", "Лист 1: Контур с номерами", "Лист 2: Палитра оттенков", "В рамке в интерьере"]
    gallery = []
    for idx_i, col_name in enumerate(["img_1", "img_2", "img_3", "img_4"]):
        val = (row.get(col_name) or "").strip()
        if val:
            gallery.append({"img": val, "label": labels[idx_i]})

    if not gallery:
        gallery.append({"img": "https://placehold.co/600x750/f3ebe1/5c4d3c?text=Gerkilop", "label": "Готовый результат"})

    main_img = gallery[0]["img"]
    tags_text = f"{topic_names.get(topic, 'Картина')} • {color_names.get(color, 'PDF')}"

    products.append({
        "slug": slug,
        "title": title,
        "price": price,
        "badge": badge,
        "audience": audience,
        "topic": topic,
        "color": color,
        "tags_text": tags_text,
        "difficulty": difficulty,
        "pages": pages,
        "short_desc": short_desc,
        "full_desc": full_desc,
        "img": main_img,
        "fallback": "https://placehold.co/600x750/f3ebe1/5c4d3c?text=Gerkilop",
        "gallery": gallery,
        "buy_url": buy_url
    })

with open("products.js", "w", encoding="utf-8") as f:
    f.write("window.GERKILOP_PRODUCTS = " + json.dumps(products, ensure_ascii=False, indent=2) + ";\n")

os.makedirs("products", exist_ok=True)
sitemap_urls = [
    "https://gerkilop.ru/test/index.html",
    "https://gerkilop.ru/test/catalog.html",
    "https://gerkilop.ru/test/articles.html",
    "https://gerkilop.ru/test/bonus.html"
]

for p in products:
    gallery = p["gallery"]
    first_raw = gallery[0]["img"]
    first_src = first_raw if first_raw.startswith("http") else "../" + first_raw

    # Показываем миниатюры ТОЛЬКО если заполнено 2 и более фото
    thumbs_block = ""
    if len(gallery) > 1:
        btns = []
        for i, g in enumerate(gallery):
            r_img = g["img"]
            s = r_img if r_img.startswith("http") else "../" + r_img
            act = " active" if i == 0 else ""
            btns.append(
                f'<button type="button" class="thumb-btn{act}" data-src="{s}" data-lbl="{g['label']}">'
                f'<img src="{s}" onerror="this.src=\'{p['fallback']}\'" alt="{g['label']}">'
                f'<span>{g['label']}</span></button>'
            )
        thumbs_block = f'<div class="thumbs-grid">{"".join(btns)}</div>'

    schema = json.dumps({
        "@context": "https://schema.org/",
        "@type": "Product",
        "name": f"Картина по номерам PDF «{p['title']}»",
        "description": p["full_desc"],
        "brand": {"@type": "Brand", "name": "АртСтудия Gerkilop"},
        "offers": {
            "@type": "Offer",
            "priceCurrency": "RUB",
            "price": str(p["price"]),
            "availability": "https://schema.org/InStock"
        }
    }, ensure_ascii=False)

    buy_href = p["buy_url"] if p["buy_url"].startswith("http") else "../" + p["buy_url"]

    prod_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{p['title']} — картина по номерам PDF для печати | АртСтудия Gerkilop</title>
  <meta name="description" content="{p['short_desc']} Скачать PDF-набор для печати на А4 и А3 в АртСтудии Gerkilop.">
  <link rel="icon" type="image/png" href="../assets/favicon.png?v=3">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:wght@600&display=swap" rel="stylesheet">
  <script type="application/ld+json">{schema}</script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: #FAF8F5; color: #2C2623; font-family: 'Inter', sans-serif; line-height: 1.6; }}
    .nav {{ max-width: 1120px; margin: 0 auto; padding: 20px; display: flex; justify-content: space-between; align-items: center; }}
    .nav a {{ color: #2C2623; text-decoration: none; font-size: 14px; font-weight: 500; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; padding: 16px 20px 80px; display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 36px; align-items: start; }}
    @media (max-width: 820px) {{ .wrap {{ grid-template-columns: 1fr; gap: 22px; }} }}
    .gallery-col {{ display: flex; flex-direction: column; gap: 12px; }}
    .main-photo {{ position: relative; background: #fff; border-radius: 24px; overflow: hidden; border: 1px solid #EAE3D9; aspect-ratio: 4/5; cursor: zoom-in; }}
    .main-photo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .photo-caption {{ position: absolute; bottom: 14px; left: 14px; background: rgba(255,255,255,0.94); padding: 6px 14px; border-radius: 99px; font-size: 12px; font-weight: 600; color: #2C2623; }}
    .zoom-hint {{ position: absolute; top: 14px; right: 14px; background: rgba(44,38,35,0.75); color: #fff; padding: 5px 11px; border-radius: 99px; font-size: 11px; }}
    .thumbs-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
    .thumb-btn {{ background: #fff; border: 2px solid #EAE3D9; border-radius: 14px; padding: 4px; cursor: pointer; text-align: center; overflow: hidden; }}
    .thumb-btn.active {{ border-color: #C46D4D; }}
    .thumb-btn img {{ width: 100%; aspect-ratio: 4/5; object-fit: cover; border-radius: 10px; display: block; margin-bottom: 4px; }}
    .thumb-btn span {{ display: block; font-size: 10px; color: #66605B; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .info {{ background: #fff; border-radius: 24px; padding: 30px; border: 1px solid #EAE3D9; }}
    .tag {{ display: inline-block; background: #F4EFE8; color: #8C7A6B; font-size: 12px; font-weight: 600; padding: 5px 12px; border-radius: 99px; margin-bottom: 12px; }}
    h1 {{ font-family: 'Playfair Display', serif; font-size: clamp(26px, 4vw, 36px); line-height: 1.2; margin-bottom: 12px; }}
    .price {{ font-size: 28px; font-weight: 700; color: #C46D4D; margin-bottom: 16px; }}
    .desc {{ color: #57504B; font-size: 15px; margin-bottom: 20px; }}
    .specs {{ list-style: none; border-top: 1px solid #EFE9E0; padding-top: 14px; margin-bottom: 22px; display: flex; flex-direction: column; gap: 8px; font-size: 13px; }}
    .specs li {{ display: flex; justify-content: space-between; }}
    .specs span {{ color: #8C7A6B; }}
    .btns {{ display: flex; flex-direction: column; gap: 10px; }}
    .buy {{ display: block; text-align: center; background: #C46D4D; color: #fff; padding: 15px 24px; border-radius: 14px; font-size: 16px; font-weight: 600; text-decoration: none; }}
    .back {{ display: block; text-align: center; background: #FAF8F5; color: #2C2623; border: 1px solid #DFD7CD; padding: 13px 24px; border-radius: 14px; font-size: 14px; text-decoration: none; }}
    .lightbox {{ display: none; position: fixed; inset: 0; background: rgba(25,22,20,0.88); z-index: 9999; align-items: center; justify-content: center; padding: 20px; cursor: zoom-out; }}
    .lightbox.open {{ display: flex; }}
    .lightbox img {{ max-width: 92vw; max-height: 90vh; border-radius: 16px; }}
  </style>
</head>
<body>
  <nav class="nav">
    <a href="../index.html"><strong>АртСтудия Gerkilop</strong></a>
    <a href="../catalog.html">← Вернуться в каталог</a>
  </nav>
  <main class="wrap">
    <div class="gallery-col">
      <div class="main-photo" id="main-photo-box">
        <span class="zoom-hint">Нажмите, чтобы приблизить</span>
        <img id="main-img" src="{first_src}" onerror="this.src='{p['fallback']}'" alt="{p['title']}">
        <span class="photo-caption" id="main-caption">{gallery[0]['label']}</span>
      </div>
      {thumbs_block}
    </div>
    <div class="info">
      <span class="tag">{p['tags_text']}</span>
      <h1>{p['title']}</h1>
      <div class="price">{p['price']} ₽</div>
      <p class="desc">{p['full_desc']}</p>
      <ul class="specs">
        <li><span>Набор:</span><strong>{p['badge']}</strong></li>
        <li><span>Сложность:</span><strong>{p['difficulty']}</strong></li>
        <li><span>Состав файла:</span><strong>{p['pages']}</strong></li>
        <li><span>Доставка:</span><strong>Мгновенно на Email (PDF)</strong></li>
      </ul>
      <div class="btns">
        <a href="{buy_href}" class="buy">Купить и скачать PDF</a>
        <a href="../catalog.html" class="back">Смотреть другие сюжеты</a>
      </div>
    </div>
  </main>
  <div class="lightbox" id="lightbox"><img id="lightbox-img" src="" alt=""></div>
  <script>
    const mainImg = document.getElementById('main-img');
    const mainCap = document.getElementById('main-caption');
    const thumbBtns = document.querySelectorAll('.thumb-btn');
    const lightbox = document.getElementById('lightbox');
    const lightboxImg = document.getElementById('lightbox-img');
    thumbBtns.forEach(btn => btn.addEventListener('click', () => {{
      thumbBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      mainImg.src = btn.dataset.src;
      mainCap.textContent = btn.dataset.lbl;
    }}));
    document.getElementById('main-photo-box').addEventListener('click', () => {{
      lightboxImg.src = mainImg.src;
      lightbox.classList.add('open');
    }});
    lightbox.addEventListener('click', () => lightbox.classList.remove('open'));
  </script>
</body>
</html>
"""
    with open(f"products/{p['slug']}.html", "w", encoding="utf-8") as f:
        f.write(prod_html)
    sitemap_urls.append(f"https://gerkilop.ru/test/products/{p['slug']}.html")

sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
    "\n".join(f"  <url><loc>{u}</loc></url>" for u in sitemap_urls) + "\n</urlset>\n"

with open("sitemap.xml", "w", encoding="utf-8") as f:
    f.write(sitemap_xml)

print(f"ГОТОВО: загружено {len(products)} товаров из Google Таблицы, страницы и sitemap.xml обновлены!")
