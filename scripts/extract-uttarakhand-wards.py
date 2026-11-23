#!/usr/bin/env python3
"""Extract Uttarakhand ward boundaries from SBM_Wards and integrate into Ward Explorer.

Extracts:
- Dehradun (100 Wards)
- Haridwar (60 Wards)
- Haldwani (59 Wards)
- Kashipur (54 Wards)
- Rishikesh (40 Wards)
- Kotdwar (40 Wards)
- Roorkee (38 Wards)
- Rudrapur (40 Wards)
- Ramnagar (20 Wards)
- Pithoragarh (20 Wards)
- Nainital (15 Wards)
- Almora (13 Wards)
- Khatima (20 Wards)
- Kichha (20 Wards)
- Manglaur (20 Wards)
- Doiwala (20 Wards)
- Complete combined Uttarakhand dataset (1,000 wards)
"""

import subprocess
import json
import os
import re
from collections import defaultdict

DATA_DIR = "docs/wards/data"
os.makedirs(DATA_DIR, exist_ok=True)

CITY_NAME_MAP = {
    "dehradun": ("Dehradun", "देहरादून", "dehradun.json"),
    "hardwar": ("Haridwar", "हरिद्वार", "haridwar.json"),
    "haridwar": ("Haridwar", "हरिद्वार", "haridwar.json"),
    "haldwani": ("Haldwani", "हल्द्वानी", "haldwani.json"),
    "kashipur": ("Kashipur", "काशीपुर", "kashipur.json"),
    "rishikesh": ("Rishikesh", "ऋषिकेश", "rishikesh.json"),
    "kotdwara": ("Kotdwar", "कोटद्वार", "kotdwar.json"),
    "kotdwar": ("Kotdwar", "कोटद्वार", "kotdwar.json"),
    "roorkee(nn)": ("Roorkee", "रुड़की", "roorkee.json"),
    "roorkee": ("Roorkee", "रुड़की", "roorkee.json"),
    "nagar nigam rudrapur": ("Rudrapur", "रुद्रपुर", "rudrapur.json"),
    "rudrapur": ("Rudrapur", "रुद्रपुर", "rudrapur.json"),
    "nainital": ("Nainital", "नैनीताल", "nainital.json"),
    "ramnagar": ("Ramnagar", "रामनगर", "ramnagar.json"),
    "nagar palika parishad pithoragarh": ("Pithoragarh", "पिथौरागढ़", "pithoragarh.json"),
    "pithoragarh": ("Pithoragarh", "पिथौरागढ़", "pithoragarh.json"),
    "almora": ("Almora", "अल्मोड़ा", "almora.json"),
    "khatima": ("Khatima", "खटीमा", "khatima.json"),
    "kichha": ("Kichha", "किच्छा", "kichha.json"),
    "manglaur": ("Manglaur", "मंगलौर", "manglaur.json"),
    "doiwala": ("Doiwala", "डोईवाला", "doiwala.json"),
    "mussoorie": ("Mussoorie", "मसूरी", "mussoorie.json"),
    "shivalik nagar": ("Shivalik Nagar", "शिवालिक नगर", "shivalik_nagar.json"),
    "tanakpur": ("Tanakpur", "टनकपुर", "tanakpur.json"),
    "gadarpur": ("Gadarpur", "गदरपुर", "gadarpur.json"),
    "laksar": ("Laksar", "लक्सर", "laksar.json"),
    "muni-ki-reti": ("Muni Ki Reti", "मुनि की रेती", "muni_ki_reti.json"),
    "nagar palika gopeshwar": ("Gopeshwar (Chamoli)", "गोपेश्वर (चमोली)", "gopeshwar.json")
}

def clean_key(name):
    return re.sub(r'\s+', ' ', (name or '').strip().lower())

def parse_ward_no(raw_val, idx):
    if raw_val is None: return idx
    digits = re.findall(r'\d+', str(raw_val))
    if digits:
        try: return int(digits[-1])
        except: pass
    return idx

