import pandas as pd
import os
import re

# ==============================================================================
# НАСТРОЙКА ПУТЕЙ (Меняй эти две строчки для каждого из 5 файлов)
# ==============================================================================
INPUT_FILE = "sred_potreb_cen_05-2026.xlsx"  # Исходный огромный файл Росстата
OUTPUT_FILE = "Очищенные_данные_05-2026.xlsx"  # Название файла на выходе
# ==============================================================================

# 1. Задаем целевые коды товаров и их точные текстовые названия
target_products = {
    '112': 'Говядина бескостная, кг',
    '114': 'Куры охлажденные и мороженые, кг',
    '701': 'Масло сливочное, кг',
    '1111': 'Молоко питьевое цельное пастеризованное 2,5-3,2% жирности, л',
    '1501': 'Яйца куриные, 10 шт.',
    '2501': 'Картофель, кг',
    '2623': 'Помидоры свежие, кг',
    '3203': 'Пиво, л',
    '5101': 'Порошок стиральный, кг',
    '7803': 'Бензин автомобильный марки АИ-95, л'
}


def is_target_territory(text):
    """
    Функция жесткой фильтрации территорий.
    Пропускает регионы (края, области) и оставляет только нужные города и РФ.
    """
    text_lower = text.lower()

    # 1. Исключаем "край" и "область" сразу, чтобы отсечь Краснодарский край и Приморский край
    if "край" in text_lower or "область" in text_lower:
        return False

    # 2. Проверяем на точное или целевое вхождение
    if "российская федерация" in text_lower:
        return True
    if "нижний тагил" in text_lower:
        return True
    if "санкт-петербург" in text_lower:
        return True
    if "владивосток" in text_lower:
        return True
    if "краснодар" in text_lower:  # Сюда попадет только город, т.к. край мы отсекли выше
        return True

    return False


def parse_sheet_period(sheet_name):
    """
    Преобразует имя листа вида "01(2022)" или просто "01" в формат "01.2022"
    """
    sheet_name = sheet_name.strip()
    # Ищем месяц и год, например из "01(2022)"
    match = re.search(r'(\d{2})\((\d{4})\)', sheet_name)
    if match:
        month, year = match.groups()
        return f"{month}.{year}"

    # Если на листе написано просто "01", а год мы не нашли,
    # попробуем вытащить год из имени самого файла INPUT_FILE (например, "sred_potreb_cen_2022.xlsx")
    file_year_match = re.search(r'202\d', INPUT_FILE)
    file_year = file_year_match.group(0) if file_year_match else "2022"

    # Если имя листа просто число (например "1" или "01")
    if sheet_name.isdigit():
        month = sheet_name.zfill(2)  # дописываем ноль спереди, если это "1" -> "01"
        return f"{month}.{file_year}"

    return sheet_name


def clean_and_collect_year_data(file_path):
    print(f"Начинаю чтение файла: {file_path}")
    xls = pd.ExcelFile(file_path)

    all_months_data = []

    # Перебираем все листы в книге
    for sheet_name in xls.sheet_names:
        # Улучшенная проверка на лист содержания (пропускаем его)
        if 'содерж' in sheet_name.lower() or sheet_name.strip() == '1':
            print(f" -> Пропускаю технический лист: {sheet_name}")
            continue

        print(f" -> Обрабатываю лист: {sheet_name}")

        # Читаем лист. Коды товаров у Росстата идут в 3-й строке (header=2)
        df = pd.read_excel(file_path, sheet_name=sheet_name, header=2)

        # ЗАЩИТА: Если лист пустой или поврежденный (меньше 2 столбцов), пропускаем его
        if df.shape[1] < 2:
            print(f"    [Предупреждение] На листе {sheet_name} недостаточно столбцов. Пропускаю.")
            continue

        # Преобразуем названия колонок в строки, чтобы избежать ошибок типов данных
        df.columns = df.columns.astype(str)

        # Переименовываем первые две колонки
        df.columns.values[0] = 'Код территории'
        df.columns.values[1] = 'Наименование территории'

        # ЗАЩИТА ОТ float/NaN: Удаляем строки, где название территории пустое
        df = df.dropna(subset=['Наименование территории'])
        df['Наименование территории'] = df['Наименование территории'].astype(str).str.strip()

        # Применяем нашу новую функцию фильтрации к строкам
        city_mask = df['Наименование территории'].apply(is_target_territory)
        df_filtered = df[city_mask].copy()

        # Оставляем только колонку наименования и целевые коды товаров (Код территории ИГНОРИРУЕМ)
        columns_to_keep = ['Наименование территории']
        for col in target_products.keys():
            if col in df_filtered.columns:
                columns_to_keep.append(col)

        # Оставляем только нужные колонки
        df_filtered = df_filtered[columns_to_keep]

        # Переименовываем числовые коды в понятные названия
        df_filtered.rename(columns=target_products, inplace=True)

        # Формируем красивый период в формате ММ.ГГГГ
        df_filtered['Период'] = parse_sheet_period(sheet_name)

        all_months_data.append(df_filtered)

    # Объединяем все месяцы в одну общую таблицу
    if all_months_data:
        final_df = pd.concat(all_months_data, ignore_index=True)

        # Переставим столбец "Период" на второе место для красоты визуального восприятия
        cols = list(final_df.columns)
        if 'Период' in cols:
            cols.insert(1, cols.pop(cols.index('Период')))
            final_df = final_df[cols]

        return final_df
    else:
        print("Не удалось извлечь данные ни из одного листа.")
        return None


# Запуск процесса обработки
if os.path.exists(INPUT_FILE):
    cleaned_table = clean_and_collect_year_data(INPUT_FILE)

    if cleaned_table is not None:
        # Сохраняем в новый аккуратный Excel файл на один лист
        cleaned_table.to_excel(OUTPUT_FILE, index=False)
        print(f"\n🎉 Успех! Очищенная таблица сохранена в файл: {OUTPUT_FILE}")
        print(f"Всего собранных строк: {len(cleaned_table)}")
else:
    print(f"❌ Ошибка: Файл {INPUT_FILE} не найден в текущей папке. Проверь название.")