#!/usr/bin/env python3
"""Build unified index for the India GeoData Explorer Portal.

Aggregates:
1. All 62 dataset metadata files across all 15+ domains.
2. Complete file lists, sizes, and download URLs from docs/_data/catalog.yml.
3. Administrative hierarchy: 35 States, 599+ Districts, 3,557+ Cities/Towns.
4. Air Quality coverage metrics by State and District.
5. Police Stations distribution (16,459 stations) by State and District.
6. Energy & Power Plants distribution (534 plants) with capacity and type.
7. Education & Transport facility points.
8. Municipal wards statistics and links.

Outputs:
- docs/explorer/data/portal_index.json
- docs/explorer/portal_data.js (for offline double-click file:// support)
"""

import os
import sys
import glob
import json
import csv
import re

GITHUB_REPO = "manmohansolanki-1996/geolocationMyWards"
RAW_BASE = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main"
RELEASES_BASE = f"https://github.com/yashveeeeeeer/india-geodata/releases/download"

def normalize_name(name):
    if not name:
        return ""
    n = name.strip().lower()
    n = re.sub(r'[^a-z0-9]', '', n)
    return n

STATE_ALIASES = {
    'ap': 'andhrapradesh',
    'andhra': 'andhrapradesh',
    'arunachal': 'arunachalpradesh',
    'assam': 'assam',
    'bihar': 'bihar',
    'chhattisgarh': 'chhattisgarh',
    'cg': 'chhattisgarh',
    'delhi': 'delhi',
    'nctofdelhi': 'delhi',
    'goa': 'goa',
    'gujarat': 'gujarat',
    'haryana': 'haryana',
    'himachal': 'himachalpradesh',
    'himachalpradesh': 'himachalpradesh',
    'hp': 'himachalpradesh',
    'jammuandkashmir': 'jammukashmir',
    'jammu': 'jammukashmir',
    'jk': 'jammukashmir',
    'jharkhand': 'jharkhand',
    'karnataka': 'karnataka',
    'kerala': 'kerala',
    'ladakh': 'ladakh',
    'madhyapradesh': 'madhyapradesh',
    'mp': 'madhyapradesh',
    'maharashtra': 'maharashtra',
    'mh': 'maharashtra',
    'manipur': 'manipur',
    'meghalaya': 'meghalaya',
    'mizoram': 'mizoram',
    'nagaland': 'nagaland',
    'odisha': 'odisha',
    'orissa': 'odisha',
    'punjab': 'punjab',
    'rajasthan': 'rajasthan',
    'rj': 'rajasthan',
    'sikkim': 'sikkim',
    'tamilnadu': 'tamilnadu',
    'tn': 'tamilnadu',
    'telangana': 'telangana',
    'ts': 'telangana',
    'tripura': 'tripura',
    'uttarpradesh': 'uttarpradesh',
    'up': 'uttarpradesh',
    'uttarakhand': 'uttarakhand',
    'uk': 'uttarakhand',
    'westbengal': 'westbengal',
    'wb': 'westbengal',
    'andamanandnicobarislands': 'andamannicobar',
    'andamannicobar': 'andamannicobar',
    'chandigarh': 'chandigarh',
    'dadraandnagarhavelianddamananddiu': 'dadranagarhaveli',
    'puducherry': 'puducherry',
    'pondicherry': 'puducherry',
}

def clean_state_key(s):
    norm = normalize_name(s)
    return STATE_ALIASES.get(norm, norm)

# Known local files for datasets that can be previewed directly
LOCAL_DATA_FILES = {
    'police-stations': 'data/police/stations/INDIA_POLICE_STATIONS.geojson',
    'energy-power-plants': 'data/energy/power-plants/INDIA_ENERGY_PLANTS.geojson',
    'transport-airports': 'data/transport/airports/INDIA_AIRPORTS_POINTS.geojson',
    'education-facilities': 'data/education/facilities/INDIA_EDUCATION_FACILITIES_POINTS.geojson',
    'air-quality-monitor-coverage': 'data/air-quality/monitor-coverage.csv',
    'electoral-pc': 'data/electoral/parliamentary-constituencies/national/india_pc_2019_simplified.geojson',
    'admin-country': 'data/administrative/country/india-composite.geojson',
    'env-soil': 'data/environment/soil/INDIA_SOIL_MAP_FAO.geojson',
    'census-historical': 'data/census/historical/District_Timeseries_1951-2024.csv',
    'env-flood-atlas': 'data/environment/flood-atlas/State_Wise_flood_risk_data.json',
    'urban-wards': 'docs/wards/index.html'
}

