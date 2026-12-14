# -*- coding: utf-8 -*-
"""第 4 步：典型案例分析（误差最大的样本、季节性拐点、样本外下跌段）。"""
import numpy as np
import pandas as pd

from common import FEATS, TARGET, best_params, build_model, load_data, metrics, save_table


def main():
    df = load_data()
    params = best_params()
    tr = df[df["划分"] == "train"]
    va = df[df["划分"] == "val"]
    te = df[df["划分"] == "test"]

    model = build_model("线性回归(Ridge)", params["线性回归(Ridge)"])
    model.fit(tr[FEATS], tr["y"])

    rows = []
    for split_name, part in (("val", va), ("test", te)):
        s = part.dropna(subset=["y"]).copy()
        s["预测"] = model.predict(s[FEATS])
        s["误差"] = s["预测"] - s["y"]
        s["绝对误差"] = s["误差"].abs()
        s["相对误差%"] = (s["绝对误差"] / s["y"] * 100).round(2)

        picks = []
        picks.append(("绝对误差最大", s.loc[s["绝对误差"].idxmax()]))
        picks.append(("相对误差最大", s.loc[s["相对误差%"].idxmax()]))
        picks.append(("价格最高", s.loc[s["y"].idxmax()]))
        picks.append(("价格最低", s.loc[s["y"].idxmin()]))
        # 相邻两个目标月落差最大的一天（拐点）
        s2 = s.sort_values("y_date")
        jump = s2["y"].diff().abs()
        picks.append(("拐点(相邻目标价差最大)", s2.loc[jump.idxmax()]))

        for tag, r in picks:
            rows.append({
                "划分": split_name, "案例类型": tag,
                "特征日期": str(r["日期"].date()), "目标日期": str(r["y_date"].date()),
                "当期均价": round(float(r[TARGET]), 2),
                "实际未来均价": round(float(r["y"]), 2),
                "模型预测": round(float(r["预测"]), 2),
                "误差": round(float(r["误差"]), 2),
                "相对误差%": float(r["相对误差%"]),
                "lag1基线预测": round(float(r["lag1"]), 2),
                "基线误差": round(float(r["lag1"] - r["y"]), 2),
            })

    tab = pd.DataFrame(rows)
    save_table(tab, "t4_cases.csv")
    print(tab.to_string(index=False))

    # 分月误差汇总，用于定位失效区间
    te2 = te.dropna(subset=["y"]).copy()
    te2["预测"] = model.predict(te2[FEATS])
    te2["月"] = te2["y_date"].dt.month
    g = te2.groupby("月").apply(
        lambda d: pd.Series({
            "样本数": len(d),
            "实际均值": round(d["y"].mean(), 2),
            "预测均值": round(d["预测"].mean(), 2),
            "MAPE": round((d["预测"] - d["y"]).abs().div(d["y"]).mean() * 100, 2),
        }), include_groups=False).reset_index()
    save_table(g, "t4_test_by_month.csv")
    print(g.to_string(index=False))


if __name__ == "__main__":
    main()