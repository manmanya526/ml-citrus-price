# 广西柑橘批发价预测 —— 数据集构建、探索性分析与一个月期价格预测

《机器学习实战》项目实践（二）（三）配套代码仓库：指南二完成数据集构建与 EDA，指南三完成建模实验。
数据集报告见根目录 `数据集报告_广西柑橘批发价预测.docx`，建模实验报告见 `reports/机器学习实战_建模实验报告_广西柑橘价格预测.docx`，运行说明见下文。

本仓库是《机器学习实战》项目实践指南（二）的实验代码，承接指南一确定的题目
**“广西柑橘批发价预测”**，完成原始数据盘点、质量检查与清洗、多源数据整合、
探索性数据分析（EDA）、候选数据集比较，并确定后续建模使用的主数据集。

## 1. 数据源

| 编号 | 数据源 | 采集方式 | 记录数 | 覆盖范围 | 关键字段 | 在本任务中的用途 |
|---|---|---|---|---|---|---|
| S1 | 北京新发地农产品批发市场每日价格（柑橘类） | `src/collect_xinfadi.py`，POST `http://www.xinfadi.com.cn/getPriceData.html` | 8607 | 2022-01-01 至 2026-12-07，12 个品种组 | 品名、最低价/最高价/平均价、单位、发布日期 | 目标变量来源（批发均价） |
| S2 | 广西 6 个柑橘主产市历史气象 | `src/collect_weather.py`，Open-Meteo Archive API | 11364（6 市 × 1894 天） | 2021-10-01 至 2026-12-07 | 平均/最高/最低气温、降水、湿度、辐射、风速、蒸散 | 产区环境解释变量（气温、降水、霜冻、积温） |
| S3 | 农业农村部重点农产品市场信息平台批发价格指数 | `src/collect_index.py`，POST `https://pfsc.agri.cn/price_portal/pi-info-day/getPortalPiInfoDay` | 90 | 2026-09-09 至 2026-12-07（平台仅开放近 90 天） | 农产品批发价格200指数、粮油指数、菜篮子指数 | 全国大盘景气控制变量（仅短窗口可用） |

> 说明：指南一原计划使用农业农村部平台的**产地批发价明细**，该明细接口（`/api/priceQuotationController/pageList`）
> 现要求图形验证码校验，无法通过脚本稳定采集；因此主价格序列改用新发地市场（全国最大销地批发市场）
> 的柑橘类日度报价，产区侧用广西主产市气象补充。该调整已在报告中说明，并作为后续数据补充的首要方向。

## 2. 目录结构

```
.
├── src/
│   ├── collect_xinfadi.py     # S1 采集
│   ├── collect_weather.py     # S2 采集
│   ├── collect_index.py       # S3 采集
│   ├── quality_check.py       # 数据盘点 + 质量检查（39 条规则）
│   ├── merge_data.py          # 清洗 + 多源整合 + 合并核查
│   ├── eda.py                 # 6 个分析问题与配图
│   ├── build_candidates.py    # 6 套候选数据集
│   └── finalize_dataset.py    # 最终数据集、划分、字段说明、样本回溯
├── data/
│   ├── raw/                   # 三个数据源的原始采集结果
│   ├── interim/               # 清洗中间结果、质量检查表、合并核查
│   ├── processed/             # C1–C6 候选数据集
│   └── final/                 # 最终数据集、字段说明、划分记录
├── figures/                   # EDA 图（Q1–Q6）
├── reports/                   # 质量对照、EDA 结论、候选比较、样本回溯
├── requirements.txt
└── README.md
```

## 3. 环境与安装

```bash
python -m pip install -r requirements.txt
```

Python 3.10+。绘图使用中文字体 `Noto Sans CJK SC`（Linux 下 `fonts-noto-cjk`，Windows 可用 `SimHei`，
在 `src/eda.py` 顶部修改 `plt.rcParams['font.sans-serif']` 即可）。

## 4. 运行顺序

```bash
python src/collect_xinfadi.py     # 采集价格 -> data/raw/xinfadi_citrus_raw.csv
python src/collect_weather.py     # 采集气象 -> data/raw/weather_raw.csv
python src/collect_index.py       # 采集指数 -> data/raw/agri_index_raw.csv

python src/quality_check.py       # 质量检查 -> data/interim/quality_checks.csv, reports/quality_before_after.md
python src/merge_data.py          # 清洗与整合 -> data/interim/merged_dataset.csv, merge_audit.json
python src/eda.py                 # 探索性分析 -> figures/q1..q6.png, reports/eda_findings.md
python src/build_candidates.py    # 候选数据集 -> data/processed/C1..C6.csv, reports/candidates_table.md
python src/finalize_dataset.py    # 最终数据集 -> data/final/*, reports/sample_trace.md
```

`src/eda.py`、`merge_data.py`、`build_candidates.py`、`finalize_dataset.py` 之间有依赖，
须按上面顺序执行（后一步读取前一步的中间结果）。采集脚本可重复执行，接口按 `id` 去重。

## 5. 如何读取数据集

