"""
Эксперимент 1: Базовый алгоритм геокодирования.
"""
import argparse
import json
import sys
import os

# Добавляем путь к src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.base_geocoder import BaseGeocoder


def main():
    parser = argparse.ArgumentParser(description='Базовый алгоритм геокодирования')
    parser.add_argument('--address', type=str, required=True,
                       help='Адрес для геокодирования')
    parser.add_argument('--data', type=str, 
                       default=os.path.join(os.path.dirname(__file__), '..', 'data', 'final_norm.csv'),
                       help='Путь к CSV или GeoJSON файлу с зданиями')
    parser.add_argument('--max-results', type=int, default=1,
                       help='Максимальное количество результатов')
    
    args = parser.parse_args()
    
    # Проверяем существование файла данных
    if not os.path.exists(args.data):
        print(f"Ошибка: файл {args.data} не найден.")
        print("Убедитесь, что файл с данными существует.")
        return
    
    # Инициализируем геокодер
    print(f"Загрузка данных из {args.data}...")
    geocoder = BaseGeocoder(args.data)
    
    # Геокодируем адрес
    print(f"\nГеокодирование адреса: {args.address}")
    results = geocoder.geocode(args.address, max_results=args.max_results)
    
    # Выводим результаты
    print("\nРезультаты:")
    print(json.dumps(results, ensure_ascii=False, indent=2))
    
    if not results['objects']:
        print("\n⚠️  Адрес не найден. Попробуйте:")
        print("   - Использовать улучшенный алгоритм (experiment2.py)")
        print("   - Проверить правильность написания адреса")
        print("   - Убедиться, что данные были предобработаны")


if __name__ == '__main__':
    main()

