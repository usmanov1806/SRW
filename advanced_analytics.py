import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

INPUT_FILE = "Данные_с_корзиной_2022_2026.xlsx"

# Персональные веса из прошлого шага
weights = {
    'Говядина бескостная, кг': 3.0,
    'Куры охлажденные и мороженые, кг': 7.0,
    'Масло сливочное, кг': 0.1,
    'Молоко питьевое цельное пастеризованное 2,5-3,2% жирности, л': 10.0,
    'Яйца куриные, 10 шт.': 2.0,
    'Картофель, кг': 3.0,
    'Помидоры свежие, кг': 5.0,
    'Пиво, л': 1.0,
    'Порошок стиральный, кг': 1.5,
    'Бензин автомобильный марки АИ-95, л': 20.0
}


def normalize_period(p):
    p_str = str(p).strip()
    if '.' in p_str:
        parts = p_str.split('.')
        if len(parts) == 2:
            return f"{parts[0].zfill(2)}.{parts[1]}"
    return p_str


def run_analytics():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ Ошибка: Файл {INPUT_FILE} не найден.")
        return

    df = pd.read_excel(INPUT_FILE)
    df['Период'] = df['Период'].apply(normalize_period)

    # 1. Пересчитываем стоимость корзины строго по вашим персональным весам
    df['Персональная_корзина'] = 0.0
    for product, w in weights.items():
        df['Персональная_корзина'] += df[product] * w

    # Добавляем колонку года для удобства агрегации
    df['Год'] = df['Период'].apply(lambda x: int(x.split('.')[1]))
    df['__date__'] = pd.to_datetime(df['Период'], format='%m.%Y')
    df = df.sort_values(by='__date__')

    # Исключаем РФ из анализа конкретных городов, создаем отдельные датасеты
    df_cities = df[df['Наименование территории'].str.lower() != 'российская федерация'].copy()
    df_rf = df[df['Наименование территории'].str.lower() == 'российская федерация'].copy()

    print("\n====================================================")
    print("АНАЛИЗ СТОИМОСТИ ПЕРСОНАЛЬНОЙ КОРЗИНЫ ПО ГОРOДАМ:")
    print("====================================================")

    # Средняя стоимость корзины за весь период по городам
    city_means = df_cities.groupby('Наименование территории')['Персональная_корзина'].mean()
    most_expensive = city_means.idxmax()
    most_cheapest = city_means.idxmin()

    print(
        f"Самый дорогой город для вашей корзины: {most_expensive} (ср. стоимость: {city_means[most_expensive]:.2f} руб.)")
    print(
        f"Самый дешевый город для вашей корзины: {most_cheapest} (ср. стоимость: {city_means[most_cheapest]:.2f} руб.)")

    print("\n====================================================")
    print("АНАЛИЗ ОТДЕЛЬНЫХ ТОВАРОВ (ЧТО ПОДОРОЖАЛО БЫСТРЕЕ ВСЕГО):")
    print("====================================================")

    # Считаем среднюю цену по РФ на начало (01.2022) и конец доступных данных (05.2026 или последний месяц)
    first_month = df_rf['__date__'].min()
    last_month = df_rf['__date__'].max()

    rf_first = df_rf[df_rf['__date__'] == first_month].iloc[0]
    rf_last = df_rf[df_rf['__date__'] == last_month].iloc[0]

    product_growth = {}
    for product in weights.keys():
        p_start = rf_first[product]
        p_end = rf_last[product]
        growth_pct = ((p_end - p_start) / p_start) * 100
        product_growth[product] = growth_pct
        print(f"  {product}: +{growth_pct:.1f}% (с {p_start:.2f} до {p_end:.2f} руб.)")

    fastest_product = max(product_growth, key=product_growth.get)
    print(f"\nЛидер по росту цен среди всех позиций в РФ: {fastest_product} (+{product_growth[fastest_product]:.1f}%)")

    print("\n====================================================")
    print("ТЕМПЫ ИНФЛЯЦИИ ПО ГОДАМ (Прирост декабрь к декабрю прошлого года, %):")
    print("====================================================")

    # Для расчета годовой инфляции нам нужны значения за декабрь каждого года
    # 2022 год считаем относительно января 2022 года, остальные декабрь к декабрю
    years = [2022, 2023, 2024, 2025]
    all_territories = df['Наименование территории'].unique()

    inflation_data = []

    for territory in all_territories:
        df_t = df[df['Наименование территории'] == territory]

        # Получаем срезы по ключевым точкам времени
        try:
            val_01_22 = df_t[df_t['Период'] == '01.2022']['Персональная_корзина'].values[0]
            val_12_22 = df_t[df_t['Период'] == '12.2022']['Персональная_корзина'].values[0]
            val_12_23 = df_t[df_t['Период'] == '12.2023']['Персональная_корзина'].values[0]
            val_12_24 = df_t[df_t['Период'] == '12.2024']['Персональная_корзина'].values[0]
            val_12_25 = df_t[df_t['Период'] == '12.2025']['Персональная_корзина'].values[0]

            inf_22 = ((val_12_22 - val_01_22) / val_01_22) * 100
            inf_23 = ((val_12_23 - val_12_22) / val_12_22) * 100
            inf_24 = ((val_12_24 - val_12_23) / val_12_23) * 100
            inf_25 = ((val_12_25 - val_12_24) / val_12_24) * 100

            inflation_data.append({
                'Территория': territory,
                '2022': inf_22,
                '2023': inf_23,
                '2024': inf_24,
                '2025': inf_25
            })
        except IndexError:
            # Если каких-то месяцев не хватает в данных
            continue

    inf_df = pd.DataFrame(inflation_data)
    print(inf_df.to_string(index=False))

    # --- ВИЗУАЛИЗАЦИЯ (ПОСТРОЕНИЕ ГРАФИКОВ) ---
    print("\nГенерирую графики...")
    plt.figure(figsize=(12, 6))

    # График 1: Динамика стоимости корзины по городам и РФ
    for territory in df['Наименование территории'].unique():
        df_t = df[df['Наименование территории'] == territory]
        if territory == 'Российская Федерация':
            plt.plot(df_t['__date__'], df_t['Персональная_корзина'], label=territory, linewidth=3.5, color='black',
                     linestyle='--')
        else:
            plt.plot(df_t['__date__'], df_t['Персональная_корзина'], label=territory, alpha=0.8)

    plt.title('Динамика стоимости персональной потребительской корзины (2022-2026)', fontsize=14, fontweight='bold')
    plt.xlabel('Временной период', fontsize=12)
    plt.ylabel('Стоимость корзины, руб.', fontsize=12)
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.legend(loc='upper left')
    plt.tight_layout()
    plt.savefig('динамика_стоимости_корзины.png', dpi=300)
    plt.close()

    # График 2: Годовая инфляция
    inf_df_plot = inf_df.set_index('Территория').T
    ax = inf_df_plot.plot(kind='bar', figsize=(10, 6), width=0.8)
    plt.title('Сравнение темпов годовой инфляции по территориям (%)', fontsize=14, fontweight='bold')
    plt.xlabel('Год', fontsize=12)
    plt.ylabel('Прирост стоимости, %', fontsize=12)
    plt.grid(True, axis='y', linestyle=':', alpha=0.6)
    plt.xticks(rotation=0)
    plt.legend(title='Территории')
    plt.tight_layout()
    plt.savefig('годовая_инфляция_города.png', dpi=300)
    plt.close()

    print("🎉 Графики успешно созданы и сохранены в файлы:")
    print("  1. 'динамика_стоимости_корзины.png'")
    print("  2. 'годовая_инфляция_города.png'")

    # Сохраняем табличные расчеты инфляции в Excel
    inf_df.to_excel("Годовая_инфляция_по_городам.xlsx", index=False)
    print("Таблица годовой инфляции сохранена в 'Годовая_инфляция_по_городам.xlsx'")


if __name__ == "__main__":
    run_analytics()