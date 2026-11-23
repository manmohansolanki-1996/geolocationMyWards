#!/usr/bin/env python3
"""Build web-ready ward boundary datasets for the Ward Map Explorer.

Generates per-city normalized GeoJSON files and a lightweight master index
in `docs/wards/data/` for rapid browser navigation.
"""

import os
import json
import glob
import re

DATA_DIR = "docs/wards/data"
os.makedirs(DATA_DIR, exist_ok=True)

STATE_TRANSLATIONS = {
    "Rajasthan": "राजस्थान",
    "Maharashtra": "महाराष्ट्र",
    "Delhi": "दिल्ली",
    "Karnataka": "कर्नाटक",
    "Tamil Nadu": "तमिलनाडु",
    "West Bengal": "पश्चिम बंगाल",
    "Telangana": "तेलंगाना",
    "Uttar Pradesh": "उत्तर प्रदेश",
    "Gujarat": "गुजरात",
    "Madhya Pradesh": "मध्य प्रदेश",
    "Odisha": "ओडिशा",
    "Kerala": "केरल",
    "Bihar": "बिहार",
    "Haryana": "हरियाणा",
    "Chandigarh": "चंडीगढ़",
    "Andhra Pradesh": "आंध्र प्रदेश",
    "Assam": "असम",
    "Chhattisgarh": "छत्तीसगढ़"
}

CITY_TRANSLATIONS = {
    "Bikaner": "बीकानेर",
    "Jaipur": "जयपुर",
    "Jodhpur": "जोधपुर",
    "Ajmer": "अजमेर",
    "Kota": "कोटा",
    "Udaipur": "उदयपुर",
    "Bhilwara": "भीलवाड़ा",
    "Alwar": "अलवर",
    "Sikar": "सीकर",
    "Bharatpur": "भरतपुर",
    "Pali": "पाली",
    "Kishangarh": "किशनगढ़",
    "Delhi": "दिल्ली",
    "Mumbai": "मुंबई",
    "Pune": "पुणे",
    "Navi Mumbai": "नवी मुंबई",
    "PCMC": "पिंपरी चिंचवड़",
    "Bengaluru": "बेंगलुरु",
    "Chennai": "चेन्नई",
    "Coimbatore": "कोयंबटूर",
    "Kolkata": "कोलकाता",
    "Hyderabad": "हैदराबाद",
    "Lucknow": "लखनऊ",
    "Kanpur": "कानपुर",
    "Ahmedabad": "अहमदाबाद",
    "Vadodara": "वडोदरा",
    "Bhopal": "भोपाल",
    "Bhubaneswar": "भुवनेश्वर",
    "Kochi": "कोच्चि",
    "Faridabad": "फरीदाबाद",
    "Purnia": "पूर्णिया",
    "Katihar": "कटिहार",
    "Bodh Gaya": "बोध गया",
    "Chandigarh": "चंडीगढ़",
    "Vijayawada": "विजयवाड़ा"
}

master_index = {
    "states": {},
    "total_wards": 0,
    "total_cities": 0
}

def register_city(state_en, city_en, features, filename):
    state_hi = STATE_TRANSLATIONS.get(state_en, state_en)
    city_hi = CITY_TRANSLATIONS.get(city_en, city_en)
    
    if state_en not in master_index["states"]:
        master_index["states"][state_en] = {
            "name": {"en": state_en, "hi": state_hi},
            "cities": {}
        }
        
    bounds = [999, 999, -999, -999]
    for feat in features:
        geom = feat.get("geometry", {})
        coords = geom.get("coordinates", [])
        def get_bounds(c):
            if not c: return
            if isinstance(c[0], (int, float)):
                bounds[0] = min(bounds[0], c[0])
                bounds[1] = min(bounds[1], c[1])
                bounds[2] = max(bounds[2], c[0])
                bounds[3] = max(bounds[3], c[1])
            else:
                for sub in c: get_bounds(sub)
        get_bounds(coords)
        
    out_path = os.path.join(DATA_DIR, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "type": "FeatureCollection",
            "metadata": {
                "city": {"en": city_en, "hi": city_hi},
                "state": {"en": state_en, "hi": state_hi},
                "ward_count": len(features),
                "bbox": bounds if bounds[0] != 999 else None
            },
            "features": features
        }, f, ensure_ascii=False)
        
    master_index["states"][state_en]["cities"][city_en] = {
        "name": {"en": city_en, "hi": city_hi},
        "ward_count": len(features),
        "file": filename,
        "bbox": bounds if bounds[0] != 999 else None
    }
    master_index["total_wards"] += len(features)
    master_index["total_cities"] += 1
    print(f"Registered {city_en} ({state_en}): {len(features)} wards -> {filename}")

