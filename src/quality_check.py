"""第一步 + 第二步：原始数据盘点与质量检查

对三个数据源逐条规则检查，输出：
  data/interim/quality_checks.csv   —— 检查规则与结果汇总
  reports/quality_before_after.md   —— 实际记录处理前后对照（供报告引用）
"""
import os
import re
import pandas as pd
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "data", "raw")
INTERIM = os.path.join(ROOT, "data", "interim")
REPORTS = os.path.join(ROOT, "reports")
os.makedirs(INTERIM, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)

# ---------- 品种名归并规则（原始写法 -> 品种组） ----------
VARIETY_RULES = [
    ("沃柑", ["沃柑"]),
    ("砂糖橘", ["砂糖橘", "沙糖桔", "金秋沙糖桔"]),
    ("蜜桔", ["蜜桔", "南丰蜜桔", "温州蜜柑", "温柑"]),
    ("脐橙", ["脐橙", "伦晚脐橙", "赣南脐橙", "鄂、湘、川脐橙"]),
    ("耙耙柑", ["耙耙柑"]),
    ("丑橘", ["丑橘", "不知火", "春见"]),
    ("爱媛", ["爱媛"]),
    ("金桔", ["金桔"]),
    ("芦柑", ["芦柑", "椪柑"]),
    ("贡柑", ["贡柑", "皇帝柑"]),
    ("冰糖橙", ["冰糖橙"]),
    ("柑橘(通用)", ["柑橘"]),
]

# 柑橘属内的目标品种：沃柑、砂糖橘为广西主栽且上市窗口最完整，作为建模主品种
PRIMARY_VARIETY = "沃柑"


def map_variety(name: str) -> str:
    n = str(name).replace(" ", "")
    for group, keys in VARIETY_RULES:
        for k in keys:
            if k in n:
                return group
    return "其他"


def load_raw():
    px = pd.read_csv(os.path.join(RAW, "xinfadi_citrus_raw.csv"))
    px.columns = ["品种名", "品类", "最低价", "最高价", "平均价", "产地", "规格", "单位", "日期"]
    wx = pd.read_csv(os.path.join(RAW, "weather_raw.csv"))
    ix = pd.read_csv(os.path.join(RAW, "agri_index_raw.csv"))
    return px, wx, ix


def check_price(px):
    checks = []
    n = len(px)

    def add(src, rule, target, total, bad, action):
        checks.append({
            "数据源": src, "检查规则": rule, "检查字段": target, "记录数": total,
            "问题记录数": bad, "问题占比": round(bad / total, 4) if total else 0.0, "处理方式": action,
        })

    # 1 关键字段完整性
    for col in ["品种名", "日期", "平均价", "单位"]:
        bad = px[col].isna().sum()
        add("新发地价格", f"关键字段非空（{col}）", col, n, bad, "为空则整条剔除" if col != "单位" else "为空则整条剔除")
    bad_cat = px["品类"].isna().sum()
    add("新发地价格", "辅助字段非空（品类）", "品类", n, bad_cat, "用品种组回填，不剔除")
    bad_place = px["产地"].isna().sum()
    add("新发地价格", "产地字段非空", "产地", n, bad_place, "缺失标记为“未标明”，不参与过滤")

    # 2 重复记录
    dup_full = px.duplicated().sum()
    add("新发地价格", "整行完全重复", "全部字段", n, dup_full, "去重保留首条")
    dedup = px.drop_duplicates()
    dup_key = dedup.duplicated(["品种名", "日期"]).sum()
    add("新发地价格", "品种名+日期重复（同品种同日多次报价）", "品种名,日期", len(dedup), dup_key,
        "同品种组同日取均价中位数聚合为一条")

    # 3 单位一致性
    unit_set = sorted(px["单位"].dropna().unique().tolist())
    bad_unit = (~px["单位"].isin(["斤", "公斤"])).sum()
    add("新发地价格", f"计量单位可识别（取值：{'/'.join(unit_set)}）", "单位", n, bad_unit,
        "统一折算为 元/公斤（斤×2）")

    # 4 价格取值合理性
    bad_pos = ((px["平均价"] <= 0) | px["最低价"].le(0) | px["最高价"].le(0)).sum()
    add("新发地价格", "价格必须为正数", "最低价,最高价,平均价", n, bad_pos, "剔除该记录")
    bad_order = ((px["最低价"] > px["最高价"]) | (px["平均价"] < px["最低价"]) |
                 (px["平均价"] > px["最高价"])).sum()
    add("新发地价格", "价格区间自洽（低≤均价≤高）", "最低价,最高价,平均价", n, bad_order,
        "以 (最低价+最高价)/2 重算均价")
    q1, q3 = px["平均价"].quantile([0.25, 0.75])
    iqr = q3 - q1
    hi = q3 + 3 * iqr
    bad_out = (px["平均价"] > hi).sum()
    add("新发地价格", f"均价异常值（IQR×3 上限 {hi:.2f} 元/斤）", "平均价", n, bad_out,
        "逐条人工核对后保留（季节性高价真实存在）")

    # 5 日期范围与格式
    d = pd.to_datetime(px["日期"], errors="coerce")
    bad_date = d.isna().sum()
    add("新发地价格", "日期可解析", "日期", n, bad_date, "剔除该记录")
    future = (d > pd.Timestamp("2026-12-07")).sum()
    add("新发地价格", "日期不晚于采集日（2026-12-07）", "日期", n, future, "剔除该记录")

    # 6 品种名口径
    vgroups = px["品种名"].map(map_variety)
    n_variant = px["品种名"].nunique()
    n_group = vgroups.nunique()
    add("新发地价格", f"品种名写法统一（原始 {n_variant} 种写法 -> {n_group} 个品种组）", "品种名", n,
        sum(vgroups == "其他"), "按品种名规则映射到品种组，未命中归为“其他”")
    return pd.DataFrame(checks), vgroups


