import os
import io
import json
from PIL import Image
from pypdf import PdfReader, PdfWriter

IMAGES_DIR = "assets/images"
PDF_DIRS = ["pdfs", "assets/pdfs", "."]
STATE_FILE = "assets/optimized_images.json"
MAX_SIZE = 1400
QUALITY = 82

def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def optimize_images(state):
    if not os.path.exists(IMAGES_DIR):
        return 0, 0

    processed_count = 0
    saved_bytes = 0

    for fname in sorted(os.listdir(IMAGES_DIR)):
        if not fname.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            continue
        fpath = os.path.join(IMAGES_DIR, fname)
        if not os.path.isfile(fpath):
            continue

        orig_size = os.path.getsize(fpath)
        key = f"img:{fname}"
        if key in state and state[key].get("final_size") == orig_size:
            continue

        try:
            with Image.open(fpath) as img:
                ext = os.path.splitext(fname)[1].lower()
                w, h = img.size
                if max(w, h) > MAX_SIZE:
                    ratio = MAX_SIZE / float(max(w, h))
                    img = img.resize((int(w * ratio), int(h * ratio)), Image.Resampling.LANCZOS)

                buf = io.BytesIO()
                if ext in (".jpg", ".jpeg"):
                    if img.mode in ("RGBA", "P"):
                        img = img.convert("RGB")
                    img.save(buf, "JPEG", quality=QUALITY, optimize=True, progressive=True)
                elif ext == ".webp":
                    img.save(buf, "WEBP", quality=QUALITY, method=6)
                elif ext == ".png":
                    img.save(buf, "PNG", optimize=True)

                out_bytes = buf.getvalue()
                if len(out_bytes) < orig_size:
                    with open(fpath, "wb") as out_f:
                        out_f.write(out_bytes)

            new_size = os.path.getsize(fpath)
            diff = max(0, orig_size - new_size)
            saved_bytes += diff
            processed_count += 1
            state[key] = {
                "orig_size": orig_size,
                "final_size": new_size,
                "saved_kb": round(diff / 1024, 1)
            }
            print(f"✓ Сжато фото: {fname} ({round(orig_size/1024)} КБ -> {round(new_size/1024)} КБ)")
        except Exception as e:
            print(f"! Ошибка фото {fname}: {e}")

    return processed_count, saved_bytes

def optimize_pdfs(state, force_recompress=False):
    processed_count = 0
    saved_bytes = 0

    for pdir in PDF_DIRS:
        if not os.path.exists(pdir):
            continue
        for fname in sorted(os.listdir(pdir)):
            if not fname.lower().endswith(".pdf"):
                continue
            fpath = os.path.join(pdir, fname)
            if not os.path.isfile(fpath):
                continue

            orig_size = os.path.getsize(fpath)
            key = f"pdf:{fpath}"
            # Пересжимаем старые PDF, если они еще не были сжаты новым методом v2 (даунскейл картинок внутри PDF)
            if not force_recompress and key in state and state[key].get("final_size") == orig_size and state[key].get("v") == 2:
                continue

            try:
                reader = PdfReader(fpath)
                writer = PdfWriter()
                for page in reader.pages:
                    writer.add_page(page)

                for page in writer.pages:
                    for img_obj in page.images:
                        try:
                            raw_data = img_obj.data
                            with Image.open(io.BytesIO(raw_data)) as pil_im:
                                if pil_im.mode not in ("RGB", "L"):
                                    pil_im = pil_im.convert("RGB")
                                w, h = pil_im.size
                                # Уменьшаем разрешение картинок внутри PDF до 1150px по длинной стороне (достаточно для четкой печати А4)
                                if max(w, h) > 1150:
                                    r = 1150 / float(max(w, h))
                                    pil_im = pil_im.resize((int(w * r), int(h * r)), Image.Resampling.LANCZOS)
                                img_obj.replace(pil_im, quality=72)
                        except Exception:
                            pass
                    page.compress_content_streams()

                buf = io.BytesIO()
                writer.write(buf)
                compressed_data = buf.getvalue()

                if len(compressed_data) < orig_size:
                    with open(fpath, "wb") as f:
                        f.write(compressed_data)

                new_size = os.path.getsize(fpath)
                diff = max(0, orig_size - new_size)
                saved_bytes += diff
                processed_count += 1
                state[key] = {
                    "orig_size": orig_size,
                    "final_size": new_size,
                    "saved_kb": round(diff / 1024, 1),
                    "v": 2
                }
                print(f"✓ Сжат PDF: {fpath} ({round(orig_size/1024)} КБ -> {round(new_size/1024)} КБ)")
            except Exception as e:
                print(f"! Ошибка PDF {fpath}: {e}")

    return processed_count, saved_bytes

def optimize_all():
    state = load_state()
    migrated = False
    for k in list(state.keys()):
        if not k.startswith("img:") and not k.startswith("pdf:"):
            state[f"img:{k}"] = state.pop(k)
            migrated = True

    img_cnt, img_saved = optimize_images(state)
    pdf_cnt, pdf_saved = optimize_pdfs(state)

    if img_cnt > 0 or pdf_cnt > 0 or migrated:
        save_state(state)

    if img_cnt > 0 or pdf_cnt > 0:
        total_kb = round((img_saved + pdf_saved) / 1024, 1)
        print(f"Готово! Сжато новых фото: {img_cnt}, PDF: {pdf_cnt}. Сэкономлено {total_kb} КБ.")
    else:
        print("Новых файлов для сжатия нет — все фото и PDF уже оптимизированы ранее.")

if __name__ == "__main__":
    optimize_all()
