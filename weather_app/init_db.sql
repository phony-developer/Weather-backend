-- Run this once to create the database before starting the app
-- $ mysql -u root -p < init_db.sql

CREATE DATABASE IF NOT EXISTS weather_app
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE weather_app;

-- SQLAlchemy will auto-create the table on first run via db.create_all().
-- This file is here for reference / manual setup.

CREATE TABLE IF NOT EXISTS weather_records (
    id                  INT AUTO_INCREMENT PRIMARY KEY,

    -- Location
    location_query      VARCHAR(255) NOT NULL,
    resolved_location   VARCHAR(255),
    latitude            FLOAT,
    longitude           FLOAT,
    country             VARCHAR(10),
    timezone            VARCHAR(100),

    -- Date range (user-provided)
    date_from           DATE NOT NULL,
    date_to             DATE NOT NULL,

    -- Weather snapshot
    temperature_c       FLOAT,
    feels_like_c        FLOAT,
    temp_min_c          FLOAT,
    temp_max_c          FLOAT,
    humidity            INT,
    wind_speed_ms       FLOAT,
    wind_direction_deg  INT,
    weather_main        VARCHAR(100),
    weather_description VARCHAR(255),
    weather_icon        VARCHAR(50),
    pressure_hpa        INT,
    visibility_m        INT,
    uv_index            FLOAT,
    cloudiness_pct      INT,

    -- 5-day forecast as JSON
    forecast_json       TEXT,

    -- User notes
    notes               TEXT,

    -- Timestamps
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_country (country),
    INDEX idx_date_from (date_from),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