def parse_catalog_yml(path):
    """Robust parser for docs/_data/catalog.yml."""
    if not os.path.exists(path):
        return {}
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    entries = {}
    current = None
    current_files = []
    in_files = False
    file_item = None

    for line in lines:
        stripped = line.rstrip()
        if not stripped or stripped.startswith('#'):
            continue
        
        if stripped.startswith('- name:'):
            if current:
                if file_item:
                    current_files.append(file_item)
                    file_item = None
                current['files'] = current_files
                entries[current['name']] = current
            name_val = stripped.split(':', 1)[1].strip()
            current = {'name': name_val, 'files': []}
            current_files = []
            in_files = False
            file_item = None
            continue
        
        if current is None:
            continue

        indent = len(line) - len(line.lstrip())

        if '  files:' in line:
            in_files = True
            continue

        if in_files:
            if stripped.strip().startswith('- name:'):
                if file_item:
                    current_files.append(file_item)
                fname = stripped.split(':', 1)[1].strip()
                file_item = {'name': fname}
            elif file_item and ':' in stripped:
                k, v = stripped.split(':', 1)
                file_item[k.strip()] = v.strip().strip('\"\'')
            elif indent <= 2 and not stripped.strip().startswith('-'):
                if file_item:
                    current_files.append(file_item)
                    file_item = None
                in_files = False

        if not in_files and ':' in stripped:
            k, v = stripped.split(':', 1)
            k = k.strip()
            v = v.strip().strip('\"\'')
            if k not in current:
                current[k] = v

    if current:
        if file_item:
            current_files.append(file_item)
        current['files'] = current_files
        entries[current['name']] = current

    return entries