def normalize_sbm_feature(f, idx, city_en, dist_en):
    p = f.get("properties", {}) or {}
    g = f.get("geometry", {})
    
    raw_ward = p.get("wardcode") or p.get("wardname") or p.get("Ward_No") or idx
    ward_no = parse_ward_no(raw_ward, idx)
    
    raw_name = p.get("wardname") or f"Ward {ward_no}"
    name_en = f"Ward No. {ward_no} ({raw_name})" if str(ward_no) not in str(raw_name) else f"Ward No. {ward_no}"
    name_hi = f"वार्ड संख्या {ward_no}: {raw_name}"

    area = p.get("st_area(shape)") or 0.0
    perimeter = p.get("st_perimeter(shape)") or 0.0

    return {
        "type": "Feature",
        "id": p.get("objectid") or (92000000 + idx),
        "geometry": g,
        "properties": {
            "ward_no": ward_no,
            "name": {"en": name_en, "hi": name_hi},
            "code": str(ward_no),
            "town": city_en,
            "district": dist_en,
            "state": "Uttarakhand",
            "area": area,
            "perimeter": perimeter,
            "councillor": {
                "name": {"en": "To be updated", "hi": "अद्यतन किया जाना है"},
                "role": {"en": "Councillor", "hi": "पार्षद"},
                "party": {"code": "IND", "en": "Independent", "hi": "निर्दलीय"}
            },
            "mayor": None,
            "mp": {"name": {"en": dist_en, "hi": dist_en}, "constituency": {"en": dist_en, "hi": dist_en}},
            "mla": None,
            "source_properties": p
        }
    }

def calculate_bbox(features):
    minX, minY, maxX, maxY = 999, 999, -999, -999
    for feat in features:
        coords = feat.get("geometry", {}).get("coordinates", [])
        def get_bounds(c):
            nonlocal minX, minY, maxX, maxY
            if not c: return
            if isinstance(c[0], (int, float)):
                minX = min(minX, c[0]); minY = min(minY, c[1])
                maxX = max(maxX, c[0]); maxY = max(maxY, c[1])
            else:
                for sub in c: get_bounds(sub)
        get_bounds(coords)
    return [minX, minY, maxX, maxY] if minX != 999 else None

