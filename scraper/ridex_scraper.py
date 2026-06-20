#!/usr/bin/env python3
"""
Scraper de fotos RIDEX en autodoc.es
Busca por código OEM y descarga imágenes de la marca Ridex.

Uso:
  pip install requests beautifulsoup4 tqdm
  python3 scraper/ridex_scraper.py
"""
import json
import os
import time
import re
import sys
from pathlib import Path
from urllib.parse import quote

try:
    import requests
    from bs4 import BeautifulSoup
    from tqdm import tqdm
except ImportError:
    print("Instalando dependencias...")
    os.system(f"{sys.executable} -m pip install requests beautifulsoup4 tqdm -q")
    import requests
    from bs4 import BeautifulSoup
    from tqdm import tqdm

BASE_DIR = Path(__file__).parent.parent
IMAGES_DIR = BASE_DIR / "images"
DATA_FILE = BASE_DIR / "data" / "productos.json"

IMAGES_DIR.mkdir(exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def search_autodoc(oem_code: str) -> list[dict]:
    """Search autodoc.es for a part by OEM code, filter for Ridex brand."""
    url = f"https://www.autodoc.es/buscar?query={quote(oem_code)}"
    results = []

    try:
        resp = SESSION.get(url, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # autodoc.es product cards
        cards = soup.select(".product-item, article.listing__item, .product-card, [data-product-id]")

        for card in cards:
            brand_el = card.select_one(".product-item__brand, .brand, [class*='brand']")
            brand = brand_el.get_text(strip=True) if brand_el else ""

            if "ridex" not in brand.lower():
                continue

            img_el = card.select_one("img")
            img_url = None
            if img_el:
                img_url = img_el.get("src") or img_el.get("data-src") or img_el.get("data-lazy-src")

            link_el = card.select_one("a[href]")
            product_url = link_el["href"] if link_el else None
            if product_url and not product_url.startswith("http"):
                product_url = "https://www.autodoc.es" + product_url

            results.append({
                "brand": brand,
                "img_url": img_url,
                "product_url": product_url,
            })

        # If no structured cards, try JSON-LD or script data
        if not results:
            scripts = soup.find_all("script", type="application/json")
            for s in scripts:
                try:
                    data = json.loads(s.string or "")
                    # Autodoc sometimes embeds product data in __NEXT_DATA__ or similar
                    if isinstance(data, dict) and "products" in str(data).lower():
                        pass  # Could parse further if needed
                except Exception:
                    pass

    except requests.RequestException as e:
        print(f"  ⚠ Error buscando {oem_code}: {e}")

    return results


def get_product_images(product_url: str) -> list[str]:
    """Get all high-res images from a Ridex product page."""
    if not product_url:
        return []

    images = []
    try:
        resp = SESSION.get(product_url, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")

        # Try gallery images
        gallery = soup.select(".gallery img, .product-gallery img, [class*='gallery'] img, .swiper-slide img")
        for img in gallery:
            src = img.get("src") or img.get("data-src") or img.get("data-zoom-image")
            if src and src.startswith("http") and any(ext in src.lower() for ext in [".jpg", ".png", ".webp"]):
                # Get highest resolution version
                src = re.sub(r'_\d+x\d+', '', src)
                images.append(src)

        # Fallback: any large images
        if not images:
            all_imgs = soup.select("img")
            for img in all_imgs:
                src = img.get("src") or img.get("data-src")
                if src and "ridex" in (src.lower() + product_url.lower()):
                    if src.startswith("http"):
                        images.append(src)

    except Exception as e:
        print(f"  ⚠ Error en página de producto: {e}")

    return list(dict.fromkeys(images))  # deduplicate preserving order


def download_image(url: str, dest_path: Path) -> bool:
    """Download an image to dest_path."""
    if dest_path.exists():
        return True
    try:
        resp = SESSION.get(url, timeout=20, stream=True)
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(8192):
                f.write(chunk)
        return True
    except Exception as e:
        print(f"  ⚠ Error descargando imagen: {e}")
        return False


def scrape_ridex_images():
    with open(DATA_FILE, encoding="utf-8") as f:
        products = json.load(f)

    print(f"\n🔍 Buscando imágenes RIDEX para {len(products)} productos en autodoc.es\n")

    results_log = {}
    oem_done = set()

    for product in tqdm(products, desc="Productos"):
        oem = product["oem"]
        safe_oem = oem.replace("/", "_")

        if oem in oem_done:
            continue
        oem_done.add(oem)

        oem_dir = IMAGES_DIR / safe_oem
        oem_dir.mkdir(exist_ok=True)

        # Search for Ridex matches
        matches = search_autodoc(oem)

        if not matches:
            results_log[oem] = {"status": "no_ridex", "images": []}
            time.sleep(1)
            continue

        downloaded = []
        for match in matches[:1]:  # First Ridex result only
            # Get detail page images
            if match.get("product_url"):
                detail_images = get_product_images(match["product_url"])
            else:
                detail_images = []

            # Fallback to thumbnail
            all_urls = detail_images or ([match["img_url"]] if match.get("img_url") else [])

            for j, img_url in enumerate(all_urls[:5]):  # Max 5 images per product
                ext = ".jpg"
                for e in [".png", ".webp", ".jpg", ".jpeg"]:
                    if e in img_url.lower():
                        ext = e
                        break
                dest = oem_dir / f"ridex_{j+1}{ext}"
                if download_image(img_url, dest):
                    downloaded.append(str(dest.relative_to(BASE_DIR)))
                time.sleep(0.3)

        results_log[oem] = {"status": "ok" if downloaded else "no_images", "images": downloaded}
        time.sleep(1.5)  # Be polite to autodoc.es

    # Save results log
    log_path = IMAGES_DIR / "scrape_log.json"
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(results_log, f, ensure_ascii=False, indent=2)

    ok = sum(1 for v in results_log.values() if v["status"] == "ok")
    print(f"\n✅ Listo: {ok}/{len(results_log)} productos con imágenes RIDEX")
    print(f"📄 Log guardado en {log_path}")

    # Update products.json with image paths
    for product in products:
        oem = product["oem"]
        if oem in results_log and results_log[oem]["images"]:
            product["imagenes_ridex"] = results_log[oem]["images"]
        else:
            product["imagenes_ridex"] = []

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)

    print(f"📦 productos.json actualizado con rutas de imágenes\n")


if __name__ == "__main__":
    scrape_ridex_images()
