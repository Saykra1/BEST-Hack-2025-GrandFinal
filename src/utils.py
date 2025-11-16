"""
Утилиты для нормализации адресов и вычисления метрик качества.
"""
import re
from typing import Tuple, List

# Попытка импортировать быструю реализацию расстояния Левенштейна
try:
    from Levenshtein import distance as levenshtein_distance
except ImportError:
    # Fallback на встроенную реализацию, если python-Levenshtein не установлен
    def levenshtein_distance(s1: str, s2: str) -> int:
        """
        Вычисляет расстояние Левенштейна между двумя строками.
        Встроенная реализация (медленнее, чем python-Levenshtein).
        """
        if len(s1) < len(s2):
            return levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]


# Словарь сокращений для нормализации
ABBREVIATIONS = {
    'ул': 'улица',
    'ул.': 'улица',
    'улица': 'улица',
    'пр': 'проспект',
    'пр.': 'проспект',
    'пр-т': 'проспект',
    'проспект': 'проспект',
    'пер': 'переулок',
    'пер.': 'переулок',
    'переулок': 'переулок',
    'пл': 'площадь',
    'пл.': 'площадь',
    'площадь': 'площадь',
    'ш': 'шоссе',
    'ш.': 'шоссе',
    'шоссе': 'шоссе',
    'б-р': 'бульвар',
    'б-р.': 'бульвар',
    'бульвар': 'бульвар',
    'наб': 'набережная',
    'наб.': 'набережная',
    'набережная': 'набережная',
    'д': 'дом',
    'д.': 'дом',
    'дом': 'дом',
    'стр': 'строение',
    'стр.': 'строение',
    'строение': 'строение',
    'корп': 'корпус',
    'корп.': 'корпус',
    'корпус': 'корпус',
}

# Города для фильтрации
MOSCOW_NAMES = ['москва', 'moscow']


def normalize_text(text: str) -> str:
    """
    Нормализует текст: приводит к нижнему регистру и удаляет лишние символы.
    
    Args:
        text: Исходный текст
        
    Returns:
        Нормализованный текст
    """
    if not text:
        return ""
    
    # Приведение к нижнему регистру
    text = text.lower().strip()
    
    # Удаление лишних символов (точки, запятые, дефисы в начале/конце)
    text = re.sub(r'[^\w\s-]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()


def normalize_street_name(street: str) -> str:
    """
    Нормализует название улицы, заменяя сокращения на полные формы.
    
    Args:
        street: Название улицы
        
    Returns:
        Нормализованное название
    """
    if not street:
        return ""
    
    street = normalize_text(street)
    
    # Замена сокращений
    words = street.split()
    normalized_words = []
    
    for word in words:
        # Удаляем точки и другие знаки препинания
        clean_word = re.sub(r'[^\w]', '', word)
        if clean_word in ABBREVIATIONS:
            normalized_words.append(ABBREVIATIONS[clean_word])
        else:
            normalized_words.append(word)
    
    return ' '.join(normalized_words)


def parse_address(address: str) -> dict:
    """
    Разбирает текстовый адрес на компоненты.
    
    Args:
        address: Текстовый адрес (например, "Москва, Арбат, 1" или "Арбат 1")
        
    Returns:
        Словарь с компонентами: {'city': ..., 'street': ..., 'number': ...}
    """
    if not address:
        return {'city': '', 'street': '', 'number': ''}
    
    # Нормализуем адрес
    normalized = normalize_text(address)
    
    # Разбиваем по запятым или пробелам
    parts = re.split(r'[,;]|\s+', normalized)
    parts = [p.strip() for p in parts if p.strip()]
    
    result = {'city': '', 'street': '', 'number': ''}
    
    # Ищем город (обычно первое слово, если это "москва")
    city_candidates = [p for p in parts if any(moscow_name in p for moscow_name in MOSCOW_NAMES)]
    if city_candidates:
        result['city'] = city_candidates[0]
        parts = [p for p in parts if p not in city_candidates]
    
    # Ищем номер дома (последнее число или число после слова "дом"/"д")
    number = None
    number_idx = -1
    
    for i, part in enumerate(parts):
        # Проверяем, является ли часть числом
        if re.match(r'^\d+[а-я]*$', part):
            number = part
            number_idx = i
            break
        # Проверяем паттерны типа "д. 1", "дом 5"
        if i < len(parts) - 1 and part in ['д', 'дом', 'д.', 'дом.']:
            if re.match(r'^\d+', parts[i + 1]):
                number = parts[i + 1]
                number_idx = i + 1
                break
    
    if number:
        result['number'] = number
        # Удаляем номер из частей
        if number_idx > 0:
            parts = parts[:number_idx] + parts[number_idx + 1:]
        else:
            parts = parts[number_idx + 1:]
    
    # Остальное - название улицы
    if parts:
        street_parts = []
        for part in parts:
            # Пропускаем служебные слова
            if part not in ['д', 'дом', 'д.', 'дом.', 'стр', 'строение', 'корп', 'корпус']:
                street_parts.append(part)
        result['street'] = normalize_street_name(' '.join(street_parts))
    
    return result


def calculate_text_score(predicted: str, true: str) -> float:
    """
    Вычисляет текстовую метрику качества на основе расстояния Левенштейна.
    
    Args:
        predicted: Предсказанный адрес
        true: Эталонный адрес
        
    Returns:
        Score от 0 до 1 (1 - полное совпадение)
    """
    if not predicted and not true:
        return 1.0
    if not predicted or not true:
        return 0.0
    
    pred_norm = normalize_text(predicted)
    true_norm = normalize_text(true)
    
    if pred_norm == true_norm:
        return 1.0
    
    max_len = max(len(pred_norm), len(true_norm))
    if max_len == 0:
        return 1.0
    
    lev_dist = levenshtein_distance(pred_norm, true_norm)
    score = 1.0 - (lev_dist / max_len)
    
    return max(0.0, score)


def calculate_coordinate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Вычисляет расстояние между двумя точками в метрах (формула гаверсинуса).
    
    Args:
        lat1, lon1: Координаты первой точки
        lat2, lon2: Координаты второй точки
        
    Returns:
        Расстояние в метрах
    """
    from math import radians, sin, cos, sqrt, atan2
    
    R = 6371000  # Радиус Земли в метрах
    
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    
    a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    
    distance = R * c
    return distance


def fuzzy_match_score(str1: str, str2: str) -> float:
    """
    Вычисляет оценку нечёткого совпадения между двумя строками.
    
    Args:
        str1: Первая строка
        str2: Вторая строка
        
    Returns:
        Score от 0 до 1
    """
    if not str1 and not str2:
        return 1.0
    if not str1 or not str2:
        return 0.0
    
    # Попытка использовать fuzzywuzzy, если установлен
    try:
        from fuzzywuzzy import fuzz
        ratio = fuzz.ratio(str1.lower(), str2.lower())
        return ratio / 100.0
    except ImportError:
        # Fallback на простое сравнение, если fuzzywuzzy не установлен
        # Используем расстояние Левенштейна для оценки
        s1_lower = str1.lower()
        s2_lower = str2.lower()
        
        if s1_lower == s2_lower:
            return 1.0
        
        max_len = max(len(s1_lower), len(s2_lower))
        if max_len == 0:
            return 1.0
        
        lev_dist = levenshtein_distance(s1_lower, s2_lower)
        score = 1.0 - (lev_dist / max_len)
        return max(0.0, score)

