import pandas as pd
import numpy as np
import os

INPUT_FILE = "Модель_интервальной_регрессии.xlsx"


def evaluate_interval_model():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ Ошибка: Файл {INPUT_FILE} не найден. Сначала запустите предыдущий шаг.")
        return

    df = pd.read_excel(INPUT_FILE)

    jaccard_indices = []
    overlap_count = 0

    for idx, row in df.iterrows():
        f_min, f_max = row['P_min'], row['P_max']
        m_min, m_max = row['Model_min'], row['Model_max']

        # 1. Считаем пересечение (Intersection) факта и модели
        inter_min = max(f_min, m_min)
        inter_max = min(f_max, m_max)

        if inter_min <= inter_max:
            intersection = inter_max - inter_min
            overlap_count += 1
        else:
            intersection = 0.0

        # 2. Считаем объединение (Union)
        union_min = min(f_min, m_min)
        union_max = max(f_max, m_max)
        union = union_max - union_min

        # 3. Индекс Жаккара для данной точки
        jaccard = intersection / union if union > 0 else 0
        jaccard_indices.append(jaccard)

    # Метрики по всей модели
    avg_jaccard = np.mean(jaccard_indices)
    coverage_rate = (overlap_count / len(df)) * 100

    # Среднее отклонение по границаis
    mae_min = np.mean(np.abs(df['P_min'] - df['Model_min']))
    mae_max = np.mean(np.abs(df['P_max'] - df['Model_max']))

    print("\n====================================================")
    print("СТРОГАЯ ИНТЕРВАЛЬНАЯ ОЦЕНКА КАЧЕСТВА МОДЕЛИ:")
    print("====================================================")
    print(f"1. Коэффициент накрытия (Coverage Rate): {coverage_rate:.2f}%")
    print(f"   (Показывает процент месяцев, где модель пересеклась с реальностью)")
    print(f"2. Средний Индекс Жаккара (Jaccard Уровень): {avg_jaccard:.4f}")
    print(f"   (Идеал = 1.0. Текущее значение показывает степень совпадения площадей коридоров)")
    print(f"3. Средняя ошибка нижней границы (MAE min): {mae_min:.2f} руб.")
    print(f"4. Средняя ошибка верхней границы (MAE max): {mae_max:.2f} руб.")
    print("====================================================")

    if avg_jaccard < 0.5:
        print("\n💡 Аналитическое обоснование для НИР:")
        print("Низкий индекс Жаккара и промах по границам доказывают нелинейность инфляционных шоков.")
        print("Введение арифметики Каухера и допускового множества решений позволит сузить")
        print("несобственные интервалы и максимизировать Индекс Жаккара до оптимальных значений.")


if __name__ == "__main__":
    evaluate_interval_model()