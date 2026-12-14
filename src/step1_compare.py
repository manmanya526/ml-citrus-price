# -*- coding: utf-8 -*-
"""第 1 步：任务口径确认 + 基线方法 + 多模型同口径比较（默认超参数）。"""
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

from common import FEATS, metrics, save_table, split_frames, load_data


def model_zoo(seed=42):
    """返回参评模型字典（默认超参数）。"""
    return {
        "KNN": make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=5)),
        "决策树": DecisionTreeRegressor(random_state=seed),
        "随机森林": RandomForestRegressor(n_estimators=300, random_state=seed, n_jobs=-1),
        "梯度提升": GradientBoostingRegressor(n_estimators=300, learning_rate=0.05,
                                         max_depth=3, random_state=seed),
        "SVR": make_pipeline(StandardScaler(), SVR(C=10, gamma="scale", epsilon=0.2)),
        "线性回归": make_pipeline(StandardScaler(), LinearRegression()),
    }


BASELINES = {
    "携带法(lag1)": lambda d: d["lag1"].to_numpy(),
    "7日均值(ma7)": lambda d: d["ma7"].to_numpy(),
    "30日均值(ma30)": lambda d: d["ma30"].to_numpy(),
}


def main():
    df = load_data()
    parts = split_frames(df)
    tr, va, te = parts["train"], parts["val"], parts["test"]

    rows = []
    for name, fn in BASELINES.items():
        r = {"方法": name, "类型": "基线"}
        for split_name, part in (("train", tr), ("val", va), ("test", te)):
            m = metrics(part["y"], fn(part))
            r[f"{split_name}_MAPE"] = m["MAPE"]
            r[f"{split_name}_MAE"] = m["MAE"]
            r[f"{split_name}_R2"] = m["R2"]
        rows.append(r)

    for name, mdl in model_zoo().items():
        mdl.fit(tr[FEATS], tr["y"])
        r = {"方法": name, "类型": "机器学习"}
        for split_name, part in (("train", tr), ("val", va), ("test", te)):
            m = metrics(part["y"], mdl.predict(part[FEATS]))
            r[f"{split_name}_MAPE"] = m["MAPE"]
            r[f"{split_name}_MAE"] = m["MAE"]
            r[f"{split_name}_R2"] = m["R2"]
        rows.append(r)

    tab = pd.DataFrame(rows).sort_values("val_MAPE")
    save_table(tab, "t1_compare.csv")
    print(tab.to_string(index=False))

    # 全部指标（含 RMSE）单独存一份，便于报告取数
    detail = []
    for name, fn in BASELINES.items():
        for split_name, part in (("train", tr), ("val", va), ("test", te)):
            m = metrics(part["y"], fn(part))
            detail.append({"方法": name, "划分": split_name, **m})
    for name, mdl in model_zoo().items():
        mdl.fit(tr[FEATS], tr["y"])
        for split_name, part in (("train", tr), ("val", va), ("test", te)):
            m = metrics(part["y"], mdl.predict(part[FEATS]))
            detail.append({"方法": name, "划分": split_name, **m})
    save_table(pd.DataFrame(detail), "t1_compare_detail.csv")


if __name__ == "__main__":
    main()