# -*- coding: utf-8 -*-
"""第 5 步：模型改进尝试（组合、收缩、自适应切换、比率目标、样本加权）。"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from common import (FEATS, best_params, build_model, load_data, metrics,
                    save_table, split_frames)


def fit_predict(train, evals, name, params, feats=None, weight=None, fity=None):
    feats = feats or FEATS
    mdl = build_model(name, params)
    ytr = fity(train) if fity else train["y"]
    if weight is None:
        mdl.fit(train[feats], ytr)
    elif hasattr(mdl, "steps"):  # Pipeline 需要指定步骤名传权重
        step = mdl.steps[-1][0]
        mdl.fit(train[feats], ytr, **{f"{step}__sample_weight": weight})
    else:
        mdl.fit(train[feats], ytr, sample_weight=weight)
    return [mdl.predict(e[feats]) for e in evals]


def main():
    parts = split_frames(load_data())
    tr, va, te = parts["train"], parts["val"], parts["test"]
    params = best_params()

    ridge_va, ridge_te = fit_predict(tr, [va, te], "线性回归(Ridge)", params["线性回归(Ridge)"])
    gb_va, gb_te = fit_predict(tr, [va, te], "梯度提升", params["梯度提升"])

    rows = []

    def add(name, va_pred, te_pred, note=""):
        m_va, m_te = metrics(va["y"], va_pred), metrics(te["y"], te_pred)
        rows.append({"改进方案": name, "val_MAPE": m_va["MAPE"], "val_MAE": m_va["MAE"],
                     "val_R2": m_va["R2"], "test_MAPE": m_te["MAPE"],
                     "test_MAE": m_te["MAE"], "说明": note})

    add("G0 基准：Ridge(调参后)", ridge_va, ridge_te, "第2步最优线性模型")
    add("G0 基准：梯度提升(调参后)", gb_va, gb_te, "第2步最优树模型")

    # I1 等权组合
    add("I1 等权组合 Ridge+GB", 0.5 * ridge_va + 0.5 * gb_va,
        0.5 * ridge_te + 0.5 * gb_te, "两模型简单平均")
    # I2 加权组合
    add("I2 加权组合 0.7Ridge+0.3GB", 0.7 * ridge_va + 0.3 * gb_va,
        0.7 * ridge_te + 0.3 * gb_te, "按验证集表现加权")

    # I3 向携带法收缩（λ 在验证集上选）
    lam_grid = np.round(np.arange(0.0, 1.01, 0.1), 2)
    best_lam, best_score = None, 1e9
    for lam in lam_grid:
        pred = va["lag1"].to_numpy() + lam * (ridge_va - va["lag1"].to_numpy())
        s = metrics(va["y"], pred)["MAPE"]
        if s < best_score:
            best_lam, best_score = lam, s
    va_s = va["lag1"].to_numpy() + best_lam * (ridge_va - va["lag1"].to_numpy())
    te_s = te["lag1"].to_numpy() + best_lam * (ridge_te - te["lag1"].to_numpy())
    add(f"I3 向携带法收缩(λ={best_lam})", va_s, te_s, "λ 由验证集网格搜索确定")

    # I4 自适应切换：滚动比较模型与携带法近 W 个已知误差
    W = 60
    ev = pd.concat([va, te]).copy()
    ev["pm"] = np.concatenate([ridge_va, ridge_te])
    ev["pc"] = ev["lag1"].to_numpy()
    ev["em"] = (ev["pm"] - ev["y"]).abs()
    ev["ec"] = (ev["pc"] - ev["y"]).abs()
    ev["yend"] = pd.to_datetime(ev["y_date"])
    picks = []
    for i, r in te.iterrows():
        hist = ev[(ev["yend"] < r["日期"])].tail(W)
        use_model = len(hist) >= 10 and hist["em"].mean() <= hist["ec"].mean()
        picks.append(ev.loc[i, "pm"] if use_model else ev.loc[i, "pc"])
    te_adapt = np.array(picks)
    va_adapt = va["lag1"].to_numpy() + best_lam * (ridge_va - va["lag1"].to_numpy())
    add("I4 自适应切换(近60期误差)", va_adapt, te_adapt, "模型更差时退回携带法")

    # I5 比率目标 y/ma30（树模型）
    def ratio_fit(train, evals):
        mdl = RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1)
        mdl.fit(train[FEATS], train["y"] / train["ma30"])
        return [e["ma30"].to_numpy() * mdl.predict(e[FEATS]) for e in evals]

    r_va, r_te = ratio_fit(tr, [va, te])
    add("I5 比率目标 y/ma30(随机森林)", r_va, r_te, "用 ma30 作基准消除价格水平")

    # I6 近期样本加权（半衰期 365 天）
    days = (tr["日期"].max() - tr["日期"]).dt.days.to_numpy()
    w = np.exp(-np.log(2) * days / 365.0)
    w_va, w_te = fit_predict(tr, [va, te], "线性回归(Ridge)", params["线性回归(Ridge)"],
                             weight=w)
    add("I6 近期样本加权(半衰期1年)", w_va, w_te, "越近样本权重越高")

    # I7 组合 + 自适应切换（验证集最优组合，测试期用滚动误差兜底）
    ens_va = 0.5 * ridge_va + 0.5 * gb_va
    ens_te = 0.5 * ridge_te + 0.5 * gb_te
    ev2 = pd.concat([va, te]).copy()
    ev2["pm"] = np.concatenate([ens_va, ens_te])
    ev2["pc"] = ev2["lag1"].to_numpy()
    ev2["em"] = (ev2["pm"] - ev2["y"]).abs()
    ev2["ec"] = (ev2["pc"] - ev2["y"]).abs()
    ev2["yend"] = pd.to_datetime(ev2["y_date"])
    picks2 = []
    for i, r in te.iterrows():
        hist = ev2[(ev2["yend"] < r["日期"])].tail(W)
        use_model = len(hist) >= 10 and hist["em"].mean() <= hist["ec"].mean()
        picks2.append(ev2.loc[i, "pm"] if use_model else ev2.loc[i, "pc"])
    add("I7 组合+自适应切换", ens_va, np.array(picks2), "组合模型为主，漂移时退回基线")

    tab = pd.DataFrame(rows).sort_values("val_MAPE")
    save_table(tab, "t5_improve.csv")
    print(tab.to_string(index=False))
    print("λ*=", best_lam)


if __name__ == "__main__":
    main()