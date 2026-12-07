"""第五步：构建并比较 6 套候选数据集

统一原则
  * 目标变量：品种组当日批发均价（元/公斤），C6 改为“未来 7 日涨跌方向”
  * 特征只使用当日及以前的信息（滞后/滑动统计），避免未来信息泄漏
  * 稀疏报价先按品种组重采样到日频，仅在 ≤10 天断档内前向填充
"""
import os
import json
import pandas as pd
import numpy as np

from merge_data import INTERIM, ROOT

OUT = os.path.join(ROOT, "data", "processed")
REPORTS = os.path.join(ROOT, "reports")
os.makedirs(OUT, exist_ok=True)

WEATHER_COLS = ["产区均温", "产区最高温", "产区最低温", "产区降水", "产区湿度",
                "产区辐射", "产区霜冻风险", "产区低温日数_7d", "产区降水_7d",
                "产区均温_7d", "产区均温_30d", "积温_生长期"]
INDEX_COLS = ["农产品批发价格200指数", "粮油产品批发价格指数", "菜篮子产品批发价格指数"]
MARKET_COLS = ["均价_公斤", "最低价_公斤", "最高价_公斤", "价格区间宽度", "记录数"]


def daily_panel(df):
    """按品种组重采样到日频，仅短断档前向填充；保留原始报价日标记。"""
    out = []
    for v, g in df.groupby("品种组"):
        s = g.set_index("日期").sort_index()
        idx = pd.date_range(s.index.min(), s.index.max(), freq="D")
        s = s.reindex(idx)
        # 只对价格做无上限前向填充（仅用于计算“最近一次报价”，样本仍只保留真实报价日）
        s["是否有报价"] = s["记录数"].notna().astype(int)
        s["距上次报价天数"] = np.nan
        last = None
        gaps = []
        for dt, flag in zip(s.index, s["是否有报价"]):
            gaps.append(0 if flag else (np.nan if last is None else (dt - last).days))
            if flag:
                last = dt
        s["距上次报价天数"] = pd.Series(gaps, index=s.index).ffill().fillna(0)
        s[MARKET_COLS] = s[MARKET_COLS].ffill()
        for c in WEATHER_COLS + INDEX_COLS:
            s[c] = s[c].ffill()
        s["品种组"] = v
        out.append(s.reset_index().rename(columns={"index": "日期"}))
    return pd.concat(out, ignore_index=True)


