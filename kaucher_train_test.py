import pandas as pd
import numpy as np
from scipy.optimize import minimize
import os

INPUT_FILE = "Интервальные_данные_2022_2026.xlsx"


def jaccard_loss(params, t, p_min, p_max):
    km, bm, kM, bM = params
    m_min = km * t + bm
    m_max = kM * t + bM

    if np.any(m_min > m_max):
        return 1e10

    total_jaccard = 0
    for i in range(len(t)):
        inter_min = max(p_min[i], m_min[i])
        inter_max = min(p_max[i], m_max[i])
        intersection = max(0.0, inter_max - inter_min)

        union = max(p_max[i], m_max[i]) - min(p_min[i], m_min[i])
        total_jaccard += intersection / union if union > 0 else 0

    return - (total_jaccard / len(t))


def calculate_metrics(t, p_min, p_max, km, bm, kM, bM):
    m_min = km * t + bm
    m_max = kM * t + bM

    overlap = 0
    jaccards = []
    for i in range(len(t)):
        inter_min = max(p_min[i], m_min[i])
        inter_max = min(p_max[i], m_max[i])
        inter = max(0.0, inter_max - inter_min)
        if inter > 0:
            overlap += 1

        union = max(p_max[i], m_max[i]) - min(p_min[i], m_min[i])
        jaccards.append(inter / union if union > 0 else 0)

    coverage = (overlap / len(t)) * 100
    avg_jaccard = np.mean(jaccards)
    mae_min = np.mean(np.abs(p_min - m_min))
    mae_max = np.mean(np.abs(p_max - m_max))

    return coverage, avg_jaccard, mae_min, mae_max


def run_experiment():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ Файл {INPUT_FILE} не найден.")
        return

    df = pd.read_excel(INPUT_FILE)

    # СТРОГОЕ РАЗДЕЛЕНИЕ ВЫБОРКИ
    # Train: 2022-2025 (t <= 48), Test: 2026 (t > 48)
    train_df = df[df['t'] <= 48]
    test_df = df[df['t'] > 48]

    print(f"Размер обучающей выборки (2022-2025): {len(train_df)} мес.")
    print(f"Размер тестовой выборки (2026): {len(test_df)} мес.")

    # Данные для обучения
    t_train = train_df['t'].values
    p_min_train = train_df['P_min'].values
    p_max_train = train_df['P_max'].values

    # Данные для теста
    t_test = test_df['t'].values
    p_min_test = test_df['P_min'].values
    p_max_test = test_df['P_max'].values

    # Базовое МНК-приближение для старта оптимизации
    initial_guess = [24.51, 2048.52, 36.68, 2721.36]

    print("\nОбучение интервальной модели Каухера на Train выборке...")
    res = minimize(jaccard_loss, initial_guess, args=(t_train, p_min_train, p_max_train),
                   method='Nelder-Mead', options={'maxiter': 3000})

    km_opt, bm_opt, kM_opt, bM_opt = res.x

    # Считаем метрики на обучении
    tr_cov, tr_jac, tr_mae_m, tr_mae_M = calculate_metrics(
        t_train, p_min_train, p_max_train, km_opt, bm_opt, kM_opt, bM_opt
    )

    # Считаем метрики на тесте (2026 год, который модель не видела)
    te_cov, te_jac, te_mae_m, te_mae_M = calculate_metrics(
        t_test, p_min_test, p_max_test, km_opt, bm_opt, kM_opt, bM_opt
    )

    print("\n====================================================")
    print("РЕЗУЛЬТАТЫ СТРОГОЙ TRAIN/TEST ВАЛИДАЦИИ (КАУХЕР):")
    print("====================================================")
    print(f"Параметры модели:")
    print(f"  [K] = [{km_opt:.2f}, {kM_opt:.2f}] руб/мес")
    print(f"  [B] = [{bm_opt:.2f}, {bM_opt:.2f}] руб")
    print("----------------------------------------------------")
    print("МЕТРИКИ НА ОБУЧАЮЩЕЙ ВЫБОРКЕ (Train, 2022-2025):")
    print(f"  Индекс Жаккара: {tr_jac:.4f}")
    print(f"  Коэффициент накрытия: {tr_cov:.2f}%")
    print(f"  MAE (нижняя/верхняя): {tr_mae_m:.2f} / {tr_mae_M:.2f} руб.")
    print("----------------------------------------------------")
    print("МЕТРИКИ НА ТЕСТОВОЙ ВЫБОРКЕ (Test, 2026 год):")
    print(f"  Индекс Жаккара: {te_jac:.4f}")
    print(f"  Коэффициент накрытия: {te_cov:.2f}%")
    print(f"  MAE (нижняя/верхняя): {te_mae_m:.2f} / {te_mae_M:.2f} руб.")
    print("====================================================")


if __name__ == "__main__":
    run_experiment()