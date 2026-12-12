import hmac
from decimal import Decimal
from pathlib import Path
import re
import secrets
from urllib.parse import urlencode

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import pymysql
from starlette.middleware.sessions import SessionMiddleware

from app.auth import ROLES, password_hash, verify_password
from app.data_views import DATA_TABLES, OBJECT_DESCRIPTIONS, OBJECT_JOINS, REPORTS
from app.db import connect
from app.region import BOUNDARY, in_bashkortostan

HERE = Path(__file__).resolve().parent
app = FastAPI(title='Нефтегазовые объекты Башкортостана')
app.add_middleware(SessionMiddleware, secret_key=secrets.token_urlsafe(32), same_site='lax', max_age=28_800)
app.mount('/static', StaticFiles(directory=HERE / 'static'), name='static')
views = Jinja2Templates(directory=HERE / 'templates')
PAGE_SIZE = 30


def redirect(path):
    return RedirectResponse(path, status_code=303)


def csrf_token(request):
    if 'csrf' not in request.session:
        request.session['csrf'] = secrets.token_urlsafe(32)
    return request.session['csrf']


def check_csrf(request, supplied):
    expected = request.session.get('csrf', '')
    if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()):
        raise HTTPException(403, 'Форма устарела. Обновите страницу.')


def current_user(request):
    user_id = request.session.get('user_id')
    if not isinstance(user_id, int):
        return None
    with connect() as db, db.cursor() as cursor:
        cursor.execute('SELECT user_id, username, role FROM users WHERE user_id = %s', (user_id,))
        return cursor.fetchone()


def require_user(request, roles=None):
    user = current_user(request)
    if user is None:
        raise HTTPException(303, headers={'Location': '/login'})
    if roles is not None and user['role'] not in roles:
        raise HTTPException(403, 'Недостаточно прав для этого действия.')
    return user


def render(request, name, user=None, status_code=200, **values):
    return views.TemplateResponse(request, name, {
        'user': user, 'roles': ROLES, 'csrf': csrf_token(request), **values,
    }, status_code=status_code)


def filters(q, type_id, operator_id, brand_id):
    conditions, params = [], []
    q = q.strip()[:120]
    if q:
        conditions.append('o.name LIKE %s')
        params.append(f'%{q}%')
    for column, value in (('o.type_id', type_id), ('o.operator_id', operator_id), ('o.brand_id', brand_id)):
        if value is not None:
            conditions.append(column + ' = %s')
            params.append(value)
    return (' WHERE ' + ' AND '.join(conditions) if conditions else ''), params


def filter_ids(*values):
    try:
        return tuple(int(value) if value else None for value in values)
    except ValueError:
        raise HTTPException(422, 'Некорректное значение фильтра.') from None


def dictionaries(cursor):
    cursor.execute('SELECT type_id, name_ru FROM object_types ORDER BY name_ru')
    types = cursor.fetchall()
    cursor.execute('SELECT organization_id, name FROM organizations ORDER BY name')
    operators = cursor.fetchall()
    cursor.execute('SELECT brand_id, name FROM brands ORDER BY name')
    return {'types': types, 'operators': operators, 'brands': cursor.fetchall()}


def get_object(cursor, object_id):
    cursor.execute(f'''SELECT o.*, {OBJECT_DESCRIPTIONS}, src.name AS source_name, src.license, src.snapshot_at
        {OBJECT_JOINS} JOIN data_sources AS src ON src.source_id = o.source_id WHERE o.object_id = %s''', (object_id,))
    obj = cursor.fetchone()
    if obj is None:
        raise HTTPException(404, 'Объект не найден.')
    return obj


@app.get('/login')
def login_page(request: Request):
    return render(request, 'login.html')


@app.post('/login')
def login(request: Request, username: str = Form(max_length=64), password: str = Form(max_length=128), csrf: str = Form()):
    check_csrf(request, csrf)
    with connect() as db, db.cursor() as cursor:
        cursor.execute('SELECT user_id, password_hash FROM users WHERE username = %s', (username.strip(),))
        user = cursor.fetchone()
    if user is None or not verify_password(password, user['password_hash']):
        return render(request, 'login.html', status_code=401, error='Неверный логин или пароль.')
    request.session.clear()
    request.session['user_id'] = user['user_id']
    return redirect('/')


