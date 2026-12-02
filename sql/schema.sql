-- ----------------------------
-- Table structure for 'batches'
-- ----------------------------

CREATE TABLE IF NOT EXISTS batches
(
    id         TEXT PRIMARY KEY,
    started_at REAL NOT NULL,
    ended_at   REAL,
    status     TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'ended', 'aborted')),
    ldpe_pct   REAL,
    synced_at  REAL
);


-- ----------------------------
-- Table structure for 'readings'
-- ----------------------------

CREATE TABLE IF NOT EXISTS readings
(
    batch_id        TEXT    NOT NULL REFERENCES batches (id) ON DELETE CASCADE,
    seq             INTEGER NOT NULL,
    ts              REAL    NOT NULL,
    phase           TEXT CHECK (phase IN ('heating', 'compression', 'cooling')),
    phase_elapsed_s REAL,
    temp_c          REAL,
    power_kw        REAL,
    pressure_psi    REAL,
    height_cm       REAL,
    PRIMARY KEY (batch_id, seq)
) WITHOUT ROWID;


-- ----------------------------
-- Table structure for 'predictions'
-- ----------------------------

CREATE TABLE IF NOT EXISTS predictions
(
    batch_id               TEXT PRIMARY KEY REFERENCES batches (id) ON DELETE CASCADE,
    strength_mpa           REAL,
    surface_ok             INTEGER CHECK (surface_ok IN (0, 1)),
    surface_score          REAL,
    image_path             TEXT,
    strength_model_version TEXT,
    surface_model_version  TEXT,
    created_at             REAL NOT NULL
);


CREATE INDEX IF NOT EXISTS idx_batches_unsynced
    ON batches (ended_at) WHERE synced_at IS NULL AND status != 'running';
