USE oilgas_map;

-- 1. Количество объектов и доля каждой категории в каталоге
SELECT t.name_ru AS type_name,
       COUNT(*) AS object_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM objects AS o
JOIN object_types AS t ON t.type_id = o.type_id
GROUP BY t.type_id, t.name_ru
ORDER BY object_count DESC;

-- 2. Восемь операторов с наибольшим числом АЗС и АГЗС
-- Доля считается среди всех заправок с указанным оператором
SELECT org.name AS operator_name,
       COUNT(*) AS station_count,
       COUNT(DISTINCT o.brand_id) AS brand_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS known_share_pct
FROM objects AS o
JOIN object_types AS t ON t.type_id = o.type_id
JOIN organizations AS org ON org.organization_id = o.operator_id
WHERE t.code = 'fuel_station'
GROUP BY org.organization_id, org.name
ORDER BY station_count DESC, org.name
LIMIT 8;

-- 3. Сведения о видах топлива по отметкам в карточках
WITH fuel_types AS (
    SELECT 'АИ-92' AS fuel, '$."fuel:octane_92"' AS tag_path
    UNION ALL SELECT 'АИ-95', '$."fuel:octane_95"'
    UNION ALL SELECT 'Дизель', '$."fuel:diesel"'
    UNION ALL SELECT 'СУГ (LPG)', '$."fuel:lpg"'
), station_fuels AS (
    SELECT f.fuel, JSON_UNQUOTE(JSON_EXTRACT(o.tags_json, f.tag_path)) AS mark
    FROM objects AS o
    JOIN object_types AS t ON t.type_id = o.type_id
    CROSS JOIN fuel_types AS f
    WHERE t.code = 'fuel_station'
)
SELECT fuel,
       COUNT(CASE WHEN mark = 'yes' THEN 1 END) AS tagged_yes,
       COUNT(CASE WHEN mark = 'no' THEN 1 END) AS tagged_no,
       COUNT(*) - COUNT(CASE WHEN mark IN ('yes', 'no') THEN 1 END) AS unknown
FROM station_fuels
GROUP BY fuel
ORDER BY tagged_yes DESC, fuel;

-- 4. Заполненность данных по категориям объектов
SELECT t.name_ru AS type_name,
       COUNT(*) AS object_count,
       COUNT(o.name) AS with_name,
       COUNT(o.operator_id) AS with_operator,
       COUNT(o.brand_id) AS with_brand,
       COUNT(o.address) AS with_address,
       ROUND(100.0 * COUNT(o.operator_id) / COUNT(*), 2) AS operator_pct
FROM objects AS o
JOIN object_types AS t ON t.type_id = o.type_id
GROUP BY t.type_id, t.name_ru
ORDER BY object_count DESC;

-- 5. По операторам: АЗС, на которых одновременно отмечены АИ-95 и дизель
WITH station_fuels AS (
    SELECT org.organization_id, org.name AS operator_name,
           JSON_UNQUOTE(JSON_EXTRACT(o.tags_json, '$."fuel:octane_95"')) = 'yes'
           AND JSON_UNQUOTE(JSON_EXTRACT(o.tags_json, '$."fuel:diesel"')) = 'yes' AS has_both
    FROM objects AS o
    JOIN object_types AS t ON t.type_id = o.type_id
    JOIN organizations AS org ON org.organization_id = o.operator_id
    WHERE t.code = 'fuel_station'
)
SELECT operator_name,
       COUNT(*) AS station_count,
       COUNT(CASE WHEN has_both THEN 1 END) AS matching_count,
       ROUND(100.0 * COUNT(CASE WHEN has_both THEN 1 END) / COUNT(*), 2) AS matching_pct
FROM station_fuels
GROUP BY organization_id, operator_name
HAVING matching_count > 0
ORDER BY matching_count DESC, operator_name;