def parse_ward_no(raw_val, idx):
    if raw_val is None: return idx
    digits = re.findall(r'\d+', str(raw_val))
    if digits:
        try: return int(digits[-1])
        except: pass
    return idx

def normalize_features(raw_features, city_en, state_en):
    norm = []
    for idx, f in enumerate(raw_features, start=1):
        if not isinstance(f, dict): continue
        p = f.get("properties", {}) or {}
        g = f.get("geometry", {})
        if not g: continue
        
        raw_ward = (
            p.get("ward_no") or p.get("WARD_NO") or p.get("Ward_No") or 
            p.get("Ward_Number") or p.get("ward_number") or p.get("Ward Num") or 
            p.get("wardnum") or p.get("ward") or p.get("WARD") or 
            p.get("wardcode") or p.get("sourcewardcode") or p.get("KGISWardNo") or idx
        )
        ward_no = parse_ward_no(raw_ward, idx)
        
        name_obj = p.get("name")
        if isinstance(name_obj, dict) and "en" in name_obj:
            name_en = name_obj["en"]
            name_hi = name_obj.get("hi", f"वार्ड संख्या {ward_no}")
        else:
            raw_name = p.get("Ward_Name") or p.get("Ward Name") or p.get("ward_name") or p.get("KGISWardName") or f"Ward No. {ward_no}"
            name_en = str(raw_name)
            name_hi = f"वार्ड संख्या {ward_no}"
            
        councillor_data = p.get("councillor")
        if not isinstance(councillor_data, dict):
            corp_name = p.get("corporator") or p.get("Corporator") or p.get("nameofthecorporator") or "To be updated"
            councillor_data = {
                "name": {"en": str(corp_name), "hi": "अद्यतन किया जाना है" if corp_name == "To be updated" else str(corp_name)},
                "role": {"en": "Councillor", "hi": "पार्षद"},
                "party": {"code": p.get("Party") or "IND", "en": "Independent", "hi": "निर्दलीय"}
            }

        norm.append({
            "type": "Feature",
            "id": p.get("id") or idx,
            "geometry": g,
            "properties": {
                "ward_no": ward_no,
                "name": {"en": name_en, "hi": name_hi},
                "code": str(ward_no),
                "town": city_en,
                "district": city_en,
                "state": state_en,
                "area": p.get("st_area(shape)") or p.get("AREA_SQ_KM") or p.get("AREA") or p.get("Shape_Area"),
                "perimeter": p.get("st_length(shape)") or p.get("PERIM_KM") or p.get("PERIMETER") or p.get("Shape_Leng"),
                "councillor": councillor_data,
                "mayor": p.get("mayor"),
                "mp": p.get("mp"),
                "mla": p.get("mla"),
                "source_properties": p.get("source_properties") or p
            }
        })
    return norm

# 1. Bikaner (from user's file)
if os.path.exists("bikaner_wards_bilingual_2026 (1).json"):
    with open("bikaner_wards_bilingual_2026 (1).json") as f:
        d = json.load(f)
    register_city("Rajasthan", "Bikaner", d["features"], "bikaner.json")

# 2. Jaipur
if os.path.exists("jaipur_wards_bilingual_2026.json"):
    with open("jaipur_wards_bilingual_2026.json") as f:
        d = json.load(f)
    register_city("Rajasthan", "Jaipur", d["features"], "jaipur.json")

# 3. Kishangarh
if os.path.exists("data/urban/municipal-boundaries/kishangarh/Kishangarh_Wards.geojson"):
    with open("data/urban/municipal-boundaries/kishangarh/Kishangarh_Wards.geojson") as f:
        d = json.load(f)
    norm = normalize_features(d["features"], "Kishangarh", "Rajasthan")
    register_city("Rajasthan", "Kishangarh", norm, "kishangarh.json")

# 4. Extract other Rajasthan and Indian cities from LivingAtlas_Wards
living_path = "/Users/home/.gemini/antigravity/brain/bd5a614a-57e0-4712-8d76-2db7ead5dbff/scratch/LivingAtlas_Wards.geojsonl"
if os.path.exists(living_path):
    town_groups = {}
    with open(living_path) as f:
        for line in f:
            d = json.loads(line)
            p = d.get("properties", {})
            st = p.get("state")
            t = p.get("townname")
            if not st or not t: continue
            
            # Group selected key cities
            key = (st, t)
            if key not in town_groups:
                town_groups[key] = []
            town_groups[key].append(d)
            
    # Process Rajasthan key cities
    for (st, t), feats in town_groups.items():
        if st == "Rajasthan" and t in ["Jodhpur North", "Jodhpur South", "Ajmer", "Kota-South", "Kota-North", "Udaipur", "Bhilwara", "Alwar", "Sikar", "Bharatpur", "Pali"]:
            clean_city = t.replace("-", " ")
            norm = normalize_features(feats, clean_city, "Rajasthan")
            fname = clean_city.lower().replace(" ", "_") + ".json"
            register_city("Rajasthan", clean_city, norm, fname)

