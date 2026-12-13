import os
import json
from PIL import Image

IMAGES_DIR = "assets/images"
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

def optimize_all():
    if not os.path.exists(IMAGES_DIR):
        print(f"Папка {IMAGES_DIR} не найдена.")
        return

    state = load_state()
    processed_count = 0
    saved_bytes = 0

    for fname in sorted(os.listdir(IMAGES_DIR)):
        if not fname.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            continue

        fpath = os.path.join(IMAGES_DIR, fname)
        if not os.path.isfile(fpath):
            continue

        orig_size = os.path.getsize(fpath)
        # Если файл уже в списке и его размер не изменился с момента последней оптимизации — пропускаем
        if fname in state and state[fname].get("final_size") == orig_size:
            continue

        try:
            with Image.open(fpath) as img:
                # Конвертируем RGBA -> RGB при сохранении в JPEG
                ext = os.path.splitext(fname)[1].lower()
                w, h = img.size
                if max(w, h) > MAX_SIZE:
                    ratio = MAX_SIZE / float(max(w, h))
                    new_w = int(w * ratio)
                    new_h = int(h * ratio)
                    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

                if ext in (".jpg", ".jpeg"):
                    if img.mode in ("RGBA", "P"):
                        img = img.convert("RGB")
                    img.save(fpath, "JPEG", quality=QUALITY, optimize=True, progressive=True)
                elif ext == ".webp":
                    img.save(fpath, "WEBP", quality=QUALITY, method=6)
                elif ext == ".png":
                    img.save(fpath, "PNG", optimize=True)

            new_size = os.path.getsize(fpath)
            diff = max(0, orig_size - new_size)
            saved_bytes += diff
            processed_count += 1

            state[fname] = {
                "orig_size": orig_size,
                "final_size": new_size,
                "saved_kb": round(diff / 1024, 1)
            }
            print(f"✓ Сжато: {fname} ({round(orig_size/1024)} КБ -> {round(new_size/1024)} КБ)")
        except Exception as e:
            print(f"! Ошибка с {fname}: {e}")

    save_state(state)
    if processed_count > 0:
        print(f"Готово! Оптимизировано новых фото: {processed_count}, сэкономлено {round(saved_bytes/1024, 1)} КБ.")
    else:
        print("Новых несжатых картинок нет — все файлы уже оптимизированы ранее.")

if __name__ == "__main__":
    optimize_all()
