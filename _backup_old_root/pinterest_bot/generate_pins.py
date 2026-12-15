import csv
import os
import subprocess
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE_DIR = os.path.expanduser("~/Desktop/gerkilop")
BOT_DIR = os.path.join(BASE_DIR, "pinterest_bot")
RAW_DIR = os.path.join(BOT_DIR, "raw_images")
SITE_IMG_DIR = os.path.join(BASE_DIR, "test", "assets", "images")
OUT_IMG_DIR = os.path.join(BASE_DIR, "test", "assets", "pins")
WHATIF_DIR = os.path.expanduser("~/Desktop/WhatIf")

PLAN_CSV = os.path.join(BOT_DIR, "pins_plan.csv")
UPLOAD_CSV = os.path.join(BOT_DIR, "pinterest_upload.csv")

PUBLIC_IMG_BASE_URL = "https://gerkilop.ru/test/assets/pins"

BG_CREAM = "#FAF8F5"
ACCENT_TERRA = "#B86B4B"
DARK_INK = "#1E1916"
SOFT_SAND = "#EFE7DF"

SLOTS_WEEK_1 = ["11:00", "19:30"]
SLOTS_WEEK_2 = ["10:00", "14:30", "18:30", "21:00"]
SLOTS_WEEK_3 = ["09:30", "12:00", "15:00", "17:30", "19:30", "21:30"]

def load_font(size, bold=False, serif=False):
    if serif:
        paths = [
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
        ]
    else:
        paths = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def wrap_text(text, font, max_width, draw):
    words = text.split()
    lines, current = [], []
    for word in words:
        test = " ".join(current + [word])
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current.append(word)
        else:
            if current:
                lines.append(" ".join(current))
            current = [word]
    if current:
        lines.append(" ".join(current))
    return lines

def find_source_file(filename):
    search_dirs = [
        RAW_DIR,
        SITE_IMG_DIR,
        os.path.join(WHATIF_DIR, "03 готовые ролики"),
        os.path.join(WHATIF_DIR, "assets"),
        os.path.join(WHATIF_DIR, "refs"),
        WHATIF_DIR,
    ]
    for folder in search_dirs:
        p = os.path.join(folder, filename)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"File not found: {filename}")

def smart_crop(img, target_size, bias_y=0.5):
    return ImageOps.fit(img, target_size, method=Image.Resampling.LANCZOS, centering=(0.5, bias_y))

def draw_pill(draw, xy, fill, radius=24):
    draw.rounded_rectangle(xy, radius=radius, fill=fill)

