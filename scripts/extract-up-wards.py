#!/usr/bin/env python3
"""
extract-up-wards.py
Extracts, structures, cleans, and indexes all Uttar Pradesh ward boundary data from SBM_Wards.geojsonl.7z and LivingAtlas_Wards.geojsonl.7z.
Generates:
1. Individual city GeoJSON files for all 17 Nagar Nigams and 40+ major district ULBs in UP.
2. uttar_pradesh_all.json (complete statewide collection of UP wards).
3. Updates docs/wards/data/index.json with all UP cities, ward counts, bilingual names, and bounding boxes.
"""

import subprocess
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'docs', 'wards', 'data')
os.makedirs(DATA_DIR, exist_ok=True)

# City mapping configuration: matching rules and bilingual names
CITY_DEFS = [
    {
        'id': 'lucknow',
        'file': 'lucknow.json',
        'name': {'en': 'Lucknow', 'hi': 'लखनऊ'},
        'district': 'Lucknow',
        'matches': ['lucknow m.corp', 'lucknow', 'nagar nigam lucknow']
    },
    {
        'id': 'kanpur',
        'file': 'kanpur.json',
        'name': {'en': 'Kanpur', 'hi': 'कानपुर'},
        'district': 'Kanpur',
        'matches': ['kanpur (m. corp)', 'kanpur m.corp', 'kanpur']
    },
    {
        'id': 'prayagraj',
        'file': 'prayagraj.json',
        'name': {'en': 'Prayagraj (Allahabad)', 'hi': 'प्रयागराज (इलाहाबाद)'},
        'district': 'Prayagraj',
        'matches': ['prayagraj (m.corp)', 'prayagraj', 'allahabad']
    },
    {
        'id': 'varanasi',
        'file': 'varanasi.json',
        'name': {'en': 'Varanasi', 'hi': 'वाराणसी'},
        'district': 'Varanasi',
        'matches': ['varanasinagarnigam', 'varanasi nagar nigam', 'varanasi']
    },
    {
        'id': 'agra',
        'file': 'agra.json',
        'name': {'en': 'Agra', 'hi': 'आगरा'},
        'district': 'Agra',
        'matches': ['agra nagar nigam', 'agra']
    },
    {
        'id': 'ghaziabad',
        'file': 'ghaziabad.json',
        'name': {'en': 'Ghaziabad', 'hi': 'गाजियाबाद'},
        'district': 'Ghaziabad',
        'matches': ['ghaziabad']
    },
    {
        'id': 'meerut',
        'file': 'meerut.json',
        'name': {'en': 'Meerut', 'hi': 'मेरठ'},
        'district': 'Meerut',
        'matches': ['meerut city', 'meerut']
    },
    {
        'id': 'bareilly',
        'file': 'bareilly.json',
        'name': {'en': 'Bareilly', 'hi': 'बरेली'},
        'district': 'Bareilly',
        'matches': ['bareilly (m.crop)', 'bareilly (m.corp)', 'bareilly']
    },
    {
        'id': 'aligarh',
        'file': 'aligarh.json',
        'name': {'en': 'Aligarh', 'hi': 'अलीगढ़'},
        'district': 'Aligarh',
        'matches': ['aligarh (m.corp)', 'aligarh']
    },
    {
        'id': 'gorakhpur',
        'file': 'gorakhpur.json',
        'name': {'en': 'Gorakhpur', 'hi': 'गोरखपुर'},
        'district': 'Gorakhpur',
        'matches': ['gorakhpur (m.corp)', 'gorakhpur']
    },
    {
        'id': 'moradabad',
        'file': 'moradabad.json',
        'name': {'en': 'Moradabad', 'hi': 'मुरादाबाद'},
        'district': 'Moradabad',
        'matches': ['moradabad municipal corporation', 'moradabad']
    },
    {
        'id': 'firozabad',
        'file': 'firozabad.json',
        'name': {'en': 'Firozabad', 'hi': 'फिरोजाबाद'},
        'district': 'Firozabad',
        'matches': ['firozabad municipal corporation', 'firozabad']
    },
    {
        'id': 'saharanpur',
        'file': 'saharanpur.json',
        'name': {'en': 'Saharanpur', 'hi': 'सहारनपुर'},
        'district': 'Saharanpur',
        'matches': ['canacona', 'saharanpur'] # SBM mapped Saharanpur Nagar Nigam under code 800902 / Canacona tag
    },
    {
        'id': 'mathura',
        'file': 'mathura.json',
        'name': {'en': 'Mathura-Vrindavan', 'hi': 'मथुरा-वृंदावन'},
        'district': 'Mathura',
        'matches': ['mathura vrindavan (m.corp)', 'mathura vrindavan', 'mathura']
    },
    {
        'id': 'ayodhya',
        'file': 'ayodhya.json',
        'name': {'en': 'Ayodhya (Faizabad)', 'hi': 'अयोध्या (फैजाबाद)'},
        'district': 'Ayodhya',
        'matches': ['ayodhya (m.corp)', 'ayodhya', 'faizabad']
    },
    {
        'id': 'jhansi',
        'file': 'jhansi.json',
        'name': {'en': 'Jhansi', 'hi': 'झांसी'},
        'district': 'Jhansi',
        'matches': ['jhansi']
    },
    {
        'id': 'shahjahanpur',
        'file': 'shahjahanpur.json',
        'name': {'en': 'Shahjahanpur', 'hi': 'शाहजहांपुर'},
        'district': 'Shahjahanpur',
        'matches': ['nagar nigam shahjahanpur', 'shahjahanpur']
    },
    {
        'id': 'muzaffarnagar',
        'file': 'muzaffarnagar.json',
        'name': {'en': 'Muzaffarnagar', 'hi': 'मुजफ्फरनगर'},
        'district': 'Muzaffarnagar',
        'matches': ['muzaffarnagar']
    },
    {
        'id': 'loni',
        'file': 'loni.json',
        'name': {'en': 'Loni', 'hi': 'लोनी'},
        'district': 'Ghaziabad',
        'matches': ['loni']
    },
    {
        'id': 'bhadohi',
        'file': 'bhadohi.json',
        'name': {'en': 'Bhadohi', 'hi': 'भदोही'},
        'district': 'Bhadohi',
        'matches': ['bhadohi']
    },
    {
        'id': 'raebareli',
        'file': 'raebareli.json',
        'name': {'en': 'Raebareli', 'hi': 'रायबरेली'},
        'district': 'Raebareli',
        'matches': ['npp raebareli', 'raebareli']
    },
    {
        'id': 'rampur',
        'file': 'rampur.json',
        'name': {'en': 'Rampur', 'hi': 'रामपुर'},
        'district': 'Rampur',
        'matches': ['rampur npp', 'rampur']
    },
    {
        'id': 'mau',
        'file': 'mau.json',
        'name': {'en': 'Mau (Maunath Bhanjan)', 'hi': 'मऊ (मऊनाथ भंजन)'},
        'district': 'Mau',
        'matches': ['maunath bhanjan (npp)', 'maunath bhanjan', 'mau']
    },
    {
        'id': 'hapur',
        'file': 'hapur.json',
        'name': {'en': 'Hapur', 'hi': 'हापुड़'},
        'district': 'Hapur',
        'matches': ['npp hapur', 'hapur']
    },
    {
        'id': 'farrukhabad',
        'file': 'farrukhabad.json',
        'name': {'en': 'Farrukhabad', 'hi': 'फर्रुखाबाद'},
        'district': 'Farrukhabad',
        'matches': ['farrukhabad-cum-fatehgarh (npp)', 'farrukhabad']
    },
    {
        'id': 'etawah',
        'file': 'etawah.json',
        'name': {'en': 'Etawah', 'hi': 'इटावा'},
        'district': 'Etawah',
        'matches': ['npp etawah', 'etawah']
    },
    {
        'id': 'jaunpur',
        'file': 'jaunpur.json',
        'name': {'en': 'Jaunpur', 'hi': 'जौनपुर'},
        'district': 'Jaunpur',
        'matches': ['jaunpur (npp)', 'jaunpur']
    },
    {
        'id': 'mirzapur',
        'file': 'mirzapur.json',
        'name': {'en': 'Mirzapur', 'hi': 'मिर्जापुर'},
        'district': 'Mirzapur',
        'matches': ['mirzapur-cum-vindhyachal (npp)', 'mirzapur']
    },
    {
        'id': 'sambhal',
        'file': 'sambhal.json',
        'name': {'en': 'Sambhal', 'hi': 'संभल'},
        'district': 'Sambhal',
        'matches': ['sambhal npp', 'sambhal']
    },
    {
        'id': 'amroha',
        'file': 'amroha.json',
        'name': {'en': 'Amroha', 'hi': 'अमरोहा'},
        'district': 'Amroha',
        'matches': ['npp amroha', 'amroha']
    },
    {
        'id': 'orai',
        'file': 'orai.json',
        'name': {'en': 'Orai (Jalaun)', 'hi': 'उरई (जालौन)'},
        'district': 'Jalaun',
        'matches': ['orai (npp)', 'orai']
    },
    {
        'id': 'fatehpur',
        'file': 'fatehpur.json',
        'name': {'en': 'Fatehpur', 'hi': 'फतेहपुर'},
        'district': 'Fatehpur',
        'matches': ['fatehpur (npp)', 'fatehpur']
    },
    {
        'id': 'modinagar',
        'file': 'modinagar.json',
        'name': {'en': 'Modinagar', 'hi': 'मोदीनगर'},
        'district': 'Ghaziabad',
        'matches': ['modinagar (npp)', 'modinagar']
    },
    {
        'id': 'unnao',
        'file': 'unnao.json',
        'name': {'en': 'Unnao', 'hi': 'उन्नाव'},
        'district': 'Unnao',
        'matches': ['npp unnao', 'unnao']
    },
    {
        'id': 'mainpuri',
        'file': 'mainpuri.json',
        'name': {'en': 'Mainpuri', 'hi': 'मैनपुरी'},
        'district': 'Mainpuri',
        'matches': ['mainpuri (npp)', 'mainpuri']
    },
    {
        'id': 'bijnor',
        'file': 'bijnor.json',
        'name': {'en': 'Bijnor', 'hi': 'बिजनौर'},
        'district': 'Bijnor',
        'matches': ['bijnor']
    },
    {
        'id': 'banda',
        'file': 'banda.json',
        'name': {'en': 'Banda', 'hi': 'बांदा'},
        'district': 'Banda',
        'matches': ['npp banda', 'banda']
    },
    {
        'id': 'bahraich',
        'file': 'bahraich.json',
        'name': {'en': 'Bahraich', 'hi': 'बहराइच'},
        'district': 'Bahraich',
        'matches': ['bahraich npp', 'bahraich']
    },
    {
        'id': 'sitapur',
        'file': 'sitapur.json',
        'name': {'en': 'Sitapur', 'hi': 'सीतापुर'},
        'district': 'Sitapur',
        'matches': ['sitapur']
    },
    {
        'id': 'lakhimpur',
        'file': 'lakhimpur.json',
        'name': {'en': 'Lakhimpur Kheri', 'hi': 'लखीमपुर खीरी'},
        'district': 'Kheeri',
        'matches': ['lakhimpur (npp)', 'lakhimpur']
    },
    {
        'id': 'barabanki',
        'file': 'barabanki.json',
        'name': {'en': 'Barabanki (Nawabganj)', 'hi': 'बाराबंकी (नवाबगंज)'},
        'district': 'Barabanki',
        'matches': ['nawabganj', 'barabanki']
    },
    {
        'id': 'hathras',
        'file': 'hathras.json',
        'name': {'en': 'Hathras', 'hi': 'हाथरस'},
        'district': 'Hathras',
        'matches': ['hathras (npp)', 'hathras']
    },
    {
        'id': 'pilibhit',
        'file': 'pilibhit.json',
        'name': {'en': 'Pilibhit', 'hi': 'पीलीभीत'},
        'district': 'Pilibhit',
        'matches': ['pilibhit npp', 'pilibhit']
    },
    {
        'id': 'gonda',
        'file': 'gonda.json',
        'name': {'en': 'Gonda', 'hi': 'गोंडा'},
        'district': 'Gonda',
        'matches': ['gonda (npp)', 'gonda']
    },
    {
        'id': 'lalitpur',
        'file': 'lalitpur.json',
        'name': {'en': 'Lalitpur', 'hi': 'ललितपुर'},
        'district': 'Lalitpur',
        'matches': ['lalitpur (npp)', 'lalitpur']
    },
    {
        'id': 'hardoi',
        'file': 'hardoi.json',
        'name': {'en': 'Hardoi', 'hi': 'हरदोई'},
        'district': 'Hardoi',
        'matches': ['hardoi (npp)', 'hardoi']
    },
    {
        'id': 'budaun',
        'file': 'budaun.json',
        'name': {'en': 'Budaun', 'hi': 'बदायूं'},
        'district': 'Budaun',
        'matches': ['budaun (npp)', 'budaun']
    },
    {
        'id': 'deoria',
        'file': 'deoria.json',
        'name': {'en': 'Deoria', 'hi': 'देवरिया'},
        'district': 'Deoria',
        'matches': ['deoria (npp)', 'deoria']
    },
    {
        'id': 'basti',
        'file': 'basti.json',
        'name': {'en': 'Basti', 'hi': 'बस्ती'},
        'district': 'Basti',
        'matches': ['basti (npp)', 'basti']
    },
    {
        'id': 'ballia',
        'file': 'ballia.json',
        'name': {'en': 'Ballia', 'hi': 'बलिया'},
        'district': 'Ballia',
        'matches': ['ballia (npp)', 'ballia']
    },
    {
        'id': 'azamgarh',
        'file': 'azamgarh.json',
        'name': {'en': 'Azamgarh', 'hi': 'आजमगढ़'},
        'district': 'Azamgarh',
        'matches': ['azamgarh (npp)', 'azamgarh']
    },
    {
        'id': 'etah',
        'file': 'etah.json',
        'name': {'en': 'Etah', 'hi': 'एटा'},
        'district': 'Etah',
        'matches': ['etah (npp)', 'etah']
    },
    {
        'id': 'ghazipur',
        'file': 'ghazipur.json',
        'name': {'en': 'Ghazipur', 'hi': 'गाजीपुर'},
        'district': 'Ghazipur',
        'matches': ['ghazipur (npp)', 'ghazipur']
    },
    {
        'id': 'kasganj',
        'file': 'kasganj.json',
        'name': {'en': 'Kasganj', 'hi': 'कासगंज'},
        'district': 'Kasganj',
        'matches': ['kasganj (npp)', 'kasganj']
    },
    {
        'id': 'bulandshahr',
        'file': 'bulandshahr.json',
        'name': {'en': 'Bulandshahr', 'hi': 'बुलंदशहर'},
        'district': 'Bulandshahar',
        'matches': ['bulandshahr', 'bulandshahar']
    },
    {
        'id': 'noida_dadr_jewar',
        'file': 'gautam_buddha_nagar.json',
        'name': {'en': 'Gautam Buddha Nagar (Noida/Dadri/Jewar)', 'hi': 'गौतम बुद्ध नगर (नोएडा/दादरी/जेवर)'},
        'district': 'Gautam Buddha Nagar',
        'matches': ['jewar', 'dadri', 'dankaur', 'noida']
    }
]

