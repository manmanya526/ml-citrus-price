"""第六步 + 第七步：确定最终数据集、划分、保存与核验

入选：C3（沃柑·全期·价格+气象）为主数据集；C2（多品种）保留为辅助数据集。
输出：
  data/final/citrus_price_main.csv        主数据集（含划分标签）
  data/final/citrus_price_multi_variety.csv
  data/final/schema_main.csv              字段说明
  data/final/split_main.csv               划分记录（样本ID + 划分 + 目标）
  data/final/dataset_summary.json         各组样本数量与范围
  reports/sample_trace.md                 一条整合样本回溯到原始记录
"""
import os
import json
import pandas as pd

from merge_data import INTERIM, ROOT, RAW

PROC = os.path.join(ROOT, "data", "processed")
FINAL = os.path.join(ROOT, "data", "final")
REPORTS = os.path.join(ROOT, "reports")
os.makedirs(FINAL, exist_ok=True)

TRAIN_END = "2024-12-31"
VAL_END = "2025-12-31"


def split_label(d):
    if d <= pd.Timestamp(TRAIN_END):
        return "train"
    if d <= pd.Timestamp(VAL_END):
        return "val"
    return "test"


SCHEMA = {
    "样本ID": ("样本唯一标识，与 data/interim/merged_dataset.csv 可回溯", "-"),
    "日期": ("批发市场报价日期", "YYYY-MM-DD"),
    "品种组": ("柑橘品种组（原始 22 种写法归并而来）", "-"),
    "均价_公斤": ("当日批发均价（原表为元/斤，已折算为元/公斤）", "元/公斤"),
    "lag1": ("前 1 日均价", "元/公斤"),
    "lag7": ("前 7 日均价", "元/公斤"),
    "lag14": ("前 14 日均价", "元/公斤"),
    "lag28": ("前 28 日均价", "元/公斤"),
    "ma7": ("前 7 日移动平均（含当日）", "元/公斤"),
    "ma30": ("前 30 日移动平均（含当日）", "元/公斤"),
    "sd30": ("前 30 日价格标准差（波动率）", "元/公斤"),
    "趋势_7v30": ("7 日均线相对 30 日均线偏离（%）", "%"),
    "报价密集度_7d": ("近 7 日有实际报价的天数", "天"),
    "月": ("日历月份", "1-12"),
    "旬": ("日历旬（1=上旬）", "1-3"),
    "上市季": ("是否处于 11 月-次年 4 月上市季", "0/1"),
    "年": ("日历年", "年"),
    "产区均温": ("广西 6 个主产市日平均气温的等权均值", "℃"),
    "产区最高温": ("6 市日最高气温均值", "℃"),
    "产区最低温": ("6 市日最低气温均值", "℃"),
    "产区降水": ("6 市日降水量均值", "mm"),
    "产区湿度": ("6 市日均相对湿度", "%"),
    "产区辐射": ("6 市日短波辐射量均值", "MJ/m²"),
    "产区霜冻风险": ("任一主产市日最低温 ≤4℃ 记为 1", "0/1"),
    "产区低温日数_7d": ("近 7 日霜冻风险天数", "天"),
    "产区降水_7d": ("近 7 日累计降水", "mm"),
    "产区均温_7d": ("近 7 日均温", "℃"),
    "产区均温_30d": ("近 30 日均温", "℃"),
    "积温_生长期": ("近 90 日积温（>0℃ 累加）", "℃·天"),
    "划分": ("时间序列划分标签：train/val/test", "-"),
}


