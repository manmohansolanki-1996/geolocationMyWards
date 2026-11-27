// Test suite for India GeoData Explorer portal logic
const fs = require('fs');
const assert = require('assert');

// 1. Verify JSON file integrity
const db = JSON.parse(fs.readFileSync('docs/explorer/data/portal_index.json', 'utf-8'));
assert(db.datasets.length === 62, `Expected 62 datasets, got ${db.datasets.length}`);
assert(db.summary.total_states === 35, `Expected 35 states, got ${db.summary.total_states}`);
assert(db.summary.total_districts === 599, `Expected 599 districts, got ${db.summary.total_districts}`);
assert(db.summary.total_police_stations === 16459, `Expected 16,459 police stations, got ${db.summary.total_police_stations}`);
assert(db.summary.total_power_plants === 534, `Expected 534 power plants, got ${db.summary.total_power_plants}`);

// 2. Verify Uttar Pradesh & Uttarakhand in hierarchy
const up = db.hierarchy['Uttar Pradesh'];
assert(up, 'Uttar Pradesh not found in hierarchy');
assert(up.ward_count === 11677, `Expected 11677 UP wards, got ${up.ward_count}`);
assert(up.districts_count === 74, `Expected 74 UP districts, got ${up.districts_count}`);
assert(up.metrics.air_quality_stations === 46, `Expected 46 UP AQ stations, got ${up.metrics.air_quality_stations}`);
assert(up.metrics.police_stations === 1713, `Expected 1713 UP police stations, got ${up.metrics.police_stations}`);

const uk = db.hierarchy['Uttarakhand'];
assert(uk, 'Uttarakhand not found in hierarchy');
assert(uk.ward_count === 1000, `Expected 1000 UK wards, got ${uk.ward_count}`);
assert(uk.districts_count === 13, `Expected 13 UK districts, got ${uk.districts_count}`);

// 3. Verify Categories
const expectedCats = [
  'administrative', 'urban', 'air-quality', 'buildings', 'environment',
  'water', 'police', 'energy', 'infrastructure', 'transport',
  'healthcare', 'education', 'census', 'electoral', 'postal',
  'remote-sensing', 'survey-of-india', 'external'
];

expectedCats.forEach(cat => {
  assert(db.categories[cat], `Missing category metadata for ${cat}`);
});

// 4. Test Filtering and Search logic
function filterDatasets(cat, query) {
  return db.datasets.filter(ds => {
    if (cat !== 'all' && ds.category !== cat) return false;
    if (query) {
      const text = `${ds.title} ${ds.description} ${ds.category} ${ds.id} ${ds.formats.join(' ')} ${ds.sources.map(s => s.authority || s.name).join(' ')}`.toLowerCase();
      if (!text.includes(query.toLowerCase())) return false;
    }
    return true;
  });
}

// Category checks
assert(filterDatasets('all', '').length === 62, 'All filter failed');
assert(filterDatasets('buildings', '').length === 3, 'Buildings filter failed');
assert(filterDatasets('police', '').length === 2, 'Police filter failed');
assert(filterDatasets('energy', '').length === 1, 'Energy filter failed');
assert(filterDatasets('water', '').length === 8, 'Water filter failed');
assert(filterDatasets('administrative', '').length === 9, 'Admin filter failed');

// Search checks
assert(filterDatasets('all', 'police').length >= 2, 'Search police failed');
assert(filterDatasets('all', 'power').length >= 1, 'Search power failed');
assert(filterDatasets('all', 'building').length >= 3, 'Search building failed');
assert(filterDatasets('all', 'air quality').length >= 1, 'Search air quality failed');

console.log('✅ ALL PORTAL LOGIC & DATA VALIDATION TESTS PASSED 100%!');
