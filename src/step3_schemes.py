# -*- coding: utf-8 -*-
"""第 3 步：数据方案比较（固定第 2 步最优超参数，只改数据侧处理）。"""
import numpy as np
import pandas as pd

from common import (BASE, CAL_FEATS, FEATS, PRICE_FEATS, TARGET, WEATHER_FEATS,
                    YEAR_FEATS, best_params, build_model, load_data, metrics,
                    save_table)

MODELS = ["线性回归(Ridge)", "梯度提升", "随机森林"]


def schemes(df):
    """返回 {方案名: (训练集, 验证集, 特征列表, 是否对数目标)}。"""
    out = {}
    full = {k: df[df["划分"] == k] for k in ("train", "val", "test")}

    def pick(feats, train=None, val=None, log=False):
        tr = (train if train is not None else full["train"]).dropna(subset=["y"] + feats)
        va = (val if val is not None else full["val"]).dropna(subset=["y"] + feats)
        return tr, va, feats, log

    out["S1 全特征(22)"] = pick(FEATS)
    out["S2 去天气(11)"] = pick(PRICE_FEATS + CAL_FEATS + YEAR_FEATS)
    out["S3 去日历(20)"] = pick(PRICE_FEATS + WEATHER_FEATS + YEAR_FEATS)
    out["S4 去年(21)"] = pick([f for f in FEATS if f != "年"])
    out["S5 仅价格特征(8)"] = pick(PRICE_FEATS)
    out["S6 训练集取2023年起"] = pick(FEATS, train=full["train"][full["train"]["年"] >= 2023])
    out["S7 训练集取2024年起"] = pick(FEATS, train=full["train"][full["train"]["年"] >= 2024])
    out["S8 对数目标"] = pick(FEATS, log=True)
    return out


def main():
    df = load_data()
    # 对数方案需要变换后的目标列
    df["y_fit"] = df["y"]
    params = best_params()
    rows = []
    for name, (tr, va, feats, log) in schemes(df).items():
        tr = tr.copy()
        va = va.copy()
        if log:
            tr["y_fit"] = np.log(tr["y"])
        for mname in MODELS:
            mdl = build_model(mname, params.get(mname, {}))
            mdl.fit(tr[feats], tr["y_fit"])
            pred = mdl.predict(va[feats])
            if log:
                pred = np.exp(pred)
            m = metrics(va["y"], pred)
            rows.append({"数据方案": name, "模型": mname, "特征数": len(feats),
                         "训练样本": len(tr), "val_MAPE": m["MAPE"],
                         "val_MAE": m["MAE"], "val_R2": m["R2"]})
    tab = pd.DataFrame(rows)
    save_table(tab, "t3_schemes.csv")
    pivot = tab.pivot(index="数据方案", columns="模型", values="val_MAPE")
    save_table(pivot.reset_index(), "t3_schemes_pivot.csv")
    print(pivot.round(3).to_string())


if __name__ == "__main__":
    main()