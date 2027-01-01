#!/usr/bin/env python3
"""Build a gallery of genuinely photographed, commercially reusable henna/mehndi images."""
import concurrent.futures, hashlib, html, json, re, time
from pathlib import Path
from urllib.parse import quote
import requests

API = "https://commons.wikimedia.org/w/api.php"
OUT = Path("images")
OUT.mkdir(exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "ShivaniMehndiGallery/2.0 (https://mpatel224234-coder.github.io/Mehandi/; reuse-compliant gallery)"})
MAX_IMAGES = 1200
QUERIES = [
    "henna hand", "mehndi hand", "henna tattoo", "mehndi design", "henna design",
    "henna artist", "mehndi artist", "henna body art", "mehndi hands",
    "bridal henna", "bridal mehndi", "henna wedding", "mehndi wedding",
    "henna palm", "henna fingers", "henna feet", "mehndi feet",
    "indian henna", "pakistani mehndi", "arabic henna", "henna pattern",
    "henna application", "henna ceremony", "mehndi ceremony", "henna stain",
    "traditional mehndi", "floral henna", "mandala henna", "henna closeup",
    "henna decoration", "henna painting"
]
CATEGORIES = [
    "Category:Henna", "Category:Mehndi", "Category:Henna_art",
    "Category:Henna_tattoos", "Category:Mehndi_art"
]

def plain(v):
    return re.sub(r"<[^>]+>", " ", html.unescape(v or "")).strip()

def allowed(meta):
    short = plain(meta.get("LicenseShortName", {}).get("value", ""))
    url = plain(meta.get("LicenseUrl", {}).get("value", ""))
    low = (short + " " + url).lower()
    if any(x in low for x in ("noncommercial", "non-commercial", "no derivatives", "no-derivatives", "nc-")):
        return False
    return ("cc0" in low or "public domain" in low or
            re.search(r"\bcc\s*by(?:-sa)?\b", low) is not None or
            "creativecommons.org/licenses/by/" in low or
            "creativecommons.org/licenses/by-sa/" in low)

def search_titles(q):
    titles, offset = [], None
    while len(titles) < 3000:
        p = {"action":"query","format":"json","list":"search","srnamespace":6,
             "srsearch":q,"srlimit":500}
        if offset: p["sroffset"] = offset
        data = S.get(API, params=p, timeout=45).json()
        batch = data.get("query", {}).get("search", [])
        if not batch: break
        titles.extend(x["title"] for x in batch)
        offset = data.get("continue", {}).get("sroffset")
        if not offset: break
        time.sleep(.12)
    return titles

def category_titles(cat):
    titles, cont = [], {}
    while len(titles) < 1500:
        p = {"action":"query","format":"json","list":"categorymembers",
             "cmtitle":cat,"cmtype":"file","cmlimit":500}
        p.update(cont)
        data = S.get(API, params=p, timeout=45).json()
        titles.extend(x["title"] for x in data.get("query",{}).get("categorymembers",[]))
        cont = data.get("continue", {})
        if not cont: break
        time.sleep(.12)
    return titles

