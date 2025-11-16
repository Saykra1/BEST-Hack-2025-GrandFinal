"""
Главный файл для демонстрации работы геокодера адресов Москвы.
"""
import argparse
import json
import os
import sys

# Добавляем путь к корню проекта
project_root = os.path.dirname(__file__)
sys.path.insert(0, project_root)

from src.base_geocoder import BaseGeocoder
from src.advanced_geocoder import AdvancedGeocoder


def print_results(results: dict, verbose: bool = True):
    """
    Красиво выводит результаты геокодирования.
    
    Args:
        results: Результаты геокодирования
        verbose: Подробный вывод
    """
    print("\n" + "="*70)
    print(f"🔍 Поиск адреса: {results['searched_address']}")
    print("="*70)
    
    if not results['objects']:
        print("\n❌ Адрес не найден")
        print("\n💡 Рекомендации:")
        print("   - Проверьте правильность написания адреса")
        print("   - Попробуйте использовать улучшенный алгоритм (--algorithm advanced)")
        print("   - Убедитесь, что данные были предобработаны")
        return
    
    print(f"\n✅ Найдено результатов: {len(results['objects'])}")
    print("-"*70)
    
    for i, obj in enumerate(results['objects'], 1):
        print(f"\n📍 Результат #{i}:")
        print(f"   Адрес: {obj.get('street', '')} {obj.get('number', '')}, {obj.get('locality', 'Москва')}")
        print(f"   Координаты: {obj['lat']:.6f}, {obj['lon']:.6f}")
        print(f"   Релевантность: {obj['score']:.3f} ({obj['score']*100:.1f}%)")
        
        if verbose:
            # Показываем ссылку на карту
            map_url = f"https://www.openstreetmap.org/?mlat={obj['lat']}&mlon={obj['lon']}&zoom=18"
            print(f"   Карта: {map_url}")


def interactive_mode(data_path: str):
    """
    Интерактивный режим работы.
    
    Args:
        data_path: Путь к файлу с данными
    """
    print("\n" + "="*70)
    print("🌍 ГЕОКОДЕР АДРЕСОВ МОСКВЫ")
    print("="*70)
    print("\nВыберите алгоритм:")
    print("  1. Базовый (точное совпадение)")
    print("  2. Улучшенный (нечёткий поиск)")
    print("  0. Выход")
    
    while True:
        try:
            choice = input("\nВаш выбор (0-2): ").strip()
            
            if choice == '0':
                print("\n👋 До свидания!")
                break
            elif choice == '1':
                algorithm = 'base'
                print("\n📌 Выбран базовый алгоритм")
                break
            elif choice == '2':
                algorithm = 'advanced'
                print("\n📌 Выбран улучшенный алгоритм")
                break
            else:
                print("❌ Неверный выбор. Введите 0, 1 или 2")
        except KeyboardInterrupt:
            print("\n\n👋 До свидания!")
            sys.exit(0)
    
    if choice == '0':
        return
    
    # Загружаем геокодер
    print(f"\n⏳ Загрузка данных из {data_path}...")
    try:
        if algorithm == 'base':
            geocoder = BaseGeocoder(data_path)
        else:
            geocoder = AdvancedGeocoder(data_path)
        print("✅ Данные загружены успешно!")
    except FileNotFoundError:
        print(f"\n❌ Ошибка: файл {data_path} не найден.")
        print("\n💡 Убедитесь, что файл с данными существует:")
        print(f"   {data_path}")
        return
    except Exception as e:
        print(f"\n❌ Ошибка при загрузке данных: {e}")
        return
    
    # Основной цикл запросов
    print("\n" + "="*70)
    print("Введите адрес для геокодирования (или 'exit' для выхода)")
    print("Примеры: 'Москва, Арбат, 1', 'Арбат 1', 'Тверская 10'")
    print("="*70)
    
    while True:
        try:
            address = input("\n📍 Адрес: ").strip()
            
            if not address:
                continue
            
            if address.lower() in ['exit', 'quit', 'выход', 'q']:
                print("\n👋 До свидания!")
                break
            
            # Геокодируем
            if algorithm == 'base':
                results = geocoder.geocode(address, max_results=1)
            else:
                results = geocoder.geocode(address, max_results=5, min_score=0.3)
            
            # Выводим результаты
            print_results(results, verbose=True)
            
        except KeyboardInterrupt:
            print("\n\n👋 До свидания!")
            break
        except Exception as e:
            print(f"\n❌ Ошибка: {e}")


def main():
    """Главная функция."""
    parser = argparse.ArgumentParser(
        description='Геокодер адресов Москвы на основе OpenStreetMap',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  # Интерактивный режим
  python main.py
  
  # Базовый алгоритм
  python main.py --address "Москва, Арбат, 1" --algorithm base
  
  # Улучшенный алгоритм
  python main.py --address "Арбат 1" --algorithm advanced --max-results 10
  
  # JSON вывод
  python main.py --address "Тверская 10" --algorithm advanced --json
        """
    )
    
    parser.add_argument('--address', type=str,
                       help='Адрес для геокодирования')
    parser.add_argument('--algorithm', type=str, choices=['base', 'advanced'],
                       default='advanced',
                       help='Алгоритм геокодирования (default: advanced)')
    parser.add_argument('--data', type=str,
                       default=os.path.join(os.path.dirname(__file__), 'data', 'final_norm.csv'),
                       help='Путь к CSV или GeoJSON файлу с зданиями')
    parser.add_argument('--max-results', type=int, default=5,
                       help='Максимальное количество результатов (default: 5)')
    parser.add_argument('--min-score', type=float, default=0.3,
                       help='Минимальный score для улучшенного алгоритма (default: 0.3)')
    parser.add_argument('--json', action='store_true',
                       help='Вывести результаты в формате JSON')
    parser.add_argument('--interactive', '-i', action='store_true',
                       help='Запустить в интерактивном режиме')
    
    args = parser.parse_args()
    
    # Интерактивный режим
    if args.interactive or not args.address:
        interactive_mode(args.data)
        return
    
    # Проверяем существование файла данных
    if not os.path.exists(args.data):
        print(f"❌ Ошибка: файл {args.data} не найден.")
        print("\n💡 Убедитесь, что файл с данными существует.")
        sys.exit(1)
    
    # Загружаем геокодер
    print(f"⏳ Загрузка данных из {args.data}...")
    try:
        if args.algorithm == 'base':
            geocoder = BaseGeocoder(args.data)
        else:
            geocoder = AdvancedGeocoder(args.data)
        print("✅ Данные загружены успешно!")
    except Exception as e:
        print(f"❌ Ошибка при загрузке данных: {e}")
        sys.exit(1)
    
    # Геокодируем адрес
    print(f"\n🔍 Геокодирование адреса: {args.address}")
    try:
        if args.algorithm == 'base':
            results = geocoder.geocode(args.address, max_results=args.max_results)
        else:
            results = geocoder.geocode(args.address, max_results=args.max_results, min_score=args.min_score)
    except Exception as e:
        print(f"❌ Ошибка при геокодировании: {e}")
        sys.exit(1)
    
    # Выводим результаты
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print_results(results, verbose=True)


if __name__ == '__main__':
    main()

