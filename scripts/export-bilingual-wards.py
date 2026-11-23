#!/usr/bin/env python3
"""Export Indian municipal ward boundaries into bilingual format (matching Bikaner schema).

Reads from LivingAtlas_Wards.geojsonl (.7z) or SBM_Wards.geojsonl (.7z) and
outputs 100% schema-compatible bilingual GeoJSON matching:
`bikaner_wards_bilingual_2026 (1).json`.

Usage:
    python3 scripts/export-bilingual-wards.py --city "Greater Jaipur" --output jaipur_wards_bilingual_2026.json
    python3 scripts/export-bilingual-wards.py --state "Rajasthan" --output rajasthan_wards_bilingual_2026.json
    python3 scripts/export-bilingual-wards.py --list-cities --state "Rajasthan"
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter

# State name translations
STATE_TRANSLATIONS = {
    "Rajasthan": "राजस्थान",
    "Maharashtra": "महाराष्ट्र",
    "Uttar Pradesh": "उत्तर प्रदेश",
    "Delhi": "दिल्ली",
    "Karnataka": "कर्नाटक",
    "Tamil Nadu": "तमिलनाडु",
    "Gujarat": "गुजरात",
    "Madhya Pradesh": "मध्य प्रदेश",
    "West Bengal": "पश्चिम बंगाल",
    "Bihar": "बिहार",
    "Haryana": "हरियाणा",
    "Punjab": "पंजाब",
    "Telangana": "तेलंगाना",
    "Andhra Pradesh": "आंध्र प्रदेश",
    "Kerala": "केरल",
    "Odisha": "ओडिशा",
    "Assam": "असम",
    "Chhattisgarh": "छत्तीसगढ़",
    "Jharkhand": "झारखंड",
    "Uttarakhand": "उत्तराखंड",
    "Himachal Pradesh": "हिमाचल प्रदेश",
    "Goa": "गोवा",
    "Meghalaya": "मेघालय",
    "Tripura": "त्रिपुरा",
    "Manipur": "मणिपुर",
    "Nagaland": "नागालैंड",
    "Mizoram": "मिजोरम",
    "Sikkim": "सिक्किम",
    "Arunachal Pradesh": "अरुणाचल प्रदेश",
    "Jammu and Kashmir": "जम्मू और कश्मीर",
    "Ladakh": "लद्दाख",
    "Chandigarh": "चंडीगढ़"
}

# City name translations
CITY_TRANSLATIONS = {
    "Bikaner": "बीकानेर",
    "Jaipur": "जयपुर",
    "Greater Jaipur": "ग्रेटर जयपुर",
    "Jaipur Heritage": "जयपुर हेरिटेज",
    "Jodhpur": "जोधपुर",
    "Jodhpur North": "जोधपुर उत्तर",
    "Jodhpur South": "जोधपुर दक्षिण",
    "Ajmer": "अजमेर",
    "Kota": "कोटा",
    "Kota-North": "कोटा उत्तर",
    "Kota-South": "कोटा दक्षिण",
    "Udaipur": "उदयपुर",
    "Bhilwara": "भीलवाड़ा",
    "Alwar": "अलवर",
    "Sikar": "सीकर",
    "Bharatpur": "भरतपुर",
    "Pali": "पाली",
    "Delhi": "दिल्ली",
    "Mumbai": "मुंबई",
    "Pune": "पुणे",
    "Bengaluru": "बेंगलुरु",
    "Bangalore": "बेंगलुरु",
    "Chennai": "चेन्नई",
    "Kolkata": "कोलकाता",
    "Hyderabad": "हैदराबाद",
    "Lucknow": "लखनऊ",
    "Kanpur": "कानपुर",
    "Ahmedabad": "अहमदाबाद",
    "Bhopal": "भोपाल",
    "Indore": "इंदौर",
    "Patna": "पटना",
    "Ranchi": "राँची",
    "Chandigarh": "चंडीगढ़"
}

def get_stream(source_path):
    """Return an iterable of lines from either an uncompressed file or .7z archive."""
    if source_path.endswith('.7z'):
        proc = subprocess.Popen(
            ['tar', '-xOf', source_path],
            stdout=subprocess.PIPE,
            text=True,
            bufsize=1024*1024
        )
        return proc.stdout
    elif os.path.exists(source_path):
        return open(source_path, 'r', encoding='utf-8')
    else:
        raise FileNotFoundError(f"Source file not found: {source_path}")

def parse_ward_no(raw_value, default_num):
    if raw_value is None:
        return default_num
    # Extract integer digits
    digits = re.findall(r'\d+', str(raw_value))
    if digits:
        try:
            return int(digits[-1])
        except ValueError:
            pass
    return default_num

def build_bilingual_feature(raw_feature, idx, default_town, default_district, default_state):
    props = raw_feature.get("properties", {})
    geom = raw_feature.get("geometry", {})
    
    town_en = props.get("townname") or props.get("ulbname") or props.get("town") or default_town
    town_hi = CITY_TRANSLATIONS.get(town_en, town_en)
    
    state_en = props.get("state") or props.get("statename") or default_state
    state_hi = STATE_TRANSLATIONS.get(state_en, state_en)
    
    dist_en = props.get("districtname") or props.get("district") or default_district or town_en
    dist_hi = CITY_TRANSLATIONS.get(dist_en, dist_en)
    
    # Ward number
    raw_ward = (
        props.get("wardcode") or props.get("sourcewardcode") or 
        props.get("wardname") or props.get("sourcewardname") or 
        props.get("Ward_No") or idx
    )
    ward_no = parse_ward_no(raw_ward, idx)
    
    obj_id = props.get("objectid") or idx
    feature_id = props.get("id")
    try:
        feature_id = int(feature_id)
    except (ValueError, TypeError):
        feature_id = 91000000 + obj_id

    area = props.get("st_area(shape)") or 0.0
    perimeter = props.get("st_length(shape)") or props.get("st_perimeter(shape)") or 0.0

    return {
        "type": "Feature",
        "id": feature_id,
        "geometry": geom,
        "properties": {
            "objectid": obj_id,
            "id": feature_id,
            "name": {
                "en": f"Ward No. {ward_no}",
                "hi": f"वार्ड संख्या {ward_no}"
            },
            "code": str(ward_no),
            "town": town_en,
            "district": dist_en,
            "state": state_en,
            "link": props.get("link") or "",
            "st_area(shape)": area,
            "st_perimeter(shape)": perimeter,
            "source_properties": props,
            "ward_no": ward_no,
            "councillor": {
                "name": {
                    "en": props.get("corporator") or "To be updated",
                    "hi": "अद्यतन किया जाना है"
                },
                "role": {
                    "en": "Councillor",
                    "hi": "पार्षद"
                },
                "party": {
                    "code": "IND",
                    "en": "Independent",
                    "hi": "निर्दलीय"
                },
                "is_current": None,
                "reported_is_current": True,
                "verification_status": "pending_verified_mapping",
                "verified_at": None,
                "reported_election_year": 2026
            },
            "assembly_constituency_id": None,
            "mla": None,
            "mla_mapping_status": "pending_verified_mapping",
            "mp": {
                "name": {
                    "en": "To be mapped",
                    "hi": "मानचित्रण प्रतीक्षित"
                },
                "role": {
                    "en": "Member of Parliament",
                    "hi": "सांसद"
                },
                "party": {
                    "code": "NA",
                    "en": "Not Available",
                    "hi": "उपलब्ध नहीं"
                },
                "is_current": None,
                "reported_is_current": True,
                "verification_status": "pending_verified_mapping",
                "verified_at": None,
                "constituency": {
                    "en": dist_en,
                    "hi": dist_hi
                }
            },
            "mayor": {
                "name": {
                    "en": "To be mapped",
                    "hi": "मानचित्रण प्रतीक्षित"
                },
                "role": {
                    "en": "Mayor",
                    "hi": "महापौर"
                },
                "party": {
                    "code": "NA",
                    "en": "Not Available",
                    "hi": "उपलब्ध नहीं"
                },
                "is_current": None,
                "reported_is_current": True,
                "verification_status": "pending_verified_mapping",
                "verified_at": None
            },
            "deputy_mayor": {
                "name": {
                    "en": "To be mapped",
                    "hi": "मानचित्रण प्रतीक्षित"
                },
                "role": {
                    "en": "Deputy Mayor",
                    "hi": "उपमहापौर"
                },
                "party": {
                    "code": "NA",
                    "en": "Not Available",
                    "hi": "उपलब्ध नहीं"
                },
                "is_current": None,
                "reported_is_current": True,
                "verification_status": "pending_verified_mapping",
                "verified_at": None
            }
        }
    }

def main():
    parser = argparse.ArgumentParser(description="Export India ward boundaries into bilingual schema.")
    parser.add_argument("--source", default=None, help="Source file (.7z or .geojsonl). Defaults to LivingAtlas_Wards.geojsonl.7z or scratch")
    parser.add_argument("--city", default=None, help="Filter by city/town name (e.g. 'Greater Jaipur', 'Bikaner')")
    parser.add_argument("--state", default=None, help="Filter by state (e.g. 'Rajasthan')")
    parser.add_argument("--output", default=None, help="Output JSON path")
    parser.add_argument("--list-cities", action="store_true", help="List available cities in the source dataset")
    args = parser.parse_args()

    # Determine source file
    source = args.source
    if not source:
        scratch_path = "/Users/home/.gemini/antigravity/brain/bd5a614a-57e0-4712-8d76-2db7ead5dbff/scratch/LivingAtlas_Wards.geojsonl"
        if os.path.exists(scratch_path):
            source = scratch_path
        elif os.path.exists("LivingAtlas_Wards.geojsonl.7z"):
            source = "LivingAtlas_Wards.geojsonl.7z"
        elif os.path.exists("SBM_Wards.geojsonl.7z"):
            source = "SBM_Wards.geojsonl.7z"
        else:
            print("Error: No source file found. Specify with --source.")
            sys.exit(1)

    print(f"Reading from source: {source}...")
    stream = get_stream(source)

    if args.list_cities:
        counts = Counter()
        for line in stream:
            try:
                d = json.loads(line)
                props = d.get("properties", {})
                st = props.get("state") or props.get("statename")
                if args.state and (not st or args.state.lower() not in st.lower()):
                    continue
                town = props.get("townname") or props.get("ulbname") or props.get("town")
                if town:
                    counts[f"{town} ({st})"] += 1
            except Exception:
                pass
        print(f"\nAvailable cities (Total {len(counts)}):")
        for name, cnt in counts.most_common(50):
            print(f"  {name:40} : {cnt} wards")
        return

    features = []
    idx = 0
    matched_towns = set()
    matched_states = set()

    for line in stream:
        try:
            d = json.loads(line)
            props = d.get("properties", {})
            st = props.get("state") or props.get("statename") or ""
            town = props.get("townname") or props.get("ulbname") or props.get("town") or ""

            if args.state and args.state.lower() not in st.lower():
                continue
            if args.city and args.city.lower() not in town.lower():
                continue

            idx += 1
            matched_towns.add(town)
            matched_states.add(st)
            
            feat = build_bilingual_feature(
                d, idx,
                default_town=args.city or (town if town else "City"),
                default_district=town,
                default_state=args.state or (st if st else "India")
            )
            features.append(feat)
        except Exception:
            pass

    if not features:
        print("No matching features found.")
        sys.exit(1)

    city_name = args.city or (list(matched_towns)[0] if len(matched_towns) == 1 else "Multiple Cities")
    state_name = args.state or (list(matched_states)[0] if len(matched_states) == 1 else "India")

    output_collection = {
        "type": "FeatureCollection",
        "metadata": {
            "schema_version": "1.0",
            "city": {
                "en": city_name,
                "hi": CITY_TRANSLATIONS.get(city_name, city_name)
            },
            "state": {
                "en": state_name,
                "hi": STATE_TRANSLATIONS.get(state_name, state_name)
            },
            "country": {
                "en": "India",
                "hi": "भारत"
            },
            "ward_count": len(features),
            "boundary_version": "2025/2026",
            "source": f"Derived from {os.path.basename(source)} with bilingual enrichment"
        },
        "city_representatives": {
            "mayor": None,
            "deputy_mayor": None
        },
        "features": features
    }

    out_path = args.output
    if not out_path:
        safe_name = city_name.lower().replace(" ", "_").replace("-", "_")
        out_path = f"{safe_name}_wards_bilingual_2026.json"

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output_collection, f, ensure_ascii=False, indent=2)

    print(f"Successfully generated: {out_path}")
    print(f"Total wards exported: {len(features)}")
    print(f"Cities included: {', '.join(sorted(list(matched_towns))[:10])}")

if __name__ == "__main__":
    main()
