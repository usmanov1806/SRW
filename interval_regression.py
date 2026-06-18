import pandas as pd
import numpy as np
import os

INPUT_FILE = "Интервальные_данные_2022_2026.xlsx"


def build_interval_regression():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ Ошибка: Файл {INPUT_FILE} не найден.")
        return

    df = pd.read_excel(INPUT_FILE)

    print("Запускаю расчет параметров интервальной регрессии по времени...")

    # Извлекаем переменные
    t = df['t'].values
    P_min = df['P_min'].values
    P_max = df['P_max'].values

    # 1. Строим линейный тренд для нижней границы (P_min) методом наименьших квадратов
    k_min, b_min = np.polyfit(t, P_min, 1)

    # 2. Строим линейный тренд для верхней границы (P_max)
    k_max, b_max = np.polyfit(t, P_max, 1)

    print("\n====================================================")
    print("МАТЕМАТИЧЕСКАЯ МОДЕЛЬ ИНТЕРВАЛЬНОГО КОРИДОРА:")
    print("====================================================")
    print(f"Нижняя граница коридора: P_min(t) = {k_min:.2f} * t + {b_min:.2f}")
    print(f"Верхняя граница коридора: P_max(t) = {k_max:.2f} * t + {b_max:.2f}")
    print("====================================================")

    # Рассчитаем теоретические (модельные) границы для проверки качества накрытия данных
    df['Model_min'] = k_min * df['t'] + b_min
    df['Model_max'] = k_max * df['t'] + b_max

    # Проверим, сколько реальных интервалов пересекаются или входят в наш коридор
    # (Метрика адекватности модели)
    is_inside = (df['P_min'] >= df['Model_min'] - 100) & (df['P_max'] <= df['Model_max'] + 100)
    coverage_pct = (is_inside.sum() / len(df)) * 100
    print(f"Качество модели: построенный коридор описывает {coverage_pct:.1f}% временного ряда с допустимым шагом.")

    # Сохраняем модель с добавленными прогнозными параметрами
    OUTPUT_FILE = "Модель_интервальной_регрессии.xlsx"
    df.to_excel(OUTPUT_FILE, index=False)
    print(f"\nДанные модели сохранены в: {OUTPUT_FILE}")


if __name__ == "__main__":
    build_interval_regression()