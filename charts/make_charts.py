"""Строит 4 графика из habit_rpg_research_data_ru.csv (по одному на группу показателей)."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CSV_PATH = "habit_rpg_research_data_ru.csv"
OUT_DIR = Path("charts")
OUT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(CSV_PATH, encoding="utf-8-sig").set_index("id_показателя")

# Группы: название графика, подпись оси, делитель значений, {id: короткая подпись}
GROUPS = {
    "prokrastinatsiya": {
        "title": "Прокрастинация среди студентов",
        "xlabel": "Процент",
        "divider": 1,
        "labels": {
            "academic_procrastination_health_students": "Студенты-медики (метаанализ)",
            "academic_procrastination_us_students": "США: проблемы из-за прокрастинации",
            "academic_performance_harm_us_students": "США: вред успеваемости",
            "significant_distress_us_students": "США: значительный дистресс",
            "undergraduate_procrastination_us": "США: бакалавриат",
        },
    },
    "tekhniki_privychek": {
        "title": "Техники формирования привычек в цифровых вмешательствах",
        "xlabel": "Доля рассмотренных исследований, %",
        "divider": 1,
        "labels": {
            "habit_formation_feedback_monitoring": "Обратная связь и мониторинг",
            "habit_formation_prompts_cues": "Напоминания и сигналы",
            "habit_formation_goal_setting": "Постановка целей",
            "habit_formation_self_monitoring": "Самостоятельное отслеживание",
        },
    },
    "telegram": {
        "title": "Охват Telegram в России (население 12+)",
        "xlabel": "Процент",
        "divider": 1,
        "labels": {
            "telegram_monthly_reach_russia": "Месячный охват",
            "telegram_daily_reach_russia": "Суточный охват",
        },
    },
    "studenty_rf": {
        "title": "Студенты российских вузов",
        "xlabel": "Миллионов человек",
        "divider": 1_000_000,
        "labels": {
            "russian_higher_education_students": "Все студенты",
            "russian_full_time_higher_education_students": "Очная форма",
        },
    },
}

for name, g in GROUPS.items():
    data = df.loc[list(g["labels"]), "значение"] / g["divider"]
    data = data.sort_values()  # самый большой столбец окажется сверху

    fig, ax = plt.subplots(figsize=(9, 4.5))
    bars = ax.barh([g["labels"][i] for i in data.index], data.values, color="#4C78A8")
    ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.set_title(g["title"])
    ax.set_xlabel(g["xlabel"])
    ax.set_xlim(0, data.max() * 1.15)
    fig.tight_layout()
    fig.savefig(OUT_DIR / f"{name}.png", dpi=200)
    plt.close(fig)

print(f"Готово: графики сохранены в папку {OUT_DIR}/")
