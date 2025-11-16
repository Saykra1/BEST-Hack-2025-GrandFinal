"""
Улучшенный алгоритм геокодирования с нечётким поиском и ранжированием.
"""
import json
from typing import List, Dict, Optional

# Попытка импортировать rtree для пространственной индексации
try:
    from rtree import index
    HAS_RTREE = True
except ImportError:
    HAS_RTREE = False
    # Простой класс-заглушка для индекса
    class SimpleIndex:
        """Простая заглушка вместо rtree индекса."""
        def __init__(self):
            self.items = []
        
        def insert(self, id, bounds):
            self.items.append((id, bounds))
        
        def intersection(self, bounds):
            # Возвращаем все элементы (без фильтрации по пространству)
            return [item[0] for item in self.items]
    
    # Создаем объект, который имитирует модуль rtree с классом Index
    class FakeRtreeModule:
        class Index:
            def __new__(cls):
                return SimpleIndex()
    
    index = FakeRtreeModule()

# Обработка импорта для работы как модуля и при прямом запуске
try:
    from .utils import (
        parse_address, normalize_text, normalize_street_name,
        fuzzy_match_score, calculate_coordinate_distance
    )
except ImportError:
    # Если запускается напрямую, используем абсолютный импорт
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.utils import (
        parse_address, normalize_text, normalize_street_name,
        fuzzy_match_score, calculate_coordinate_distance
    )


class AdvancedGeocoder:
    """Улучшенный геокодер с нечётким поиском и ранжированием."""
    
    def __init__(self, data_path: str):
        """
        Инициализация геокодера.
        
        Args:
            data_path: Путь к CSV или GeoJSON файлу с зданиями
        """
        self.buildings = self._load_buildings(data_path)
        self.spatial_index = self._build_spatial_index()
        print(f"Загружено {len(self.buildings)} зданий")
        if not HAS_RTREE:
            print("⚠️  Внимание: rtree не установлен. Пространственная индексация отключена (поиск может быть медленнее)")
    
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
        
        # Читаем CSV, игнорируя первую колонку с индексом
        df = pd.read_csv(csv_path, encoding='utf-8', index_col=0)
        
        buildings = []
        for idx, row in df.iterrows():
            # Пропускаем строки с пустыми значениями
            if pd.isna(row.get('lon')) or pd.isna(row.get('lat')):
                continue
            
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
    
    def _build_spatial_index(self):
        """Строит пространственный индекс для ускорения поиска."""
        idx = index.Index()
        for i, building in enumerate(self.buildings):
            # Используем координаты как bounding box
            idx.insert(i, (building['lon'], building['lat'], building['lon'], building['lat']))
        return idx
    
    def _has_spatial_index(self) -> bool:
        """Проверяет, доступен ли пространственный индекс."""
        return HAS_RTREE and self.spatial_index is not None
    
    def _calculate_score(self, parsed_address: Dict, building: Dict) -> float:
        """
        Вычисляет оценку релевантности здания для запроса.
        
        Args:
            parsed_address: Разобранный адрес запроса
            building: Данные здания
            
        Returns:
            Score от 0 до 1
        """
        scores = []
        weights = []
        
        # Проверка города
        query_city = parsed_address.get('city', '').strip()
        building_city = building.get('city', '').strip()
        
        if query_city:
            if 'москва' in query_city or 'moscow' in query_city:
                # Если запрос для Москвы, проверяем здание
                if not building_city or 'москва' in building_city or 'moscow' in building_city:
                    city_score = 1.0
                else:
                    city_score = 0.0
            else:
                city_score = fuzzy_match_score(query_city, building_city) if building_city else 0.5
        else:
            # Город не указан, предполагаем Москву
            city_score = 1.0 if (not building_city or 'москва' in building_city or 'moscow' in building_city) else 0.5
        
        scores.append(city_score)
        weights.append(0.2)  # Город менее важен
        
        # Проверка улицы
        query_street = parsed_address.get('street', '').strip()
        building_street = building.get('street', '').strip()
        
        if query_street and building_street:
            street_score = fuzzy_match_score(query_street, building_street)
        elif query_street and not building_street:
            street_score = 0.0
        elif not query_street:
            street_score = 1.0  # Улица не указана, не штрафуем
        else:
            street_score = 0.5
        
        scores.append(street_score)
        weights.append(0.5)  # Улица очень важна
        
        # Проверка номера дома
        query_number = parsed_address.get('number', '').strip()
        building_number = building.get('housenumber', '').strip()
        
        if query_number and building_number:
            # Нормализуем номера
            query_num_clean = ''.join(filter(str.isdigit, query_number))
            building_num_clean = ''.join(filter(str.isdigit, building_number))
            
            if query_num_clean and building_num_clean:
                if query_num_clean == building_num_clean:
                    number_score = 1.0
                else:
                    # Частичное совпадение (например, "1" и "1А")
                    if query_num_clean in building_num_clean or building_num_clean in query_num_clean:
                        number_score = 0.8
                    else:
                        number_score = fuzzy_match_score(query_number, building_number)
            else:
                number_score = fuzzy_match_score(query_number, building_number)
        elif query_number and not building_number:
            number_score = 0.0
        elif not query_number:
            number_score = 1.0  # Номер не указан, не штрафуем
        else:
            number_score = 0.5
        
        scores.append(number_score)
        weights.append(0.3)  # Номер дома важен
        
        # Взвешенная сумма
        total_weight = sum(weights)
        if total_weight == 0:
            return 0.0
        
        weighted_score = sum(s * w for s, w in zip(scores, weights)) / total_weight
        
        return weighted_score
    
    def geocode(self, address: str, max_results: int = 5, min_score: float = 0.3) -> Dict:
        """
        Геокодирует адрес с нечётким поиском.
        
        Args:
            address: Текстовый адрес
            max_results: Максимальное количество результатов
            min_score: Минимальный score для включения в результаты
            
        Returns:
            Словарь с результатами геокодирования, отсортированными по score
        """
        parsed = parse_address(address)
        
        # Вычисляем score для всех зданий
        candidates = []
        for building in self.buildings:
            score = self._calculate_score(parsed, building)
            if score >= min_score:
                candidates.append((score, building))
        
        # Сортируем по score (убывание)
        candidates.sort(key=lambda x: x[0], reverse=True)
        
        # Формируем результаты
        matches = []
        for score, building in candidates[:max_results]:
            match = {
                'locality': building.get('properties', {}).get('city') or 
                           building.get('properties', {}).get('addr:city') or 'Москва',
                'street': building.get('properties', {}).get('street') or 
                         building.get('properties', {}).get('addr:street') or '',
                'number': building.get('properties', {}).get('housenumber') or 
                         building.get('properties', {}).get('addr:housenumber') or '',
                'lon': building['lon'],
                'lat': building['lat'],
                'score': round(score, 3)
            }
            matches.append(match)
        
        return {
            'searched_address': address,
            'objects': matches
        }

