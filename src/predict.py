# -*- coding: utf-8 -*-
"""用保存的模型做一次预测（演示 + 可复用入口）。

用法：
    python src/predict.py                # 用数据集中最后一条可预测样本演示
    python src/predict.py 8.5 8.2 8.0 7.8 8.3 8.4 0.4 0.1
                                        # 依次传入 lag1 lag7 lag14 lag28 ma7 ma30 sd30 趋势_7v30
"""
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd

from common import DATA_MAIN, MODEL_DIR

MODEL_PATH = os.path.join(MODEL_DIR, "citrus_price_model.joblib")


def load_model():
    bundle = joblib.load(MODEL_PATH)
    return bundle["ridge"], bundle["gb"], bundle["meta"]


def predict_from_row(row, ridge, gb, meta):
    """row: dict，键为特征名。返回 (点预测, 下限, 上限)。"""
    X = pd.DataFrame([{f: row[f] for f in meta["features"]}])
    p = 0.5 * ridge.predict(X)[0] + 0.5 * gb.predict(X)[0]
    q10, q90 = meta["interval"]["q10"], meta["interval"]["q90"]
    return float(p), float(p + q10), float(p + q90)


def main():
    ridge, gb, meta = load_model()
    print(f"任务：{meta['task']}")
    print(f"入模特征 {meta['n_features']} 个，训练样本 {meta['train_rows']} 条")

    if len(sys.argv) > 1:
        keys = ["lag1", "lag7", "lag14", "lag28", "ma7", "ma30", "sd30", "趋势_7v30"]
        vals = [float(x) for x in sys.argv[1:]]
        df = pd.read_csv(DATA_MAIN)
        row = df.iloc[-1][meta["features"]].astype(float).to_dict()
        row.update(dict(zip(keys, vals)))
        p, lo, hi = predict_from_row(row, ridge, gb, meta)
        print(f"输入价格特征：{dict(zip(keys, vals))}")
    else:
        df = pd.read_csv(DATA_MAIN)
        row = df.iloc[-1][meta["features"]].astype(float).to_dict()
        p, lo, hi = predict_from_row(row, ridge, gb, meta)
        print(f"演示样本日期：{df.iloc[-1]['日期']}，当期均价 {df.iloc[-1]['均价_公斤']}")
    print(f"预测 {meta['horizon_days']} 天后均价：{p:.2f} 元/公斤（80% 区间 {lo:.2f} ~ {hi:.2f}）")


if __name__ == "__main__":
    main()