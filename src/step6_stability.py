# -*- coding: utf-8 -*-
"""第 6 步：稳定性检验（5 组走步切分，比较候选最终模型）。"""
import numpy as np
import pandas as pd

from common import (FEATS, best_params, build_model, load_data, metrics,
                    save_table)


def batches(df):
    """构造 5 组“训练期 / 验证期”切分，均按时间先后。"""
    out = []
    specs = [
        ("B1 训练2022→验证2023", [2022], [2023]),
        ("B2 训练2022-2023→验证2024", [2022, 2023], [2024]),
        ("B3 训练2022-2024→验证2025", [2022, 2023, 2024], [2025]),
        ("B4 训练2023-2024→验证2025", [2023, 2024], [2025]),
        ("B5 训练2022-2025→验证2026", [2022, 2023, 2024, 2025], [2026]),
    ]
    d = df.dropna(subset=["y"]).copy()
    d["年份"] = d["日期"].dt.year
    for name, tr_years, va_years in specs:
        tr = d[d["年份"].isin(tr_years)]
        va = d[d["年份"].isin(va_years)]
        out.append((name, tr, va))
    return out


def main():
    df = load_data()
    params = best_params()
    rows = []
    for name, tr, va in batches(df):
        ridge = build_model("线性回归(Ridge)", params["线性回归(Ridge)"]).fit(tr[FEATS], tr["y"])
        gb = build_model("梯度提升", params["梯度提升"]).fit(tr[FEATS], tr["y"])
        preds = {
            "A 组合(Ridge+GB)": 0.5 * ridge.predict(va[FEATS]) + 0.5 * gb.predict(va[FEATS]),
            "B 梯度提升": gb.predict(va[FEATS]),
            "C 线性回归(Ridge)": ridge.predict(va[FEATS]),
            "D 携带法(基线)": va["lag1"].to_numpy(),
        }
        for mname, p in preds.items():
            m = metrics(va["y"], p)
            rows.append({"切分": name, "模型": mname, "训练样本": len(tr), "验证样本": len(va),
                         "MAPE": m["MAPE"], "MAE": m["MAE"], "RMSE": m["RMSE"], "R2": m["R2"]})

    tab = pd.DataFrame(rows)
    save_table(tab, "t6_stability.csv")

    piv = tab.pivot(index="切分", columns="模型", values="MAPE")
    print(piv.round(2).to_string())

    summary = []
    for mname in piv.columns:
        s = piv[mname]
        summary.append({"模型": mname, "MAPE均值": round(s.mean(), 2),
                        "MAPE标准差": round(s.std(ddof=1), 2),
                        "最差批次MAPE": round(s.max(), 2),
                        "最优批次MAPE": round(s.min(), 2)})
    summ = pd.DataFrame(summary).sort_values("MAPE均值")
    # A 与 B 的逐批胜负
    wins = int((piv["A 组合(Ridge+GB)"] < piv["B 梯度提升"]).sum())
    summ["A优于B批次数"] = "-"
    summ.loc[summ["模型"] == "A 组合(Ridge+GB)", "A优于B批次数"] = f"{wins}/5"
    save_table(summ, "t6_summary.csv")
    print(summ.to_string(index=False))


if __name__ == "__main__":
    main()