#!/usr/bin/env python3
"""
build_full_up_uk_districts.py
Extracts and structures all 74 districts of Uttar Pradesh (11,677 wards)
and all 13 districts of Uttarakhand (1,000 wards) into dedicated, clean GeoJSON files.
Updates index.json with full bilingual Hindi/English metadata, bounding boxes, and town hierarchies.
"""

import json
import os
import re
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'docs', 'wards', 'data')
os.makedirs(DATA_DIR, exist_ok=True)

UP_HI_MAP = {
    "Agra": "आगरा", "Aligarh": "अलीगढ़", "Ambedkar Nagar": "अम्बेडकर नगर", "Amethi": "अमेठी",
    "Amroha": "अमरोहा", "Auraiya": "औरैया", "Ayodhya": "अयोध्या", "Azamgarh": "आजमगढ़",
    "Baghpat": "बागपत", "Bahraich": "बहराइच", "Ballia": "बलिया", "Balrampur": "बलरामपुर",
    "Banda": "बांदा", "Barabanki": "बाराबंकी", "Bareilly": "बरेली", "Basti": "बस्ती",
    "Bhadohi": "भदोही", "Bijnor": "बिजनौर", "Budaun": "बदायूं", "Bulandshahar": "बुलंदशहर",
    "Chandauli": "चंदौली", "Chitrakoot": "चित्रकूट", "Deoria": "देवरिया", "Etah": "एटा",
    "Etawah": "इटावा", "Farrukhabad": "फर्रुखाबाद", "Fatehpur": "फतेहपुर", "Firozabad": "फिरोजाबाद",
    "Gautam Budh Nagar": "गौतम बुद्ध नगर", "Ghaziabad": "गाजियाबाद", "Ghazipur": "गाजीपुर",
    "Gonda": "गोंडा", "Gorakhpur": "गोरखपुर", "Hamirpur": "हमीरपुर", "Hapur": "हापुड़",
    "Hardoi": "हरदोई", "Hathras": "हाथरस", "Jalaun": "जालौन", "Jaunpur": "जौनपुर",
    "Jhansi": "झांसी", "Kannauj": "कन्नौज", "Kanpur": "कानपुर नगर", "Kanpur Dehat": "कानपुर देहात",
    "Kasganj": "कासगंज", "Kaushambi": "कौशाम्बी", "Kheeri": "लखीमपुर खीरी", "Kushinagar": "कुशीनगर",
    "Lalitpur": "ललितपुर", "Lucknow": "लखनऊ", "Mahoba": "महोबा", "Mahrajganj": "महराजगंज",
    "Mainpuri": "मैनपुरी", "Mathura": "मथुरा", "Mau": "मऊ", "Meerut": "मेरठ",
    "Mirzapur-Cum-Vindhyachal": "मिर्ज़ापुर", "Moradabad": "मुरादाबाद", "Muzaffarnagar": "मुजफ्फरनगर",
    "Pilibhit": "पीलीभीत", "Pratapgarh": "प्रतापगढ़", "Prayagraj": "प्रयागराज", "Rae Bareli": "रायबरेली",
    "Rampur": "रामपुर", "Saharanpur": "सहारनपुर", "Sambhal": "संभल", "Sant Kabir Nagar": "संत कबीर नगर",
    "Shahjahanpur": "शाहजहांपुर", "Shamli": "शामली", "Shrawasti": "श्रावस्ती", "Sitapur": "सीतापुर",
    "Sonbhadra": "सोनभद्र", "Sultanpur": "सुलतानपुर", "Unnao": "उन्नाव", "Varanasi": "वाराणसी"
}

UK_HI_MAP = {
    "Dehradun": "देहरादून", "Hardwar": "हरिद्वार", "Nainital": "नैनीताल", "Udhamsingh Nagar": "उधम सिंह नगर",
    "Tehri": "टिहरी गढ़वाल", "Pauri Garhwal": "पौड़ी गढ़वाल", "Pithoragarh": "पिथौरागढ़", "Almora": "अल्मोड़ा",
    "Champawat": "चंपावत", "Chamoli Gopeshwar": "चमोली", "Bageshwar": "बागेश्वर", "Uttarkashi": "उत्तरकाशी",
    "Rudraprayag": "रुद्रप्रयाग"
}

def to_slug(s):
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')

def calculate_bbox(features):
    min_x, min_y = 999.0, 999.0
    max_x, max_y = -999.0, -999.0

    def check(c):
        nonlocal min_x, min_y, max_x, max_y
        if not c or len(c) == 0:
            return
        if isinstance(c[0], (int, float)):
            x, y = float(c[0]), float(c[1])
            min_x = min(min_x, x)
            min_y = min(min_y, y)
            max_x = max(max_x, x)
            max_y = max(max_y, y)
        else:
            for sub in c:
                check(sub)

    for f in features:
        geom = f.get('geometry')
        if geom and 'coordinates' in geom:
            check(geom['coordinates'])

    if min_x == 999.0:
        return [77.5, 25.5, 84.0, 29.5]
    return [round(min_x, 5), round(min_y, 5), round(max_x, 5), round(max_y, 5)]

