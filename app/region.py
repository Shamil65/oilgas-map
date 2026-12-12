from functools import lru_cache
import json
from pathlib import Path


BOUNDARY = Path(__file__).resolve().parents[1] / 'data/bashkortostan.geojson'


def in_ring(x, y, ring):
    inside = False
    last_x, last_y = ring[-1]
    for next_x, next_y in ring:
        if (next_y > y) != (last_y > y) and x < (last_x - next_x) * (y - next_y) / (last_y - next_y) + next_x:
            inside = not inside
        last_x, last_y = next_x, next_y
    return inside


@lru_cache(maxsize=1)
def region_polygons():
    geometry = json.loads(BOUNDARY.read_text(encoding='utf-8'))['geometry']
    if geometry['type'] == 'Polygon':
        return [geometry['coordinates']]
    return geometry['coordinates']


def in_bashkortostan(latitude, longitude):
    x, y = float(longitude), float(latitude)
    return any(in_ring(x, y, outline) and not any(in_ring(x, y, hole) for hole in holes)
               for outline, *holes in region_polygons())