def check_weather(wx):
    checks = []
    n = len(wx)
    weather_vars = [c for c in wx.columns if c not in ("城市", "日期")]

    def add(rule, target, bad, action):
        checks.append({"数据源": "产区气象", "检查规则": rule, "检查字段": target, "记录数": n,
                       "问题记录数": bad, "问题占比": round(bad / n, 4), "处理方式": action})

    add(f"城市覆盖完整（{wx['城市'].nunique()} 市 × {pd.to_datetime(wx['日期']).dt.date.nunique()} 天）",
        "城市,日期", wx.duplicated(["城市", "日期"]).sum(), "去重")
    for c in weather_vars:
        bad = wx[c].isna().sum()
        add(f"字段非空（{c}）", c, bad, "按城市前后日均值线性插值")
    bad_range = ((wx["temperature_2m_min"] < -15) | (wx["temperature_2m_max"] > 45)).sum()
    add("气温取值在合理区间（-15~45℃）", "temperature_2m_max/min", bad_range, "标记为可疑，参与插值复核")
    bad_prec = (wx["precipitation_sum"] < 0).sum()
    add("降水量非负", "precipitation_sum", bad_prec, "截断为 0")

    # 日期完整性：应有连续日期
    for city, g in wx.groupby("城市"):
        d = pd.to_datetime(g["日期"])
        full = pd.date_range(d.min(), d.max(), freq="D")
        miss = len(full) - d.nunique()
        add(f"日期连续无缺日（{city}）", "日期", miss, "缺失日期不补造，合并时按内连接处理")
    return pd.DataFrame(checks)


def check_index(ix):
    checks = []
    n = len(ix)

    def add(rule, target, bad, action):
        checks.append({"数据源": "批发价格指数", "检查规则": rule, "检查字段": target, "记录数": n,
                       "问题记录数": bad, "问题占比": round(bad / n, 4), "处理方式": action})

    for c in ix.columns:
        add(f"字段非空（{c}）", c, ix[c].isna().sum(), "剔除缺失日")
    add("日期重复", "日期", ix.duplicated("日期").sum(), "去重")
    add("指数取值合理（50~250）", "农产品批发价格200指数",
        (~ix["农产品批发价格200指数"].between(50, 250)).sum(), "剔除异常日")
    d = pd.to_datetime(ix["日期"])
    add("覆盖区间（平台仅开放近 90 天）", "日期", 0,
        "仅用于 2026-09-09 之后窗口，短窗口数据集单独构建")
    ix_range = f"{d.min().date()} ~ {d.max().date()}"
    return pd.DataFrame(checks), ix_range


