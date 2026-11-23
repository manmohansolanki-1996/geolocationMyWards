#!/usr/bin/env python3
"""
build_production_bundle.py
Generates a complete, production-ready bundle.js for India Ward Boundary Explorer.
Includes:
- Master Index with all states, 115+ cities, and 16,000+ total wards.
- Preloaded GeoJSON with minified coordinates for:
  - Uttar Pradesh Major Cities & Nagar Nigams:
    - lucknow.json (203 wards)
    - kanpur.json (169 wards)
    - prayagraj.json (222 wards)
    - varanasi.json (107 wards)
    - agra.json (307 wards)
    - ghaziabad.json (219 wards)
    - meerut.json (316 wards)
    - ayodhya.json (169 wards)
    - gorakhpur.json (250 wards)
    - bareilly.json (378 wards)
    - aligarh.json (156 wards)
    - moradabad.json (212 wards)
    - firozabad.json (146 wards)
    - jhansi.json (220 wards)
    - mathura.json (227 wards)
    - saharanpur.json (160 wards)
    - shahjahanpur.json (79 wards)
    - muzaffarnagar.json (190 wards)
    - gautam_buddha_nagar.json (71 wards)
  - Uttarakhand:
    - uttarakhand_all.json (1,000 wards)
    - dehradun.json (100 wards)
    - haridwar.json (60 wards)
    - haldwani.json (60 wards)
    - rishikesh.json (40 wards)
    - roorkee.json (39 wards)
    - rudrapur.json (40 wards)
    - kashipur.json (54 wards)
    - kotdwar.json (40 wards)
    - nainital.json (15 wards)
  - Rajasthan:
    - bikaner.json (80 wards)
    - jaipur.json (150 wards)
  - Delhi:
    - delhi.json (290 wards)
  - Maharashtra:
    - mumbai.json (227 wards)
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'docs', 'wards', 'data')
BUNDLE_PATH = os.path.join(DATA_DIR, 'bundle.js')
INDEX_PATH = os.path.join(DATA_DIR, 'index.json')

PRELOAD_FILES = [
    # Uttar Pradesh Nagar Nigams
    'lucknow.json',
    'kanpur.json',
    'prayagraj.json',
    'varanasi.json',
    'agra.json',
    'ghaziabad.json',
    'meerut.json',
    'ayodhya.json',
    'gorakhpur.json',
    'bareilly.json',
    'aligarh.json',
    'moradabad.json',
    'firozabad.json',
    'jhansi.json',
    'mathura.json',
    'saharanpur.json',
    'shahjahanpur.json',
    'muzaffarnagar.json',
    'gautam_buddha_nagar.json',

    # Uttarakhand
    'uttarakhand_all.json',
    'dehradun.json',
    'haridwar.json',
    'haldwani.json',
    'rishikesh.json',
    'roorkee.json',
    'rudrapur.json',
    'kashipur.json',
    'kotdwar.json',
    'nainital.json',

    # Other Major Metros
    'bikaner.json',
    'jaipur.json',
    'delhi.json',
    'mumbai.json',
]

def round_coords(obj):
    if isinstance(obj, list):
        if len(obj) == 2 and isinstance(obj[0], (int, float)) and isinstance(obj[1], (int, float)):
            return [round(obj[0], 5), round(obj[1], 5)]
        return [round_coords(x) for x in obj]
    return obj

def main():
    print("Building production bundle.js with Uttar Pradesh...")
    with open(INDEX_PATH, 'r', encoding='utf-8') as f:
        master_index = json.load(f)

    preloaded = {}
    total_features = 0

    for fname in PRELOAD_FILES:
        fpath = os.path.join(DATA_DIR, fname)
        if not os.path.exists(fpath):
            print(f"Warning: {fpath} does not exist, skipping.")
            continue
        
        with open(fpath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        feats = data.get('features', [])
        total_features += len(feats)
        for feat in feats:
            geom = feat.get('geometry')
            if geom and 'coordinates' in geom:
                geom['coordinates'] = round_coords(geom['coordinates'])
        
        preloaded[fname] = data
        print(f"  + Preloaded {fname:30}: {len(feats):4} wards")

    bundle_content = (
        "// Production Offline Bundle for India Ward Explorer\n"
        "// Generated with Uttar Pradesh, Uttarakhand, and major Indian cities\n"
        f"window.WARD_MASTER_INDEX = {json.dumps(master_index, separators=(',', ':'))};\n"
        f"window.PRELOADED_CITIES = {json.dumps(preloaded, separators=(',', ':'))};\n"
    )

    with open(BUNDLE_PATH, 'w', encoding='utf-8') as f:
        f.write(bundle_content)

    size_mb = os.path.getsize(BUNDLE_PATH) / (1024 * 1024)
    print(f"\nSuccessfully generated {BUNDLE_PATH} ({size_mb:.2f} MB, {total_features} total wards preloaded across {len(preloaded)} cities)")

if __name__ == '__main__':
    main()