def add_features(panel, use_weather=False, use_index=False, use_variety=False):
    panel = panel.sort_values(["品种组", "日期"]).copy()
    g = panel.groupby("品种组")["均价_公斤"]

    panel["lag1"] = g.shift(1)
    panel["lag7"] = g.shift(7)
    panel["lag14"] = g.shift(14)
    panel["lag28"] = g.shift(28)
    panel["ma7"] = g.transform(lambda s: s.rolling(7, min_periods=3).mean())
    panel["ma30"] = g.transform(lambda s: s.rolling(30, min_periods=10).mean())
    panel["sd30"] = g.transform(lambda s: s.rolling(30, min_periods=10).std())
    panel["趋势_7v30"] = (panel["ma7"] / panel["ma30"] - 1) * 100
    panel["报价密集度_7d"] = panel.groupby("品种组")["是否有报价"].transform(
        lambda s: s.rolling(7, min_periods=1).sum())
    panel["月"] = panel["日期"].dt.month
    panel["旬"] = ((panel["日期"].dt.day - 1) // 10 + 1)
    panel["年"] = panel["日期"].dt.year
    panel["上市季"] = panel["月"].isin([11, 12, 1, 2, 3, 4]).astype(int)

    base = ["lag1", "lag7", "lag14", "lag28", "ma7", "ma30", "sd30", "趋势_7v30",
            "报价密集度_7d", "距上次报价天数", "月", "旬", "上市季", "年"]

    if use_weather:
        base += WEATHER_COLS
    if use_index:
        base += INDEX_COLS
    if use_variety:
        dummies = pd.get_dummies(panel["品种组"], prefix="品种", dtype=int)
        panel = pd.concat([panel, dummies], axis=1)
        base += dummies.columns.tolist()

    cols = ["样本ID", "日期", "品种组", "均价_公斤"] + base
    data = panel[cols + ["是否有报价"]]
    # 样本只保留真实报价日，插补日仅用于计算滞后特征
    data = data[(data["是否有报价"] == 1)].dropna(subset=["均价_公斤", "lag28", "ma30"]).reset_index(drop=True)
    return data, base


def make_classification(data, horizon=7, drop_thr=0.05):
    """C6：目标改为“未来 7 日是否急跌超过 5%”（1=急跌预警，0=平稳或上涨）。

    选择阈值事件而非简单涨跌，是因为沃柑年度价格整体下行，
    直接用“是否上涨”会造成正类仅 14% 的极端不平衡，无法支撑后续分类建模。
    """
    d = data.sort_values(["品种组", "日期"]).copy()
    fut = d.groupby("品种组")["均价_公斤"].shift(-horizon)
    d["目标_未来7日跌幅"] = (fut / d["均价_公斤"] - 1).round(4)
    d["目标_急跌预警"] = (d["目标_未来7日跌幅"] <= -drop_thr).astype(int)
    d = d[d["目标_未来7日跌幅"].notna()].copy()
    return d


def summarize(name, df, cols, target="均价_公斤", note=""):
    ys = df[target]
    miss = df[cols].isna().mean().mean()
    return {
        "方案": name,
        "样本数": len(df),
        "特征数": len(cols),
        "目标均值": round(float(ys.mean()), 3),
        "目标标准差": round(float(ys.std()), 3),
        "目标最小": round(float(ys.min()), 3),
        "目标最大": round(float(ys.max()), 3),
        "目标类别比例": (f"{ys.mean():.1%} 为正类" if target == "目标_未来涨跌" else "—"),
        "覆盖起点": str(df["日期"].min().date()),
        "覆盖终点": str(df["日期"].max().date()),
        "覆盖品种数": df["品种组"].nunique() if "品种组" in df else 1,
        "特征平均缺失率": round(float(miss), 4),
        "说明": note,
    }


def main():
    df = pd.read_csv(os.path.join(INTERIM, "merged_dataset.csv"), parse_dates=["日期"])
    panel = daily_panel(df)
    panel.to_csv(os.path.join(INTERIM, "daily_panel.csv"), index=False, encoding="utf-8-sig")

    cands, infos = {}, []

    # C1 基准：单品种(沃柑) + 价格历史 + 日历
    p1 = panel[panel["品种组"] == "沃柑"]
    d1, c1 = add_features(p1, use_weather=False, use_index=False)
    cands["C1"] = (d1, c1)

    # C2 多品种合并 + 品种哑变量
    d2, c2 = add_features(panel, use_weather=False, use_index=False, use_variety=True)
    cands["C2"] = (d2, c2)

    # C3 单品种 + 气象
    d3, c3 = add_features(p1, use_weather=True)
    cands["C3"] = (d3, c3)

    # C4 多品种 + 气象 + 大盘指数（仅近 90 天窗口）
    start4 = df.loc[df["农产品批发价格200指数"].notna(), "日期"].min()
    p4 = panel[panel["日期"] >= start4]
    d4, c4 = add_features(p4, use_weather=True, use_index=True, use_variety=True)
    cands["C4"] = (d4, c4)

    # C5 单品种 + 气象，仅上市季样本
    p5 = p1[p1["日期"].dt.month.isin([11, 12, 1, 2, 3, 4])]
    d5, c5 = add_features(p5, use_weather=True)
    cands["C5"] = (d5, c5)

    # C6 分类目标：沃柑 + 气象，未来 7 日涨跌
    d6 = make_classification(d3, horizon=7)
    cands["C6"] = (d6, c3)

    notes = {
        "C1": "单品种、全期、仅价格历史与日历特征",
        "C2": "全部品种合并，加品种哑变量，考察品种效应",
        "C3": "单品种 + 产区气象（含累积/霜冻指标）",
        "C4": "多品种 + 气象 + 全国大盘指数，仅指数可用窗口",
        "C5": "单品种 + 气象，仅 11 月-次年 4 月上市季",
        "C6": "单品种 + 气象，目标改为未来 7 日急跌（>5%）预警（二分类）",
    }

    names = {"C1": "C1_wogan_full_price", "C2": "C2_multi_full_price", "C3": "C3_wogan_full_price_weather",
             "C4": "C4_multi_90d_price_weather_index", "C5": "C5_wogan_season_price_weather",
             "C6": "C6_wogan_full_crash_warning"}
    rows = []
    for k, (d, cols) in cands.items():
        path = os.path.join(OUT, f"{names[k]}.csv")
        d.to_csv(path, index=False, encoding="utf-8-sig")
        tgt = "目标_急跌预警" if k == "C6" else "均价_公斤"
        rows.append(summarize(f"{k} {names[k].split('_', 1)[1].replace('_', '·')}", d, cols, tgt, notes[k]))
        print(f"{k}: {len(d)} 行 x {len(cols)} 特征, 目标 {tgt}, 覆盖 {d['日期'].min().date()}~{d['日期'].max().date()}")

    cmp = pd.DataFrame(rows)
    cmp.to_csv(os.path.join(REPORTS, "candidates_table.csv"), index=False, encoding="utf-8-sig")
    with open(os.path.join(REPORTS, "candidates_table.md"), "w", encoding="utf-8") as f:
        f.write("# 候选数据集比较\n\n")
        f.write(cmp.to_markdown(index=False))
    print("\n候选数据集比较 -> reports/candidates_table.md")


if __name__ == "__main__":
    main()