def main():
    candidates, seen = [], set()
    for q in QUERIES:
        try:
            for title in search_titles(q):
                if title not in seen:
                    seen.add(title); candidates.append(title)
        except Exception as e:
            print("Search issue", q, str(e)[:140])
    for cat in CATEGORIES:
        try:
            for title in category_titles(cat):
                if title not in seen:
                    seen.add(title); candidates.append(title)
        except Exception as e:
            print("Category issue", cat, str(e)[:140])
    print("Unique Commons candidates:", len(candidates), flush=True)

    accepted, credits, seen_hash = [], [], set()
    for start in range(0, len(candidates), 50):
        if len(accepted) >= MAX_IMAGES: break
        batch = candidates[start:start+50]
        try:
            data = S.get(API, params={
                "action":"query","format":"json","prop":"imageinfo","titles":"|".join(batch),
                "iiprop":"url|extmetadata|mime|size","iiurlwidth":640
            }, timeout=60).json()
        except Exception as e:
            print("Metadata batch issue:", str(e)[:140]); continue
        pages = data.get("query", {}).get("pages", {})
        downloads = []
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            if not info.get("thumburl") or not allowed(meta): continue
            title = page.get("title", "")
            desc = plain(meta.get("ImageDescription", {}).get("value", ""))
            searchable = (title + " " + desc).lower()
            # Strict relevance gate: reject generic files (clothes, people, events,
            # decorations) even if their long description happens to mention hands.
            # The actual file title must identify a hand/palm/finger henna sample.
            title_text = title.lower()
            if not re.search(r"henna|mehndi", searchable): continue
            if not re.search(r"\b(hand|hands|palm|palms|finger|fingers|wrist|wrists)\b", title_text): continue
            # Exclude portraits, people, clothing and event photos; gallery is for
            # close-up hand-design references, not general henna-related scenes.
            reject = r"\b(face|head|portrait|woman|women|girl|girls|child|children|person|people|man|men|boy|boys|family|group|school|award|ceremony|event|wedding|dress|gown|shirt|suit|clothes|clothing|fashion|model|baby|camel|animal|dog|cat|horse|pet)\b|tigray|ethiopia|rod waddington"
            if re.search(reject, searchable): continue
            mime = info.get("mime", "")
            ext = {"image/jpeg":".jpg","image/png":".png","image/webp":".webp"}.get(mime)
            if not ext or (info.get("size", 0) and info["size"] > 18_000_000): continue
            digest = hashlib.sha1(title.encode("utf-8")).hexdigest()[:16]
            if digest in seen_hash: continue
            seen_hash.add(digest)
            downloads.append((title, info, meta, ext, digest))
        def get_image(item):
            title, info, meta, ext, digest = item
            target = OUT / (digest + ext)
            if not target.exists():
                try:
                    response = S.get(info["thumburl"], timeout=50)
                    response.raise_for_status()
                    if len(response.content) < 2500 or len(response.content) > 1_500_000:
                        return None
                    target.write_bytes(response.content)
                except Exception as e:
                    print("Download skipped:", title, str(e)[:90])
                    return None
            author = plain(meta.get("Artist", {}).get("value", "")) or plain(meta.get("Credit", {}).get("value", "")) or "Wikimedia Commons contributor"
            lic = plain(meta.get("LicenseShortName", {}).get("value", "")) or "See source"
            lic_url = plain(meta.get("LicenseUrl", {}).get("value", "")) or "https://commons.wikimedia.org/wiki/Commons:Licensing"
            source = "https://commons.wikimedia.org/wiki/" + quote(title.replace(" ", "_"), safe=":/")
            return {"name": re.sub(r"^File:", "", title).rsplit(".",1)[0].replace("_"," "),
                    "by":author,"src":"images/"+target.name,"page":source,
                    "license":lic,"licenseUrl":lic_url}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for item in pool.map(get_image, downloads):
                if item and len(accepted) < MAX_IMAGES:
                    item["id"] = "WC-" + str(len(accepted)+1).zfill(4)
                    item["cat"] = "Henna Art"
                    accepted.append(item)
                    credits.append(f'{len(accepted)}. {item["name"]} — {item["by"]} — {item["license"]} ({item["licenseUrl"]}) — {item["page"]}')
        if len(accepted) % 100 < 50:
            print("Reusable photos downloaded so far:", len(accepted), flush=True)
        time.sleep(.12)

    Path("images/gallery.json").write_text(json.dumps(accepted, ensure_ascii=False, indent=2), encoding="utf-8")
    Path("images/ATTRIBUTION.txt").write_text(
        "Wikimedia Commons photo credits and licences. Each photo links to its original file page.\n"
        "Only CC0, Public Domain, CC BY and CC BY-SA images are included. Follow each licence's attribution/share-alike terms.\n\n" +
        "\n".join(credits), encoding="utf-8")
    print("FINAL REUSABLE PHOTOS:", len(accepted), flush=True)
    print("Images directory size:", sum(p.stat().st_size for p in OUT.glob("*") if p.is_file()), "bytes", flush=True)

if __name__ == "__main__":
    main()
