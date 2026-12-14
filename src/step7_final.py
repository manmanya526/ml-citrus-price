# -*- coding: utf-8 -*-
"""第 7 步：最终模型训练、测试集一次性评估、模型保存。"""
import json
import os

import joblib
import numpy as np
import pandas as pd

from common import (FEATS, HORIZON, MODEL_DIR, best_params, build_model,
                    load_data, metrics, save_table)


def main():
    df = load_data()
    parts = {k: df[df["划分"] == k].dropna(subset=["y"] + FEATS) for k in ("train", "val", "test")}
    tr_va = pd.concat([parts["train"], parts["val"]])
    te = parts["test"]
    params = best_params()

    ridge = build_model("线性回归(Ridge)", params["线性回归(Ridge)"]).fit(tr_va[FEATS], tr_va["y"])
    gb = build_model("梯度提升", params["梯度提升"]).fit(tr_va[FEATS], tr_va["y"])

    p_ridge = ridge.predict(te[FEATS])
    p_gb = gb.predict(te[FEATS])
    p_ens = 0.5 * p_ridge + 0.5 * p_gb

    rows = []
    for name, pred in (("A 组合(Ridge+GB)", p_ens), ("B 线性回归(Ridge)", p_ridge),
                       ("C 梯度提升", p_gb), ("D 携带法(基线)", te["lag1"].to_numpy())):
        m = metrics(te["y"], pred)
        rows.append({"模型": name, **m})
    tab = pd.DataFrame(rows)
    save_table(tab, "t7_final.csv")
    print(tab.to_string(index=False))

    # 残差区间（用验证集残差，组合模型）
    p_val = 0.5 * ridge.predict(parts["val"][FEATS]) + 0.5 * gb.predict(parts["val"][FEATS])
    resid = parts["val"]["y"].to_numpy() - p_val
    q10, q90 = np.quantile(resid, [0.1, 0.9])
    cover_val = float(((parts["val"]["y"] >= p_val + q10) & (parts["val"]["y"] <= p_val + q90)).mean())
    cover_test = float(((te["y"] >= p_ens + q10) & (te["y"] <= p_ens + q90)).mean())

    meta = {
        "task": f"预测 {HORIZON} 天后的沃柑批发均价（元/公斤）",
        "horizon_days": HORIZON,
        "features": FEATS,
        "n_features": len(FEATS),
        "train_rows": int(len(tr_va)),
        "test_rows": int(len(te)),
        "params_ridge": params["线性回归(Ridge)"],
        "params_gb": params["梯度提升"],
        "ensemble_weight": {"ridge": 0.5, "gb": 0.5},
        "interval": {"q10": round(float(q10), 4), "q90": round(float(q90), 4),
                     "coverage_val": round(cover_val, 4), "coverage_test": round(cover_test, 4)},
        "test_metrics": {r["模型"]: {"MAPE": r["MAPE"], "MAE": r["MAE"], "RMSE": r["RMSE"],
                                   "R2": r["R2"]} for _, r in tab.iterrows()},
    }
    joblib.dump({"ridge": ridge, "gb": gb, "meta": meta},
                os.path.join(MODEL_DIR, "citrus_price_model.joblib"))
    with open(os.path.join(MODEL_DIR, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    out = te[["日期", "y_date", "均价_公斤", "lag1", "y"]].copy()
    out["预测_组合"] = np.round(p_ens, 3)
    out["误差"] = np.round(p_ens - out["y"], 3)
    out["下限"] = np.round(p_ens + q10, 3)
    out["上限"] = np.round(p_ens + q90, 3)
    out["命中区间"] = (out["y"] >= out["下限"]) & (out["y"] <= out["上限"])
    save_table(out, "t7_test_predict.csv", index=False)
    print(meta["interval"])
    print("区间覆盖率 val=%.3f test=%.3f" % (cover_val, cover_test))


if __name__ == "__main__":
    main()