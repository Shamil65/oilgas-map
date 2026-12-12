USE oilgas_map;
SET NAMES utf8mb4;

START TRANSACTION;

INSERT INTO object_types (code, name_ru)
VALUES ('fuel_station', 'АЗС / АГЗС'),
       ('well', 'Скважина'),
       ('industry_review_required', 'Промышленная площадка')
ON DUPLICATE KEY UPDATE code = object_types.code;

INSERT INTO organizations (name)
SELECT sample.name
FROM (SELECT 'Учебный оператор А' AS name
      UNION ALL SELECT 'Учебный оператор Б'
      UNION ALL SELECT 'Учебный оператор В') AS sample
WHERE NOT EXISTS (SELECT 1 FROM organizations WHERE name = sample.name);

INSERT INTO brands (name)
SELECT sample.name
FROM (SELECT 'Учебная сеть А' AS name
      UNION ALL SELECT 'Учебная сеть Б') AS sample
WHERE NOT EXISTS (SELECT 1 FROM brands WHERE name = sample.name);

INSERT INTO data_sources (name)
SELECT 'Вымышленные учебные данные'
WHERE NOT EXISTS (SELECT 1 FROM data_sources WHERE name = 'Вымышленные учебные данные');

INSERT INTO objects (name, type_id, operator_id, brand_id, source_id, latitude, longitude,
                     coordinate_kind, address, ref, tags_json)
WITH sample (ref, name, type_code, latitude, longitude, operator_name, brand_name, address,
             fuel_92, fuel_95, diesel, lpg) AS (
    SELECT 'U-01', 'Учебная АЗС 01', 'fuel_station', 52.59, 57.29, 'Учебный оператор А', 'Учебная сеть А', 'Учебный проезд, 1', 'yes', 'yes', 'yes', NULL
    UNION ALL SELECT 'U-02', 'Учебная АЗС 02', 'fuel_station', 55.35, 54.99, 'Учебный оператор А', 'Учебная сеть А', 'Учебный проезд, 2', 'yes', 'yes', 'no', NULL
    UNION ALL SELECT 'U-03', 'Учебная АЗС 03', 'fuel_station', 55.60, 55.86, 'Учебный оператор А', 'Учебная сеть А', NULL, 'yes', NULL, 'yes', 'no'
    UNION ALL SELECT 'U-04', 'Учебная АЗС 04', 'fuel_station', 55.05, 56.48, 'Учебный оператор Б', 'Учебная сеть Б', 'Учебный проезд, 4', 'yes', 'yes', 'yes', 'no'
    UNION ALL SELECT 'U-05', 'Учебная АЗС 05', 'fuel_station', 55.56, 55.22, 'Учебный оператор Б', 'Учебная сеть Б', NULL, NULL, 'yes', 'yes', 'yes'
    UNION ALL SELECT 'U-06', 'Учебная АГЗС 06', 'fuel_station', 53.63, 55.73, 'Учебный оператор В', NULL, 'Учебный проезд, 6', 'no', 'no', 'no', 'yes'
    UNION ALL SELECT 'U-07', 'Учебная АЗС 07', 'fuel_station', 53.97, 56.32, NULL, NULL, NULL, 'yes', 'yes', NULL, NULL
    UNION ALL SELECT 'U-08', 'Учебная АГЗС 08', 'fuel_station', 53.19, 56.56, NULL, NULL, NULL, NULL, NULL, NULL, 'yes'
    UNION ALL SELECT 'U-09', 'Учебная скважина 01', 'well', 53.06, 55.21, 'Учебный оператор В', NULL, NULL, NULL, NULL, NULL, NULL
    UNION ALL SELECT 'U-10', 'Учебная скважина 02', 'well', 55.00, 58.07, 'Учебный оператор В', NULL, NULL, NULL, NULL, NULL, NULL
    UNION ALL SELECT 'U-11', 'Учебная скважина 03', 'well', 53.66, 56.54, NULL, NULL, NULL, NULL, NULL, NULL, NULL
    UNION ALL SELECT 'U-12', 'Учебная скважина 04', 'well', 53.63, 56.84, NULL, NULL, NULL, NULL, NULL, NULL, NULL
    UNION ALL SELECT 'U-13', 'Учебная площадка 01', 'industry_review_required', 54.12, 56.42, 'Учебный оператор Б', NULL, NULL, NULL, NULL, NULL, NULL
    UNION ALL SELECT 'U-14', 'Учебная площадка 02', 'industry_review_required', 54.68, 56.77, 'Учебный оператор В', NULL, NULL, NULL, NULL, NULL, NULL
    UNION ALL SELECT 'U-15', 'Учебная площадка 03', 'industry_review_required', 55.03, 54.77, NULL, NULL, NULL, NULL, NULL, NULL, NULL
    UNION ALL SELECT 'U-16', 'Учебная площадка 04', 'industry_review_required', 54.94, 54.54, NULL, NULL, NULL, NULL, NULL, NULL, NULL
), source AS (
    SELECT MIN(source_id) AS source_id FROM data_sources WHERE name = 'Вымышленные учебные данные'
), operators AS (
    SELECT name, MIN(organization_id) AS organization_id FROM organizations GROUP BY name
), catalog_brands AS (
    SELECT name, MIN(brand_id) AS brand_id FROM brands GROUP BY name
)
SELECT sample.name, types.type_id, operators.organization_id, catalog_brands.brand_id, source.source_id,
       sample.latitude, sample.longitude, 'manual', sample.address, sample.ref,
       CASE WHEN sample.type_code = 'fuel_station' THEN
           JSON_MERGE_PATCH(JSON_OBJECT(), JSON_OBJECT('fuel:octane_92', sample.fuel_92,
               'fuel:octane_95', sample.fuel_95, 'fuel:diesel', sample.diesel, 'fuel:lpg', sample.lpg))
           ELSE JSON_OBJECT()
       END
FROM sample
JOIN object_types AS types ON types.code = sample.type_code
CROSS JOIN source
LEFT JOIN operators ON operators.name = sample.operator_name
LEFT JOIN catalog_brands ON catalog_brands.name = sample.brand_name
WHERE NOT EXISTS (SELECT 1 FROM objects AS o WHERE o.source_id = source.source_id AND o.ref = sample.ref)
ORDER BY sample.ref;

COMMIT;
