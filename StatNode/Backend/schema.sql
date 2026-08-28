-- StatNode: database schema
-- Run this once against your Supabase database (SQL Editor, or via psql).

CREATE TABLE IF NOT EXISTS readings (
    id          SERIAL PRIMARY KEY,
    n           REAL NOT NULL,              -- Nitrogen, ppm
    p           REAL NOT NULL,              -- Phosphorus, ppm
    k           REAL NOT NULL,              -- Potassium, ppm
    ph          REAL NOT NULL,              -- pH level
    moisture    REAL NOT NULL,              -- Moisture, %
    temperature REAL,                       -- Temperature, °C (optional - only from 7-in-1 sensors)
    ec          REAL,                       -- Electrical conductivity, µS/cm (optional - only from 7-in-1 sensors)
    soil_texture      TEXT,                 -- Optional - manual ribbon test result, e.g. 'sand', 'loam', 'clay'
    penetrometer_psi  REAL,                 -- Optional - manual penetrometer reading (compaction proxy)
    geom        GEOMETRY(Point, 4326) NOT NULL,  -- GPS location (longitude, latitude), SRID 4326 = standard GPS coordinates
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Speeds up map/location-based queries later (e.g. "readings near this point")
CREATE INDEX IF NOT EXISTS readings_geom_idx ON readings USING GIST (geom);

-- Links a farmer's Telegram account permanently to one plot location, once
-- they've confirmed it via the QR-code flow. Prevents mislinking farmers
-- to the wrong plot's data.
CREATE TABLE IF NOT EXISTS farmer_links (
    telegram_user_id  BIGINT PRIMARY KEY,   -- Telegram's unique user ID
    plot_lat          REAL NOT NULL,        -- The confirmed plot's location
    plot_lng          REAL NOT NULL,
    field_area_ha     REAL NOT NULL DEFAULT 1.0,  -- FIXED: was used by main.py's
                                                    -- /recommendations endpoint but
                                                    -- missing from this schema entirely
    linked_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- If you already have a farmer_links table from before this fix, run this
-- instead of the CREATE TABLE above to safely add the missing column
-- without losing existing data:
-- ALTER TABLE farmer_links ADD COLUMN IF NOT EXISTS field_area_ha REAL NOT NULL DEFAULT 1.0;