def process_state(state_name, state_hi, source_file, hi_map, prefix):
    src_path = os.path.join(DATA_DIR, source_file)
    print(f"\n=== Processing {state_name} from {source_file} ===")
    with open(src_path, 'r', encoding='utf-8') as f:
        state_data = json.load(f)

    features = state_data.get('features', [])
    print(f"Total features: {len(features)}")

    # Group by district
    dist_buckets = defaultdict(list)
    for feat in features:
        p = feat.get('properties', {})
        sp = p.get('source_properties', {})
        d = p.get('district') or sp.get('districtname') or 'Unknown'
        dist_buckets[d].append(feat)

    state_districts_index = {}

    for d_name, d_feats in sorted(dist_buckets.items()):
        d_slug = to_slug(d_name)
        d_hi = hi_map.get(d_name, d_name)
        fname = f"{prefix}_{d_slug}.json"
        d_bbox = calculate_bbox(d_feats)

        # Sort features by town and ward_no
        def sort_key(f):
            t = (f.get('properties', {}).get('town') or '')
            wn = f.get('properties', {}).get('ward_no') or 0
            try:
                wn_int = int(wn)
            except:
                wn_int = 9999
            return (t, wn_int)

        d_feats.sort(key=sort_key)

        # Group by town inside district
        town_buckets = defaultdict(list)
        for f in d_feats:
            t = f.get('properties', {}).get('town') or f.get('properties', {}).get('district') or 'Town'
            town_buckets[t].append(f)

        # Generate individual district GeoJSON
        dist_out = {
            'type': 'FeatureCollection',
            'metadata': {
                'district': {'en': d_name, 'hi': d_hi},
                'state': {'en': state_name, 'hi': state_hi},
                'ward_count': len(d_feats),
                'town_count': len(town_buckets),
                'bbox': d_bbox
            },
            'features': d_feats
        }

        dist_path = os.path.join(DATA_DIR, fname)
        with open(dist_path, 'w', encoding='utf-8') as f:
            json.dump(dist_out, f, separators=(',', ':'))

        # Build towns index for index.json
        cities_index = {}
        all_key = f"All Wards ({d_name})"
        cities_index[all_key] = {
            'name': {'en': all_key, 'hi': f"समस्त वार्ड ({d_hi})"},
            'ward_count': len(d_feats),
            'file': fname,
            'district': d_name,
            'bbox': d_bbox
        }

        for t_name, t_feats in sorted(town_buckets.items(), key=lambda x: -len(x[1])):
            t_bbox = calculate_bbox(t_feats)
            t_slug = to_slug(t_name)
            # If large town (>20 wards), also write dedicated town file
            t_fname = fname
            if len(t_feats) >= 30:
                t_fname = f"{t_slug}.json"
                t_path = os.path.join(DATA_DIR, t_fname)
                if not os.path.exists(t_path):
                    with open(t_path, 'w', encoding='utf-8') as f:
                        json.dump({
                            'type': 'FeatureCollection',
                            'metadata': {
                                'city': {'en': t_name, 'hi': t_name},
                                'district': {'en': d_name, 'hi': d_hi},
                                'state': {'en': state_name, 'hi': state_hi},
                                'ward_count': len(t_feats),
                                'bbox': t_bbox
                            },
                            'features': t_feats
                        }, f, separators=(',', ':'))

            cities_index[t_name] = {
                'name': {'en': t_name, 'hi': t_name},
                'ward_count': len(t_feats),
                'file': t_fname,
                'district': d_name,
                'bbox': t_bbox
            }

        state_districts_index[d_name] = {
            'name': {'en': d_name, 'hi': d_hi},
            'ward_count': len(d_feats),
            'file': fname,
            'bbox': d_bbox,
            'cities': cities_index
        }

        print(f"  + {d_name.ljust(26)} ({d_hi.ljust(16)}): {len(d_feats):4} wards, {len(town_buckets):2} ULBs -> {fname}")

    return state_districts_index

def main():
    up_districts = process_state(
        "Uttar Pradesh", "उत्तर प्रदेश", "uttar_pradesh_all.json", UP_HI_MAP, "uttar_pradesh"
    )

    uk_districts = process_state(
        "Uttarakhand", "उत्तराखंड", "uttarakhand_all.json", UK_HI_MAP, "uttarakhand"
    )

    # Update index.json
    index_path = os.path.join(DATA_DIR, 'index.json')
    with open(index_path, 'r', encoding='utf-8') as f:
        master_index = json.load(f)

    # Uttar Pradesh Entry
    total_up_wards = sum(d['ward_count'] for d in up_districts.values())
    master_index['states']['Uttar Pradesh'] = {
        'name': {'en': 'Uttar Pradesh', 'hi': 'उत्तर प्रदेश'},
        'ward_count': total_up_wards,
        'file': 'uttar_pradesh_all.json',
        'bbox': [77.16279, 24.16535, 84.49111, 30.17659],
        'districts': up_districts
    }

    # Uttarakhand Entry
    total_uk_wards = sum(d['ward_count'] for d in uk_districts.values())
    master_index['states']['Uttarakhand'] = {
        'name': {'en': 'Uttarakhand', 'hi': 'उत्तराखंड'},
        'ward_count': total_uk_wards,
        'file': 'uttarakhand_all.json',
        'bbox': [77.56846, 28.71802, 81.04281, 31.45502],
        'districts': uk_districts
    }

    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(master_index, f, indent=2, ensure_ascii=False)

    print(f"\nSuccessfully updated {index_path}!")
    print(f"Uttar Pradesh: {len(up_districts)} districts, {total_up_wards} wards.")
    print(f"Uttarakhand:   {len(uk_districts)} districts, {total_uk_wards} wards.")

if __name__ == '__main__':
    main()