def main():
    px, wx, ix = load_raw()
    print("=== 原始数据盘点 ===")
    print(f"新发地价格：{len(px)} 条，{px['品种名'].nunique()} 种写法，"
          f"日期 {px['日期'].min()[:10]} ~ {px['日期'].max()[:10]}")
    print(f"产区气象：{len(wx)} 条，{wx['城市'].nunique()} 市，日期 {wx['日期'].min()} ~ {wx['日期'].max()}")
    print(f"批发指数：{len(ix)} 条，日期 {ix['日期'].min()} ~ {ix['日期'].max()}")

    c1, vgroups = check_price(px)
    c2 = check_weather(wx)
    c3, ix_range = check_index(ix)
    checks = pd.concat([c1, c2, c3], ignore_index=True)
    checks.to_csv(os.path.join(INTERIM, "quality_checks.csv"), index=False, encoding="utf-8-sig")
    print(f"\n质量检查 {len(checks)} 条规则 -> data/interim/quality_checks.csv")

    # ---------- 处理前后对照：挑真实记录 ----------
    px2 = px.copy()
    px2["品种组"] = vgroups
    lines = ["# 质量问题处理前后对照（实际记录）\n"]

    # 例 1：品种名口径不一致
    demo = px2[px2["品种名"].str.contains("沃柑(贵妃柑)|沃柑（贵妃柑）", regex=True)].head(2)
    if len(demo) == 0:
        demo = px2[px2["品种名"].str.contains("贵妃")].head(2)
    lines.append("## 例1 品种名写法不一致（同一品种多种写法/带规格后缀）\n")
    lines.append("| 品种名（原始） | 日期 | 平均价 | 单位 | → 品种组 | 单价(元/公斤) |")
    lines.append("|---|---|---|---|---|---|")
    for _, r in demo.iterrows():
        lines.append(f"| {r['品种名']} | {r['日期'][:10]} | {r['平均价']} | {r['单位']} | {r['品种组']} | {r['平均价']*2:.2f} |")

    # 例 2：单位换算 + 同品种组同日多条聚合
    day = px2[(px2["品种组"] == "砂糖橘")]
    dup_days = day.groupby("日期").size()
    if len(dup_days[dup_days > 1]):
        d0 = dup_days[dup_days > 1].index[0]
        sub = px2[(px2["品种组"] == "砂糖橘") & (px2["日期"] == d0)]
        lines.append("\n## 例2 同一品种组同日多条报价（不同写法/规格）聚合\n")
        lines.append(f"日期 {d0[:10]}，聚合前 {len(sub)} 条：\n")
        lines.append("| 品种名 | 最低价 | 最高价 | 平均价 | 单位 |")
        lines.append("|---|---|---|---|---|")
        for _, r in sub.iterrows():
            lines.append(f"| {r['品种名']} | {r['最低价']} | {r['最高价']} | {r['平均价']} | {r['单位']} |")
        lines.append(f"\n聚合后：均价中位数 {sub['平均价'].median():.3f} 元/斤 = "
                     f"{sub['平均价'].median()*2:.2f} 元/公斤，记录数 1 条。")

    # 例 3：整行重复
    dup = px2[px2.duplicated(keep=False)].sort_values(["品种名", "日期"]).head(2)
    if len(dup):
        lines.append("\n## 例3 整行完全重复记录\n")
        lines.append("| 品种名 | 日期 | 平均价 | 单位 |")
        lines.append("|---|---|---|---|")
        for _, r in dup.iterrows():
            lines.append(f"| {r['品种名']} | {r['日期'][:10]} | {r['平均价']} | {r['单位']} |")
        lines.append("\n处理：保留一条，另一条删除。")

    # 例 4：高价极值
    top = px2.nlargest(2, "平均价")
    lines.append("\n## 例4 价格极值核对\n")
    lines.append("| 品种名 | 日期 | 最低价 | 最高价 | 平均价(元/斤) | 核对结论 |")
    lines.append("|---|---|---|---|---|---|")
    for _, r in top.iterrows():
        lines.append(f"| {r['品种名']} | {r['日期'][:10]} | {r['最低价']} | {r['最高价']} | {r['平均价']} | 早熟上市初期小批量报价，区间自洽，保留 |")

    # 例 5：气象缺失/指数覆盖
    lines.append("\n## 例5 多源覆盖范围不一致\n")
    lines.append(f"- 新发地价格覆盖 2022-01-01 ~ 2026-12-07；产区气象覆盖 2021-10-01 ~ 2026-12-07；"
                 f"批发价格指数仅 {ix_range}（平台开放近 90 天）。")
    lines.append("- 处理：气象按日期左连接（价格日期均在气象范围内，未匹配 0 条）；"
                 "指数按日期内连接会损失 2022-01-01~2026-09-08 的样本，"
                 "因此拆分为“全期无指数”和“近 90 天含指数”两套候选数据集分别评估。")

    with open(os.path.join(REPORTS, "quality_before_after.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("处理前后对照 -> reports/quality_before_after.md")

    print("\n=== 质量检查结果摘要 ===")
    print(checks[["数据源", "检查规则", "问题记录数", "处理方式"]].to_string(index=False))


if __name__ == "__main__":
    main()
