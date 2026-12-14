# -*- coding: utf-8 -*-
"""生成报告用图（fig1~fig8）。"""
import json
import os

import numpy as np
import pandas as pd

from common import DATA_MAIN, FEATS, FIG_DIR, TAB_DIR, load_data, set_plot_style

plt = set_plot_style()
C = {"主": "#2f6f9f", "辅": "#d98b3a", "灰": "#8a8f98", "红": "#b8443c", "绿": "#4a8b6f"}


def t(name):
    return pd.read_csv(os.path.join(TAB_DIR, name))


def fig1_price_series():
    df = load_data()
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    colors = {"train": C["主"], "val": C["辅"], "test": C["红"]}
    labels = {"train": "训练集(2022-2024)", "val": "验证集(2025)", "test": "测试集(2026)"}
    for k in ("train", "val", "test"):
        s = df[df["划分"] == k]
        ax.plot(s["日期"], s["均价_公斤"], color=colors[k], lw=1.1, label=labels[k])
    ax.set_ylabel("批发均价（元/公斤）")
    ax.set_title("图1  沃柑批发均价序列与数据划分", fontsize=10)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    fig.savefig(os.path.join(FIG_DIR, "fig1_price_series.png"))
    plt.close(fig)


def fig2_season():
    df = pd.read_csv(DATA_MAIN)
    df["日期"] = pd.to_datetime(df["日期"])
    df["月"] = df["日期"].dt.month
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    data = [df.loc[df["月"] == m, "均价_公斤"].values for m in range(1, 13)]
    bp = ax.boxplot(data, widths=0.6, patch_artist=True, showfliers=False)
    for box in bp["boxes"]:
        box.set(facecolor="#cfe0ee", edgecolor=C["主"], lw=0.9)
    for med in bp["medians"]:
        med.set(color=C["红"], lw=1.2)
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels([f"{m}月" for m in range(1, 13)], fontsize=8)
    ax.set_ylabel("批发均价（元/公斤）")
    ax.set_title("图2  各月份价格分布（季节性）", fontsize=10)
    fig.savefig(os.path.join(FIG_DIR, "fig2_season.png"))
    plt.close(fig)


