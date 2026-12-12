USE oilgas_map;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS object_types (
    type_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    code VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    name_ru VARCHAR(160) NOT NULL,
    PRIMARY KEY (type_id),
    CONSTRAINT uq_object_types_code UNIQUE (code)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4;

CREATE TABLE IF NOT EXISTS organizations (
    organization_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    PRIMARY KEY (organization_id)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4;

CREATE TABLE IF NOT EXISTS brands (
    brand_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    PRIMARY KEY (brand_id)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4;

CREATE TABLE IF NOT EXISTS data_sources (
    source_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(120) NOT NULL,
    url VARCHAR(512) NULL,
    license VARCHAR(64) NULL,
    snapshot_at DATETIME NULL COMMENT 'Время среза в UTC',
    PRIMARY KEY (source_id)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4;

CREATE TABLE IF NOT EXISTS objects (
    object_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    osm_type ENUM('node', 'way', 'relation') NULL,
    osm_id BIGINT UNSIGNED NULL,
    name VARCHAR(255) NULL,
    type_id INT UNSIGNED NOT NULL,
    operator_id INT UNSIGNED NULL,
    brand_id INT UNSIGNED NULL,
    source_id INT UNSIGNED NOT NULL,
    latitude DECIMAL(9, 7) NOT NULL,
    longitude DECIMAL(10, 7) NOT NULL,
    coordinate_kind ENUM('node', 'center', 'manual') NOT NULL,
    address VARCHAR(512) NULL,
    ref VARCHAR(128) NULL,
    website TEXT NULL,
    opening_hours TEXT NULL,
    source_url VARCHAR(512) NULL,
    tags_json JSON NOT NULL,
    PRIMARY KEY (object_id),
    CONSTRAINT uq_objects_osm UNIQUE (osm_type, osm_id),
    CONSTRAINT chk_objects_osm_id CHECK (osm_id > 0),
    CONSTRAINT chk_objects_origin CHECK (
        (coordinate_kind = 'manual' AND osm_type IS NULL AND osm_id IS NULL
            AND source_url IS NULL AND name IS NOT NULL AND CHAR_LENGTH(TRIM(name)) > 0)
        OR
        (coordinate_kind IN ('node', 'center') AND osm_type IS NOT NULL AND osm_id IS NOT NULL
            AND source_url IS NOT NULL)
    ),
    CONSTRAINT chk_objects_latitude CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT chk_objects_longitude CHECK (longitude BETWEEN -180 AND 180),
    CONSTRAINT fk_objects_type FOREIGN KEY (type_id)
        REFERENCES object_types (type_id) ON DELETE RESTRICT,
    CONSTRAINT fk_objects_operator FOREIGN KEY (operator_id)
        REFERENCES organizations (organization_id) ON DELETE RESTRICT,
    CONSTRAINT fk_objects_brand FOREIGN KEY (brand_id)
        REFERENCES brands (brand_id) ON DELETE RESTRICT,
    CONSTRAINT fk_objects_source FOREIGN KEY (source_id)
        REFERENCES data_sources (source_id) ON DELETE RESTRICT
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4;

CREATE TABLE IF NOT EXISTS users (
    user_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    username VARCHAR(64) NOT NULL,
    password_hash VARCHAR(255) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    role ENUM('viewer', 'editor', 'admin') NOT NULL DEFAULT 'viewer',
    PRIMARY KEY (user_id),
    CONSTRAINT uq_users_username UNIQUE (username)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4;

INSERT INTO data_sources (name)
SELECT 'Ручной ввод'
WHERE NOT EXISTS (SELECT 1 FROM data_sources WHERE name = 'Ручной ввод' AND url IS NULL);
