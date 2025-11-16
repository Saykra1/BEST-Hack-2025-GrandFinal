"""
Предобработка OSM данных: извлечение зданий с адресами в границах Москвы.
"""
import argparse
import json
import sys
from shapely.geometry import Point

try:
    import pyosmium
except ImportError:
    print("Ошибка: pyosmium не установлен.")
    print("Установите его командой: pip install pyosmium")
    print("Или через conda: conda install -c conda-forge pyosmium")
    sys.exit(1)


# Примерные границы Москвы (можно уточнить по OSM)
MOSCOW_BOUNDS = {
    'min_lat': 55.4899,
    'max_lat': 55.9578,
    'min_lon': 37.3197,
    'max_lon': 37.9677
}


class BuildingHandler(pyosmium.SimpleHandler):
    """Обработчик для извлечения зданий из OSM данных."""
    
    def __init__(self):
        super().__init__()
        self.buildings = []
    
    def node(self, n):
        """Обрабатывает узлы (nodes) с тегами building."""
        if 'building' in n.tags:
            # Проверяем границы Москвы
            if (MOSCOW_BOUNDS['min_lat'] <= n.location.lat <= MOSCOW_BOUNDS['max_lat'] and
                MOSCOW_BOUNDS['min_lon'] <= n.location.lon <= MOSCOW_BOUNDS['max_lon']):
                
                building = {
                    'type': 'node',
                    'id': n.id,
                    'lat': n.location.lat,
                    'lon': n.location.lon,
                    'geometry': Point(n.location.lon, n.location.lat),
                    'tags': dict(n.tags)
                }
                self.buildings.append(building)
    
    def way(self, w):
        """Обрабатывает пути (ways) с тегами building."""
        if 'building' in w.tags:
            # Для ways нужны координаты всех узлов, но в простом случае
            # можно использовать центр bounding box
            # В полной реализации нужно загружать координаты узлов
            pass
    
    def relation(self, r):
        """Обрабатывает отношения (relations) с тегами building."""
        pass


def extract_buildings_from_pbf(pbf_path: str) -> list:
    """
    Извлекает здания из PBF файла.
    
    Args:
        pbf_path: Путь к PBF файлу
        
    Returns:
        Список словарей с информацией о зданиях
    """
    handler = BuildingHandler()
    handler.apply_file(pbf_path, locations=True)
    return handler.buildings


def filter_moscow_buildings(buildings: list) -> list:
    """
    Фильтрует здания по наличию адресных данных и границам Москвы.
    
    Args:
        buildings: Список зданий
        
    Returns:
        Отфильтрованный список зданий с адресами
    """
    address_tags = ['addr:city', 'addr:street', 'addr:housenumber', 
                    'addr:suburb', 'addr:place', 'addr:postcode']
    
    filtered = []
    for building in buildings:
        tags = building.get('tags', {})
        
        # Проверяем наличие хотя бы одного адресного тега
        has_address = any(tag in tags for tag in address_tags)
        
        # Проверяем, что город - Москва (если указан)
        city = tags.get('addr:city', '').lower()
        if city and 'москва' not in city and 'moscow' not in city:
            continue
        
        if has_address:
            # Извлекаем адресные данные
            building['address'] = {
                'city': tags.get('addr:city', ''),
                'street': tags.get('addr:street', ''),
                'housenumber': tags.get('addr:housenumber', ''),
                'suburb': tags.get('addr:suburb', ''),
                'place': tags.get('addr:place', ''),
                'postcode': tags.get('addr:postcode', '')
            }
            filtered.append(building)
    
    return filtered


def buildings_to_geojson(buildings: list, output_path: str):
    """
    Сохраняет здания в формате GeoJSON.
    
    Args:
        buildings: Список зданий
        output_path: Путь для сохранения GeoJSON файла
    """
    features = []
    
    for building in buildings:
        geometry = building.get('geometry')
        if geometry is None:
            continue
        
        feature = {
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [building['lon'], building['lat']]
            },
            'properties': {
                'id': building['id'],
                'type': building['type'],
                **building.get('address', {}),
                **{k: v for k, v in building.get('tags', {}).items() 
                   if k not in ['addr:city', 'addr:street', 'addr:housenumber', 
                               'addr:suburb', 'addr:place', 'addr:postcode']}
            }
        }
        features.append(feature)
    
    geojson = {
        'type': 'FeatureCollection',
        'features': features
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(geojson, f, ensure_ascii=False, indent=2)
    
    print(f"Сохранено {len(features)} зданий в {output_path}")


def preprocess_osm_data(input_path: str, output_path: str):
    """
    Основная функция предобработки OSM данных.
    
    Args:
        input_path: Путь к входному PBF файлу
        output_path: Путь для сохранения обработанных данных
    """
    print(f"Извлечение зданий из {input_path}...")
    buildings = extract_buildings_from_pbf(input_path)
    print(f"Найдено {len(buildings)} зданий")
    
    print("Фильтрация зданий с адресами в Москве...")
    filtered_buildings = filter_moscow_buildings(buildings)
    print(f"Отфильтровано {len(filtered_buildings)} зданий с адресами")
    
    print(f"Сохранение в {output_path}...")
    buildings_to_geojson(filtered_buildings, output_path)
    print("Предобработка завершена!")


def main():
    parser = argparse.ArgumentParser(description='Предобработка OSM данных для геокодирования')
    parser.add_argument('--input', type=str, required=True,
                       help='Путь к входному PBF файлу')
    parser.add_argument('--output', type=str, required=True,
                       help='Путь для сохранения обработанных данных (GeoJSON)')
    
    args = parser.parse_args()
    preprocess_osm_data(args.input, args.output)


if __name__ == '__main__':
    main()

