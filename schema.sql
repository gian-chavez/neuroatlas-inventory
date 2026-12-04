PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS collections (
 id INTEGER PRIMARY KEY, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 name TEXT NOT NULL, institution TEXT NOT NULL, country TEXT, custodian TEXT, contact TEXT,
 species TEXT, estimated_cases INTEGER CHECK(estimated_cases>=0), modalities TEXT NOT NULL DEFAULT '[]',
 tracers TEXT, regions TEXT, coverage TEXT, tissue TEXT, stains TEXT, viability TEXT,
 digitization TEXT, plots TEXT, reconstruction TEXT, mri TEXT, software TEXT, formats TEXT,
 metadata TEXT, reference_space TEXT, publications TEXT, access_conditions TEXT, restrictions TEXT,
 sharing TEXT, support TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS cases (
 id INTEGER PRIMARY KEY, collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
 case_code TEXT NOT NULL, species TEXT, age TEXT, sex TEXT, tracer TEXT, injection_site TEXT,
 injection_volume TEXT, concentration TEXT, survival_time TEXT, fixation TEXT, section_plane TEXT,
 section_thickness TEXT, section_spacing TEXT, available_series TEXT, data_status TEXT, notes TEXT,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(collection_id,case_code)
);
