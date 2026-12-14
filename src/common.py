# -*- coding: utf-8 -*-
"""公共工具：数据加载、特征定义、指标计算、模型库、绘图风格。
任务口径：用第 t 日已知信息预测 t+30 日的沃柑批发均价（提前一个月）。
"""
import json
import os

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 优先读仓库内的数据集（data/final/），回退到本地副本 data_main.csv
_CANDIDATES = [os.path.join(BASE, "data", "final", "citrus_price_main.csv"),
               os.path.join(BASE, "data_main.csv")]
DATA_MAIN = next((p for p in _CANDIDATES if os.path.exists(p)), _CANDIDATES[-1])
DATA_SPLIT = os.path.join(BASE, "data", "final", "split_main.csv")
TAB_DIR = os.path.join(BASE, "outputs", "tables")
FIG_DIR = os.path.join(BASE, "figures")
MODEL_DIR = os.path.join(BASE, "models")
for _d in (TAB_DIR, FIG_DIR, MODEL_DIR):
    os.makedirs(_d, exist_ok=True)

HORIZON = 30  # 提前天数

# 说明：原始 32 列中，"距上次报价天数""上市季""产区霜冻风险""报价密集度_7d"
# "是否有报价" 在全体样本上为常数，信息量为零，建模前剔除。
PRICE_FEATS = ["lag1", "lag7", "lag14", "lag28", "ma7", "ma30", "sd30", "趋势_7v30"]
CAL_FEATS = ["月", "旬"]
WEATHER_FEATS = ["产区均温", "产区最高温", "产区最低温", "产区降水", "产区湿度",
                 "产区辐射", "产区低温日数_7d", "产区降水_7d",
                 "产区均温_7d", "产区均温_30d", "积温_生长期"]
YEAR_FEATS = ["年"]
FEATS = PRICE_FEATS + CAL_FEATS + WEATHER_FEATS + YEAR_FEATS  # 22 维入模特征

TARGET = "均价_公斤"


def load_data(horizon=HORIZON, use_log=False):
    """读取主数据集，构造 t+horizon 的预测目标。"""
    df = pd.read_csv(DATA_MAIN)
    df["日期"] = pd.to_datetime(df["日期"])
    df = df.sort_values("日期").reset_index(drop=True)
    df["y"] = df[TARGET].shift(-horizon)
    df["y_date"] = df["日期"].shift(-horizon)
    df["y_log"] = np.log(df["y"]) if use_log else np.nan
    return df


def split_frames(df, feats=None):
    """按仓库给定的 train/val/test 划分取子集，并剔除无标签样本。"""
    feats = feats or FEATS
    d = df.dropna(subset=["y"] + feats).copy()
    return {k: d[d["划分"] == k].copy() for k in ("train", "val", "test")}


def metrics(y_true, y_pred):
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    err = y_pred - y_true
    ss_res = float((err ** 2).sum())
    ss_tot = float(((y_true - y_true.mean()) ** 2).sum())
    return {
        "MAE": round(float(np.abs(err).mean()), 4),
        "RMSE": round(float(np.sqrt((err ** 2).mean())), 4),
        "MAPE": round(float((np.abs(err) / y_true).mean() * 100), 3),
        "R2": round(1 - ss_res / ss_tot, 4) if ss_tot > 0 else float("nan"),
        "n": int(len(y_true)),
    }


def evaluate(model, tr, ev, feats=None):
    feats = feats or FEATS
    model.fit(tr[feats], tr["y"])
    pred = model.predict(ev[feats])
    return metrics(ev["y"], pred), pred


def save_table(df, name, index=False):
    path = os.path.join(TAB_DIR, name)
    df.to_csv(path, index=index, encoding="utf-8-sig")
    return path


def save_json(obj, name):
    path = os.path.join(TAB_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return path


def build_model(name, params=None):
    """按名称+参数字典构造模型（供第 3 步之后复用第 2 步的最优超参数）。"""
    import json as _json

    from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.neighbors import KNeighborsRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVR
    from sklearn.tree import DecisionTreeRegressor

    params = params or {}
    if isinstance(params, str):
        params = _json.loads(params)
    if name in ("线性回归", "线性回归(Ridge)"):
        return make_pipeline(StandardScaler(), Ridge(**params))
    if name == "KNN":
        return make_pipeline(StandardScaler(), KNeighborsRegressor(**params))
    if name == "决策树":
        return DecisionTreeRegressor(random_state=42, **params)
    if name == "随机森林":
        return RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1, **params)
    if name == "梯度提升":
        return GradientBoostingRegressor(random_state=42, **params)
    if name == "SVR":
        return make_pipeline(StandardScaler(), SVR(**params))
    raise ValueError(f"未知模型：{name}")


def best_params():
    """读取第 2 步调参结果，返回 {模型名: 参数字典}。"""
    import json as _json
    path = os.path.join(TAB_DIR, "t2_best.csv")
    tab = pd.read_csv(path)
    return {r["模型"]: _json.loads(r["最优参数"]) for _, r in tab.iterrows()}


def set_plot_style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    candidates = [
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            font_manager.fontManager.addfont(p)
            name = font_manager.FontProperties(fname=p).get_name()
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 160
    plt.rcParams["savefig.bbox"] = "tight"
    plt.rcParams["axes.grid"] = True
    plt.rcParams["grid.alpha"] = 0.25
    plt.rcParams["axes.edgecolor"] = "#666666"
    return plt