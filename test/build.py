import os, json, re

with open("products.js", "r", encoding="utf-8") as f:
    raw = f.read()

m = re.search(r"window\.GERKILOP_PRODUCTS\s*=\s*(\[.*\]);", raw, flags=re.S)
products = json.loads(m.group(1))

for p in products:
    if "gallery" not in p:
        p["gallery"] = [
            {"img": p["img"], "fallback": p["fallback"], "label": "Готовый результат"},
            {"img": "", "fallback": "https://placehold.co/600x750/fcfbf9/8c7a6b?text=Контур+с+номерами+А4", "label": "Лист 1: Контур с номерами"},
            {"img": "", "fallback": "https://placehold.co/600x750/f4efe8/5c4d3c?text=Палитра+оттенков", "label": "Лист 2: Палитра и номера"},
            {"img": "", "fallback": "https://placehold.co/600x750/eee6dc/3d352e?text=Вид+в+интерьере", "label": "В рамке в интерьере"}
        ]
    if "whats_inside" not in p:
        p["whats_inside"] = [
            "Четкий векторный контур с крупными цифрами (форматы А4 и А3)",
            "Лист с палитрой цветов и номерами оттенков",
            "Цветной образец готовой картины для сверки",
            "Пошаговая мини-инструкция по раскрашиванию"
        ]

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
    gallery = p.get("gallery") or [{"img": p["img"], "fallback": p["fallback"], "label": "Готовый вид"}]
    thumbs_html = []
    first_src = ""
    first_fb = p["fallback"]

    for i, g in enumerate(gallery):
        raw_img = g.get("img", "")
        src = raw_img if raw_img.startswith("http") else ("../" + raw_img if raw_img else g.get("fallback", p["fallback"]))
        fb = g.get("fallback", p["fallback"])
        lbl = g.get("label", f"Фото {i+1}")
        if i == 0:
            first_src = src
            first_fb = fb
        active_cls = " active" if i == 0 else ""
        thumbs_html.append(
            f'<button type="button" class="thumb-btn{active_cls}" data-src="{src}" data-fb="{fb}" data-lbl="{lbl}">'
            f'<img src="{src}" onerror="this.src=\'{fb}\'" alt="{lbl}">'
            f'<span>{lbl}</span></button>'
        )

    inside_list = p.get("whats_inside") or ["Контур с номерами (А4 и А3)", "Таблица палитры оттенков", "Цветной образец"]
    inside_html = "".join(f"<li>✓ {item}</li>" for item in inside_list)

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

    prod_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{p['title']} — картина по номерам PDF для печати | АртСтудия Gerkilop</title>
  <meta name="description" content="{p['short_desc']} Посмотрите листы внутри PDF-набора и скачайте для печати на А4 и А3.">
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
    .photo-caption {{ position: absolute; bottom: 14px; left: 14px; background: rgba(255,255,255,0.94); padding: 6px 14px; border-radius: 99px; font-size: 12px; font-weight: 600; color: #2C2623; box-shadow: 0 4px 12px rgba(0,0,0,0.06); }}
    .zoom-hint {{ position: absolute; top: 14px; right: 14px; background: rgba(44,38,35,0.75); color: #fff; padding: 5px 11px; border-radius: 99px; font-size: 11px; }}
    .thumbs-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
    .thumb-btn {{ background: #fff; border: 2px solid #EAE3D9; border-radius: 14px; padding: 4px; cursor: pointer; text-align: center; transition: 0.15s; overflow: hidden; }}
    .thumb-btn.active {{ border-color: #C46D4D; }}
    .thumb-btn img {{ width: 100%; aspect-ratio: 4/5; object-fit: cover; border-radius: 10px; display: block; margin-bottom: 4px; }}
    .thumb-btn span {{ display: block; font-size: 10px; color: #66605B; line-height: 1.2; padding: 0 2px 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

    .info {{ background: #fff; border-radius: 24px; padding: 30px; border: 1px solid #EAE3D9; }}
    .tag {{ display: inline-block; background: #F4EFE8; color: #8C7A6B; font-size: 12px; font-weight: 600; padding: 5px 12px; border-radius: 99px; margin-bottom: 12px; }}
    h1 {{ font-family: 'Playfair Display', serif; font-size: clamp(26px, 4vw, 36px); line-height: 1.2; margin-bottom: 12px; }}
    .price {{ font-size: 28px; font-weight: 700; color: #C46D4D; margin-bottom: 16px; }}
    .desc {{ color: #57504B; font-size: 15px; margin-bottom: 20px; }}
    .inside-box {{ background: #FAF8F5; border: 1px solid #EFE9E0; border-radius: 16px; padding: 16px 18px; margin-bottom: 20px; }}
    .inside-box h3 {{ font-size: 14px; font-weight: 600; margin-bottom: 10px; color: #2C2623; }}
    .inside-list {{ list-style: none; display: flex; flex-direction: column; gap: 6px; font-size: 13px; color: #57504B; }}
    .specs {{ list-style: none; border-top: 1px solid #EFE9E0; padding-top: 14px; margin-bottom: 22px; display: flex; flex-direction: column; gap: 8px; font-size: 13px; }}
    .specs li {{ display: flex; justify-content: space-between; }}
    .specs span {{ color: #8C7A6B; }}
    .btns {{ display: flex; flex-direction: column; gap: 10px; }}
    .buy {{ display: block; text-align: center; background: #C46D4D; color: #fff; padding: 15px 24px; border-radius: 14px; font-size: 16px; font-weight: 600; text-decoration: none; }}
    .back {{ display: block; text-align: center; background: #FAF8F5; color: #2C2623; border: 1px solid #DFD7CD; padding: 13px 24px; border-radius: 14px; font-size: 14px; text-decoration: none; }}

    .lightbox {{ display: none; position: fixed; inset: 0; background: rgba(25,22,20,0.88); z-index: 9999; align-items: center; justify-content: center; padding: 20px; cursor: zoom-out; }}
    .lightbox.open {{ display: flex; }}
    .lightbox img {{ max-width: 92vw; max-height: 90vh; border-radius: 16px; box-shadow: 0 20px 60px rgba(0,0,0,0.5); }}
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
        <img id="main-img" src="{first_src}" onerror="this.src='{first_fb}'" alt="{p['title']} — обзор PDF">
        <span class="photo-caption" id="main-caption">{gallery[0].get('label', 'Готовый результат')}</span>
      </div>
      <div class="thumbs-grid">
        {''.join(thumbs_html)}
      </div>
    </div>

    <div class="info">
      <span class="tag">{p['tags_text']}</span>
      <h1>{p['title']}</h1>
      <div class="price">{p['price']} ₽</div>
      <p class="desc">{p['full_desc']}</p>
      <div class="inside-box">
        <h3>Что внутри PDF-файла (видно на фото слева):</h3>
        <ul class="inside-list">{inside_html}</ul>
      </div>
      <ul class="specs">
        <li><span>Количество цветов:</span><strong>{p['colors_count']}</strong></li>
        <li><span>Сложность:</span><strong>{p['difficulty']}</strong></li>
        <li><span>Формат листов:</span><strong>{p['pages']}</strong></li>
        <li><span>Доставка:</span><strong>Мгновенно на Email (PDF)</strong></li>
      </ul>
      <div class="btns">
        <a href="../{p['buy_url']}" class="buy">Купить и скачать PDF</a>
        <a href="../catalog.html" class="back">Смотреть другие сюжеты</a>
      </div>
    </div>
  </main>

  <div class="lightbox" id="lightbox">
    <img id="lightbox-img" src="" alt="Увеличенный лист">
  </div>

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
      mainImg.onerror = () => {{ mainImg.src = btn.dataset.fb; }};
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

print("OK: Gallery with zoom + build.py + updated product pages generated!")
