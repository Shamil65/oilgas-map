from dataclasses import dataclass


OBJECT_JOINS = '''FROM objects AS o
JOIN object_types AS t ON t.type_id = o.type_id
LEFT JOIN organizations AS org ON org.organization_id = o.operator_id
LEFT JOIN brands AS b ON b.brand_id = o.brand_id'''
OBJECT_DESCRIPTIONS = '''COALESCE(o.name, 'Без названия') AS display_name,
t.name_ru AS type_name, t.code AS type_code, org.name AS operator_name, b.name AS brand_name'''


@dataclass(frozen=True)
class DataTable:
    title: str
    columns: dict[str, str]
    source: str
    order: str
    search_columns: tuple[str, ...] = ()
    selection: str | None = None


DATA_TABLES = {
    'objects': DataTable(
        'Объекты',
        {'object_id': 'ID', 'display_name': 'Название', 'type_name': 'Тип',
         'operator_name': 'Оператор', 'brand_name': 'Бренд', 'latitude': 'Широта', 'longitude': 'Долгота'},
        OBJECT_JOINS, 'o.object_id', selection=f'o.object_id, {OBJECT_DESCRIPTIONS}, o.latitude, o.longitude',
    ),
    'object_types': DataTable(
        'Типы объектов', {'type_id': 'ID', 'code': 'Код', 'name_ru': 'Название'},
        'FROM object_types', 'type_id', ('name_ru', 'code'),
    ),
    'organizations': DataTable(
        'Операторы', {'organization_id': 'ID', 'name': 'Название'},
        'FROM organizations', 'organization_id', ('name',),
    ),
    'brands': DataTable(
        'Бренды', {'brand_id': 'ID', 'name': 'Название'}, 'FROM brands', 'brand_id', ('name',),
    ),
    'data_sources': DataTable(
        'Источники', {'source_id': 'ID', 'name': 'Источник', 'url': 'Адрес',
                      'license': 'Лицензия', 'snapshot_at': 'Дата среза (UTC)'},
        'FROM data_sources', 'source_id', ('name', 'license'),
    ),
}


@dataclass(frozen=True)
class Report:
    title: str
    procedure: str
    columns: dict[str, str]
    note: str = ''


REPORTS = {
    'categories': Report(
        'Категории', 'get_object_statistics',
        {'type_name': 'Категория', 'object_count': 'Объектов', 'share_pct': 'Доля в каталоге, %'},
    ),
    'operators': Report(
        'Операторы АЗС', 'get_fuel_station_operators',
        {'operator_name': 'Оператор', 'station_count': 'Заправок', 'brand_count': 'Брендов',
         'known_share_pct': 'Доля среди заправок с указанным оператором, %'},
        'Показаны восемь операторов с наибольшим числом АЗС и АГЗС.',
    ),
    'fuels': Report(
        'Виды топлива', 'get_station_fuel_types',
        {'fuel': 'Топливо', 'tagged_yes': 'Есть', 'tagged_no': 'Нет', 'unknown': 'Не указано'},
        'У одной заправки может быть несколько видов топлива. «Не указано» означает, что сведений о виде топлива нет.',
    ),
    'completeness': Report(
        'Заполненность карточек', 'get_catalog_completeness',
        {'type_name': 'Категория', 'object_count': 'Объектов', 'with_name': 'С названием',
         'with_operator': 'С оператором', 'with_brand': 'С брендом', 'with_address': 'С адресом',
         'operator_pct': 'Доля с оператором, %'},
    ),
    'dual_fuel': Report(
        'АЗС с АИ-95 и дизелем', 'get_dual_fuel_stations',
        {'operator_name': 'Оператор', 'station_count': 'АЗС в каталоге',
         'matching_count': 'АЗС с обоими видами', 'matching_pct': 'Доля, %'},
        'Учитываются АЗС с указанным оператором, у которых в карточке отмечены оба вида топлива.',
    ),
}