def main():
    print("Step 1: Reading catalog.yml and dataset metadata files...")
    catalog_entries = parse_catalog_yml('docs/_data/catalog.yml')
    print(f"Catalog entries parsed: {len(catalog_entries)}")

    meta_files = sorted(glob.glob('data/**/metadata.json', recursive=True))
    datasets = []
    category_counts = {}

    category_display_map = {
        'administrative': {'en': 'Administrative Boundaries', 'hi': 'प्रशासनिक सीमाएँ', 'icon': '🏛️', 'order': 1},
        'urban': {'en': 'Urban & Municipal Wards', 'hi': 'शहरी व नगरपालिका वार्ड', 'icon': '🏙️', 'order': 2},
        'air-quality': {'en': 'Air Quality & Atmosphere', 'hi': 'वायु गुणवत्ता', 'icon': '🌬️', 'order': 3},
        'buildings': {'en': 'Buildings & Footprints', 'hi': 'भवन व इमारतें', 'icon': '🏢', 'order': 4},
        'environment': {'en': 'Environment & Climate', 'hi': 'पर्यावरण एवं जलवायु', 'icon': '🌿', 'order': 5},
        'water': {'en': 'Water & Hydrology', 'hi': 'जल संसाधन व नदियाँ', 'icon': '💧', 'order': 6},
        'police': {'en': 'Police & Public Safety', 'hi': 'पुलिस एवं सुरक्षा', 'icon': '🚓', 'order': 7},
        'energy': {'en': 'Energy & Power', 'hi': 'ऊर्जा व विद्युत संयंत्र', 'icon': '⚡', 'order': 8},
        'infrastructure': {'en': 'Infrastructure & Roads', 'hi': 'बुनियादी ढांचा व सड़कें', 'icon': '🛣️', 'order': 9},
        'transport': {'en': 'Transport & Aviation', 'hi': 'परिवहन व हवाई अड्डे', 'icon': '✈️', 'order': 10},
        'healthcare': {'en': 'Healthcare Facilities', 'hi': 'स्वास्थ्य सेवाएँ', 'icon': '🏥', 'order': 11},
        'education': {'en': 'Education Facilities', 'hi': 'शिक्षा संस्थान', 'icon': '🎓', 'order': 12},
        'census': {'en': 'Census & Demographics', 'hi': 'जनगणना व जनसांख्यिकी', 'icon': '👥', 'order': 13},
        'electoral': {'en': 'Electoral Constituencies', 'hi': 'निर्वाचन क्षेत्र', 'icon': '🗳️', 'order': 14},
        'postal': {'en': 'Postal PIN Codes', 'hi': 'डाक पिन कोड सीमाएं', 'icon': '📮', 'order': 15},
        'remote-sensing': {'en': 'Earth Observation & Nightlights', 'hi': 'रिमोट सेंसिंग व उपग्रह डेटा', 'icon': '🛰️', 'order': 16},
        'survey-of-india': {'en': 'Survey of India Toposheets', 'hi': 'भारतीय सर्वेक्षण विभाग', 'icon': '🗺️', 'order': 17},
        'external': {'en': 'Socioeconomic Platform (SHRUG)', 'hi': 'सामाजिक-आर्थिक डेटा', 'icon': '🌐', 'order': 18},
    }

    for mf in meta_files:
        with open(mf, 'r', encoding='utf-8') as f:
            try:
                meta = json.load(f)
            except Exception as e:
                print(f"Error reading {mf}: {e}")
                continue

        ds_id = meta.get('name', os.path.basename(os.path.dirname(mf)))
        cat = meta.get('category', 'other')
        
        # Determine specific subcategories
        if 'air-quality' in mf:
            cat = 'air-quality'
        elif 'buildings' in mf:
            cat = 'buildings'

        category_counts[cat] = category_counts.get(cat, 0) + 1

        # Use files from catalog.yml if available
        cat_item = catalog_entries.get(ds_id, {})
        files_info = []

        if cat_item.get('files'):
            for fl in cat_item['files']:
                fname = fl.get('name', '')
                fmt = fl.get('format', fname.split('.')[-1] if '.' in fname else 'unknown')
                fsize = fl.get('size', 'N/A')
                durl = fl.get('download_url') or fl.get('url') or f"{RAW_BASE}/{os.path.dirname(mf)}/{fname}"
                files_info.append({
                    'name': fname,
                    'format': fmt,
                    'size': fsize,
                    'description': fl.get('description', ''),
                    'url': durl
                })
        else:
            # Fallback to metadata files
            storage_val = meta.get('storage')
            rel_tag = storage_val.get('release_tag') if isinstance(storage_val, dict) else None
            
            for fl in meta.get('files', []):
                if isinstance(fl, str):
                    fname = fl
                    fmt = fl.split('.')[-1] if '.' in fl else 'unknown'
                    fsize = 'N/A'
                    fdesc = ''
                    fstorage = 'release'
                elif isinstance(fl, dict):
                    fname = fl.get('name') or fl.get('filename') or ''
                    fmt = fl.get('format', 'unknown')
                    fsize = fl.get('size', 'N/A')
                    fdesc = fl.get('description', '')
                    fstorage = fl.get('storage', 'release')
                else:
                    continue

                if fstorage == 'repo':
                    durl = f"{RAW_BASE}/{os.path.dirname(mf)}/{fname}"
                elif rel_tag:
                    durl = f"{RELEASES_BASE}/{rel_tag}/{fname}"
                else:
                    durl = f"https://github.com/yashveeeeeeer/india-geodata/tree/main/{os.path.dirname(mf)}"

                files_info.append({
                    'name': fname,
                    'format': fmt,
                    'size': fsize,
                    'description': fdesc,
                    'url': durl
                })

        sources_info = []
        for s in meta.get('sources', []):
            if isinstance(s, dict):
                sources_info.append({
                    'name': s.get('name', ''),
                    'url': s.get('url', ''),
                    'authority': s.get('authority', '')
                })
            elif isinstance(s, str):
                sources_info.append({
                    'name': s,
                    'url': '',
                    'authority': ''
                })

        lic_val = meta.get('license', 'Open Data License')
        if isinstance(lic_val, dict):
            license_name = lic_val.get('name') or lic_val.get('id') or 'Open Data License'
        else:
            license_name = str(lic_val)

        local_file = LOCAL_DATA_FILES.get(ds_id)
        has_direct_map = local_file is not None

        datasets.append({
            'id': ds_id,
            'title': meta.get('title', ds_id),
            'category': cat,
            'description': meta.get('description', ''),
            'level': meta.get('level', 'national'),
            'spatial_coverage': meta.get('coverage', {}).get('spatial', 'India (national)'),
            'temporal_coverage': meta.get('coverage', {}).get('temporal', 'Recent'),
            'formats': meta.get('formats', ['geojson']),
            'coordinate_system': meta.get('coordinate_system', 'EPSG:4326'),
            'license': license_name,
            'sources': sources_info,
            'files': files_info,
            'local_file': local_file,
            'has_direct_map': has_direct_map,
            'rel_dir': os.path.dirname(mf),
            'last_updated': meta.get('last_updated', '2026')
        })

    print(f"Loaded {len(datasets)} datasets across {len(category_counts)} categories.")

    # Step 2: Read Air Quality monitor coverage
    print("Step 2: Processing Air Quality monitor coverage...")
    aq_by_state = {}
    aq_by_district = {}
    if os.path.exists('data/air-quality/monitor-coverage.csv'):
        with open('data/air-quality/monitor-coverage.csv', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                lvl = row.get('level', '').strip()
                name = row.get('name', '').strip()
                item = {
                    'name': name,
                    'stations': int(row.get('stations') or 0),
                    'cities': int(row.get('cities') or 0),
                    'pct_coverage_50km': float(row.get('pct_area_within_50km') or 0.0),
                    'area_km2': float(row.get('area_km2') or 0.0)
                }
                if lvl == 'state':
                    aq_by_state[clean_state_key(name)] = item
                elif lvl == 'district':
                    aq_by_district[normalize_name(name)] = item

    print(f"AQ state records: {len(aq_by_state)}, district records: {len(aq_by_district)}")

    # Step 3: Police Stations aggregation
    print("Step 3: Processing Police Stations (16,459 points)...")
    police_by_state = {}
    police_by_district = {}
    police_samples = []
    if os.path.exists('data/police/stations/INDIA_POLICE_STATIONS.geojson'):
        with open('data/police/stations/INDIA_POLICE_STATIONS.geojson', 'r', encoding='utf-8') as f:
            p_data = json.load(f)
            feats = p_data.get('features', [])
            for feat in feats:
                props = feat.get('properties', {})
                st = props.get('state', '').strip()
                dist = props.get('district', '').strip()
                
                st_key = clean_state_key(st)
                dist_key = normalize_name(dist)
                
                police_by_state[st_key] = police_by_state.get(st_key, 0) + 1
                police_by_district[dist_key] = police_by_district.get(dist_key, 0) + 1

            # Sample 200 police stations for quick table preview
            for feat in feats[:200]:
                p = feat.get('properties', {})
                police_samples.append({
                    'name': p.get('ps', 'Police Station'),
                    'state': p.get('state', ''),
                    'district': p.get('district', ''),
                    'lat': p.get('latitude'),
                    'lng': p.get('longitude')
                })

    print(f"Police by state: {len(police_by_state)} states, {len(police_by_district)} districts")

    # Step 4: Energy Plants aggregation
    print("Step 4: Processing Energy Plants (534 plants)...")
    energy_by_state = {}
    energy_by_district = {}
    energy_details = []
    if os.path.exists('data/energy/power-plants/INDIA_ENERGY_PLANTS.geojson'):
        with open('data/energy/power-plants/INDIA_ENERGY_PLANTS.geojson', 'r', encoding='utf-8') as f:
            e_data = json.load(f)
            for feat in e_data.get('features', []):
                props = feat.get('properties', {})
                geom = feat.get('geometry', {})
                coords = geom.get('coordinates', [None, None])
                
                pname = props.get('plant_name') or 'Power Plant'
                st = props.get('state', '').strip()
                dist = props.get('district', '').strip()
                ptype = props.get('type', 'thermal')
                cap = props.get('inst_cap', '0')
                try:
                    cap_mw = float(cap)
                except ValueError:
                    cap_mw = 0.0

                st_key = clean_state_key(st)
                dist_key = normalize_name(dist)

                if st_key not in energy_by_state:
                    energy_by_state[st_key] = {'count': 0, 'capacity_mw': 0.0, 'types': {}}
                energy_by_state[st_key]['count'] += 1
                energy_by_state[st_key]['capacity_mw'] += cap_mw
                energy_by_state[st_key]['types'][ptype] = energy_by_state[st_key]['types'].get(ptype, 0) + 1

                if dist_key:
                    if dist_key not in energy_by_district:
                        energy_by_district[dist_key] = {'count': 0, 'capacity_mw': 0.0, 'types': {}}
                    energy_by_district[dist_key]['count'] += 1
                    energy_by_district[dist_key]['capacity_mw'] += cap_mw
                    energy_by_district[dist_key]['types'][ptype] = energy_by_district[dist_key]['types'].get(ptype, 0) + 1

                if coords[0] and coords[1]:
                    energy_details.append({
                        'name': pname,
                        'state': st,
                        'district': dist,
                        'type': ptype,
                        'cap_mw': cap_mw,
                        'lng': round(coords[0], 4),
                        'lat': round(coords[1], 4)
                    })

    print(f"Energy plants: {len(energy_details)} mapped, state count: {len(energy_by_state)}")

    # Step 5: Read Wards Hierarchy from docs/wards/data/index.json
    print("Step 5: Processing Wards Hierarchy...")
    with open('docs/wards/data/index.json', 'r', encoding='utf-8') as f:
        wards_idx = json.load(f)

    states_dict = wards_idx.get('states', {})
    print(f"Found {len(states_dict)} states in wards hierarchy.")

    hierarchy = {}
    total_national_wards = 0
    total_national_cities = 0
    total_national_districts = 0

    for state_name, state_data in sorted(states_dict.items()):
        s_key = clean_state_key(state_name)
        s_aq = aq_by_state.get(s_key, {'stations': 0, 'cities': 0, 'pct_coverage_50km': 0.0})
        s_police = police_by_state.get(s_key, 0)
        s_energy = energy_by_state.get(s_key, {'count': 0, 'capacity_mw': 0.0, 'types': {}})

        s_districts = {}
        for dist_name, dist_data in state_data.get('districts', {}).items():
            d_key = normalize_name(dist_name)
            d_aq = aq_by_district.get(d_key, {'stations': 0, 'cities': 0, 'pct_coverage_50km': 0.0})
            d_police = police_by_district.get(d_key, 0)
            d_energy = energy_by_district.get(d_key, {'count': 0, 'capacity_mw': 0.0, 'types': {}})

            raw_cities = dist_data.get('cities', {})
            clean_cities = []
            for c_name, c_info in raw_cities.items():
                if c_name.startswith('All Wards'):
                    continue
                clean_cities.append({
                    'name': c_name,
                    'name_hi': c_info.get('name', {}).get('hi', c_name),
                    'ward_count': c_info.get('ward_count', 0),
                    'bbox': c_info.get('bbox', [])
                })
            clean_cities.sort(key=lambda x: -x['ward_count'])

            s_districts[dist_name] = {
                'name_en': dist_data.get('name', {}).get('en', dist_name),
                'name_hi': dist_data.get('name', {}).get('hi', dist_name),
                'ward_count': dist_data.get('ward_count', 0),
                'bbox': dist_data.get('bbox', []),
                'cities_count': len(clean_cities),
                'cities': clean_cities,
                'metrics': {
                    'air_quality_stations': d_aq['stations'],
                    'air_quality_monitored_cities': d_aq['cities'],
                    'air_quality_coverage_pct': d_aq['pct_coverage_50km'],
                    'police_stations': d_police,
                    'power_plants': d_energy['count'],
                    'power_capacity_mw': round(d_energy['capacity_mw'], 1)
                }
            }
            total_national_districts += 1
            total_national_cities += len(clean_cities)

        w_count = state_data.get('ward_count', 0)
        total_national_wards += w_count

        hierarchy[state_name] = {
            'name_en': state_data.get('name', {}).get('en', state_name),
            'name_hi': state_data.get('name', {}).get('hi', state_name),
            'ward_count': w_count,
            'bbox': state_data.get('bbox', []),
            'districts_count': len(s_districts),
            'districts': s_districts,
            'metrics': {
                'air_quality_stations': s_aq['stations'],
                'air_quality_monitored_cities': s_aq['cities'],
                'air_quality_coverage_pct': s_aq['pct_coverage_50km'],
                'police_stations': s_police,
                'power_plants': s_energy['count'],
                'power_capacity_mw': round(s_energy['capacity_mw'], 1)
            }
        }

    portal_summary = {
        'total_datasets': len(datasets),
        'total_categories': len(category_counts),
        'total_states': len(hierarchy),
        'total_districts': total_national_districts,
        'total_cities': total_national_cities,
        'total_wards': total_national_wards,
        'total_police_stations': sum(police_by_state.values()),
        'total_power_plants': len(energy_details),
        'total_air_quality_stations': sum(s['stations'] for s in aq_by_state.values()),
        'categories_meta': category_display_map,
        'category_counts': category_counts
    }

    portal_database = {
        'summary': portal_summary,
        'categories': category_display_map,
        'datasets': datasets,
        'hierarchy': hierarchy,
        'sample_power_plants': energy_details[:100],
        'sample_police_stations': police_samples[:100]
    }

    os.makedirs('docs/explorer/data', exist_ok=True)

    json_path = 'docs/explorer/data/portal_index.json'
    print(f"Step 6: Writing {json_path}...")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(portal_database, f, separators=(',', ':'), ensure_ascii=False)
    
    file_size_mb = os.path.getsize(json_path) / (1024 * 1024)
    print(f"Wrote {json_path} ({file_size_mb:.2f} MB)")

    js_path = 'docs/explorer/portal_data.js'
    print(f"Writing {js_path} for offline execution...")
    with open(js_path, 'w', encoding='utf-8') as f:
        f.write("window.GEODATA_PORTAL_DATABASE = ")
        json.dump(portal_database, f, separators=(',', ':'), ensure_ascii=False)
        f.write(";\n")
    js_size_mb = os.path.getsize(js_path) / (1024 * 1024)
    print(f"Wrote {js_path} ({js_size_mb:.2f} MB)")

    print("Portal index build complete!")

if __name__ == '__main__':
    main()