```python
import pandas as pd

# 主数据集（后续建模使用）：沃柑，日频报价样本，含价格历史 + 产区气象特征
df = pd.read_csv('data/final/citrus_price_main.csv', parse_dates=['日期'])
train = df[df['划分'] == 'train']   # 615 条
val   = df[df['划分'] == 'val']     # 227 条
test  = df[df['划分'] == 'test']    # 249 条
X, y = df.drop(columns=['样本ID', '日期', '品种组', '均价_公斤', '划分', '是否有报价']), df['均价_公斤']

# 辅助数据集（多品种，用于品种效应与泛化性检验）
multi = pd.read_csv('data/final/citrus_price_multi_variety.csv', parse_dates=['日期'])

# 字段说明与划分记录
schema = pd.read_csv('data/final/schema_main.csv')
split  = pd.read_csv('data/final/split_main.csv')
```

## 6. 数据集要点

* 主数据集 **1091 条样本、26 个特征**，单品种（沃柑）、日频、2022-01-29 至 2026-12-07；
  按时间划分 train 615 / val 227 / test 249，目标均值 7.90 元/公斤，标准差 1.82。
* 全部特征只使用**当日及以前**的信息（滞后价格、滑动统计、当日气象），目标变量为当日批发均价，
  无未来信息泄漏；`样本ID` 可回溯到 `data/interim/merged_dataset.csv` 中的整合记录。
* 价格原始单位为元/斤，已统一折算为**元/公斤**；同品种组同日多条报价取中位数。
* 第三数据源（大盘指数）仅覆盖近 90 天，故主数据集不含该字段，对应短窗口方案见 `C4`。

## 7. 已知限制

1. 缺少产地批发价明细，价格来自销地市场，不能直接反映广西田头价；
2. 大盘指数仅 90 天，无法进入长周期模型；
3. 每个产季开头的样本因缺少 28 天滞后历史被剔除，全期共损失约 28 天/季；
4. 气象为 6 市等权合成，尚未按各市柑橘产量加权（缺分市产量数据）。

## 8. 项目（三）建模实验：一个月期价格预测

在指南二产出的主数据集 `data/final/citrus_price_main.csv` 上完成建模实验，报告见
`reports/机器学习实战_建模实验报告_广西柑橘价格预测.docx`（另有同名 PDF 便于预览）。

**任务口径**：用第 t 日已知的价格、日历与产区气象信息，预测第 t+30 日的批发均价（提前一个月）。
不用“同日预测”，因为同日目标与 `lag1` 几乎重合，任务会退化成“抄昨天的价”，没有决策价值。
22 维入模特征、训练 615 条（2022—2024）/ 验证 227 条（2025）/ 测试 219 条（2026），测试集只在最后评估一次。

**主要结论**

| 环节 | 结果 |
|---|---|
| 基线与多模型 | 验证集 MAPE：线性回归 7.79% < 随机森林 7.96% < 梯度提升 8.21% < SVR 11.14% < 决策树 12.36% < KNN 14.08%，携带法基线 16.51% |
| 调参 | 岭回归 alpha=10 → 7.03%；随机森林 7.13%；梯度提升 7.30%；SVR 8.26% |
| 数据方案 | 去天气特征误差恶化到 9.8%—11.1%（天气特征有效）；去年特征使线性模型崩到 15.2%；缩短训练样本无益 |
| 改进 | 线性+树等权组合 6.19%（最优）；比率目标、样本加权、向基线收缩均无提升 |
| 稳定性 | 5 组走步切分：组合模型 5/5 批次优于梯度提升，但标准差 10.27 vs 携带法 1.69 |
| 最终测试 | 组合模型 MAPE 32.24%，线性回归 25.00%，梯度提升 40.45%，携带法 12.75% |

**核心发现**：模型在价格中枢平稳的年份显著优于基线（2025 年 6.19% vs 16.51%），
但 2026 年价格中枢比训练期下移 29.8%，所有基于历史水平映射的模型集体失效（80% 区间覆盖率从 79.7% 掉到 9.6%）。
因此落地形态是“模型 + 漂移监控 + 兜底切换 + 区间输出”，漂移兜底可把测试期误差从 32.24% 压到 18.18%。

**新增文件**

```
├── src/
│   ├── common.py              # 数据加载、22 维特征定义、指标、模型工厂
│   ├── step0_overview.py      # 数据概览与常数特征检查
│   ├── step1_compare.py       # 3 个基线 + 6 个模型的同口径比较
│   ├── step2_tune.py          # 网格搜索调参（验证集选参）
│   ├── step3_schemes.py       # 8 种数据方案比较
│   ├── step4_cases.py         # 典型案例与测试集分月误差
│   ├── step5_improve.py       # 7 种改进方案
│   ├── step6_stability.py     # 5 组走步切分稳定性检验
│   ├── step7_final.py         # 重训、测试集评估、保存模型
│   ├── figures.py             # fig1–fig8
│   └── predict.py             # 加载模型做单次预测
├── models/
│   ├── citrus_price_model.joblib   # 岭回归 + 梯度提升组合模型
│   └── metadata.json               # 特征列表、超参数、区间、测试指标
├── outputs/tables/            # 15 张中间结果表（报告所有数字的来源）
├── figures/fig1–fig8.png      # 报告配图
├── reports/                   # 建模实验报告（docx + pdf）
└── report/build_report.py     # 由 outputs/tables 生成报告
```

**运行顺序**

```bash
python src/step0_overview.py
python src/step1_compare.py
python src/step2_tune.py
python src/step3_schemes.py
python src/step4_cases.py
python src/step5_improve.py
python src/step6_stability.py
python src/step7_final.py
python src/figures.py
python report/build_report.py
python src/predict.py                 # 用现有模型预测一次
```

全部随机过程固定 `random_state=42`，从 `data/final/citrus_price_main.csv` 出发可复现报告中的每个数字。