# 5. Process local municipal boundaries for major cities
city_map = [
    ("Delhi", "Delhi", "data/urban/municipal-boundaries/delhi/Delhi_Wards.geojson", "delhi.json"),
    ("Maharashtra", "Mumbai", "data/urban/municipal-boundaries/mumbai/bmc_electoral_wards_2017", "mumbai.json"),
    ("Maharashtra", "Pune", "data/urban/municipal-boundaries/pune/pune-electoral-wards_2022.geojson", "pune.json"),
    ("Maharashtra", "Navi Mumbai", "data/urban/municipal-boundaries/nmmc/NMC_ElectoralWards.geojson", "navi_mumbai.json"),
    ("Maharashtra", "PCMC", "data/urban/municipal-boundaries/pcmc/pcmc-electoral-wards.geojson", "pcmc.json"),
    ("Karnataka", "Bengaluru", "data/urban/municipal-boundaries/bangalore/BBMP.geojson", "bengaluru.json"),
    ("Tamil Nadu", "Chennai", "data/urban/municipal-boundaries/chennai/Wards.geojson", "chennai.json"),
    ("Tamil Nadu", "Coimbatore", "data/urban/municipal-boundaries/coimbatore/Cbe2011Wards.geojson", "coimbatore.json"),
    ("West Bengal", "Kolkata", "data/urban/municipal-boundaries/kolkata/kolkata.geojson", "kolkata.json"),
    ("Telangana", "Hyderabad", "data/urban/municipal-boundaries/hyderabad/ghmc-wards.geojson", "hyderabad.json"),
    ("Uttar Pradesh", "Lucknow", "data/urban/municipal-boundaries/lucknow/Lucknow_ward_boundary.geojson", "lucknow.json"),
    ("Uttar Pradesh", "Kanpur", "data/urban/municipal-boundaries/kanpur/Kanpur_wards.geojson", "kanpur.json"),
    ("Gujarat", "Ahmedabad", "data/urban/municipal-boundaries/ahmedabad/Wards.geojson", "ahmedabad.json"),
    ("Gujarat", "Vadodara", "data/urban/municipal-boundaries/vadodara/vardodara_wards.geojson", "vadodara.json"),
    ("Madhya Pradesh", "Bhopal", "data/urban/municipal-boundaries/bhopal/Bhopal_wards.geojson", "bhopal.json"),
    ("Odisha", "Bhubaneswar", "data/urban/municipal-boundaries/bhubaneswar/Wards.GeoJSON", "bhubaneswar.json"),
    ("Kerala", "Kochi", "data/urban/municipal-boundaries/kochi/KCH_wards.geojson", "kochi.json"),
    ("Haryana", "Faridabad", "data/urban/municipal-boundaries/faridabad/Faridabad_Wards.geojson", "faridabad.json"),
    ("Chandigarh", "Chandigarh", "data/urban/municipal-boundaries/chandigarh/Chandigarh_Wards.geojson", "chandigarh.json"),
    ("Andhra Pradesh", "Vijayawada", "data/urban/municipal-boundaries/vijayawada/Vijayawada_Wards.geojson", "vijayawada.json"),
    ("Bihar", "Purnia", "data/urban/municipal-boundaries/purnia/Purnia_Wards.geojson", "purnia.json"),
    ("Bihar", "Katihar", "data/urban/municipal-boundaries/katihar/Katihar_Wards.geojson", "katihar.json"),
    ("Bihar", "Bodh Gaya", "data/urban/municipal-boundaries/bodh_gaya/Bodh_Gaya_Wards.geojson", "bodh_gaya.json")
]

for st, city, path, fname in city_map:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read().strip()
            feats = []
            if content.startswith("{"):
                try:
                    d = json.loads(content)
                    feats = d.get("features", [])
                except:
                    for line in content.splitlines():
                        if line.strip():
                            try: feats.append(json.loads(line))
                            except: pass
            if feats:
                norm = normalize_features(feats, city, st)
                register_city(st, city, norm, fname)
        except Exception as e:
            print(f"Error processing {city}: {e}")

# Save master index
with open(os.path.join(DATA_DIR, "index.json"), "w", encoding="utf-8") as f:
    json.dump(master_index, f, ensure_ascii=False, indent=2)

print(f"\n Master index written to {DATA_DIR}/index.json")
print(f"Total States: {len(master_index['states'])}")
print(f"Total Cities: {master_index['total_cities']}")
print(f"Total Wards: {master_index['total_wards']}")
