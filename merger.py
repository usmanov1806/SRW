import pandas as pd
import os

# ==============================================================================
# НАСТРОЙКА ПУТЕЙ И ФАЙЛОВ
# ==============================================================================
files_to_merge = [
    "Очищенные_данные_2022.xlsx",
    "Очищенные_данные_2023.xlsx",
    "Очищенные_данные_2024.xlsx",
    "Очищенные_данные_2025.xlsx",
    "Очищенные_данные_05-2026.xlsx"
]

FINAL_OUTPUT_FILE = "Сводные_данные_2022_2026.xlsx"


# ==============================================================================

def merge_and_sort_datasets():
    all_dfs = []

    print("Начинаю сборку и объединение файлов...")

    for file_name in files_to_merge:
        if os.path.exists(file_name):
            print(f" -> Чтение файла: {file_name}")
            df = pd.read_excel(file_name)

            if 'Период' in df.columns:
                # Приводим к строке
                df['Период'] = df['Период'].astype(str).str.strip()

                # ИСПРАВЛЕНО: \d{1,2} вместо \d{2}, чтобы корректно ловить "1.2026", "2.2026" и т.д.
                df = df[df['Период'].str.contains(r'\d{1,2}\.\d{4}', na=False)]

                # Дополнительно: если месяц превратился в "1.2026", сделаем его красивым "01.2026"
                def fix_period_format(p_str):
                    if '.' in p_str:
                        parts = p_str.split('.')
                        if len(parts) == 2 and len(parts[0]) == 1:
                            return f"{parts[0].zfill(2)}.{parts[1]}"
                    return p_str

                df['Период'] = df['Период'].apply(fix_period_format)

            all_dfs.append(df)
        else:
            print(f" ⚠️ [Предупреждение] Файл {file_name} не найден. Пропускаю.")

    if not all_dfs:
        print("❌ Ошибка: Не найдено ни одного корректного файла для объединения!")
        return

    # Склеиваем все таблицы по вертикали
    combined_df = pd.concat(all_dfs, ignore_index=True)

    print("\nСортировка временного ряда...")

    # Переводим во временной тип для правильной сортировки
    combined_df['__temp_date__'] = pd.to_datetime(combined_df['Период'], format='%m.%Y', errors='coerce')

    # Удаляем строки, которые не распознались
    initial_len = len(combined_df)
    combined_df = combined_df.dropna(subset=['__temp_date__'])
    dropped_rows = initial_len - len(combined_df)
    if dropped_rows > 0:
        print(f"    [Очистка] Удалено {dropped_rows} строк с некорректным форматом периода.")

    # Сортируем хронологически
    combined_df = combined_df.sort_values(by=['__temp_date__', 'Наименование территории'], ascending=[True, True])

    # Удаляем временную колонку
    combined_df = combined_df.drop(columns=['__temp_date__'])

    # Сохраняем итоговый файл
    combined_df.to_excel(FINAL_OUTPUT_FILE, index=False)

    print(f"\n🎉 Успех! Полный датасет объединен и сохранен в: {FINAL_OUTPUT_FILE}")
    print(f"Итоговая таблица содержит строк: {len(combined_df)}")
    print(f"Доступные территории: {combined_df['Наименование территории'].unique()}")


if __name__ == "__main__":
    merge_and_sort_datasets()