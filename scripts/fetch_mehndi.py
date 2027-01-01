#!/usr/bin/env python3
"""Download freely reusable henna/mehndi photos from Wikimedia Commons for the gallery."""
import hashlib, html, json, os, re, time
from pathlib import Path
import requests

API = "https://commons.wikimedia.org/w/api.php"
OUT = Path("images")
OUT.mkdir(exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "ShivaniMehndiGallery/1.0 (GitHub Pages gallery; educational/art inspiration)"})
QUERIES = ["henna hand", "mehndi hand", "henna tattoo", "mehndi design", "henna design", "henna artist"]
MAX_IMAGES = 1000

def plain(value):
    return re.sub(r"<[^>]+>", " ", html.unescape(value or "")).strip()

def allowed_license(meta):
    short = plain(meta.get("LicenseShortName", {}).get("value", ""))
    url = plain(meta.get("LicenseUrl", {}).get("value", ""))
    low = (short + " " + url).lower()
    if "noncommercial" in low or "non-commercial" in low or "no derivatives" in low or "no-derivatives" in low:
        return False
    return ("cc0" in low or "public domain" in low or re.search(r"\bcc\s*by(?:-sa)?\b", low) is not None or "creativecommons.org/licenses/by/" in low or "creativecommons.org/licenses/by-sa/" in low)

def search_titles(query):
    titles, offset = [], None
    while len(titles) < 500:
        params = {"action":"query","format":"json","list":"search","srnamespace":6,"srsearch":query,"srlimit":500}
        if offset: params["sroffset"] = offset
        data = S.get(API, params=params, timeout=40).json()
        batch = data.get("query", {}).get("search", [])
        if not batch: break
        titles.extend(x["title"] for x in batch)
        offset = data.get("continue", {}).get("sroffset")
        if not offset: break
        time.sleep(0.15)
    return titles

def main():
    candidates = []
    seen = set()
    for q in QUERIES:
        try:
            for title in search_titles(q):
                if title not in seen:
                    seen.add(title); candidates.append(title)
        except Exception as e:
            print("Search issue", q, str(e)[:180])
        if len(candidates) >= 2500: break
    print("Commons candidates:", len(candidates))
    gallery, credits = [], []
    for start in range(0, len(candidates), 40):
        if len(gallery) >= MAX_IMAGES: break
        batch = candidates[start:start+40]
        try:
            data = S.get(API, params={
                "action":"query","format":"json","prop":"imageinfo","titles":"|".join(batch),
                "iiprop":"url|extmetadata|mime","iiurlwidth":600
            }, timeout=50).json()
        except Exception as e:
            print("Metadata batch issue:", str(e)[:160]); continue
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            if len(gallery) >= MAX_IMAGES: break
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            if not info.get("thumburl") or not allowed_license(meta): continue
            title = page.get("title", "")
            desc = plain(meta.get("ImageDescription", {}).get("value", ""))
            searchable = (title + " " + desc).lower()
            if "henna" not in searchable and "mehndi" not in searchable: continue
            mime = info.get("mime", "")
            if not mime.startswith("image/"): continue
            ext = {"image/jpeg":".jpg","image/png":".png","image/webp":".webp"}.get(mime)
            if not ext: continue
            author = plain(meta.get("Artist", {}).get("value", "")) or plain(meta.get("Credit", {}).get("value", "")) or "Wikimedia Commons contributor"
            license_name = plain(meta.get("LicenseShortName", {}).get("value", "")) or "Free licence (see source)"
            license_url = plain(meta.get("LicenseUrl", {}).get("value", "")) or "https://commons.wikimedia.org/wiki/Commons:Licensing"
            source = "https://commons.wikimedia.org/wiki/" + requests.utils.quote(title.replace(" ", "_"), safe=":/")
            digest = hashlib.sha1(title.encode("utf-8")).hexdigest()[:14]
            filename = digest + ext
            target = OUT / filename
            if not target.exists():
                try:
                    response = S.get(info["thumburl"], timeout=45)
                    response.raise_for_status()
                    if len(response.content) < 3000 or len(response.content) > 2_000_000: continue
                    target.write_bytes(response.content)
                except Exception as e:
                    print("Image download skipped:", title, str(e)[:100]); continue
            gallery.append({
                "id": "WC-" + str(len(gallery)+1).zfill(4),
                "name": re.sub(r"^File:", "", title).rsplit(".",1)[0].replace("_"," "),
                "cat": "Henna Art",
                "by": author,
                "src": "images/" + filename,
                "page": source,
                "license": license_name,
                "licenseUrl": license_url
            })
            credits.append(f'{len(gallery)}. {title} — {author} — {license_name} ({license_url}) — {source}')
        time.sleep(0.15)
    Path("images/gallery.json").write_text(json.dumps(gallery, ensure_ascii=False, indent=2), encoding="utf-8")
    Path("images/ATTRIBUTION.txt").write_text(
        "Wikimedia Commons image credits and licences\n"
        "Each image is linked to its original file page. Check the licence before reuse.\n\n" +
        "\n".join(credits), encoding="utf-8")
    print("Downloaded and indexed:", len(gallery))
    print("Images directory size:", sum(p.stat().st_size for p in OUT.glob("*") if p.is_file()), "bytes")

if __name__ == "__main__":
    main()
