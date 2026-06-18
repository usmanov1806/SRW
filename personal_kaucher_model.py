import pandas as pd
import numpy as np
from scipy.optimize import minimize
import os

# Меняем на Excel-файл, который точно успешно создавался на первом шаге
INPUT_FILE = "Данные_с_корзиной_2022_2026.xlsx"

# Ваши персональные веса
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


def jaccard_loss(params, t, p_min, p_max):
    km, bm, kM, bM = params
    m_min = km * t + bm
    m_max = kM * t + bM
    if np.any(m_min > m_max): return 1e10

    total_jaccard = 0
    for i in range(len(t)):
        inter_min = max(p_min[i], m_min[i])
        inter_max = min(p_max[i], m_max[i])
        inter = max(0.0, inter_max - inter_min)
        union = max(p_max[i], m_max[i]) - min(p_min[i], m_min[i])
        total_jaccard += inter / union if union > 0 else 0
    return - (total_jaccard / len(t))


def run_personal_analysis():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ Ошибка: Файл {INPUT_FILE} не найден.")
        return

    df = pd.read_excel(INPUT_FILE)
    df['Pediod_str'] = df['Период'].apply(normalize_period)

    # Расчет взвешенной персональной корзины
    df['Персональная_корзина'] = 0.0
    for product, w in weights.items():
        df['Персональная_корзина'] += df[product] * w

    # Разделение РФ и городов
    df_rf = df[df['Наименование территории'].str.lower() == 'российская федерация'][
        ['Pediod_str', 'Персональная_корзина']].rename(
        columns={'Персональная_корзина': 'РФ_Точка', 'Pediod_str': 'Период'})
    df_cities = df[df['Наименование территории'].str.lower() != 'российская федерация']

    intervals = df_cities.groupby('Pediod_str')['Персональная_корзина'].agg(P_min='min', P_max='max').reset_index()
    intervals = intervals.rename(columns={'Pediod_str': 'Период'})
    final_df = pd.merge(intervals, df_rf, on='Период', how='left')

    final_df['__date__'] = pd.to_datetime(final_df['Период'], format='%m.%Y', errors='coerce')
    final_df = final_df.sort_values(by='__date__').reset_index(drop=True)
    final_df.insert(0, 't', final_df.index + 1)
    final_df = final_df.drop(columns=['__date__'])

    # Train/Test split
    train_df = final_df[final_df['t'] <= 48]
    test_df = final_df[final_df['t'] > 48]

    # Оптимизация Каухера
    initial_guess = [50.0, 5000.0, 70.0, 7000.0]

    res = minimize(jaccard_loss, initial_guess,
                   args=(train_df['t'].values, train_df['P_min'].values, train_df['P_max'].values),
                   method='Nelder-Mead', options={'maxiter': 5000})

    km, bm, kM, bM = res.x

    # Оценка на тесте (2026)
    t_test = test_df['t'].values
    p_m_test = test_df['P_min'].values
    p_M_test = test_df['P_max'].values

    m_min_test = km * t_test + bm
    m_max_test = kM * t_test + bM

    jaccards = []
    overlap = 0
    for i in range(len(t_test)):
        inter = max(0.0, min(p_M_test[i], m_max_test[i]) - max(p_m_test[i], m_min_test[i]))
        if inter > 0: overlap += 1
        union = max(p_M_test[i], m_max_test[i]) - min(p_m_test[i], m_min_test[i])
        jaccards.append(inter / union if union > 0 else 0)

    print("\n====================================================")
    print("ИТОГОВАЯ ПЕРСОНАЛЬНАЯ МОДЕЛЬ КАУХЕРА:")
    print("====================================================")
    print(f"Персональный темп инфляции [K]: [{km:.2f}, {kM:.2f}] руб/мес")
    print(f"Базис стоимости корзины    [B]: [{bm:.2f}, {bM:.2f}] руб")
    print("----------------------------------------------------")
    print("ПРОВЕРКА НА ТЕСТОВОЙ ВЫБОРКЕ (Прошлые месяцы 2026):")
    print(f"  Индекс Жаккара (Точность): {np.mean(jaccards):.4f}")
    print(f"  Коэффициент накрытия: {(overlap / len(t_test)) * 100:.2f}%")
    print("----------------------------------------------------")
    print("ПЕРСОНАЛЬНЫЙ ИНТЕРВАЛЬНЫЙ ПРОГНОЗ НА ДЕКАБРЬ 2026 (t=60):")
    print(f"  Нижняя граница (Оптимистичная): {km * 60 + bm:.2f} руб.")
    print(f"  Верхняя граница (Пессимистичная): {kM * 60 + bM:.2f} руб.")
    print("====================================================")

    # Сохраняем финальный прогноз по месяцам
    future_t = np.arange(54, 61)
    future_months = ["06.2026", "07.2026", "08.2026", "09.2026", "10.2026", "11.2026", "12.2026"]
    pd.DataFrame({
        'Период': future_months,
        'Прогноз_P_min': np.round(km * future_t + bm, 2),
        'Прогноз_P_max': np.round(kM * future_t + bM, 2)
    }).to_excel("Персональный_прогноз_2026.xlsx", index=False)
    print("Файл 'Персональный_прогноз_2026.xlsx' успешно сохранен.")


if __name__ == "__main__":
    run_personal_analysis()