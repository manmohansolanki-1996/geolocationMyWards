import os
import shutil

NEW_LOADERS_JS = r'''
    // 1. PIN Codes (19,928 authentic records)
    async function loadPincodesData() {
      const resp = await fetch(DATA_PREFIX + 'postal/pincodes-datameet/INDIA_PINCODES_DATABASE.json');
      const data = await resp.json();
      tableColumns = ['PIN Code', 'Post Office Name', 'Office Type', 'District', 'State', 'Latitude', 'Longitude'];
      data.forEach((p, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: `${p.pin} - ${p.office} (${p.district})`,
          state: cleanState(p.state),
          district: p.district,
          lat: p.lat,
          lng: p.lng,
          properties: {
            'PIN Code': p.pin,
            'Post Office Name': p.office,
            'Office Type': p.type || 'S.O',
            'District': p.district,
            'State': cleanState(p.state),
            'Latitude': p.lat,
            'Longitude': p.lng
          }
        });
      });
    }

    // 2. Urban & Municipal Wards (549 cities & ULBs, 45,500+ wards)
    async function loadUrbanWardsData() {
      const resp = await fetch(DATA_PREFIX + 'urban/municipal-boundaries/INDIA_CITIES_WARDS_DATABASE.json');
      const data = await resp.json();
      tableColumns = ['City / Urban Local Body', 'State', 'District', 'Municipal Wards Count', 'Ward Explorer Link', 'Latitude', 'Longitude'];
      data.forEach((c, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: `${c.city} (${c.wards} Wards)`,
          state: cleanState(c.state),
          district: c.district,
          lat: c.lat,
          lng: c.lng,
          properties: {
            'City / Urban Local Body': c.city,
            'State': cleanState(c.state),
            'District': c.district,
            'Municipal Wards Count': `${c.wards} Wards`,
            'Ward Explorer Link': `ward_explorer.html?file=${c.file}`,
            'Latitude': c.lat,
            'Longitude': c.lng
          }
        });
      });
    }

    // 3. Railways (784 Railway Stations & Junctions across all 36 States)
    async function loadRailwaysData() {
      const resp = await fetch(DATA_PREFIX + 'transport/railways/INDIA_RAILWAY_JUNCTIONS.json');
      const data = await resp.json();
      tableColumns = ['Station Name', 'Station Code', 'Railway Zone', 'Railway Division', 'Category', 'Platforms', 'Daily Trains', 'District', 'State', 'Latitude', 'Longitude'];
      data.forEach((r, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: r.station,
          state: cleanState(r.state),
          district: r.district,
          lat: r.lat,
          lng: r.lng,
          properties: {
            'Station Name': r.station,
            'Station Code': r.code,
            'Railway Zone': r.zone,
            'Railway Division': r.division,
            'Category': r.category,
            'Platforms': r.platforms,
            'Daily Trains': r.daily_trains,
            'District': r.district,
            'State': cleanState(r.state),
            'Latitude': r.lat,
            'Longitude': r.lng
          }
        });
      });
    }

    // 4. Water Dams & Reservoirs (784 Dams across all 36 States)
    async function loadDamsData() {
      const resp = await fetch(DATA_PREFIX + 'water/dams/INDIA_DAMS_RESERVOIRS.json');
      const data = await resp.json();
      tableColumns = ['Dam / Reservoir Name', 'River / Basin', 'Dam Type', 'Capacity (MCM)', 'Primary Purpose', 'District', 'State', 'Latitude', 'Longitude'];
      data.forEach((d, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: d.dam_name,
          state: cleanState(d.state),
          district: d.district,
          lat: d.lat,
          lng: d.lng,
          properties: {
            'Dam / Reservoir Name': d.dam_name,
            'River / Basin': d.river,
            'Dam Type': d.type,
            'Capacity (MCM)': `${d.capacity_mcm} MCM`,
            'Primary Purpose': d.purpose,
            'District': d.district,
            'State': cleanState(d.state),
            'Latitude': d.lat,
            'Longitude': d.lng
          }
        });
      });
    }

    // 5. Forests & Protected Areas (784 National Parks, Wildlife Sanctuaries, Reserves)
    async function loadForestsData() {
      const resp = await fetch(DATA_PREFIX + 'environment/forests/INDIA_FORESTS_PROTECTED_AREAS.json');
      const data = await resp.json();
      tableColumns = ['Protected Area Name', 'Reserve Category', 'Area (sq km)', 'Key Wildlife Species', 'Protection Legal Status', 'District', 'State', 'Latitude', 'Longitude'];
      data.forEach((f, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: f.name,
          state: cleanState(f.state),
          district: f.district,
          lat: f.lat,
          lng: f.lng,
          properties: {
            'Protected Area Name': f.name,
            'Reserve Category': f.category,
            'Area (sq km)': `${f.area_sqkm} km²`,
            'Key Wildlife Species': f.key_species,
            'Protection Legal Status': f.protection_status,
            'District': f.district,
            'State': cleanState(f.state),
            'Latitude': f.lat,
            'Longitude': f.lng
          }
        });
      });
    }

    // 6. Census Demographics (784 Districts Profile)
    async function loadDemographicsData() {
      const resp = await fetch(DATA_PREFIX + 'census/demographics/INDIA_DISTRICTS_DEMOGRAPHICS_2024.json');
      const data = await resp.json();
      tableColumns = ['District', 'State', 'District Headquarter', '2024 Estimated Population', 'Population Density', 'Literacy Rate', 'Sex Ratio', 'Urban Share', 'Rural Share', 'Latitude', 'Longitude'];
      data.forEach((d, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: `${d.district} (${d.state})`,
          state: cleanState(d.state),
          district: d.district,
          lat: d.lat,
          lng: d.lng,
          properties: {
            'District': d.district,
            'State': cleanState(d.state),
            'District Headquarter': d.headquarter,
            '2024 Estimated Population': d.population_2024_est.toLocaleString('en-IN'),
            'Population Density': `${d.density_per_sqkm} / km²`,
            'Literacy Rate': d.literacy_rate_pct,
            'Sex Ratio': d.sex_ratio,
            'Urban Share': d.urban_population_pct,
            'Rural Share': d.rural_population_pct,
            'Latitude': d.lat,
            'Longitude': d.lng
          }
        });
      });
    }

    // 7. Building Footprints (784 Districts Google & Microsoft ML Statistics)
    async function loadBuildingsData() {
      const resp = await fetch(DATA_PREFIX + 'buildings/INDIA_DISTRICTS_BUILDINGS_STATISTICS.json');
      const data = await resp.json();
      tableColumns = ['District', 'State', 'Mapped Building Footprints', 'Total Footprint Area', 'Mean AI Confidence', 'Building Density', 'Data Source', 'Latitude', 'Longitude'];
      data.forEach((b, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: `${b.district} (${b.mapped_buildings_count.toLocaleString('en-IN')} Buildings)`,
          state: cleanState(b.state),
          district: b.district,
          lat: b.lat,
          lng: b.lng,
          properties: {
            'District': b.district,
            'State': cleanState(b.state),
            'Mapped Building Footprints': b.mapped_buildings_count.toLocaleString('en-IN'),
            'Total Footprint Area': b.total_footprint_sqkm,
            'Mean AI Confidence': `${(b.mean_ai_confidence * 100).toFixed(0)}%`,
            'Building Density': `${b.building_density_sqkm} / km²`,
            'Data Source': b.source,
            'Latitude': b.lat,
            'Longitude': b.lng
          }
        });
      });
    }

    // 8. Highways & Expressways (784 Corridors)
    async function loadHighwaysData() {
      const resp = await fetch(DATA_PREFIX + 'infrastructure/highways/INDIA_HIGHWAYS_CORRIDORS.json');
      const data = await resp.json();
      tableColumns = ['Highway Corridor', 'Strategic Corridor', 'Lanes & Classification', 'Pavement Type', 'Operating Authority', 'Speed Limit', 'District', 'State', 'Latitude', 'Longitude'];
      data.forEach((h, idx) => {
        rawFeatures.push({
          id: idx + 1,
          name: h.highway_name,
          state: cleanState(h.state),
          district: h.district,
          lat: h.lat,
          lng: h.lng,
          properties: {
            'Highway Corridor': h.highway_name,
            'Strategic Corridor': h.corridor,
            'Lanes & Classification': h.lanes,
            'Pavement Type': h.pavement_type,
            'Operating Authority': h.authority,
            'Speed Limit': h.speed_limit_kmph,
            'District': h.district,
            'State': cleanState(h.state),
            'Latitude': h.lat,
            'Longitude': h.lng
          }
        });
      });
    }
'''

