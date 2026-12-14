# -*- coding: utf-8 -*-
"""第 2 步：超参数调优（在训练集上拟合，用验证集 MAPE 选参）。"""
import itertools
import json

import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

from common import FEATS, metrics, save_table, split_frames, load_data


def grids():
    return {
        "线性回归(Ridge)": {
            "build": lambda **p: make_pipeline(StandardScaler(), Ridge(**p)),
            "grid": {"alpha": [0.01, 0.1, 1.0, 10.0, 100.0]},
        },
        "KNN": {
            "build": lambda **p: make_pipeline(StandardScaler(), KNeighborsRegressor(**p)),
            "grid": {"n_neighbors": [3, 5, 7, 11, 17, 25], "weights": ["uniform", "distance"]},
        },
        "决策树": {
            "build": lambda **p: DecisionTreeRegressor(random_state=42, **p),
            "grid": {"max_depth": [3, 5, 8, 12, None], "min_samples_leaf": [1, 3, 8]},
        },
        "随机森林": {
            "build": lambda **p: RandomForestRegressor(n_estimators=300, random_state=42,
                                                       n_jobs=-1, **p),
            "grid": {"max_depth": [4, 6, 10, None], "min_samples_leaf": [1, 3, 6],
                     "max_features": [0.5, 1.0]},
        },
        "梯度提升": {
            "build": lambda **p: GradientBoostingRegressor(random_state=42, **p),
            "grid": {"n_estimators": [200, 400], "learning_rate": [0.03, 0.05, 0.1],
                     "max_depth": [2, 3, 4], "subsample": [0.8, 1.0]},
        },
        "SVR": {
            "build": lambda **p: make_pipeline(StandardScaler(), SVR(**p)),
            "grid": {"C": [1.0, 10.0, 50.0, 100.0], "gamma": ["scale", 0.01, 0.03, 0.1],
                     "epsilon": [0.1, 0.2, 0.5]},
        },
    }


def main():
    parts = split_frames(load_data())
    tr, va = parts["train"], parts["val"]
    all_rows, best_rows = [], []

    for name, conf in grids().items():
        best = None
        keys = list(conf["grid"].keys())
        for values in itertools.product(*[conf["grid"][k] for k in keys]):
            params = dict(zip(keys, values))
            mdl = conf["build"](**params)
            mdl.fit(tr[FEATS], tr["y"])
            m_val = metrics(va["y"], mdl.predict(va[FEATS]))
            m_tr = metrics(tr["y"], mdl.predict(tr[FEATS]))
            all_rows.append({
                "模型": name,
                "参数": json.dumps(params, ensure_ascii=False),
                "train_MAPE": m_tr["MAPE"],
                "val_MAPE": m_val["MAPE"],
                "val_MAE": m_val["MAE"],
                "val_R2": m_val["R2"],
            })
            if best is None or m_val["MAPE"] < best[1]["MAPE"]:
                best = (params, m_val)
        best_rows.append({"模型": name, "最优参数": json.dumps(best[0], ensure_ascii=False),
                          "val_MAPE": best[1]["MAPE"], "val_MAE": best[1]["MAE"],
                          "val_RMSE": best[1]["RMSE"], "val_R2": best[1]["R2"]})
        print(name, best[0], best[1]["MAPE"])

    all_tab = pd.DataFrame(all_rows)
    save_table(all_tab, "t2_grid_all.csv")
    best_tab = pd.DataFrame(best_rows).sort_values("val_MAPE")
    save_table(best_tab, "t2_best.csv")
    print(best_tab.to_string(index=False))


if __name__ == "__main__":
    main()