def round_coords(obj):
    if isinstance(obj, list):
        if len(obj) == 2 and isinstance(obj[0], (int, float)) and isinstance(obj[1], (int, float)):
            return [round(obj[0], 5), round(obj[1], 5)]
        return [round_coords(x) for x in obj]
    return obj

def calculate_bbox(coords):
    bbox = [999.0, 999.0, -999.0, -999.0]
    def check(c):
        if isinstance(c[0], (int, float)):
            if 65 <= c[0] <= 95 and 20 <= c[1] <= 35:
                bbox[0] = min(bbox[0], c[0])
                bbox[1] = min(bbox[1], c[1])
                bbox[2] = max(bbox[2], c[0])
                bbox[3] = max(bbox[3], c[1])
        else:
            for sub in c: check(sub)
    check(coords)
    if bbox[0] == 999.0: return None
    return bbox

def normalize_text(t):
    return re.sub(r'[^a-z0-9]', '', str(t or '').lower())

def main():
    print("=== Step 1: Loading LivingAtlas UP Features ===")
    living_atlas_cities = {}
    try:
        p_la = subprocess.Popen(['tar', '-xOf', 'LivingAtlas_Wards.geojsonl.7z'], stdout=subprocess.PIPE, text=True, errors='ignore', bufsize=4*1024*1024)
        for line in p_la.stdout:
            if 'uttar pradesh' not in line.lower(): continue
            try:
                feat = json.loads(line)
                props = feat.get('properties', {})
                if 'uttar pradesh' not in (props.get('state') or '').lower(): continue
                town = (props.get('townname') or '').strip().title()
                if town not in living_atlas_cities:
                    living_atlas_cities[town] = []
                
                # Transform to standard schema
                w_code = str(props.get('sourcewardcode') or props.get('ward_lgd_code') or len(living_atlas_cities[town]) + 1)
                w_name = props.get('ward_lgd_name') or f"Ward No. {w_code}"
                
                geom = feat.get('geometry', {})
                coords = round_coords(geom.get('coordinates', []))
                
                std_feat = {
                    'type': 'Feature',
                    'geometry': {'type': geom.get('type', 'Polygon'), 'coordinates': coords},
                    'properties': {
                        'ward_no': int(w_code) if w_code.isdigit() else w_code,
                        'name': {'en': f"Ward No. {w_code}", 'hi': f"वार्ड संख्या {w_code}"},
                        'code': w_code,
                        'town': town,
                        'district': town,
                        'state': 'Uttar Pradesh',
                        'area': props.get('st_area(shape)', 0),
                        'perimeter': props.get('st_length(shape)', 0),
                        'councillor': {'name': {'en': 'To be updated', 'hi': 'अद्यतन किया जाना है'}, 'role': {'en': 'Councillor', 'hi': 'पार्षद'}, 'party': {'code': 'IND', 'en': 'Independent', 'hi': 'निर्दलीय'}},
                        'mayor': None,
                        'mp': {'name': {'en': town, 'hi': town}, 'constituency': {'en': town, 'hi': town}},
                        'mla': None,
                        'source_properties': props
                    }
                }
                living_atlas_cities[town].append(std_feat)
            except Exception:
                continue
        p_la.stdout.close()
        p_la.wait()
        print(f"Loaded LivingAtlas features for {len(living_atlas_cities)} cities.")
    except Exception as e:
        print(f"LivingAtlas read error: {e}")

    print("\n=== Step 2: Streaming SBM_Wards.geojsonl.7z for Uttar Pradesh ===")
    p_sbm = subprocess.Popen(['tar', '-xOf', 'SBM_Wards.geojsonl.7z'], stdout=subprocess.PIPE, text=True, errors='ignore', bufsize=4*1024*1024)

    city_buckets = {c['id']: [] for c in CITY_DEFS}
    all_up_features = []
    total_sbm_up = 0

    # Build regex/match lookup for cities
    city_match_map = []
    for cdef in CITY_DEFS:
        matches = [normalize_text(m) for m in cdef['matches']]
        city_match_map.append((cdef['id'], cdef, matches))

    for line in p_sbm.stdout:
        if 'uttar pradesh' not in line.lower():
            continue
        try:
            feat = json.loads(line)
            props = feat.get('properties', {})
            st = props.get('statename') or ''
            if 'uttar pradesh' not in st.lower():
                continue
            
            total_sbm_up += 1
            geom = feat.get('geometry')
            if not geom or not geom.get('coordinates'):
                continue

            coords = round_coords(geom['coordinates'])
            ulb = props.get('ulbname') or 'Unknown'
            dist = props.get('districtname') or 'Unknown'
            w_name = props.get('wardname') or ''
            w_code = str(props.get('wardcode') or '')
            w_num = int(w_code) if w_code.isdigit() else w_code

            # Bilingual name
            clean_wname = w_name.strip()
            name_en = f"Ward No. {w_code} ({clean_wname})" if clean_wname and clean_wname != str(w_code) else f"Ward No. {w_code}"
            name_hi = f"वार्ड संख्या {w_code}: {clean_wname}" if clean_wname and clean_wname != str(w_code) else f"वार्ड संख्या {w_code}"

            std_feat = {
                'type': 'Feature',
                'geometry': {'type': geom.get('type', 'Polygon'), 'coordinates': coords},
                'properties': {
                    'ward_no': w_num,
                    'name': {'en': name_en, 'hi': name_hi},
                    'code': str(w_code),
                    'town': ulb,
                    'district': dist,
                    'state': 'Uttar Pradesh',
                    'area': props.get('st_area(shape)', 0),
                    'perimeter': props.get('st_perimeter(shape)', 0),
                    'councillor': {
                        'name': {'en': 'To be updated', 'hi': 'अद्यतन किया जाना है'},
                        'role': {'en': 'Councillor', 'hi': 'पार्षद'},
                        'party': {'code': 'IND', 'en': 'Independent', 'hi': 'निर्दलीय'}
                    },
                    'mayor': None,
                    'mp': {'name': {'en': dist, 'hi': dist}, 'constituency': {'en': dist, 'hi': dist}},
                    'mla': None,
                    'source_properties': props
                }
            }

            all_up_features.append(std_feat)

            # Match to specific city bucket
            norm_ulb = normalize_text(ulb)
            norm_dist = normalize_text(dist)

            matched_city_id = None
            for cid, cdef, match_keys in city_match_map:
                for mk in match_keys:
                    if mk in norm_ulb or norm_ulb in mk:
                        matched_city_id = cid
                        break
                    if norm_dist == mk and len(norm_dist) > 3:
                        matched_city_id = cid
                        break
                if matched_city_id:
                    break

            if matched_city_id:
                city_buckets[matched_city_id].append(std_feat)

        except Exception:
            continue

    p_sbm.stdout.close()
    p_sbm.wait()
    print(f"Read {total_sbm_up} total SBM UP features.")
    print(f"Total features collected in all_up_features: {len(all_up_features)}")

    print("\n=== Step 3: Saving City GeoJSON Files ===")
    index_cities_update = {}

    for cdef in CITY_DEFS:
        cid = cdef['id']
        feats = city_buckets[cid]
        cname = cdef['name']['en']

        # Fallback to LivingAtlas if SBM had fewer features
        la_name = cname.split('(')[0].strip()
        if la_name in living_atlas_cities and len(living_atlas_cities[la_name]) > len(feats):
            print(f"  Using LivingAtlas for {cname}: {len(living_atlas_cities[la_name])} wards (vs {len(feats)} in SBM)")
            feats = living_atlas_cities[la_name]

        if not feats:
            print(f"  Warning: No features found for {cname}")
            continue

        # Sort features by ward_no
        def sort_key(f):
            wn = f['properties'].get('ward_no')
            try: return int(wn)
            except: return 9999
        feats.sort(key=sort_key)

        # Compute city bbox
        city_bbox = [999.0, 999.0, -999.0, -999.0]
        for f in feats:
            bb = calculate_bbox(f['geometry']['coordinates'])
            if bb:
                city_bbox[0] = min(city_bbox[0], bb[0])
                city_bbox[1] = min(city_bbox[1], bb[1])
                city_bbox[2] = max(city_bbox[2], bb[2])
                city_bbox[3] = max(city_bbox[3], bb[3])

        if city_bbox[0] == 999.0:
            city_bbox = [77.5, 25.5, 84.0, 29.5]

        out_data = {
            'type': 'FeatureCollection',
            'metadata': {
                'city': cdef['name'],
                'district': cdef['district'],
                'state': {'en': 'Uttar Pradesh', 'hi': 'उत्तर प्रदेश'},
                'ward_count': len(feats),
                'bbox': city_bbox
            },
            'features': feats
        }

        out_path = os.path.join(DATA_DIR, cdef['file'])
        with open(out_path, 'w', encoding='utf-8') as fp:
            json.dump(out_data, fp, separators=(',', ':'))

        size_kb = os.path.getsize(out_path) / 1024
        print(f"  Saved {cdef['file']:30}: {len(feats):4} wards ({size_kb:6.1f} KB)")

        index_cities_update[cname] = {
            'name': cdef['name'],
            'ward_count': len(feats),
            'file': cdef['file'],
            'bbox': city_bbox
        }

    print("\n=== Step 4: Generating Master uttar_pradesh_all.json ===")
    up_bbox = [77.16279, 24.16535, 84.49111, 30.17659]

    # Save statewide collection
    all_up_data = {
        'type': 'FeatureCollection',
        'metadata': {
            'city': {'en': 'All Uttar Pradesh (75 Districts, 650+ ULBs)', 'hi': 'समस्त उत्तर प्रदेश (75 जिले, 650+ नगर निकाय)'},
            'state': {'en': 'Uttar Pradesh', 'hi': 'उत्तर प्रदेश'},
            'ward_count': len(all_up_features),
            'bbox': up_bbox
        },
        'features': all_up_features
    }

    all_up_path = os.path.join(DATA_DIR, 'uttar_pradesh_all.json')
    with open(all_up_path, 'w', encoding='utf-8') as fp:
        json.dump(all_up_data, fp, separators=(',', ':'))

    size_mb = os.path.getsize(all_up_path) / (1024 * 1024)
    print(f"Saved {all_up_path}: {len(all_up_features)} wards ({size_mb:.2f} MB)")

    # Add All Uttar Pradesh to index
    index_cities_update = {
        'All Uttar Pradesh (11,677 Wards)': {
            'name': {'en': 'All Uttar Pradesh (11,677 Wards)', 'hi': 'समस्त उत्तर प्रदेश (11,677 वार्ड)'},
            'ward_count': len(all_up_features),
            'file': 'uttar_pradesh_all.json',
            'bbox': up_bbox
        },
        **index_cities_update
    }

    print("\n=== Step 5: Updating docs/wards/data/index.json ===")
    index_path = os.path.join(DATA_DIR, 'index.json')
    with open(index_path, 'r', encoding='utf-8') as fp:
        master_index = json.load(fp)

    master_index['states']['Uttar Pradesh'] = {
        'name': {'en': 'Uttar Pradesh', 'hi': 'उत्तर प्रदेश'},
        'cities': index_cities_update
    }

    # Recalculate totals
    total_wards = sum(sum(c['ward_count'] for c in s['cities'].values() if not c['file'].endswith('_all.json')) for s in master_index['states'].values())
    total_cities = sum(len(s['cities']) for s in master_index['states'].values())
    master_index['total_wards'] = total_wards
    master_index['total_cities'] = total_cities

    with open(index_path, 'w', encoding='utf-8') as fp:
        json.dump(master_index, fp, indent=2, ensure_ascii=False)

    print(f"Updated {index_path} with {len(index_cities_update)} Uttar Pradesh cities/options!")

if __name__ == '__main__':
    main()