def render_pin(src_path, out_path, template, title, subtitle, badge, bias_y=0.5):
    W, H = 1000, 1500
    src = Image.open(src_path).convert("RGB")

    if template == "pure_art":
        canvas = smart_crop(src, (W, H), bias_y=bias_y).convert("RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        draw_pill(odraw, [W - 260, H - 86, W - 44, H - 40], fill=(250, 248, 245, 215), radius=23)
        odraw.text((W - 152, H - 63), "GERKILOP.RU", fill=DARK_INK, font=load_font(20, bold=True), anchor="mm")
        canvas = Image.alpha_composite(canvas, overlay).convert("RGB")

    elif template == "editorial_story":
        canvas = smart_crop(src, (W, H), bias_y=bias_y).convert("RGBA")
        grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(grad)
        for y in range(780, H):
            alpha = int(205 * ((y - 780) / (H - 780)) ** 1.35)
            gdraw.line([(0, y), (W, y)], fill=(24, 19, 16, alpha))
        canvas = Image.alpha_composite(canvas, grad)
        odraw = ImageDraw.Draw(canvas)

        if badge:
            f_b = load_font(24, bold=True)
            bb = odraw.textbbox((0, 0), badge.upper(), font=f_b)
            bw = (bb[2] - bb[0]) + 44
            draw_pill(odraw, [68, 1020, 68 + bw, 1072], fill=(250, 248, 245, 235), radius=26)
            odraw.text((68 + bw // 2, 1046), badge.upper(), fill=ACCENT_TERRA, font=f_b, anchor="mm")

        f_t = load_font(54, bold=True, serif=True)
        lines = wrap_text(title, f_t, W - 136, odraw)[:3]
        ty = 1105
        for line in lines:
            odraw.text((68, ty), line, fill="#FFFFFF", font=f_t)
            ty += 66

        if subtitle:
            odraw.text((68, ty + 14), subtitle, fill="#EFE6DF", font=load_font(29, bold=False))

        odraw.text((68, H - 56), "АртСтудия Gerkilop", fill="#D8C9BE", font=load_font(24, bold=False), anchor="lm")
        odraw.text((W - 68, H - 56), "Читать идею  >>", fill="#FFFFFF", font=load_font(25, bold=True), anchor="rm")
        canvas = canvas.convert("RGB")

    elif template == "split_story":
        canvas = Image.new("RGB", (W, H), BG_CREAM)
        top_img = smart_crop(src, (W, 735), bias_y=bias_y)
        w0, h0 = src.size
        crop_box = (int(w0 * 0.18), int(h0 * 0.25), int(w0 * 0.82), int(h0 * 0.85))
        zoom_src = src.crop(crop_box)
        bot_img = smart_crop(zoom_src, (W, 735), bias_y=0.5)

        canvas.paste(top_img, (0, 0))
        canvas.paste(bot_img, (0, 765))

        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)

        box_y1, box_y2 = 590, 910
        draw_pill(odraw, [64, box_y1, W - 64, box_y2], fill=(250, 248, 245, 246), radius=32)
        odraw.rounded_rectangle([64, box_y1, W - 64, box_y2], radius=32, outline=ACCENT_TERRA, width=3)

        f_b = load_font(24, bold=True)
        f_t = load_font(46, bold=True, serif=True)
        f_s = load_font(28, bold=False)

        if badge:
            bb = odraw.textbbox((0, 0), badge.upper(), font=f_b)
            bw = (bb[2] - bb[0]) + 44
            draw_pill(odraw, [W // 2 - bw // 2, box_y1 - 25, W // 2 + bw // 2, box_y1 + 25], fill=ACCENT_TERRA, radius=25)
            odraw.text((W // 2, box_y1), badge.upper(), fill="#FFFFFF", font=f_b, anchor="mm")

        lines = wrap_text(title, f_t, W - 180, odraw)[:3]
        ty = box_y1 + 52
        for line in lines:
            odraw.text((W // 2, ty), line, fill=DARK_INK, font=f_t, anchor="ma")
            ty += 56

        if subtitle:
            odraw.text((W // 2, box_y2 - 54), subtitle, fill=ACCENT_TERRA, font=f_s, anchor="ma")

        canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

    else:  # guide_card
        canvas = Image.new("RGB", (W, H), BG_CREAM)
        draw = ImageDraw.Draw(canvas)

        f_b = load_font(24, bold=True)
        f_t = load_font(54, bold=True, serif=True)
        f_s = load_font(30, bold=False)

        if badge:
            bb = draw.textbbox((0, 0), badge.upper(), font=f_b)
            bw = (bb[2] - bb[0]) + 42
            draw_pill(draw, [64, 64, 64 + bw, 114], fill=SOFT_SAND, radius=25)
            draw.text((64 + bw // 2, 89), badge.upper(), fill=ACCENT_TERRA, font=f_b, anchor="mm")

        lines = wrap_text(title, f_t, W - 128, draw)[:3]
        ty = 148
        for line in lines:
            draw.text((64, ty), line, fill=DARK_INK, font=f_t)
            ty += 66

        if subtitle:
            draw.text((64, ty + 14), subtitle, fill="#5E4F47", font=f_s)
            ty += 64

        photo_y1 = max(ty + 28, 450)
        photo_h = H - photo_y1 - 64
        photo = smart_crop(src, (W - 128, photo_h), bias_y=bias_y)

        mask = Image.new("L", (W - 128, photo_h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 128, photo_h], radius=32, fill=255)
        canvas.paste(photo, (64, photo_y1), mask)

        draw_pill(draw, [104, H - 156, W - 104, H - 88], fill=(30, 25, 22, 235), radius=34)
        draw.text((W // 2, H - 122), "ПОДРОБНЫЙ РАЗБОР В СТАТЬЕ  >>", fill="#FFFFFF", font=load_font(24, bold=True), anchor="mm")

    canvas.save(out_path, "JPEG", quality=92, optimize=True)

def build_slideshow_pin(file_list_str, out_path, thumb_path, title, subtitle):
    files = [find_source_file(x.strip()) for x in file_list_str.split("|") if x.strip()]
    tmp_dir = os.path.join(BOT_DIR, "tmp_slides")
    os.makedirs(tmp_dir, exist_ok=True)

    clip_paths = []
    for i, fpath in enumerate(files):
        prepared_img = os.path.join(tmp_dir, f"slide_{i}.jpg")
        img = Image.open(fpath).convert("RGB")
        fitted = smart_crop(img, (1000, 1500), bias_y=0.5)
        fitted.save(prepared_img, "JPEG", quality=95)
        if i == 0:
            render_pin(prepared_img, thumb_path, "editorial_story", title, subtitle, "ВИДЕО-ВДОХНОВЕНИЕ")

        clip_mp4 = os.path.join(tmp_dir, f"clip_{i}.mp4")
        # Плавный наезд камеры (Ken Burns) на 2.5 секунды (75 кадров при 30 fps)
        vf = "scale=2000:3000,zoompan=z='min(zoom+0.0012,1.12)':d=75:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1000x1500:fps=30,format=yuv420p"
        subprocess.run(
            ["ffmpeg", "-y", "-loop", "1", "-i", prepared_img, "-vf", vf, "-t", "2.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", clip_mp4],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        clip_paths.append(clip_mp4)

    list_txt = os.path.join(tmp_dir, "concat.txt")
    with open(list_txt, "w") as f:
        for cp in clip_paths:
            f.write(f"file '{cp}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_txt, "-c:v", "libx264", "-crf", "22", "-preset", "fast", "-movflags", "+faststart", "-an", out_path],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

def build_schedule(count, start_date_msk):
    schedule = []
    day_offset = 0
    while len(schedule) < count:
        current_day = start_date_msk + timedelta(days=day_offset)
        if day_offset < 7:
            slots = SLOTS_WEEK_1
        elif day_offset < 14:
            slots = SLOTS_WEEK_2
        else:
            slots = SLOTS_WEEK_3

        for t_str in slots:
            if len(schedule) >= count:
                break
            hh, mm = map(int, t_str.split(":"))
            dt_msk = current_day.replace(hour=hh, minute=mm, second=0, microsecond=0)
            dt_utc = dt_msk - timedelta(hours=3)
            schedule.append(dt_utc.strftime("%Y-%m-%dT%H:%M:%S"))
        day_offset += 1
    return schedule

def main():
    os.makedirs(OUT_IMG_DIR, exist_ok=True)
    with open(PLAN_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # Партия №2 стартует с 17.12.2026 (сразу после 15 и 16 декабря)
    start_day = datetime(2026, 12, 17, 0, 0, tzinfo=timezone.utc)
    publish_dates = build_schedule(len(rows), start_day)

    pinterest_rows = []
    for idx, row in enumerate(rows):
        src_file = row["image_file"].strip()
        template = row.get("template", "editorial_story").strip() or "editorial_story"
        title = row["pin_title"].strip()
        subtitle = row.get("card_subtitle", "").strip()
        badge = row.get("card_badge", "").strip()
        desc = row["description"].strip()
        board = row["board"].strip()
        link = row["link"].strip()
        keywords = row.get("keywords", "").strip()
        bias_y = float(row.get("crop_y", "0.5") or 0.5)

        num = idx + 5  # нумерация продолжается с 005
        thumb_url = ""

        if template == "slideshow":
            out_name = f"pin-{num:03d}-slideshow.mp4"
            thumb_name = f"pin-{num:03d}-slideshow-thumb.jpg"
            out_path = os.path.join(OUT_IMG_DIR, out_name)
            thumb_path = os.path.join(OUT_IMG_DIR, thumb_name)
            build_slideshow_pin(src_file, out_path, thumb_path, title, subtitle)
            thumb_url = f"{PUBLIC_IMG_BASE_URL}/{thumb_name}"
        else:
            src_path = find_source_file(src_file)
            out_name = f"pin-{num:03d}-{os.path.splitext(src_file)[0]}.jpg"
            out_path = os.path.join(OUT_IMG_DIR, out_name)
            render_pin(src_path, out_path, template, title, subtitle, badge, bias_y=bias_y)

        media_url = f"{PUBLIC_IMG_BASE_URL}/{out_name}"

        pinterest_rows.append({
            "Title": title[:100],
            "Media URL": media_url,
            "Pinterest board": board,
            "Thumbnail": thumb_url,
            "Description": desc[:500],
            "Link": link,
            "Publish date": publish_dates[idx],
            "Keywords": keywords
        })
        print(f"[{num}] OK ({template}): {out_name}")

    fieldnames = ["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"]
    with open(UPLOAD_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(pinterest_rows)

    print(f"DONE: {len(pinterest_rows)} pins -> {UPLOAD_CSV}")

if __name__ == "__main__":
    main()