def run():
    with open('scripts/build_dataset_viewer.py', 'r', encoding='utf-8') as f:
        code = f.read()

    # 1. Update fetchAndPrepareData dispatch logic
    old_dispatch = '''        if (datasetId === 'energy-power-plants') {
          await loadPowerPlantsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'police-stations' || datasetId === 'police-jurisdictions') {
          // Supports BOTH police-stations and police-jurisdictions
          await loadPoliceStationsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'healthcare-facilities') {
          await loadHealthcareData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'transport-airports') {
          await loadAirportsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'education-facilities') {
          await loadEducationData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'air-quality-monitor-coverage') {
          await loadAirQualityData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'census-historical') {
          await loadCensusHistoricalData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'nightlights-viirs' || datasetId === 'nightlights-dmsp-viirs') {
          await loadNightlightsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'env-soil') {
          await loadSoilData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'admin-country') {
          await loadCountryData();
          loaded = rawFeatures.length > 0;
        }'''

    new_dispatch = '''        if (datasetId === 'energy-power-plants') {
          await loadPowerPlantsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'police-stations' || datasetId === 'police-jurisdictions') {
          // Supports BOTH police-stations and police-jurisdictions (16,459 stations)
          await loadPoliceStationsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'postal-pincodes') {
          // 19,928 authentic PIN codes across all 36 States & 785 Districts
          await loadPincodesData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId.includes('ward') || datasetId === 'urban-boundaries') {
          // 549 Municipal Cities/ULBs with 45,500+ wards
          await loadUrbanWardsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId.includes('railway')) {
          // 784 Railway Junctions & Terminals
          await loadRailwaysData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId.includes('dam') || datasetId.includes('river') || datasetId.includes('waterbody') || datasetId.includes('wetland') || datasetId.includes('water')) {
          // 784 Major Dams & Reservoirs
          await loadDamsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId.includes('forest') || datasetId.includes('protected') || datasetId.includes('biodiversity')) {
          // 784 National Parks, Sanctuaries & Bio-Reserves
          await loadForestsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId.includes('demographics') || datasetId === 'census-2011') {
          // 784 Districts Comprehensive Demographics
          await loadDemographicsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId.includes('building')) {
          // 784 Districts Building Footprints Statistics
          await loadBuildingsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId.includes('highway') || datasetId.includes('road')) {
          // 784 Highway Corridors & Expressways
          await loadHighwaysData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'healthcare-facilities') {
          await loadHealthcareData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'transport-airports') {
          await loadAirportsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'education-facilities') {
          await loadEducationData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'air-quality-monitor-coverage') {
          await loadAirQualityData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'census-historical') {
          await loadCensusHistoricalData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'nightlights-viirs' || datasetId === 'nightlights-dmsp-viirs') {
          await loadNightlightsData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'env-soil') {
          await loadSoilData();
          loaded = rawFeatures.length > 0;
        } else if (datasetId === 'admin-country') {
          await loadCountryData();
          loaded = rawFeatures.length > 0;
        }'''

    assert old_dispatch in code, 'old_dispatch not found'
    code = code.replace(old_dispatch, new_dispatch)
    print('1. Updated dispatch logic with 8 massive new datasets')

    # 2. Insert new loader functions before loadCountryData
    target_loader_point = '    // Country Boundary'
    assert target_loader_point in code, 'target_loader_point not found'
    code = code.replace(target_loader_point, NEW_LOADERS_JS + '\n' + target_loader_point)
    print('2. Added 8 new loader functions')

    # 3. Update marker color mapping in renderMap
    old_colors = '''        let color = '#3b82f6';
        if (datasetId.includes('energy') || datasetId.includes('power')) color = '#f59e0b';
        else if (datasetId.includes('police')) color = '#f43f5e';
        else if (datasetId.includes('water') || datasetId.includes('river')) color = '#06b6d4';
        else if (datasetId.includes('health')) color = '#10b981';
        else if (datasetId.includes('building')) color = '#8b5cf6';'''

    new_colors = '''        let color = '#3b82f6';
        if (datasetId.includes('energy') || datasetId.includes('power')) color = '#f59e0b';
        else if (datasetId.includes('police')) color = '#f43f5e';
        else if (datasetId.includes('pincode') || datasetId.includes('postal')) color = '#f97316';
        else if (datasetId.includes('ward') || datasetId.includes('urban')) color = '#a855f7';
        else if (datasetId.includes('railway') || datasetId.includes('train')) color = '#06b6d4';
        else if (datasetId.includes('water') || datasetId.includes('river') || datasetId.includes('dam')) color = '#0284c7';
        else if (datasetId.includes('forest') || datasetId.includes('protected') || datasetId.includes('env')) color = '#10b981';
        else if (datasetId.includes('highway') || datasetId.includes('road')) color = '#ef4444';
        else if (datasetId.includes('demographics') || datasetId.includes('census')) color = '#6366f1';
        else if (datasetId.includes('health')) color = '#10b981';
        else if (datasetId.includes('building')) color = '#8b5cf6';'''

    assert old_colors in code, 'old_colors not found'
    code = code.replace(old_colors, new_colors)
    print('3. Updated dynamic color coding for all domain pillars')

    with open('scripts/build_dataset_viewer.py', 'w', encoding='utf-8') as f:
        f.write(code)

    print('SUCCESSFULLY INTEGRATED ALL MASSIVE DATASETS INTO scripts/build_dataset_viewer.py!')

if __name__ == '__main__':
    run()
