import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

data_fin = pd.read_csv("/mnt/data/financial_data(1).csv")
data_prol = pd.read_csv("/mnt/data/prolongations(1).csv")


month_cols = [
    c for c in data_fin.columns if c not in ["id", "Причина дубля", "Account"]
]
data_fin = data_fin.groupby(["id", "Account"], as_index=False)[month_cols].sum()


df = data_prol.merge(data_fin.drop(columns=["Account"]), on="id", how="left")


def month_to_dt(m):
    """Преобразование колонки месяца в datetime (YYYY-MM)."""
    return datetime.strptime(m, "%Y-%m")


months = sorted(month_cols, key=lambda x: month_to_dt(x))


res = []

for i in range(1, len(months)):
    m_prev = months[i - 1]
    m_cur = months[i]

    base1 = df.loc[df["month"] == m_prev]
    sum_last_prev = base1[m_prev].sum()
    sum_next_cur = base1[base1[m_cur] > 0][m_cur].sum()
    coef1_total = sum_next_cur / sum_last_prev if sum_last_prev else np.nan

    if i >= 2:
        m_2prev = months[i - 2]
        base2 = df.loc[df["month"] == m_2prev]
        base2 = base2[base2[m_prev] == 0]
        sum_last_2prev = base2[m_2prev].sum()
        sum_next_cur2 = base2[base2[m_cur] > 0][m_cur].sum()
        coef2_total = sum_next_cur2 / sum_last_2prev if sum_last_2prev else np.nan
    else:
        coef2_total = np.nan

    for am, grp in df.groupby("AM"):
        s1 = grp.loc[grp["month"] == m_prev]
        base1_sum = s1[m_prev].sum()
        next1_sum = s1[s1[m_cur] > 0][m_cur].sum()
        c1 = next1_sum / base1_sum if base1_sum else np.nan

        if i >= 2:
            s2 = grp.loc[grp["month"] == m_2prev]
            s2 = s2[s2[m_prev] == 0]
            base2_sum = s2[m_2prev].sum()
            next2_sum = s2[s2[m_cur] > 0][m_cur].sum()
            c2 = next2_sum / base2_sum if base2_sum else np.nan
        else:
            c2 = np.nan

        res.append({"month": m_cur, "AM": am, "coef1": c1, "coef2": c2})

    res.append(
        {"month": m_cur, "AM": "TOTAL", "coef1": coef1_total, "coef2": coef2_total}
    )

result_df = pd.DataFrame(res)


annual = (
    result_df.groupby("AM", as_index=False)[["coef1", "coef2"]]
    .mean(numeric_only=True)
    .assign(month="YEAR_2023")
)

final = pd.concat([result_df, annual], ignore_index=True)


out_path = Path("/mnt/data/prolongation_report.xlsx")
with pd.ExcelWriter(out_path) as writer:
    final.to_excel(writer, sheet_name="Monthly_Coefs", index=False)
    # сводная таблица по менеджерам
    pivot = final.pivot_table(
        index="AM", columns="month", values=["coef1", "coef2"], aggfunc="mean"
    )
    pivot.to_excel(writer, sheet_name="Pivot_AM")

print("Отчет сохранен в", out_path)
