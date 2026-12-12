import os

import pymysql
from pymysql.cursors import DictCursor


def connect(*, autocommit=True):
    return pymysql.connect(
        host='127.0.0.1', port=3306, database='oilgas_map', user='oilgas_map_app',
        password=os.environ['OILGAS_MAP_DB_PASSWORD'], charset='utf8mb4',
        cursorclass=DictCursor, connect_timeout=5, read_timeout=10,
        write_timeout=15, autocommit=autocommit,
    )