@app.post('/logout')
def logout(request: Request, csrf: str = Form()):
    check_csrf(request, csrf)
    request.session.clear()
    return redirect('/login')


@app.get('/')
def catalog(request: Request, q: str = '', type_id: str = '', operator_id: str = '',
            brand_id: str = '', view: str = 'map', page: int = 1, deleted: bool = False):
    user = require_user(request)
    view = 'list' if view == 'list' else 'map'
    type_id, operator_id, brand_id = filter_ids(type_id, operator_id, brand_id)
    where, params = filters(q, type_id, operator_id, brand_id)
    with connect() as db, db.cursor() as cursor:
        choices = dictionaries(cursor)
        cursor.execute('SELECT COUNT(*) AS total ' + OBJECT_JOINS + where, params)
        count = cursor.fetchone()['total']
        pages = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
        page = min(max(1, page), pages)
        rows = []
        if view == 'list':
            cursor.execute(f'SELECT o.object_id, {OBJECT_DESCRIPTIONS} {OBJECT_JOINS}{where} '
                           'ORDER BY o.name IS NULL, o.name, o.object_id LIMIT %s OFFSET %s',
                           [*params, PAGE_SIZE, (page - 1) * PAGE_SIZE])
            rows = cursor.fetchall()
    query = urlencode({key: value for key, value in {
        'q': q.strip()[:120], 'type_id': type_id, 'operator_id': operator_id, 'brand_id': brand_id,
    }.items() if value is not None and value != ''})
    return render(request, 'catalog.html', user, **choices, q=q.strip()[:120], view=view, rows=rows,
                  type_id=type_id, operator_id=operator_id, brand_id=brand_id,
                  count=count, page=page, pages=pages, query=query, deleted=deleted)


@app.get('/data')
def browse_data(request: Request, dataset: str = 'objects', q: str = '', type_id: str = '',
                operator_id: str = '', brand_id: str = '', page: int = 1):
    user = require_user(request)
    table = DATA_TABLES.get(dataset)
    if table is None:
        raise HTTPException(404, 'Таблица не найдена в каталоге.')

    q = q.strip()[:120]
    object_table = dataset == 'objects'
    if object_table:
        type_id, operator_id, brand_id = filter_ids(type_id, operator_id, brand_id)
        where, params = filters(q, type_id, operator_id, brand_id)
    else:
        type_id = operator_id = brand_id = None
        conditions = [f'{column} LIKE %s' for column in table.search_columns] if q else []
        where = f' WHERE ({" OR ".join(conditions)})' if conditions else ''
        params = [f'%{q}%'] * len(conditions)

    with connect() as db, db.cursor() as cursor:
        choices = dictionaries(cursor) if object_table else {}
        cursor.execute(f'SELECT COUNT(*) AS total {table.source}{where}', params)
        count = cursor.fetchone()['total']
        pages = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
        page = min(max(1, page), pages)
        columns = table.selection or ', '.join(table.columns)
        cursor.execute(f'SELECT {columns} {table.source}{where} ORDER BY {table.order} LIMIT %s OFFSET %s',
                       [*params, PAGE_SIZE, (page - 1) * PAGE_SIZE])
        rows = cursor.fetchall()

    query = urlencode({key: value for key, value in {
        'dataset': dataset, 'q': q, 'type_id': type_id, 'operator_id': operator_id, 'brand_id': brand_id,
    }.items() if value is not None and value != ''})
    return render(request, 'data.html', user, tab='tables', tables=DATA_TABLES, table=table,
                  dataset=dataset, q=q, type_id=type_id, operator_id=operator_id, brand_id=brand_id,
                  count=count, page=page, pages=pages, query=query, rows=rows, **choices)


@app.get('/data/reports')
def data_reports(request: Request):
    user = require_user(request)
    return render(request, 'data.html', user, tab='reports', reports=REPORTS, selected=None)


