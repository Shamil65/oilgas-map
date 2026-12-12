<h1 align="center">Карта нефтегазовых объектов Башкортостана</h1>

<p align="center">Учебный проект на FastAPI и MySQL с интерактивной картой, каталогом и SQL-отчётами.</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-306998?style=for-the-badge&amp;logo=python&amp;logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-007F73?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white">
  <img alt="MySQL" src="https://img.shields.io/badge/MySQL-005C84?style=for-the-badge&amp;logo=mysql&amp;logoColor=white">
  <img alt="Jinja" src="https://img.shields.io/badge/Jinja-A32A29?style=for-the-badge&amp;logo=jinja&amp;logoColor=white">
  <img alt="Leaflet" src="https://img.shields.io/badge/Leaflet-376B16?style=for-the-badge&amp;logo=leaflet&amp;logoColor=white">
</p>

![Каталог объектов с фильтрами и картой Башкортостана на учебных данных](docs/map-preview.png)

**В каталоге 16 вымышленных объектов.** Названия, адреса, операторы, характеристики и координаты подобраны для учебных примеров. Точки расположены внутри контура Башкортостана и обозначают условные АЗС, скважины и промышленные площадки.

## Возможности

- Карта и таблица объектов с поиском, фильтрами и отдельными карточками.
- Пять отчётов по типам объектов, операторам АЗС, топливу и заполненности каталога. Кнопка «Выполнить» запускает хранимую процедуру MySQL.
- Три уровня доступа. Первый позволяет просматривать данные и запускать отчёты, второй — добавлять и редактировать объекты, третий — удалять объекты и управлять учётными записями.
- Пять триггеров MySQL для обработки и проверки данных при записи.

## Быстрый запуск

Нужны Windows, Python 3.12 или новее в PATH и MySQL Server 8.0.45 на `127.0.0.1:3306`. SQL-файлы можно выполнить через MySQL Workbench.

```powershell
git clone https://github.com/Shamil65/oilgas-map.git
cd oilgas-map
```

### 1. Подготовить MySQL

Выполните SQL под администратором MySQL. Вместо `REPLACE_WITH_STRONG_PASSWORD` задайте свой пароль для `oilgas_map_app`.

```sql
CREATE DATABASE IF NOT EXISTS oilgas_map CHARACTER SET utf8mb4;
CREATE USER 'oilgas_map_app'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_STRONG_PASSWORD';
GRANT SELECT, INSERT, UPDATE ON oilgas_map.* TO 'oilgas_map_app'@'127.0.0.1';
```

Выполните под тем же администратором файлы по порядку.

1. [Создание таблиц](sql/schema.sql)
2. [Хранимые процедуры](sql/procedures.sql)
3. [Триггеры](sql/triggers.sql)
4. [Заполнение учебными данными](sql/seed.sql)

Выдайте приложению право удаления объектов. Это действие в интерфейсе доступно третьей категории пользователей.

```sql
GRANT DELETE ON oilgas_map.objects TO 'oilgas_map_app'@'127.0.0.1';
```

### 2. Запустить сайт

1. Запустите `start.bat` из корня проекта. Скрипт создаст `.venv` и установит зависимости.
2. Введите пароль `oilgas_map_app`. При первом запуске задайте отдельный пароль для учётной записи сайта `admin`.
3. Откройте [http://127.0.0.1:8001](http://127.0.0.1:8001) и войдите под `admin`. Другие учётные записи можно создать через раздел «Пользователи».

## Источники данных и API

| Данные | Источник |
|---|---|
| Объекты каталога | Вымышленные записи из [sql/seed.sql](sql/seed.sql). |
| Контур Башкортостана | [Граница в OpenStreetMap](https://www.openstreetmap.org/relation/77677), сохранённая в [GeoJSON](data/bashkortostan.geojson). |
| Подложка карты | [OpenStreetMap](https://www.openstreetmap.org/). Leaflet загружает тайлы при просмотре карты. [Правила использования тайлов](https://operations.osmfoundation.org/policies/tiles/). |

Контур и подложка © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Картографические данные доступны по лицензии [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

FastAPI отдаёт объекты по `GET /api/objects`, а контур по `GET /api/boundary` после входа. Документация API открывается на запущенном сайте в [Swagger UI](http://127.0.0.1:8001/docs).

[Пять аналитических запросов для MySQL Workbench](sql/statistika_oilgas_rb.sql) · [Лицензия Leaflet](app/static/leaflet/LICENSE)
