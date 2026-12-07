"""第二步（清洗）+ 第三步（多源整合）

处理链：
  价格：去重 -> 单位折算(元/公斤) -> 取值校验 -> 品种组归并 -> 同组同日聚合
  气象：6 市日值 -> 产区加权合成（等权）-> 衍生霜冻/连雨等指标
  指数：日度大盘指数
  合并：价格(品种组×日期) LEFT JOIN 气象(日期) LEFT JOIN 指数(日期)
        并统计匹配成功/未匹配记录数，核查样本是否被重复生成

输出：
  data/interim/price_clean.csv
  data/interim/weather_daily.csv
  data/interim/merged_dataset.csv
  data/interim/merge_audit.json
"""
import os
import json
import pandas as pd
import numpy as np

from quality_check import map_variety, PRIMARY_VARIETY, RAW, INTERIM, ROOT

PRICE_TOL = (0.2, 40.0)  # 元/斤 合理区间（超出按缺失处理，避免把录入错误带入建模）


def clean_price():
    px = pd.read_csv(os.path.join(RAW, "xinfadi_citrus_raw.csv"))
    px.columns = ["品种名", "品类", "最低价", "最高价", "平均价", "产地", "规格", "单位", "日期"]
    n0 = len(px)

    px["日期"] = pd.to_datetime(px["日期"], errors="coerce").dt.normalize()
    px = px.dropna(subset=["日期", "品种名", "平均价"])

    # 单位统一：斤 -> 公斤
    px["折算系数"] = np.where(px["单位"] == "斤", 2.0, 1.0)
    px["最低价_公斤"] = px["最低价"] * px["折算系数"]
    px["最高价_公斤"] = px["最高价"] * px["折算系数"]
    px["均价_公斤"] = px["平均价"] * px["折算系数"]

    # 取值校验：区间自洽，均价用低高价均值修正
    bad_order = (px["最低价_公斤"] > px["最高价_公斤"])
    px.loc[bad_order, ["最低价_公斤", "最高价_公斤"]] = np.sort(
        px.loc[bad_order, ["最低价_公斤", "最高价_公斤"]].values, axis=1)
    px["均价_公斤"] = np.where(
        (px["均价_公斤"] < px["最低价_公斤"]) | (px["均价_公斤"] > px["最高价_公斤"]),
        (px["最低价_公斤"] + px["最高价_公斤"]) / 2, px["均价_公斤"])
    px.loc[~px["均价_公斤"].between(*PRICE_TOL), "均价_公斤"] = np.nan
    px = px.dropna(subset=["均价_公斤"])

    # 品种组归并
    px["品种组"] = px["品种名"].map(map_variety)
    px["产地"] = px["产地"].fillna("未标明")

    # 同品种组同日多条报价：取中位数
    agg = (px.groupby(["品种组", "日期"], as_index=False)
             .agg(均价_公斤=("均价_公斤", "median"),
                  最低价_公斤=("最低价_公斤", "min"),
                  最高价_公斤=("最高价_公斤", "max"),
                  记录数=("均价_公斤", "size"),
                  原始写法=("品种名", lambda s: "/".join(sorted(set(s))))))
    agg["价格区间宽度"] = (agg["最高价_公斤"] - agg["最低价_公斤"]).round(3)
    agg = agg.sort_values(["品种组", "日期"]).reset_index(drop=True)

    print(f"价格：原始 {n0} 条 -> 去重/校验后 {len(px)} 条 -> 品种组×日期面板 {len(agg)} 行")
    return px, agg


def build_weather():
    wx = pd.read_csv(os.path.join(RAW, "weather_raw.csv"))
    wx["日期"] = pd.to_datetime(wx["日期"])
    num_cols = [c for c in wx.columns if c not in ("城市", "日期")]
    wx[num_cols] = wx.sort_values("日期").groupby("城市")[num_cols].transform(
        lambda s: s.interpolate(limit_direction="both"))

    g = wx.groupby("日期").agg(
        产区均温=("temperature_2m_mean", "mean"),
        产区最高温=("temperature_2m_max", "max"),
        产区最低温=("temperature_2m_min", "min"),
        产区降水=("precipitation_sum", "mean"),
        产区湿度=("relative_humidity_2m_mean", "mean"),
        产区辐射=("shortwave_radiation_sum", "mean"),
        产区风速=("wind_speed_10m_max", "mean"),
        产区蒸散=("et0_fao_evapotranspiration", "mean"),
    )
    # 霜冻：有任一主产市日最低温 <= 4℃
    frost = wx.groupby("日期")["temperature_2m_min"].min()
    g["产区霜冻风险"] = (frost <= 4).astype(int)
    g["产区低温日数_7d"] = g["产区霜冻风险"].rolling(7, min_periods=1).sum()
    g["产区降水_7d"] = g["产区降水"].rolling(7, min_periods=1).sum()
    g["产区均温_7d"] = g["产区均温"].rolling(7, min_periods=1).mean()
    g["产区均温_30d"] = g["产区均温"].rolling(30, min_periods=10).mean()
    g["积温_生长期"] = g["产区均温"].rolling(90, min_periods=30).sum()
    g = g.round(3).reset_index()
    print(f"气象：{wx['城市'].nunique()} 市 {len(wx)} 条 -> 产区日序列 {len(g)} 行")
    return g


def merge(price_panel, weather, index):
    n0 = len(price_panel)
    m = price_panel.merge(weather, on="日期", how="left", validate="many_to_one")
    miss_w = m["产区均温"].isna().sum()
    m = m.merge(index, on="日期", how="left", validate="many_to_one")
    miss_i = m["农产品批发价格200指数"].isna().sum()

    audit = {
        "价格面板行数": int(n0),
        "气象匹配成功": int(n0 - miss_w),
        "气象未匹配": int(miss_w),
        "指数匹配成功": int(n0 - miss_i),
        "指数未匹配": int(miss_i),
        "合并后行数": int(len(m)),
        "合并后是否重复生成样本": bool(len(m) != n0),
        "价格日期范围": [str(m["日期"].min().date()), str(m["日期"].max().date())],
        "气象日期范围": [str(weather["日期"].min().date()), str(weather["日期"].max().date())],
        "指数日期范围": [str(index["日期"].min().date()), str(index["日期"].max().date())],
    }
    print("整合核查：", json.dumps(audit, ensure_ascii=False, indent=2))
    return m, audit


def main():
    px, panel = clean_price()
    weather = build_weather()
    index = pd.read_csv(os.path.join(RAW, "agri_index_raw.csv"))
    index["日期"] = pd.to_datetime(index["日期"])

    px.to_csv(os.path.join(INTERIM, "price_records_clean.csv"), index=False, encoding="utf-8-sig")
    panel.to_csv(os.path.join(INTERIM, "price_clean.csv"), index=False, encoding="utf-8-sig")
    weather.to_csv(os.path.join(INTERIM, "weather_daily.csv"), index=False, encoding="utf-8-sig")

    merged, audit = merge(panel, weather, index)
    merged["样本ID"] = ["S%05d" % (i + 1) for i in range(len(merged))]
    merged.to_csv(os.path.join(INTERIM, "merged_dataset.csv"), index=False, encoding="utf-8-sig")
    with open(os.path.join(INTERIM, "merge_audit.json"), "w", encoding="utf-8") as f:
        json.dump(audit, f, ensure_ascii=False, indent=2)
    print(f"整合数据 -> data/interim/merged_dataset.csv  {merged.shape}")


if __name__ == "__main__":
    main()
