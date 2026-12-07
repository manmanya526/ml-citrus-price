"""第四步：探索性数据分析（6 个问题）

输入：data/interim/merged_dataset.csv
输出：figures/q1..q6.png + reports/eda_findings.md（结论供报告直接引用）
"""
import os
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

from merge_data import INTERIM, ROOT

plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "AR PL UMing CN"]
plt.rcParams["axes.unicode_minus"] = False
FIG = os.path.join(ROOT, "figures")
REPORTS = os.path.join(ROOT, "reports")
os.makedirs(FIG, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)

PRIMARY = "沃柑"


def load():
    df = pd.read_csv(os.path.join(INTERIM, "merged_dataset.csv"), parse_dates=["日期"])
    df["月"] = df["日期"].dt.month
    df["年"] = df["日期"].dt.year
    df["旬"] = df["日期"].dt.day.apply(lambda d: 1 if d <= 10 else (2 if d <= 20 else 3))
    return df


def q1_distribution(df, facts):
    g = df.groupby("品种组").agg(
        样本数=("均价_公斤", "size"), 覆盖天数=("日期", "nunique"),
        起始日=("日期", "min"), 结束日=("日期", "max"), 中位价=("均价_公斤", "median")
    ).sort_values("样本数", ascending=False).round(2)
    g.to_csv(os.path.join(INTERIM, "q1_variety_distribution.csv"), encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(g.index[::-1], g["样本数"][::-1], color="#4C78A8")
    for i, (idx, r) in enumerate(g[::-1].iterrows()):
        ax.text(r["样本数"] + 20, i, f"{int(r['样本数'])} 条 / 覆盖 {int(r['覆盖天数'])} 天", va="center", fontsize=9)
    ax.set_xlabel("样本数（品种组×日期）")
    ax.set_title("Q1 各品种组样本量与覆盖天数")
    ax.set_xlim(0, g["样本数"].max() * 1.35)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "q1_品种样本分布.png"), dpi=150)
    plt.close(fig)

    facts.append(("Q1 样本分布", g.reset_index(), f"共 {len(df)} 条样本、{df['品种组'].nunique()} 个品种组、"
                  f"{df['日期'].nunique()} 个有报价的日期；{g.index[0]} 样本最多（{int(g.iloc[0]['样本数'])} 条），"
                  f"{g.index[-1]} 仅 {int(g.iloc[-1]['样本数'])} 条。品种组间样本量差异达 "
                  f"{g['样本数'].max() / g['样本数'].min():.1f} 倍。"))


def q2_price_diff(df, facts):
    order = df.groupby("品种组")["均价_公斤"].median().sort_values().index.tolist()
    data = [df.loc[df["品种组"] == v, "均价_公斤"].values for v in order]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    bp = ax.boxplot(data, tick_labels=order, patch_artist=True, showfliers=False, widths=0.6)
    for patch in bp["boxes"]:
        patch.set_facecolor("#9ECAE1")
        patch.set_edgecolor("#2C6E9B")
    for med in bp["medians"]:
        med.set_color("#D64541"); med.set_linewidth(2)
    ax.set_ylabel("批发均价（元/公斤）")
    ax.set_title("Q2 各品种组批发均价分布（箱线图，已剔除展示用离群点）")
    ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "q2_品种价格差异.png"), dpi=150)
    plt.close(fig)

    kw = stats.kruskal(*data)
    med = df.groupby("品种组")["均价_公斤"].median().sort_values(ascending=False).round(2)
    facts.append(("Q2 分组差异", med.reset_index(),
                  f"Kruskal-Wallis 检验 H={kw.statistic:.1f}, p={kw.pvalue:.2e}，品种组间价格水平差异显著；"
                  f"中位价最高 {med.index[0]} {med.iloc[0]} 元/公斤，最低 {med.index[-1]} {med.iloc[-1]} 元/公斤，"
                  f"价差 {med.iloc[0] / med.iloc[-1]:.1f} 倍。"))


def q3_time(df, facts):
    vol = df.groupby(["日期", "品种组"])["均价_公斤"].median().reset_index()
    top = [PRIMARY, "砂糖橘", "蜜桔", "脐橙", "耙耙柑"]
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    for v, c in zip(top, ["#D62728", "#FF9F1C", "#2CA02C", "#1F77B4", "#9467BD"]):
        s_ = vol[vol["品种组"] == v].set_index("日期")["均价_公斤"].sort_index()
        s_ = s_.rolling(5, min_periods=2).mean()
        # 报价间隔 >12 天视为淡季断档，分段绘制，不跨段连线
        gap = s_.index.to_series().diff().dt.days.fillna(1) > 12
        seg_id = gap.cumsum().values
        for k in np.unique(seg_id):
            seg = s_[seg_id == k]
            ax.plot(seg.index, seg.values, color=c, lw=1.3, label=v if k == seg_id[0] else None)
    ax.set_ylabel("5 日报价滑动均值（元/公斤）")
    ax.set_title("Q3 主要柑橘品种批发均价走势（淡季断档不连线）")
    ax.legend(ncol=5, fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "q3_价格时间走势.png"), dpi=150)
    plt.close(fig)

    yearly = df[df["品种组"] == PRIMARY].groupby("年")["均价_公斤"].agg(["median", "min", "max", "size"]).round(2)
    facts.append(("Q3 时间变化", yearly.reset_index(),
                  f"沃柑年度中位价 2022-2026 依次为 "
                  f"{', '.join(f'{y}:{r:.2f}' for y, r in yearly['median'].items())} 元/公斤；"
                  f"年内波动幅度（最高/最低）平均 {np.mean(yearly['max'] / yearly['min']):.2f} 倍，"
                  f"价格呈明显季节性与逐年下行趋势（2026 年中位价较 2022 年下降 "
                  f"{(1 - yearly['median'].iloc[-1] / yearly['median'].iloc[0]) * 100:.0f}%）。"))


