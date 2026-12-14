# -*- coding: utf-8 -*-
"""第 0 步：数据概览与检查。"""
import numpy as np
import pandas as pd

from common import (BASE, DATA_MAIN, DATA_SPLIT, FEATS, HORIZON, TARGET, load_data,
                    save_json, save_table, split_frames)


def main():
    df = load_data()
    raw = pd.read_csv(DATA_MAIN)
    split_ref = pd.read_csv(DATA_SPLIT)

    info = {
        "n_rows": int(len(raw)),
        "n_cols": int(raw.shape[1]),
        "date_min": str(raw["日期"].min()),
        "date_max": str(raw["日期"].max()),
        "n_variety": int(raw["品种组"].nunique()),
        "variety": raw["品种组"].unique().tolist(),
        "target_mean": round(float(raw[TARGET].mean()), 3),
        "target_std": round(float(raw[TARGET].std()), 3),
        "target_min": round(float(raw[TARGET].min()), 3),
        "target_max": round(float(raw[TARGET].max()), 3),
        "n_feats_used": len(FEATS),
        "horizon": HORIZON,
        "missing_cells": int(raw.isna().sum().sum()),
        "dup_dates": int(raw["日期"].duplicated().sum()),
        "split_ref_rows": int(len(split_ref)),
    }

    parts = split_frames(df)
    rows = []
    for k in ("train", "val", "test"):
        s = parts[k]
        rows.append({
            "划分": k,
            "样本数": len(s),
            "特征日期区间": f"{s['日期'].min()} ~ {s['日期'].max()}",
            "目标日期区间": f"{s['y_date'].min()} ~ {s['y_date'].max()}",
            "均价均值": round(float(s[TARGET].mean()), 3),
            "均价标准差": round(float(s[TARGET].std()), 3),
            "目标均值": round(float(s["y"].mean()), 3),
        })
    tab = pd.DataFrame(rows)
    save_table(tab, "t0_split.csv")
    info["split"] = rows

    # 各划分价格水平变化幅度（用于解释样本外失效）
    info["level_shift_test_vs_train"] = round(
        float(parts["test"][TARGET].mean() / parts["train"][TARGET].mean() - 1) * 100, 2)

    # 特征缺失/常数检查
    chk = []
    for c in FEATS:
        chk.append({"特征": c, "缺失率": round(float(df[c].isna().mean()), 4),
                    "唯一值数": int(df[c].nunique())})
    chk = pd.DataFrame(chk)
    save_table(chk, "t0_features.csv")
    info["constant_feats"] = chk[chk["唯一值数"] <= 2]["特征"].tolist()

    save_json(info, "t0_info.json")
    print(tab.to_string(index=False))
    print(info)


if __name__ == "__main__":
    main()