@app.post('/data/reports')
def run_data_report(request: Request, report: str = Form(), csrf: str = Form()):
    user = require_user(request)
    check_csrf(request, csrf)
    selected = REPORTS.get(report)
    if selected is None:
        raise HTTPException(404, 'Отчёт не найден.')
    with connect() as db, db.cursor() as cursor:
        cursor.callproc(selected.procedure)
        rows = cursor.fetchall()
    return render(request, 'data.html', user, tab='reports', reports=REPORTS,
                  selected=selected, rows=rows)


@app.get('/api/objects')
def map_objects(request: Request, q: str = '', type_id: str = '', operator_id: str = '',
                brand_id: str = ''):
    require_user(request)
    where, params = filters(q, *filter_ids(type_id, operator_id, brand_id))
    with connect() as db, db.cursor() as cursor:
        cursor.execute(f'''SELECT o.object_id, o.latitude, o.longitude, {OBJECT_DESCRIPTIONS}
            {OBJECT_JOINS}{where} ORDER BY o.object_id''', params)
        return cursor.fetchall()


@app.get('/api/boundary')
def boundary(request: Request):
    require_user(request)
    return FileResponse(BOUNDARY, media_type='application/geo+json')


def new_object_form(request, user, obj, error=None):
    with connect() as db, db.cursor() as cursor:
        choices = dictionaries(cursor)
    return render(request, 'object_new.html', user, status_code=400 if error else 200,
                  obj=obj, error=error, **choices)


@app.get('/objects/new')
def new_object(request: Request):
    return new_object_form(request, require_user(request, ('editor', 'admin')), {})


@app.post('/objects/new')
def create_object(request: Request, csrf: str = Form(), name: str = Form(max_length=255),
                  type_id: int = Form(gt=0), latitude: str = Form(max_length=20),
                  longitude: str = Form(max_length=20), operator_id: int = Form(0, ge=0),
                  brand_id: int = Form(0, ge=0), address: str = Form('', max_length=512)):
    user = require_user(request, ('editor', 'admin'))
    check_csrf(request, csrf)
    obj = dict(name=name, type_id=type_id, latitude=latitude, longitude=longitude,
               operator_id=operator_id, brand_id=brand_id, address=address)
    if not name.strip():
        return new_object_form(request, user, obj, 'Введите название объекта.')

    coordinates = (latitude.strip().replace(',', '.'), longitude.strip().replace(',', '.'))
    if not all(re.fullmatch(r'[+-]?[0-9]{1,3}(\.[0-9]{1,7})?', part) for part in coordinates):
        return new_object_form(request, user, obj, 'Введите широту и долготу с точностью до 7 знаков.')
    lat, lon = map(Decimal, coordinates)
    if not in_bashkortostan(lat, lon):
        return new_object_form(request, user, obj, 'Точка должна находиться в Республике Башкортостан.')

    try:
        with connect() as db, db.cursor() as cursor:
            cursor.execute('''INSERT INTO objects
                (name, type_id, operator_id, brand_id, source_id, latitude, longitude, coordinate_kind, address, tags_json)
                SELECT %s, %s, %s, %s, source_id, %s, %s, 'manual', %s, JSON_OBJECT()
                FROM data_sources WHERE name = %s AND url IS NULL ORDER BY source_id LIMIT 1''',
                (name.strip(), type_id, operator_id or None, brand_id or None,
                 lat, lon, address.strip() or None, 'Ручной ввод'))
            if not cursor.rowcount:
                raise HTTPException(503, 'В базе не настроен источник ручного ввода.')
            object_id = cursor.lastrowid
    except pymysql.IntegrityError as exc:
        if exc.args[0] != 1452:
            raise
        return new_object_form(request, user, obj, 'Выберите значения из справочников.')
    return redirect(f'/objects/{object_id}?created=1')


@app.get('/objects/{object_id}')
def object_page(request: Request, object_id: int, edit: bool = False, saved: bool = False, created: bool = False):
    user = require_user(request, ('editor', 'admin') if edit else None)
    with connect() as db, db.cursor() as cursor:
        obj = get_object(cursor, object_id)
        choices = dictionaries(cursor) if edit else {}
    return render(request, 'object.html', user, obj=obj, edit=edit, saved=saved, created=created, **choices)