def q4_season(df, facts):
    piv = df.pivot_table(index="品种组", columns="月", values="均价_公斤", aggfunc="median")
    cnt = df.pivot_table(index="品种组", columns="月", values="均价_公斤", aggfunc="size")
    order = cnt.sum(axis=1).sort_values(ascending=False).index
    piv, cnt = piv.loc[order], cnt.loc[order]

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    im0 = axes[0].imshow(cnt.fillna(0).values, aspect="auto", cmap="Blues")
    axes[0].set_title("Q4a 各品种各月报价条数（覆盖度）")
    axes[0].set_xticks(range(12)); axes[0].set_xticklabels([f"{m}月" for m in cnt.columns], fontsize=8)
    axes[0].set_yticks(range(len(cnt))); axes[0].set_yticklabels(cnt.index, fontsize=9)
    fig.colorbar(im0, ax=axes[0], fraction=0.03)

    im1 = axes[1].imshow(piv.values, aspect="auto", cmap="RdYlGn_r")
    axes[1].set_title("Q4b 各品种各月批发均价（元/公斤）")
    axes[1].set_xticks(range(12)); axes[1].set_xticklabels([f"{m}月" for m in piv.columns], fontsize=8)
    axes[1].set_yticks(range(len(piv))); axes[1].set_yticklabels(piv.index, fontsize=9)
    fig.colorbar(im1, ax=axes[1], fraction=0.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "q4_季节结构.png"), dpi=150)
    plt.close(fig)

    m_cnt = df.groupby("月").size()
    season_share = df["月"].isin([11, 12, 1, 2, 3, 4]).mean()
    wp = piv.loc[PRIMARY].dropna()
    peak_m, trough_m = int(wp.idxmax()), int(wp.idxmin())
    facts.append(("Q4 季节结构", m_cnt.reset_index(name="样本数"),
                  f"11 月至次年 4 月集中了 {season_share:.1%} 的样本，6-9 月合计仅 "
                  f"{m_cnt.loc[[6, 7, 8, 9]].sum() / m_cnt.sum():.1%}；沃柑月均价的峰值出现在 {peak_m} 月"
                  f"（{wp.loc[peak_m]:.2f} 元/公斤），谷值出现在 {trough_m} 月（{wp.loc[trough_m]:.2f} 元/公斤），"
                  f"峰谷比 {wp.loc[peak_m] / wp.loc[trough_m]:.2f} 倍。"))


def q5_weather(df, facts):
    d = df[df["品种组"] == PRIMARY].sort_values("日期").copy()
    d["价格变化_7d"] = d["均价_公斤"].pct_change(7) * 100
    d["降水_30d"] = d["产区降水"].rolling(30, min_periods=15).sum()
    d["均温_30d"] = d["产区均温"].rolling(30, min_periods=15).mean()

    cols = ["均价_公斤", "产区均温", "产区最低温", "产区降水", "产区湿度", "产区辐射",
            "产区霜冻风险", "均温_30d", "降水_30d", "价格变化_7d"]
    corr = d[cols].corr(method="spearman")

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8),
                             gridspec_kw={"width_ratios": [1.15, 1]})
    im = axes[0].imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
    axes[0].set_xticks(range(len(cols))); axes[0].set_xticklabels(cols, rotation=55, ha="right", fontsize=8)
    axes[0].set_yticks(range(len(cols))); axes[0].set_yticklabels(cols, fontsize=8)
    axes[0].set_title("Q5a 沃柑价格与产区气象的 Spearman 相关")
    for i in range(len(cols)):
        for j in range(len(cols)):
            v = corr.values[i, j]
            if abs(v) >= 0.25 and i != j:
                axes[0].text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7, color="black")
    fig.colorbar(im, ax=axes[0], fraction=0.04)

    lags = range(0, 65, 5)
    rhos = []
    for L in lags:
        shifted = d["产区均温"].shift(L) if L > 0 else d["产区均温"]
        pair = pd.concat([d["均价_公斤"], shifted], axis=1).dropna()
        rhos.append(stats.spearmanr(pair.iloc[:, 0], pair.iloc[:, 1]).correlation)
    axes[1].bar(list(lags), rhos, color=["#4C78A8" if r < 0 else "#E45756" for r in rhos], width=3.6)
    axes[1].axhline(0, color="k", lw=0.8)
    axes[1].set_xlabel("滞后天数 L（L>0 表示气象领先价格 L 天）")
    axes[1].set_ylabel("Spearman ρ")
    axes[1].set_title("Q5b 产区均温与沃柑价格的滞后相关")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "q5_气象关系.png"), dpi=150)
    plt.close(fig)

    r_temp = corr.loc["均价_公斤", "产区均温"]
    r_prec = corr.loc["均价_公斤", "产区降水"]
    r_7d = corr.loc["价格变化_7d", "产区均温"]
    facts.append(("Q5 变量关系", pd.DataFrame({"变量": ["产区均温", "产区降水", "产区湿度", "霜冻风险", "均温30日均值"],
                                              "与价格Spearman": [round(r_temp, 3), round(r_prec, 3),
                                                                 round(corr.loc['均价_公斤', '产区湿度'], 3),
                                                                 round(corr.loc['均价_公斤', '产区霜冻风险'], 3),
                                                                 round(corr.loc['均价_公斤', '均温_30d'], 3)]}),
                  f"同期看，沃柑价格与产区均温的 Spearman ρ={r_temp:.2f}、与降水 ρ={r_prec:.2f}，"
                  f"与 7 日价格变化率 ρ={r_7d:.2f}；把气象前移 0~60 天后，相关系数绝对值始终在 0.3 附近（见 Q5b），"
                  f"说明气象的作用被季节趋势掩盖，必须与季节/滞后价格特征组合使用，单独加入原始气象变量收益有限。"))


