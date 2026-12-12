const regionMap = document.querySelector('#map');
const statusLine = document.querySelector('#map-status');
const colors = {
    fuel_station: '#1666a2',
    well: '#26734f',
    industry_review_required: '#a45b0e',
};

function showStatus(message) {
    statusLine.textContent = message;
    statusLine.hidden = !message;
}

async function loadJSON(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
}

function popup(object) {
    const content = document.createElement('div');
    content.className = 'map-popup';
    const title = document.createElement('strong');
    title.textContent = object.display_name;
    const type = document.createElement('span');
    type.textContent = object.type_name;
    const link = document.createElement('a');
    link.href = '/objects/' + encodeURIComponent(object.object_id);
    link.textContent = 'Карточка объекта';
    content.append(title, type, link);
    return content;
}

async function drawMap() {
    const map = L.map(regionMap, {preferCanvas: true}).setView([54.5, 56.0], 7);
    map.attributionControl.setPrefix(false);
    let tilesFailed = false;
    const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
    });
    tiles.on('tileerror', () => {
        tilesFailed = true;
        showStatus('Подложка OpenStreetMap недоступна. Контур и объекты доступны на карте.');
    });
    tiles.addTo(map);

    const [geometry, objects] = await Promise.all([
        loadJSON('/api/boundary'),
        loadJSON('/api/objects?' + regionMap.dataset.query),
    ]);
    const outline = L.geoJSON(geometry, {style: {color: '#335e7d', weight: 2, fillOpacity: 0, interactive: false}}).addTo(map);
    const bounds = outline.getBounds();
    map.setMaxBounds(bounds.pad(.5));
    map.fitBounds(bounds, {padding: [14, 14]});

    for (const object of objects) {
        L.circleMarker([object.latitude, object.longitude], {
            radius: 5, color: '#ffffff', weight: 1, fillOpacity: .88,
            fillColor: colors[object.type_code] || '#526379',
        }).bindPopup(popup(object)).addTo(map);
    }
    if (!tilesFailed) showStatus(objects.length ? '' : 'По этим фильтрам объекты не найдены.');
}

drawMap().catch(() => showStatus('Данные карты не загрузились. Обновите страницу или откройте список.'));
