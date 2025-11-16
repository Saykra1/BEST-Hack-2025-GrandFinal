"""
Базовый алгоритм геокодирования: точное совпадение нормализованных строк.
"""
import json
from typing import List, Dict, Optional
# Обработка импорта для работы как модуля и при прямом запуске
try:
    from .utils import parse_address, normalize_text, normalize_street_name
except ImportError:
    # Если запускается напрямую, используем абсолютный импорт
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.utils import parse_address, normalize_text, normalize_street_name


class BaseGeocoder:
    """Базовый геокодер с точным совпадением адресов."""
    
    def __init__(self, data_path: str):
        """
        Инициализация геокодера.
        
        Args:
            data_path: Путь к CSV или GeoJSON файлу с зданиями
        """
        self.buildings = self._load_buildings(data_path)
        print(f"Загружено {len(self.buildings)} зданий")
    
    def _load_buildings(self, data_path: str) -> List[Dict]:
        """
        Загружает здания из CSV или GeoJSON файла.
        
        Args:
            data_path: Путь к CSV или GeoJSON файлу
        """
        import os
        
        # Определяем тип файла по расширению
        file_ext = os.path.splitext(data_path)[1].lower()
        
        if file_ext == '.csv':
            return self._load_buildings_from_csv(data_path)
        else:
            return self._load_buildings_from_geojson(data_path)
    
    def _load_buildings_from_csv(self, csv_path: str) -> List[Dict]:
        """Загружает здания из CSV файла."""
        import pandas as pd
        
        df = pd.read_csv(csv_path, encoding='utf-8')
        
        buildings = []
        for idx, row in df.iterrows():
            building = {
                'id': str(idx),
                'city': normalize_text(str(row.get('city', '') or '')),
                'street': normalize_street_name(str(row.get('street', '') or '')),
                'housenumber': normalize_text(str(row.get('housenumber', '') or '')),
                'lon': float(row.get('lon', 0)),
                'lat': float(row.get('lat', 0)),
                'properties': {
                    'city': str(row.get('city', '') or ''),
                    'street': str(row.get('street', '') or ''),
                    'housenumber': str(row.get('housenumber', '') or '')
                }
            }
            buildings.append(building)
        
        return buildings
    
    def _load_buildings_from_geojson(self, geojson_path: str) -> List[Dict]:
        """Загружает здания из GeoJSON файла."""
        with open(geojson_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        buildings = []
        for feature in data.get('features', []):
            props = feature.get('properties', {})
            coords = feature.get('geometry', {}).get('coordinates', [])
            
            if len(coords) >= 2:
                building = {
                    'id': props.get('id', ''),
                    'city': normalize_text(props.get('city', '') or props.get('addr:city', '')),
                    'street': normalize_street_name(props.get('street', '') or props.get('addr:street', '')),
                    'housenumber': normalize_text(props.get('housenumber', '') or props.get('addr:housenumber', '')),
                    'lon': coords[0],
                    'lat': coords[1],
                    'properties': props
                }
                buildings.append(building)
        
        return buildings
    
    def _exact_match(self, parsed_address: Dict, building: Dict) -> bool:
        """
        Проверяет точное совпадение адреса со зданием.
        
        Args:
            parsed_address: Разобранный адрес запроса
            building: Данные здания
            
        Returns:
            True если есть точное совпадение
        """
        # Проверка города (если указан в запросе)
        if parsed_address.get('city'):
            if 'москва' not in parsed_address['city'] and 'moscow' not in parsed_address['city']:
                return False
            # Проверяем, что в здании тоже Москва (или не указан город)
            if building['city'] and 'москва' not in building['city'] and 'moscow' not in building['city']:
                return False
        
        # Проверка улицы
        query_street = parsed_address.get('street', '').strip()
        building_street = building.get('street', '').strip()
        
        if query_street and building_street:
            if query_street != building_street:
                return False
        elif query_street and not building_street:
            return False
        
        # Проверка номера дома
        query_number = parsed_address.get('number', '').strip()
        building_number = building.get('housenumber', '').strip()
        
        if query_number and building_number:
            # Нормализуем номера (убираем буквы для сравнения)
            query_num_clean = ''.join(filter(str.isdigit, query_number))
            building_num_clean = ''.join(filter(str.isdigit, building_number))
            
            if query_num_clean and building_num_clean:
                if query_num_clean != building_num_clean:
                    return False
        elif query_number and not building_number:
            return False
        
        return True
    
    def geocode(self, address: str, max_results: int = 1) -> Dict:
        """
        Геокодирует адрес.
        
        Args:
            address: Текстовый адрес
            max_results: Максимальное количество результатов
            
        Returns:
            Словарь с результатами геокодирования
        """
        parsed = parse_address(address)
        
        matches = []
        for building in self.buildings:
            if self._exact_match(parsed, building):
                match = {
                    'locality': building.get('properties', {}).get('city') or 
                               building.get('properties', {}).get('addr:city') or 'Москва',
                    'street': building.get('properties', {}).get('street') or 
                             building.get('properties', {}).get('addr:street') or '',
                    'number': building.get('properties', {}).get('housenumber') or 
                             building.get('properties', {}).get('addr:housenumber') or '',
                    'lon': building['lon'],
                    'lat': building['lat'],
                    'score': 1.0  # Точное совпадение
                }
                matches.append(match)
                
                if len(matches) >= max_results:
                    break
        
        return {
            'searched_address': address,
            'objects': matches
        }