def fig3_compare():
    tab = t("t1_compare.csv").sort_values("val_MAPE")
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    y = np.arange(len(tab))
    ax.barh(y + 0.18, tab["val_MAPE"], height=0.34, color=C["主"], label="验证集(2025)")
    ax.barh(y - 0.18, tab["test_MAPE"], height=0.34, color=C["红"], label="测试集(2026)")
    ax.set_yticks(y)
    ax.set_yticklabels(tab["方法"], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("MAPE（%）")
    ax.set_title("图3  六个模型与三个基线方法的误差对比", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    for i, (v1, v2) in enumerate(zip(tab["val_MAPE"], tab["test_MAPE"])):
        ax.text(v1 + 0.4, i + 0.18, f"{v1:.1f}", va="center", fontsize=7)
        ax.text(v2 + 0.4, i - 0.18, f"{v2:.1f}", va="center", fontsize=7)
    fig.savefig(os.path.join(FIG_DIR, "fig3_compare.png"))
    plt.close(fig)


def fig4_tuning():
    base = t("t1_compare.csv")
    best = t("t2_best.csv")
    name_map = {"线性回归(Ridge)": "线性回归", "梯度提升": "梯度提升", "随机森林": "随机森林",
                "SVR": "SVR", "决策树": "决策树", "KNN": "KNN"}
    rows = []
    for _, r in best.iterrows():
        b = base[base["方法"] == name_map[r["模型"]]]
        if len(b):
            rows.append((name_map[r["模型"]], float(b["val_MAPE"].iloc[0]), float(r["val_MAPE"])))
    rows.sort(key=lambda x: x[2])
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    x = np.arange(len(rows))
    ax.bar(x - 0.2, [r[1] for r in rows], width=0.38, color=C["灰"], label="默认参数")
    ax.bar(x + 0.2, [r[2] for r in rows], width=0.38, color=C["主"], label="调参后")
    ax.set_xticks(x)
    ax.set_xticklabels([r[0] for r in rows], fontsize=8)
    ax.set_ylabel("验证集 MAPE（%）")
    ax.set_title("图4  调参前后验证集误差变化", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    for i, r in enumerate(rows):
        ax.text(i + 0.2, r[2] + 0.15, f"{r[2]:.1f}", ha="center", fontsize=7)
    fig.savefig(os.path.join(FIG_DIR, "fig4_tuning.png"))
    plt.close(fig)


def fig5_schemes():
    piv = t("t3_schemes_pivot.csv").set_index("数据方案")
    fig, ax = plt.subplots(figsize=(6.8, 3.2))
    im = ax.imshow(piv.values, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels(piv.columns, fontsize=8)
    ax.set_yticks(range(piv.shape[0]))
    ax.set_yticklabels(piv.index, fontsize=8)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            ax.text(j, i, f"{piv.values[i, j]:.1f}", ha="center", va="center", fontsize=7)
    ax.set_title("图5  八种数据方案的验证集 MAPE（%）", fontsize=10)
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.85, label="MAPE（%）")
    fig.savefig(os.path.join(FIG_DIR, "fig5_schemes.png"))
    plt.close(fig)


def fig6_improve():
    tab = t("t5_improve.csv").sort_values("val_MAPE")
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    x = np.arange(len(tab))
    ax.bar(x - 0.2, tab["val_MAPE"], width=0.38, color=C["主"], label="验证集(2025)")
    ax.bar(x + 0.2, tab["test_MAPE"], width=0.38, color=C["红"], label="测试集(2026)")
    ax.set_xticks(x)
    lab = {"G0 基准：Ridge(调参后)": "G0a 线性回归", "G0 基准：梯度提升(调参后)": "G0b 梯度提升"}
    ax.set_xticklabels([lab.get(s, s.split(" ")[0]) for s in tab["改进方案"]], fontsize=8)
    ax.set_ylabel("MAPE（%）")
    ax.set_title("图6  七种改进方案的验证集与测试集误差", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    fig.savefig(os.path.join(FIG_DIR, "fig6_improve.png"))
    plt.close(fig)


def fig7_stability():
    tab = t("t6_stability.csv")
    piv = tab.pivot(index="切分", columns="模型", values="MAPE")
    fig, ax = plt.subplots(figsize=(6.8, 3.1))
    markers = ["o", "s", "^", "D"]
    for (col, mk) in zip(piv.columns, markers):
        ax.plot(range(len(piv)), piv[col], marker=mk, ms=4, lw=1.2,
                label=col, color=None if False else None)
    ax.set_xticks(range(len(piv)))
    ax.set_xticklabels([i.split(" ")[0] for i in piv.index], fontsize=8)
    ax.set_ylabel("MAPE（%）")
    ax.set_title("图7  五组走步切分下的误差稳定性", fontsize=10)
    ax.legend(frameon=False, fontsize=7, ncol=2)
    fig.savefig(os.path.join(FIG_DIR, "fig7_stability.png"))
    plt.close(fig)


def fig8_final():
    pred = t("t7_test_predict.csv")
    pred["y_date"] = pd.to_datetime(pred["y_date"])
    fig, ax = plt.subplots(figsize=(6.8, 3.2))
    ax.fill_between(pred["y_date"], pred["下限"], pred["上限"], color=C["辅"], alpha=0.22,
                    label="80% 预测区间")
    ax.plot(pred["y_date"], pred["y"], color="#222222", lw=1.3, label="实际值")
    ax.plot(pred["y_date"], pred["预测_组合"], color=C["主"], lw=1.2, ls="--", label="组合模型预测")
    ax.plot(pred["y_date"], pred["lag1"], color=C["灰"], lw=0.9, ls=":", label="携带法基线")
    ax.set_ylabel("均价（元/公斤）")
    import matplotlib.dates as mdates
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m月"))
    ax.tick_params(axis="x", labelsize=7)
    ax.set_title("图8  测试集（2026 年）预测与实际对比", fontsize=10)
    ax.legend(frameon=False, fontsize=7.5, ncol=2, loc="upper right")
    fig.savefig(os.path.join(FIG_DIR, "fig8_final.png"))
    plt.close(fig)


if __name__ == "__main__":
    fig1_price_series()
    fig2_season()
    fig3_compare()
    fig4_tuning()
    fig5_schemes()
    fig6_improve()
    fig7_stability()
    fig8_final()
    print("figures done:", sorted(os.listdir(FIG_DIR)))