def main():
    main_df = pd.read_csv(os.path.join(PROC, "C3_wogan_full_price_weather.csv"), parse_dates=["日期"])
    multi_df = pd.read_csv(os.path.join(PROC, "C2_multi_full_price.csv"), parse_dates=["日期"])

    main_df["划分"] = main_df["日期"].map(split_label)
    multi_df["划分"] = multi_df["日期"].map(split_label)
    main_df = main_df.sort_values("日期").reset_index(drop=True)
    multi_df = multi_df.sort_values(["品种组", "日期"]).reset_index(drop=True)

    main_df.to_csv(os.path.join(FINAL, "citrus_price_main.csv"), index=False, encoding="utf-8-sig")
    multi_df.to_csv(os.path.join(FINAL, "citrus_price_multi_variety.csv"), index=False, encoding="utf-8-sig")

    # 字段说明
    schema = pd.DataFrame([{"字段": k, "含义": v[0], "单位/取值": v[1],
                            "来源": "新发地价格" if k in ("均价_公斤", "lag1", "lag7", "lag14", "lag28", "ma7", "ma30", "sd30", "趋势_7v30", "报价密集度_7d")
                                    else ("Open-Meteo 气象" if k.startswith("产区") or k.startswith("积温")
                                          else ("派生字段" if k in ("划分", "样本ID") else "日历派生"))}
                           for k, v in SCHEMA.items() if k in main_df.columns])
    schema.to_csv(os.path.join(FINAL, "schema_main.csv"), index=False, encoding="utf-8-sig")

    split = main_df[["样本ID", "日期", "品种组", "均价_公斤", "划分"]].copy()
    split.to_csv(os.path.join(FINAL, "split_main.csv"), index=False, encoding="utf-8-sig")

    summary = {
        "主数据集": {
            "文件": "data/final/citrus_price_main.csv",
            "样本数": int(len(main_df)),
            "特征数": int(main_df.shape[1] - 5),
            "品种": main_df["品种组"].unique().tolist(),
            "日期范围": [str(main_df["日期"].min().date()), str(main_df["日期"].max().date())],
            "目标": {"名称": "均价_公斤", "均值": round(float(main_df["均价_公斤"].mean()), 3),
                     "标准差": round(float(main_df["均价_公斤"].std()), 3)},
            "分组样本数": main_df.groupby("划分").size().to_dict(),
            "分组日期范围": {k: [str(g["日期"].min().date()), str(g["日期"].max().date())]
                        for k, g in main_df.groupby("划分")},
            "分组目标均值": {k: round(float(g["均价_公斤"].mean()), 3) for k, g in main_df.groupby("划分")},
        },
        "辅助数据集": {
            "文件": "data/final/citrus_price_multi_variety.csv",
            "样本数": int(len(multi_df)),
            "品种数": int(multi_df["品种组"].nunique()),
            "分组样本数": multi_df.groupby("划分").size().to_dict(),
            "日期范围": [str(multi_df["日期"].min().date()), str(multi_df["日期"].max().date())],
        },
    }
    with open(os.path.join(FINAL, "dataset_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    # ---------- 一条整合样本回溯到原始记录 ----------
    pick = main_df[(main_df["日期"] == "2025-01-15")].head(1)
    if len(pick) == 0:
        pick = main_df.head(1)
    r = pick.iloc[0]
    d = r["日期"].strftime("%Y-%m-%d")

    px = pd.read_csv(os.path.join(RAW, "xinfadi_citrus_raw.csv"))
    px.columns = ["品种名", "品类", "最低价", "最高价", "平均价", "产地", "规格", "单位", "日期"]
    raw_px = px[(px["日期"].str[:10] == d) & (px["品种名"].str.contains("沃柑"))]

    wx = pd.read_csv(os.path.join(RAW, "weather_raw.csv"))
    raw_wx = wx[wx["日期"] == d]
    ix = pd.read_csv(os.path.join(RAW, "agri_index_raw.csv"))
    raw_ix = ix[ix["日期"] == d]

    lines = [f"# 整合样本回溯：{r['样本ID']}（{d}，{r['品种组']}）\n",
             "## 1. 价格来源原始记录（新发地，元/斤）\n",
             "| 品种名 | 最低价 | 最高价 | 平均价 | 单位 |", "|---|---|---|---|---|"]
    for _, x in raw_px.iterrows():
        lines.append(f"| {x['品种名']} | {x['最低价']} | {x['最高价']} | {x['平均价']} | {x['单位']} |")
    lines.append(f"\n清洗后：取同品种组当日均价中位数 {raw_px['平均价'].median():.2f} 元/斤 → ×2 = "
                 f"{raw_px['平均价'].median() * 2:.2f} 元/公斤（数据集中的 均价_公斤={r['均价_公斤']}）。\n")

    lines += ["## 2. 气象来源原始记录（Open-Meteo，6 个主产市）\n",
              "| 城市 | 均温 | 最高温 | 最低温 | 降水 | 湿度 | 辐射 |", "|---|---|---|---|---|---|---|"]
    for _, x in raw_wx.iterrows():
        lines.append(f"| {x['城市']} | {x['temperature_2m_mean']} | {x['temperature_2m_max']} | "
                     f"{x['temperature_2m_min']} | {x['precipitation_sum']} | "
                     f"{x['relative_humidity_2m_mean']} | {x['shortwave_radiation_sum']} |")
    lines.append(f"\n合成为产区指标：均温 {r['产区均温']}℃、降水 {r['产区降水']}mm、"
                 f"霜冻风险 {int(r['产区霜冻风险'])}（最低温 min={raw_wx['temperature_2m_min'].min()}℃）。\n")

    lines += ["## 3. 大盘指数来源原始记录（农业农村部平台）\n"]
    if len(raw_ix):
        x = raw_ix.iloc[0]
        lines.append(f"| 日期 | 200 指数 | 粮油指数 | 菜篮子指数 |\n|---|---|---|---|\n"
                     f"| {x['日期']} | {x['农产品批发价格200指数']} | {x['粮油产品批发价格指数']} | "
                     f"{x['菜篮子产品批发价格指数']} |\n")
        lines.append("\n注：大盘指数仅覆盖 2026-09-09 之后，因此主数据集（全期）不含该字段，"
                     "对应 C4 短窗口数据集。\n")
    else:
        lines.append("该日期早于平台开放窗口（2026-09-09），整合时未匹配到指数记录 ——"
                     "这正是 C4 只能限定在近 90 天窗口的原因。\n")

    with open(os.path.join(REPORTS, "sample_trace.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"\n样本回溯 -> reports/sample_trace.md（{r['样本ID']}）")


if __name__ == "__main__":
    main()