@app.post('/objects/{object_id}')
def update_object(request: Request, object_id: int, csrf: str = Form(), name: str = Form('', max_length=255),
                  type_id: int = Form(gt=0), operator_id: int = Form(0, ge=0), brand_id: int = Form(0, ge=0),
                  address: str = Form('', max_length=512)):
    user = require_user(request, ('editor', 'admin'))
    check_csrf(request, csrf)
    try:
        with connect() as db, db.cursor() as cursor:
            obj = get_object(cursor, object_id)
            if obj['coordinate_kind'] == 'manual' and not name.strip():
                obj.update(name=name, type_id=type_id, operator_id=operator_id, brand_id=brand_id, address=address)
                return render(request, 'object.html', user, status_code=400, obj=obj, edit=True,
                              error='Введите название объекта.', **dictionaries(cursor))
            cursor.execute('''UPDATE objects SET name = %s, type_id = %s, operator_id = %s,
                brand_id = %s, address = %s WHERE object_id = %s''',
                (name.strip() or None, type_id, operator_id or None, brand_id or None, address.strip() or None, object_id))
    except pymysql.IntegrityError as exc:
        if exc.args[0] != 1452:
            raise
        raise HTTPException(400, 'Выберите значения из справочников.') from None
    return redirect(f'/objects/{object_id}?saved=1')


@app.get('/objects/{object_id}/delete')
def confirm_delete_object(request: Request, object_id: int):
    user = require_user(request, ('admin',))
    with connect() as db, db.cursor() as cursor:
        obj = get_object(cursor, object_id)
    return render(request, 'object_delete.html', user, obj=obj)


@app.post('/objects/{object_id}/delete')
def delete_object(request: Request, object_id: int, csrf: str = Form()):
    user = require_user(request, ('admin',))
    check_csrf(request, csrf)
    with connect() as db, db.cursor() as cursor:
        cursor.execute('''DELETE o FROM objects AS o
            JOIN users AS actor ON actor.user_id = %s AND actor.role = 'admin'
            WHERE o.object_id = %s''', (user['user_id'], object_id))
        if not cursor.rowcount:
            raise HTTPException(404, 'Объект не найден.')
    return redirect('/?view=list&deleted=1')


def user_table(request, user, error=None, saved=False, status_code=200):
    with connect() as db, db.cursor() as cursor:
        cursor.execute('SELECT user_id, username, role FROM users ORDER BY username')
        accounts = cursor.fetchall()
    return render(request, 'users.html', user, status_code=status_code, accounts=accounts, error=error, saved=saved)


@app.get('/users')
def users(request: Request, saved: bool = False):
    return user_table(request, require_user(request, ('admin',)), saved=saved)


@app.post('/users')
def create_account(request: Request, username: str = Form(max_length=64), password: str = Form(max_length=128),
                   role: str = Form(), csrf: str = Form()):
    user = require_user(request, ('admin',))
    check_csrf(request, csrf)
    username = username.strip()
    if not re.fullmatch(r'[A-Za-z0-9._-]{3,64}', username) or len(password) < 8 or role not in ROLES:
        return user_table(request, user, 'Проверьте логин, пароль и роль.', status_code=400)
    try:
        with connect() as db, db.cursor() as cursor:
            cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)',
                           (username, password_hash(password), role))
    except pymysql.IntegrityError as exc:
        if exc.args[0] != 1062:
            raise
        return user_table(request, user, 'Такой логин уже есть.', status_code=409)
    return redirect('/users?saved=1')


@app.post('/users/{user_id}/role')
def change_role(request: Request, user_id: int, role: str = Form(), csrf: str = Form()):
    user = require_user(request, ('admin',))
    check_csrf(request, csrf)
    if role not in ROLES or user_id == user['user_id']:
        return user_table(request, user, 'Операция недоступна для этой учётной записи.', status_code=400)
    with connect() as db, db.cursor() as cursor:
        cursor.execute('''UPDATE users AS target JOIN users AS actor
            ON actor.user_id = %s AND actor.role = 'admin'
            SET target.role = %s WHERE target.user_id = %s AND target.user_id <> actor.user_id''',
            (user['user_id'], role, user_id))
    return redirect('/users?saved=1')
