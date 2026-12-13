import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2
from sklearn.cluster import KMeans
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors

def register_font():
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Supplemental/DejaVuSans.ttf"
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont("RuFont", path))
                return "RuFont"
            except Exception:
                pass
    return "Helvetica"

def get_pil_font(size):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf"
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()

def build_kit(src_path, slug, title, n_colors=12):
    if not os.path.exists(src_path):
        print(f"Ошибка: файл {src_path} не найден!")
        sys.exit(1)

    os.makedirs("pdfs", exist_ok=True)
    os.makedirs("assets/images", exist_ok=True)
    os.makedirs("temp_kit", exist_ok=True)

    print(f"Обрабатываем '{title}' ({n_colors} цветов)...")
    pil_orig = Image.open(src_path).convert("RGB")
    # Приводим к пропорции 4:5 (1000x1250) аккуратной обрезкой по центру
    target_w, target_h = 1000, 1250
    w, h = pil_orig.size
    target_ratio = target_w / target_h
    curr_ratio = w / h
    if curr_ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        pil_crop = pil_orig.crop((left, 0, left + new_w, h))
    else:
        new_h = int(w / target_ratio)
        top = (h - new_h) // 2
        pil_crop = pil_orig.crop((0, top, w, top + new_h))
    pil_crop = pil_crop.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # 1. Сохраняем превью 1 (готовый результат)
    img1_path = f"assets/images/{slug}-1.jpg"
    pil_crop.save(img1_path, "JPEG", quality=85, optimize=True)

    # Сглаживаем мелкий шум для чистых контуров раскраски
    img_np = np.array(pil_crop)
    smooth = cv2.bilateralFilter(img_np, d=9, sigmaColor=65, sigmaSpace=65)
    smooth = cv2.medianBlur(smooth, 5)

    pixels = smooth.reshape(-1, 3).astype(np.float32)
    kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=5)
    labels = kmeans.fit_predict(pixels)
    centers = kmeans.cluster_centers_.astype(np.uint8)

    # Сортируем цвета от светлых к темным
    brightness = [0.299*c[0] + 0.587*c[1] + 0.114*c[2] for c in centers]
    order = np.argsort(brightness)[::-1]
    inv_order = np.zeros_like(order)
    for new_idx, old_idx in enumerate(order):
        inv_order[old_idx] = new_idx
    labels = inv_order[labels]
    centers = centers[order]

    label_map = labels.reshape(target_h, target_w).astype(np.int32)
    quantized_img = centers[label_map]
    quant_pil = Image.fromarray(quantized_img)

    # Находим границы областей
    diff_x = np.zeros_like(label_map, dtype=np.uint8)
    diff_y = np.zeros_like(label_map, dtype=np.uint8)
    diff_x[:, :-1] = (label_map[:, :-1] != label_map[:, 1:]).astype(np.uint8)
    diff_y[:-1, :] = (label_map[:-1, :] != label_map[1:, :]).astype(np.uint8)
    edges = np.clip(diff_x + diff_y, 0, 1) * 255

    # Рисуем контур с номерами на белом фоне
    contour_canvas = np.full((target_h, target_w, 3), 255, dtype=np.uint8)
    contour_canvas[edges > 0] = [145, 140, 135]
    contour_pil = Image.fromarray(contour_canvas)
    draw = ImageDraw.Draw(contour_pil)
    num_font = get_pil_font(15)

    for c_idx in range(n_colors):
        mask = (label_map == c_idx).astype(np.uint8)
        num_labels, stats_labels, stats, centroids = cv2.connectedComponentsWithStats(mask)
        for comp_id in range(1, num_labels):
            area = stats[comp_id, cv2.CC_STAT_AREA]
            if area < 380:
                continue
            comp_mask = (stats_labels == comp_id).astype(np.uint8)
            dist = cv2.distanceTransform(comp_mask, cv2.DIST_L2, 5)
            _, max_val, _, max_loc = cv2.minMaxLoc(dist)
            if max_val < 9:
                continue
            cx, cy = max_loc
            txt = str(c_idx + 1)
            bbox = draw.textbbox((0, 0), txt, font=num_font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((cx - tw // 2, cy - th // 2), txt, fill=(115, 110, 105), font=num_font)

    # 2. Сохраняем превью 2 (контур с номерами)
    img2_path = f"assets/images/{slug}-2.jpg"
    contour_pil.save(img2_path, "JPEG", quality=85, optimize=True)

    # 3. Создаем и сохраняем превью 3 (таблица палитры цветов)
    pal_img = Image.new("RGB", (target_w, target_h), (250, 248, 245))
    pdraw = ImageDraw.Draw(pal_img)
    title_f = get_pil_font(38)
    sub_f = get_pil_font(22)
    pdraw.text((80, 70), "Палитра оттенков", fill=(44, 38, 35), font=title_f)
    pdraw.text((80, 125), f"{title} • {n_colors} цветов", fill=(140, 122, 107), font=sub_f)

    cols = 3
    box_w, box_h = 260, 110
    start_x, start_y = 80, 200
    for idx, rgb in enumerate(centers):
        r_idx = idx // cols
        c_idx = idx % cols
        x0 = start_x + c_idx * (box_w + 30)
        y0 = start_y + r_idx * (box_h + 25)
        pdraw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=18, fill=(255, 255, 255), outline=(230, 224, 216), width=2)
        pdraw.ellipse([x0 + 18, y0 + 20, x0 + 88, y0 + 90], fill=tuple(int(v) for v in rgb), outline=(200, 195, 190), width=1)
        hex_code = "#{:02X}{:02X}{:02X}".format(rgb[0], rgb[1], rgb[2])
        pdraw.text((x0 + 105, y0 + 26), f"№ {idx + 1}", fill=(44, 38, 35), font=sub_f)
        pdraw.text((x0 + 105, y0 + 60), hex_code, fill=(130, 120, 112), font=get_pil_font(18))

    img3_path = f"assets/images/{slug}-3.jpg"
    pal_img.save(img3_path, "JPEG", quality=85, optimize=True)

    # 4. Создаем и сохраняем превью 4 (мокап в деревянной рамке на стене)
    wall = Image.new("RGB", (target_w, target_h), (235, 228, 219))
    wdraw = ImageDraw.Draw(wall)
    # Мягкая тень стены
    wdraw.rectangle([0, 980, target_w, target_h], fill=(224, 215, 204))
    fx0, fy0, fx1, fy1 = 190, 160, 810, 935
    wdraw.rounded_rectangle([fx0 + 14, fy0 + 18, fx1 + 14, fy1 + 18], radius=14, fill=(195, 186, 175))
    wdraw.rounded_rectangle([fx0, fy0, fx1, fy1], radius=10, fill=(166, 123, 86))
    wdraw.rectangle([fx0 + 26, fy0 + 26, fx1 - 26, fy1 - 26], fill=(252, 250, 247))
    art_small = pil_crop.resize((fx1 - fx0 - 92, fy1 - fy0 - 92), Image.Resampling.LANCZOS)
    wall.paste(art_small, (fx0 + 46, fy0 + 46))
    img4_path = f"assets/images/{slug}-4.jpg"
    wall.save(img4_path, "JPEG", quality=85, optimize=True)

    # 5. Верстка многостраничного PDF (Вариант 1: Уютная классика АртСтудии)
    font_name = register_font()
    pdf_path = f"pdfs/{slug}.pdf"
    c = canvas.Canvas(pdf_path, pagesize=A4)
    pw, ph = A4

    # Стр. 1: Обложка
    c.setFillColor(colors.HexColor("#FAF8F5"))
    c.rect(0, 0, pw, ph, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#8C7A6B"))
    c.setFont(font_name, 11)
    c.drawCentredString(pw / 2, ph - 65, "АРТСТУДИЯ GERKILOP • ЦИФРОВОЙ НАБОР ДЛЯ ПЕЧАТИ")
    c.setFillColor(colors.HexColor("#2C2623"))
    c.setFont(font_name, 26)
    c.drawCentredString(pw / 2, ph - 105, title)
    c.setFillColor(colors.HexColor("#C46D4D"))
    c.setFont(font_name, 12)
    c.drawCentredString(pw / 2, ph - 130, f"Формат А4 и А3 • {n_colors} оттенков • Контур с номерами")

    c.setFillColor(colors.white)
    c.roundRect(105, 165, pw - 210, 505, 16, fill=1, stroke=0)
    c.drawImage(img1_path, 120, 180, width=pw - 240, height=475, preserveAspectRatio=True)

    c.setFillColor(colors.HexColor("#66605B"))
    c.setFont(font_name, 10)
    c.drawCentredString(pw / 2, 115, "Внутри: инструкция, палитра оттенков, контур А4, большой формат А3 (2 листа) и контрольный лист")
    c.drawCentredString(pw / 2, 95, "gerkilop.ru")
    c.showPage()

    # Стр. 2: Инструкция и палитра цветов
    c.setFillColor(colors.HexColor("#FAF8F5"))
    c.rect(0, 0, pw, ph, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#2C2623"))
    c.setFont(font_name, 20)
    c.drawString(45, ph - 60, "Как раскрашивать и палитра оттенков")
    c.setFont(font_name, 10)
    c.setFillColor(colors.HexColor("#57504B"))
    tips = [
        "1. Распечатайте контур на плотной бумаге (160–200 г/м²) для акварели, гуаши или акрила.",
        "2. Начинайте со светлых оттенков (№ 1–4) и постепенно переходите к более темным.",
        "3. Если цифра немного просвечивает под светлой краской, нанесите второй тонкий слой."
    ]
    for i, t in enumerate(tips):
        c.drawString(45, ph - 90 - i * 18, t)
    c.drawImage(img3_path, 45, 70, width=pw - 90, height=580, preserveAspectRatio=True)
    c.showPage()

    # Стр. 3: Контур А4
    c.setFillColor(colors.white)
    c.rect(0, 0, pw, ph, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#8C7A6B"))
    c.setFont(font_name, 9)
    c.drawString(40, ph - 32, f"АртСтудия Gerkilop — {title} (Лист А4)")
    c.drawImage(img2_path, 35, 35, width=pw - 70, height=ph - 85, preserveAspectRatio=True)
    c.showPage()

    # Стр. 4–5: Большой формат А3 (верхняя и нижняя половины для склейки)
    top_half = contour_pil.crop((0, 0, target_w, target_h // 2 + 25))
    bot_half = contour_pil.crop((0, target_h // 2 - 25, target_w, target_h))
    top_p = "temp_kit/top.jpg"
    bot_p = "temp_kit/bot.jpg"
    top_half.save(top_p, "JPEG", quality=90)
    bot_half.save(bot_p, "JPEG", quality=90)

    for idx_h, (hp, part_lbl) in enumerate([(top_p, "Лист 1 из 2 — Верхняя часть (формат А3)"), (bot_p, "Лист 2 из 2 — Нижняя часть (формат А3)")]):
        c.setFillColor(colors.white)
        c.rect(0, 0, pw, ph, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#8C7A6B"))
        c.setFont(font_name, 9)
        c.drawString(40, ph - 32, f"АртСтудия Gerkilop — {title} | {part_lbl}")
        c.drawImage(hp, 35, 45, width=pw - 70, height=ph - 95, preserveAspectRatio=True)
        c.showPage()

    # Стр. 6: Контрольный лист
    quant_p = "temp_kit/quant.jpg"
    quant_pil.save(quant_p, "JPEG", quality=88)
    c.setFillColor(colors.white)
    c.rect(0, 0, pw, ph, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#8C7A6B"))
    c.setFont(font_name, 9)
    c.drawString(40, ph - 32, f"АртСтудия Gerkilop — {title} (Контрольный цветной лист)")
    c.drawImage(quant_p, 35, 35, width=pw - 70, height=ph - 85, preserveAspectRatio=True)
    c.showPage()

    c.save()
    print(f"ГОТОВО! Создан PDF: {pdf_path}")
    print(f"Созданы фото для галереи: {img1_path}, {img2_path}, {img3_path}, {img4_path}")

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Использование: python3 make_kit.py <исходное_фото> <slug> <Название> [кол-во_цветов]")
        sys.exit(1)
    src = sys.argv[1]
    slg = sys.argv[2]
    ttl = sys.argv[3]
    nc = int(sys.argv[4]) if len(sys.argv) > 4 else 12
    build_kit(src, slg, ttl, nc)
