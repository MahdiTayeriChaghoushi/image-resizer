from pathlib import Path
from PIL import Image, ImageOps, ImageFile

# اجازه بده تصاویر ناقص (truncated) هم لود شوند تا اسکریپت متوقف نشود
ImageFile.LOAD_TRUNCATED_IMAGES = True

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}

def _norm_fmt(fmt: str) -> str:
    """
    Normalize format names so that JPG -> JPEG, etc.
    """
    if not fmt:
        return "JPEG"
    fmt = fmt.upper()
    return "JPEG" if fmt == "JPG" else fmt

def resize_images(input_dir: Path, max_w: int, max_h: int, out_format: str = "same", quality: int = 85):
    if not input_dir.exists() or not input_dir.is_dir():
        print("❌ Folder path is not valid.")
        return

    out_dir = input_dir / f"resized_{max_w}x{max_h}"
    out_dir.mkdir(exist_ok=True)

    count_in, count_done = 0, 0

    for p in input_dir.iterdir():
        if not p.is_file():
            continue
        if p.suffix.lower() not in SUPPORTED_EXTS:
            continue

        count_in += 1
        try:
            with Image.open(p) as im:
                # اصلاح چرخش از EXIF (عکس‌های موبایل)
                im = ImageOps.exif_transpose(im)

                w, h = im.size
                scale = min(max_w / w, max_h / h, 1.0)  # بزرگ‌نمایی نکن
                new_size = (max(1, int(w * scale)), max(1, int(h * scale)))

                if new_size != im.size:
                    im = im.resize(new_size, Image.LANCZOS)

                # تعیین فرمت خروجی
                if out_format.lower() == "same":
                    # از فرمت اصلی یا پسوند فایل استفاده کن
                    base_fmt = im.format or p.suffix.replace(".", "")
                    fmt = _norm_fmt(base_fmt)
                else:
                    fmt = _norm_fmt(out_format)

                # برای فرمت‌هایی که شفافیت ندارند، به RGB تبدیل کن
                if fmt in {"JPEG", "WEBP"} and im.mode in ("RGBA", "P"):
                    im = im.convert("RGB")

                # نام فایل خروجی
                base = p.stem
                out_name = f"{base}_{new_size[0]}x{new_size[1]}"
                ext_map = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp", "TIFF": ".tif"}
                ext = ext_map.get(fmt, p.suffix.lower())
                out_path = out_dir / f"{out_name}{ext}"

                # جلوگیری از تداخل نام
                k = 2
                while out_path.exists():
                    out_path = out_dir / f"{out_name}_{k}{ext}"
                    k += 1

                # پارامترهای ذخیره‌سازی
                save_kwargs = {"optimize": True}
                if fmt in {"JPEG", "WEBP"}:
                    # محدودهٔ امن کیفیت: 1..95
                    q = max(1, min(95, int(quality)))
                    save_kwargs["quality"] = q

                im.save(out_path, fmt, **save_kwargs)
                count_done += 1

        except Exception as e:
            print(f"⚠️  Skipped '{p.name}' ({e})")

    print(f"✅ {count_done} / {count_in} images processed.")
    print(f"📁 Output folder: {out_dir}")

if __name__ == "__main__":
    folder = input("Enter folder path: ").strip()
    try:
        max_w = int(input("Enter max width (default 1080): ").strip() or "1080")
        max_h = int(input("Enter max height (default 1080): ").strip() or "1080")
    except ValueError:
        print("❌ Width/height must be numbers.")
        raise SystemExit(1)

    fmt = (input("Output format [same/jpeg/png/webp] (default: same): ").strip() or "same").lower()
    if fmt not in {"same", "jpeg", "jpg", "png", "webp"}:
        print("❌ Invalid format. Use: same/jpeg/png/webp")
        raise SystemExit(1)
    if fmt == "jpg":
        fmt = "jpeg"

    try:
        quality = int(input("Quality (1–95, default 85): ").strip() or "85")
    except ValueError:
        quality = 85

    resize_images(Path(folder), max_w, max_h, fmt, quality)
