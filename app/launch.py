from getpass import getpass
import os

import pymysql
import uvicorn

from app.auth import password_hash
from app.db import connect


def prepare_database():
    if not os.environ.get('OILGAS_MAP_DB_PASSWORD'):
        os.environ['OILGAS_MAP_DB_PASSWORD'] = getpass('Пароль MySQL для oilgas_map_app: ')

    with connect() as db, db.cursor() as cursor:
        cursor.execute('SELECT user_id FROM users WHERE role = %s LIMIT 1', ('admin',))
        if cursor.fetchone():
            return

        print('Первый запуск. Создаём администратора сайта с логином admin.')
        while True:
            password = getpass('Придумай пароль для входа на сайт (8–128 символов): ')
            if not 8 <= len(password) <= 128:
                print('Пароль должен содержать от 8 до 128 символов.')
                continue
            if password == getpass('Повтори пароль: '):
                break
            print('Пароли различаются.')
        cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)',
                       ('admin', password_hash(password), 'admin'))
        print('Администратор сайта создан.')


if __name__ == '__main__':
    try:
        prepare_database()
    except pymysql.MySQLError as exc:
        raise SystemExit(f'Не удалось подключиться к MySQL oilgas_map: {exc}') from None
    print('Открой http://127.0.0.1:8001 в браузере.')
    uvicorn.run('app.main:app', host='127.0.0.1', port=8001)