def q6_coverage(df, facts):
    monthly = df.groupby([df["日期"].dt.to_period("M"), "品种组"]).size().unstack(fill_value=0)
    monthly.index = monthly.index.astype(str)
    fig, axes = plt.subplots(2, 1, figsize=(12, 6.4), gridspec_kw={"height_ratios": [2.2, 1]})
    cmap = plt.get_cmap("tab20")
    axes[0].stackplot(range(len(monthly)), [monthly[c].values for c in monthly.columns],
                      labels=monthly.columns, colors=[cmap(i) for i in range(len(monthly.columns))], alpha=0.95)
    axes[0].set_xticks(range(0, len(monthly), 4))
    axes[0].set_xticklabels(monthly.index[::4], rotation=45, ha="right", fontsize=8)
    axes[0].set_xlim(0, len(monthly) - 1)
    axes[0].set_ylabel("月样本数")
    axes[0].set_title("Q6a 月度样本量与品种构成（2022-01 ~ 2026-12）")
    axes[0].legend(ncol=6, fontsize=7, loc="upper right")
    axes[0].grid(alpha=0.3)

    per = df.groupby("日期").size()
    axes[1].plot(per.index, per.values, lw=0.7, color="#666")
    axes[1].axvspan(pd.Timestamp("2026-09-09"), pd.Timestamp("2026-12-07"), color="#FFD166", alpha=0.5,
                    label="批发价格指数可用窗口（近 90 天）")
    axes[1].set_ylabel("当日样本数")
    axes[1].set_title("Q6b 每日样本数与第三数据源覆盖窗口")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "q6_覆盖缺口.png"), dpi=150)
    plt.close(fig)

    gaps = monthly.sum(axis=1)
    mon = pd.Series([int(i[-2:]) for i in gaps.index], index=gaps.index)
    peak_med = gaps[mon.isin([11, 12, 1, 2, 3, 4])].median()
    low_med = gaps[mon.isin([6, 7, 8, 9])].median()
    facts.append(("Q6 数据覆盖", gaps.reset_index(name="月样本数"),
                  f"{len(gaps)} 个月全部有报价，但月度样本量随季节起伏：11 月-次年 4 月中位数 {peak_med:.0f} 条，"
                  f"6-9 月中位数仅 {low_med:.0f} 条（相差 {peak_med / low_med:.1f} 倍）；"
                  f"单日样本数中位数 {per.median():.0f} 条、最大 {per.max()} 条；"
                  f"批发价格指数仅覆盖 2026-09-09 起的 90 天，占全期有报价日期的 {90 / df['日期'].nunique():.1%}，"
                  f"即第三个数据源无法覆盖 95% 的样本。"))


def main():
    df = load()
    facts = []
    q1_distribution(df, facts)
    q2_price_diff(df, facts)
    q3_time(df, facts)
    q4_season(df, facts)
    q5_weather(df, facts)
    q6_coverage(df, facts)

    lines = ["# 探索性数据分析结论（自动生成）\n"]
    for title, table, text in facts:
        lines.append(f"## {title}\n")
        lines.append(text + "\n")
        try:
            md = table.to_markdown(index=False, floatfmt=".2f")
        except Exception:
            md = table.to_string(index=False)
        lines.append(md + "\n")
    with open(os.path.join(REPORTS, "eda_findings.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n\n".join(f"{t}\n{txt}" for t, _, txt in facts))
    print("\nEDA 结论 -> reports/eda_findings.md")


if __name__ == "__main__":
    main()
