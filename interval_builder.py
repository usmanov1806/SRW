import pandas as pd
import os

INPUT_FILE = "Данные_с_корзиной_2022_2026.xlsx"
OUTPUT_FILE = "Интервальные_данные_2022_2026.xlsx"


def build_intervals():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ Ошибка: Файл {INPUT_FILE} не найден.")
        return

    df = pd.read_excel(INPUT_FILE)

    print("Формирую интервальные показатели стоимости корзины по периодам...")

    # 1. Принудительно чистим формат периода, превращая "1.2026" в "01.2026"
    def normalize_period(p):
        p_str = str(p).strip()
        if '.' in p_str:
            parts = p_str.split('.')
            if len(parts) == 2:
                return f"{parts[0].zfill(2)}.{parts[1]}"
        return p_str

    df['Период'] = df['Период'].apply(normalize_period)

    # 2. Выделяем отдельно данные по Российской Федерации
    df_rf = df[df['Наименование территории'].str.lower() == 'российская федерация'].copy()
    df_rf = df_rf[['Период', 'Стоимость_корзины']].rename(columns={'Стоимость_корзины': 'РФ_Точка'})

    # 3. По городам ищем минимумы и максимумы
    df_cities = df[df['Наименование территории'].str.lower() != 'российская федерация']

    intervals = df_cities.groupby('Период')['Стоимость_корзины'].agg(
        P_min='min',
        P_max='max'
    ).reset_index()

    # Объединяем интервалы и точечное значение РФ
    final_intervals = pd.merge(intervals, df_rf, on='Период', how='left')

    # ИСПРАВЛЕНИЕ СОРТИРОВКИ: Строим временную колонку для честной хронологии
    final_intervals['__date__'] = pd.to_datetime(final_intervals['Период'], format='%m.%Y', errors='coerce')
    final_intervals = final_intervals.sort_values(by='__date__').reset_index(drop=True)
    final_intervals = final_intervals.drop(columns=['__date__'])

    # Создаем порядковый номер месяца для регрессии (t = 1, 2, 3...)
    final_intervals.insert(0, 't', final_intervals.index + 1)

    # Рассчитаем ширину интервала
    final_intervals['Ширина_интервала'] = final_intervals['P_max'] - final_intervals['P_min']

    # Сохраняем интервальный датасет
    final_intervals.to_excel(OUTPUT_FILE, index=False)
    print(f"🎉 Интервальный датасет успешно пересобран и отсортирован: {OUTPUT_FILE}")

    print("\n--- Проверяем хронологический порядок (Первые 5 месяцев): ---")
    print(final_intervals.head(5))

    print("\n--- Проверяем завершение ряда (Последние 5 месяцев): ---")
    print(final_intervals.tail(5))


if __name__ == "__main__":
    build_intervals()