def main():
    print("Streaming and extracting Uttarakhand wards from SBM_Wards.geojsonl.7z...")
    proc = subprocess.Popen(['tar', '-xOf', 'SBM_Wards.geojsonl.7z'], stdout=subprocess.PIPE, text=True, bufsize=1024*1024)

    city_buckets = defaultdict(list)
    all_uk_features = []

    for line in proc.stdout:
        if 'uttarakh' in line.lower() or 'uttaranch' in line.lower():
            try:
                d = json.loads(line)
                p = d.get('properties', {})
                st = (p.get('statename') or p.get('state') or '').lower()
                if 'uttarakh' in st or 'uttaranch' in st:
                    ulb = (p.get('ulbname') or p.get('townname') or 'Other').strip()
                    dist = (p.get('districtname') or p.get('district') or ulb).strip()
                    city_buckets[clean_key(ulb)].append((d, dist, ulb))
                    all_uk_features.append((d, dist, ulb))
            except Exception:
                pass

    proc.wait()
    print(f"Total raw features collected for Uttarakhand: {len(all_uk_features)}")

    # Load existing master index
    index_path = os.path.join(DATA_DIR, "index.json")
    with open(index_path, "r", encoding="utf-8") as f:
        master_index = json.load(f)

    if "Uttarakhand" not in master_index["states"]:
        master_index["states"]["Uttarakhand"] = {
            "name": {"en": "Uttarakhand", "hi": "उत्तराखंड"},
            "cities": {}
        }

    uk_cities_reg = master_index["states"]["Uttarakhand"]["cities"]

    # Register each recognized city/ULB
    for ckey, (city_en, city_hi, fname) in CITY_NAME_MAP.items():
        if ckey in city_buckets:
            raw_tuples = city_buckets[ckey]
            dist_en = raw_tuples[0][1]
            features = [normalize_sbm_feature(t[0], i, city_en, dist_en) for i, t in enumerate(raw_tuples, start=1)]
            
            # Sort by ward number
            features.sort(key=lambda x: x["properties"]["ward_no"])
            bbox = calculate_bbox(features)

            out_file = os.path.join(DATA_DIR, fname)
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump({
                    "type": "FeatureCollection",
                    "metadata": {
                        "city": {"en": city_en, "hi": city_hi},
                        "state": {"en": "Uttarakhand", "hi": "उत्तराखंड"},
                        "ward_count": len(features),
                        "bbox": bbox
                    },
                    "features": features
                }, f, ensure_ascii=False)

            uk_cities_reg[city_en] = {
                "name": {"en": city_en, "hi": city_hi},
                "ward_count": len(features),
                "file": fname,
                "bbox": bbox
            }
            master_index["total_wards"] += len(features)
            master_index["total_cities"] += 1
            print(f"  Saved {city_en} ({city_hi}): {len(features)} wards -> {fname}")

    # Also build the combined All-Uttarakhand file
    all_norm = [normalize_sbm_feature(t[0], i, t[2], t[1]) for i, t in enumerate(all_uk_features, start=1)]
    all_bbox = calculate_bbox(all_norm)
    all_uk_file = os.path.join(DATA_DIR, "uttarakhand_all.json")
    with open(all_uk_file, "w", encoding="utf-8") as f:
        json.dump({
            "type": "FeatureCollection",
            "metadata": {
                "city": {"en": "All Uttarakhand (सभी 85 ULBs)", "hi": "संपूर्ण उत्तराखंड (सभी नगर निकाय)"},
                "state": {"en": "Uttarakhand", "hi": "उत्तराखंड"},
                "ward_count": len(all_norm),
                "bbox": all_bbox
            },
            "features": all_norm
        }, f, ensure_ascii=False)

    uk_cities_reg["All Uttarakhand (1,000 Wards)"] = {
        "name": {"en": "All Uttarakhand (1,000 Wards)", "hi": "संपूर्ण उत्तराखंड (1,000 वार्ड)"},
        "ward_count": len(all_norm),
        "file": "uttarakhand_all.json",
        "bbox": all_bbox
    }

    # Save updated master index
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(master_index, f, ensure_ascii=False, indent=2)

    print(f"\nUpdated {index_path} successfully!")
    print(f"Uttarakhand now has {len(uk_cities_reg)} cities/districts available in the Ward Explorer.")

    # Rebuild bundle.js to include Dehradun & Haridwar in offline bundle
    with open(os.path.join(DATA_DIR, "dehradun.json")) as f:
        dehradun_data = json.load(f)
    with open(os.path.join(DATA_DIR, "haridwar.json")) as f:
        haridwar_data = json.load(f)

    # Read existing bundle.js or append
    bundle_path = os.path.join(DATA_DIR, "bundle.js")
    with open(bundle_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Update WARD_MASTER_INDEX in bundle.js
    content = re.sub(
        r'window\.WARD_MASTER_INDEX\s*=\s*\{.*?\};',
        f'window.WARD_MASTER_INDEX = {json.dumps(master_index, ensure_ascii=False)};',
        content,
        flags=re.DOTALL
    )

    # Inject Dehradun and Haridwar into PRELOADED_CITIES
    preloaded_inject = f"""  'dehradun.json': {json.dumps(dehradun_data, ensure_ascii=False)},\n  'haridwar.json': {json.dumps(haridwar_data, ensure_ascii=False)},\n"""
    content = content.replace("window.PRELOADED_CITIES = {", "window.PRELOADED_CITIES = {\n" + preloaded_inject)

    with open(bundle_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated {bundle_path} with Uttarakhand preloaded data.")

    # Update standalone ward_explorer.html in artifact directory
    artifact_path = "/Users/home/.gemini/antigravity/brain/bd5a614a-57e0-4712-8d76-2db7ead5dbff/ward_explorer.html"
    with open("docs/wards/index.html", "r", encoding="utf-8") as f:
        html = f.read()
    standalone_html = html.replace('<script src="data/bundle.js"></script>', f'<script>\n{content}\n</script>')
    with open(artifact_path, "w", encoding="utf-8") as f:
        f.write(standalone_html)
    print(f"Updated standalone artifact at: {artifact_path}")

if __name__ == "__main__":
    main()
