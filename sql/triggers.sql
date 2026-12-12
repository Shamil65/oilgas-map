USE oilgas_map;
SET NAMES utf8mb4;

DELIMITER $$

CREATE TRIGGER IF NOT EXISTS trg_objects_before_insert
BEFORE INSERT ON objects FOR EACH ROW
BEGIN
    SET NEW.name = NULLIF(TRIM(NEW.name), '');
    SET NEW.address = NULLIF(TRIM(NEW.address), '');
END$$

CREATE TRIGGER IF NOT EXISTS trg_objects_before_update
BEFORE UPDATE ON objects FOR EACH ROW
BEGIN
    IF NOT (NEW.osm_type <=> OLD.osm_type) OR NOT (NEW.osm_id <=> OLD.osm_id)
        OR NEW.coordinate_kind <> OLD.coordinate_kind THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Нельзя менять идентификатор OSM и способ получения координат.';
    END IF;
    SET NEW.name = NULLIF(TRIM(NEW.name), '');
    SET NEW.address = NULLIF(TRIM(NEW.address), '');
END$$

CREATE TRIGGER IF NOT EXISTS trg_organizations_before_insert
BEFORE INSERT ON organizations FOR EACH ROW
BEGIN
    SET NEW.name = TRIM(NEW.name);
    IF NEW.name = '' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Укажите название оператора.';
    END IF;
END$$

CREATE TRIGGER IF NOT EXISTS trg_brands_before_insert
BEFORE INSERT ON brands FOR EACH ROW
BEGIN
    SET NEW.name = TRIM(NEW.name);
    IF NEW.name = '' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Укажите название бренда.';
    END IF;
END$$

CREATE TRIGGER IF NOT EXISTS trg_users_before_insert
BEFORE INSERT ON users FOR EACH ROW
BEGIN
    SET NEW.username = TRIM(NEW.username);
    IF NOT REGEXP_LIKE(NEW.username, '^[A-Za-z0-9._-]{3,64}$', 'c') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Логин должен содержать от 3 до 64 допустимых символов.';
    END IF;
END$$

DELIMITER ;
