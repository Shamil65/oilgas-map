USE oilgas_map;
SET NAMES utf8mb4;

DELIMITER $$
-- 1. Количество объектов и доля каждой категории в каталоге
CREATE PROCEDURE IF NOT EXISTS get_object_statistics()
    READS SQL DATA
    SQL SECURITY INVOKER
BEGIN
    SELECT t.name_ru AS type_name,
           COUNT(*) AS object_count,
           ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
    FROM objects AS o
    JOIN object_types AS t ON t.type_id = o.type_id
    GROUP BY t.type_id, t.name_ru
    ORDER BY object_count DESC;
END$$

-- 2. Восемь операторов с наибольшим числом АЗС и АГЗС
-- Доля считается среди всех заправок с указанным оператором
CREATE PROCEDURE IF NOT EXISTS get_fuel_station_operators()
    READS SQL DATA
    SQL SECURITY INVOKER
BEGIN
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
END$$

-- 3. Сведения о видах топлива по отметкам в карточках
CREATE PROCEDURE IF NOT EXISTS get_station_fuel_types()
    READS SQL DATA
    SQL SECURITY INVOKER
BEGIN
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
END$$

-- 4. Заполненность данных по категориям объектов
CREATE PROCEDURE IF NOT EXISTS get_catalog_completeness()
    READS SQL DATA
    SQL SECURITY INVOKER
BEGIN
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
END$$

-- 5. По операторам: АЗС, на которых одновременно отмечены АИ-95 и дизель
CREATE PROCEDURE IF NOT EXISTS get_dual_fuel_stations()
    READS SQL DATA
    SQL SECURITY INVOKER
BEGIN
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
END$$

DELIMITER ;

GRANT EXECUTE ON PROCEDURE oilgas_map.get_object_statistics TO 'oilgas_map_app'@'127.0.0.1';
GRANT EXECUTE ON PROCEDURE oilgas_map.get_fuel_station_operators TO 'oilgas_map_app'@'127.0.0.1';
GRANT EXECUTE ON PROCEDURE oilgas_map.get_station_fuel_types TO 'oilgas_map_app'@'127.0.0.1';
GRANT EXECUTE ON PROCEDURE oilgas_map.get_catalog_completeness TO 'oilgas_map_app'@'127.0.0.1';
GRANT EXECUTE ON PROCEDURE oilgas_map.get_dual_fuel_stations TO 'oilgas_map_app'@'127.0.0.1';
