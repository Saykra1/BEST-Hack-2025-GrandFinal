"""
Эксперимент 2: Улучшенный алгоритм геокодирования с нечётким поиском.
"""
import argparse
import json
import sys
import os

# Добавляем путь к src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.advanced_geocoder import AdvancedGeocoder


def main():
    parser = argparse.ArgumentParser(description='Улучшенный алгоритм геокодирования')
    parser.add_argument('--address', type=str, required=True,
                       help='Адрес для геокодирования')
    parser.add_argument('--data', type=str, 
                       default=os.path.join(os.path.dirname(__file__), '..', 'data', 'final_norm.csv'),
                       help='Путь к CSV или GeoJSON файлу с зданиями')
    parser.add_argument('--max-results', type=int, default=5,
                       help='Максимальное количество результатов')
    parser.add_argument('--min-score', type=float, default=0.3,
                       help='Минимальный score для включения в результаты')
    
    args = parser.parse_args()
    
    # Проверяем существование файла данных
    if not os.path.exists(args.data):
        print(f"Ошибка: файл {args.data} не найден.")
        print("Убедитесь, что файл с данными существует.")
        return
    
    # Инициализируем геокодер
    print(f"Загрузка данных из {args.data}...")
    geocoder = AdvancedGeocoder(args.data)
    
    # Геокодируем адрес
    print(f"\nГеокодирование адреса: {args.address}")
    results = geocoder.geocode(args.address, max_results=args.max_results, min_score=args.min_score)
    
    # Выводим результаты
    print("\nРезультаты:")
    print(json.dumps(results, ensure_ascii=False, indent=2))
    
    if not results['objects']:
        print("\n⚠️  Адрес не найден. Попробуйте:")
        print("   - Уменьшить --min-score (текущее значение: {})".format(args.min_score))
        print("   - Проверить правильность написания адреса")
        print("   - Убедиться, что данные были предобработаны")
    else:
        print(f"\n✅ Найдено {len(results['objects'])} результатов")
        print("\nТоп-3 результата:")
        for i, obj in enumerate(results['objects'][:3], 1):
            print(f"{i}. {obj['street']} {obj['number']}, {obj['locality']}")
            print(f"   Координаты: ({obj['lat']}, {obj['lon']}), Score: {obj['score']}")


if __name__ == '__main__':
    main()

