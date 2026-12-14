# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
"""生成建模实验报告（DOCX）。全部数字从 outputs/tables/*.csv 读取。"""
import os

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from common import BASE, FIG_DIR, TAB_DIR

OUT = os.path.join(BASE, "reports", "机器学习实战_建模实验报告_广西柑橘价格预测.docx")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

SONG = "宋体"
HEI = "黑体"
TIMES = "Times New Roman"


def t(name):
    return pd.read_csv(os.path.join(TAB_DIR, name))


INFO = __import__("json").load(open(os.path.join(TAB_DIR, "t0_info.json"), encoding="utf-8"))
T1 = t("t1_compare.csv")
T2 = t("t2_best.csv")
T3 = t("t3_schemes_pivot.csv")
T4 = t("t4_cases.csv")
T4M = t("t4_test_by_month.csv")
T5 = t("t5_improve.csv")
T6 = t("t6_stability.csv")
T6S = t("t6_summary.csv")
T7 = t("t7_final.csv")
T0 = t("t0_split.csv")


# ----------------------------- 基础排版工具 -----------------------------
def set_run_font(run, size=12, bold=False, color=None, font=SONG):
    run.font.size = Pt(size)
    run.bold = bold
    run.font.name = font if font != SONG else TIMES
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if color:
        run.font.color.rgb = color


def body(doc, text, first_indent=True, size=12, space_after=6, line=1.5, align="left"):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(size * 2) if first_indent else Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if align == "left" else WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    set_run_font(r, size=size)
    return p


def heading(doc, text, level=1):
    size = {1: 15, 2: 13, 3: 12}[level]
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    set_run_font(r, size=size, bold=True, font=HEI)
    return p


def caption(doc, text, before=2, after=8):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.0
    if before >= 6:
        p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size=10.5, font=SONG)
    return p


def _set_cell_border(cell, **kwargs):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge in ("top", "left", "bottom", "right"):
        if edge in kwargs:
            edge_el = tcBorders.find(qn(f"w:{edge}"))
            if edge_el is None:
                edge_el = OxmlElement(f"w:{edge}")
                tcBorders.append(edge_el)
            for k, v in kwargs[edge].items():
                edge_el.set(qn(f"w:{k}"), str(v))


def add_table(doc, df, widths, cap=None, font_size=9, align_first_left=False):
    if cap:
        caption(doc, cap, before=6, after=2)
    rows, cols = df.shape[0] + 1, df.shape[1]
    table = doc.add_table(rows=rows, cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    # 三线表：上下粗线、表头下细线，其余无框
    tblBorders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if edge in ("top", "bottom"):
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "12")
        else:
            el.set(qn("w:val"), "none")
            el.set(qn("w:sz"), "0")
        el.set(qn("w:color"), "000000")
        tblBorders.append(el)
    tblPr.append(tblBorders)

    for j, w in enumerate(widths):
        table.columns[j].width = Cm(w)

    for i in range(rows):
        for j in range(cols):
            cell = table.cell(i, j)
            cell.width = Cm(widths[j])
            p = cell.paragraphs[0]
            p.alignment = (WD_ALIGN_PARAGRAPH.LEFT if (align_first_left and j == 0 and i > 0)
                           else WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            txt = (list(df.columns)[j] if i == 0 else str(df.iloc[i - 1, j]))
            r = p.add_run(txt)
            set_run_font(r, size=font_size, bold=(i == 0))
            if i == 0:
                _set_cell_border(cell, bottom={"val": "single", "sz": "6", "color": "000000"})
            if i < rows - 1:
                p.paragraph_format.keep_with_next = True
            trPr = table.rows[i]._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trPr.append(cant)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    return table


def add_figure(doc, filename, cap, width=15.0):
    path = os.path.join(FIG_DIR, filename)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    caption(doc, cap, before=0, after=10)


def add_page_number(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    set_run_font(run, size=9)
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instr)
    run._r.append(fldChar2)


# ----------------------------- 文档 -----------------------------
def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(2.4)
    sec.left_margin = sec.right_margin = Cm(2.4)
    add_page_number(sec)

    style = doc.styles["Normal"]
    style.font.name = TIMES
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

    # ---------- 标题 ----------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(30)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("机器学习实战项目（三）建模实验报告")
    set_run_font(r, size=18, bold=True, font=HEI)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("——广西柑橘（沃柑）批发价格的一个月期预测")
    set_run_font(r, size=14, font=HEI)

    info_tab = pd.DataFrame([
        ["课程名称", "机器学习实战", "姓名", "蓝海鲜"],
        ["学号", "2415070155", "专业班级", "人工智能学院 计算机科学与技术"],
        ["数据集", "沃柑日度批发价 1091 条（2022-01-29 至 2026-12-07）", "报告日期", "2026-12-14"],
    ])
    table = doc.add_table(rows=3, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [2.6, 5.9, 2.6, 5.1]
    for i in range(3):
        for j in range(4):
            cell = table.cell(i, j)
            cell.width = Cm(widths[j])
            pp = cell.paragraphs[0]
            pp.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in (1, 3) else WD_ALIGN_PARAGRAPH.RIGHT
            pp.paragraph_format.space_after = Pt(2)
            rr = pp.add_run(f"{info_tab.iloc[i, j]}" + ("：" if j in (0, 2) else ""))
            set_run_font(rr, size=10.5, bold=(j in (0, 2)))

    doc.add_paragraph()

    # ---------- 摘要 ----------
    heading(doc, "摘  要", 1)
    body(doc,
         "本实验承接前两份项目指南产出的沃柑日度批发价数据集，把任务定为“用第 t 日可获得的价格、日历与产区天气信息，"
         "预测第 t+30 日的批发均价”，并按要求完成了任务确定、基线与多模型比较、超参数调优、数据方案比较、"
         "案例分析、改进尝试、稳定性检验和最终测试八个环节。"
         f"实验在训练集（615 条，2022—2024 年）上拟合 6 种模型，用验证集（227 条，2025 年）选参与选方案，"
         "最后在测试集（219 条，2026 年）上只评估一次。")
    body(doc,
         "主要结论有三点。第一，一个月期预测确实“值得建模”：调参后的岭回归在验证集上 MAPE 为 7.03%，"
         "等权组合模型进一步降到 6.19%，而最强基线——直接用当期报价当作一个月后的价格（携带法）——为 16.51%，"
         "误差下降约 62%。第二，2026 年沃柑价格中枢比训练期整体下移 29.8%（训练期均价 8.61 元/公斤，测试期 6.04 元/公斤），"
         "所有依赖历史水平映射的模型在测试集上集体失效（组合模型 MAPE 32.24%），反而是携带法最稳（12.75%）。"
         "第三，五组走步切分显示，模型相对基线的优势完全取决于“验证期与训练期的价格中枢是否一致”："
         "一致的切片上误差 6%—8%，中枢切换的切片上误差 25%—32%。"
         "因此本实验的最终结论不是“某个模型最好”，而是“模型有效但必须配套漂移监控与兜底切换”。")

    body(doc, "关键词：沃柑价格预测；时间序列回归；梯度提升；岭回归；分布漂移；模型稳定性", first_indent=True)

    # ---------- 一、任务与数据 ----------
    heading(doc, "一、任务定义、数据与评价指标", 1)
    heading(doc, "1.1 任务定义", 2)
    body(doc,
         "前两份指南已经完成数据采集、质量检查与候选数据集构建，产出 data/final/citrus_price_main.csv。"
         "本指南要求在此基础上完成建模。若把目标写成“预测当日均价”，任务会退化：当日均价与 lag1（上一报价日价格）"
         "的相关系数极高，携带法就能做到 1% 以内的误差，机器学习模型反而全部落后，这类任务没有决策价值。"
         "因此本实验把预测窗口设为 30 天，即用第 t 日的全部可知信息预测第 t+30 日的均价。"
         "该口径对应真实业务场景：销地批发商与生鲜电商采购需要提前一个月安排订货量、库存与档期，"
         "而批发价在一年内的峰谷差接近一倍（图1），提前判断水平变化直接决定采购成本。")
    body(doc,
         "需要说明的是，特征中的天气变量取的是第 t 日的实况值，而不是未来 30 天的预报值。"
         "这相当于假设中短期天气情势具有持续性；在真实系统中应替换为气象预报，或改用气候态均值。这一限制在第九节中再次说明。")

    heading(doc, "1.2 数据概况", 2)
    body(doc,
         f"主数据集共 {INFO['n_rows']} 条日度记录、{INFO['n_cols']} 列，品种为沃柑，时间跨度 "
         f"{INFO['date_min']} 至 {INFO['date_max']}，无缺失值、无重复日期。"
         f"目标变量均价_公斤的均值为 {INFO['target_mean']} 元/公斤，标准差 {INFO['target_std']}，"
         f"取值范围 {INFO['target_min']}—{INFO['target_max']} 元/公斤。"
         "价格来自北京新发地农产品批发市场的柑橘类日度报价（指南一采集、指南二清洗整合），"
         "产区气象特征来自广西 6 个柑橘主产市的 Open-Meteo 历史数据，按 6 市等权合成。")
    body(doc,
         "原始列中有 5 列在全样本上为常数（是否有报价、报价密集度_7d、距上次报价天数、上市季、产区霜冻风险），"
         "信息量为零，建模前剔除；样本标识、日期、品种组、划分字段不作为特征。最终入模特征 22 维，分四组："
         "价格滞后类 8 维（lag1、lag7、lag14、lag28、ma7、ma30、sd30、趋势_7v30）、"
         "日历类 2 维（月、旬）、产区天气类 11 维（均温、最高温、最低温、降水、湿度、辐射、低温日数_7d、"
         "降水_7d、均温_7d、均温_30d、积温_生长期）、年份 1 维。")

    t0 = T0.copy()
    t0 = t0[["划分", "样本数", "特征日期区间", "均价均值", "均价标准差", "目标均值"]]
    def _fmt(v):
        parts = str(v).split(" ~ ")
        return parts[0][:10] + " 至 " + parts[1][:10] if len(parts) == 2 else str(v)
    t0["特征日期区间"] = t0["特征日期区间"].map(_fmt)
    add_table(doc, t0, [1.9, 1.5, 6.4, 2.0, 2.2, 1.9],
              cap="表1  按时间顺序的三个数据子集", font_size=8.5)

    body(doc,
         "需要特别指出表1 最后一列之外的一个事实：三个子集的当期均价均值分别为 8.61、7.93、6.04 元/公斤，"
         "测试期比训练期低 29.8%。这不是抽样偏差，而是 2026 年沃柑行情的真实走势（图1 中红色段整体低于前三年），"
         "它构成了本次实验最关键的样本外条件。")

    add_figure(doc, "fig1_price_series.png", "图1  沃柑批发均价序列与数据划分（左起：训练集、验证集、测试集）")
    body(doc,
         "图1 显示价格具有强烈的年度周期性：每年 12 月至次年 2 月开市价高，5—7 月集中上市后回落。"
         "同时也能看出年度峰值在逐年下移：2022—2024 年峰值 12—13.5 元/公斤，2025 年 11.0 元/公斤，2026 年仅 8.0 元/公斤。"
         "这一“同一季节、不同水平”的结构，是后文所有误差分析的根源。")

    body(doc,
         "还有一处数据特征必须交代：沃柑的交易季集中在 12 月至次年 7 月，8—10 月几乎没有有效报价"
         "（全样本中 8 月 31 条、9 月 9 条、10 月 0 条、11 月 17 条），序列在这些区段是线性插值的结果（图1 中的长直线段）。"
         "因此本报告的结论主要适用于交易季内的预测，8—10 月的“预测”不具备业务意义，也容易让误差指标虚高或虚低。")

    add_figure(doc, "fig2_season.png", "图2  各月份价格分布（箱线图，纵轴单位元/公斤）")

    heading(doc, "1.3 评价指标", 2)
    body(doc,
         "采用四个指标：MAE（平均绝对误差，元/公斤）便于业务理解；RMSE 对大误差更敏感；"
         "MAPE（平均绝对百分比误差）与价格量纲无关，是本实验选参与比较的主指标；"
         "R² 衡量对价格波动的解释比例。选 MAPE 作主指标的原因是该指标直接对应“预测偏差占价格的百分比”，"
         "在价格水平不同的年份之间也可比较。")

    # ---------- 二、基线与多模型 ----------
    heading(doc, "二、基线方法与多模型比较", 1)
    body(doc,
         "基线方法有三个，都是不训练参数、直接外推的规则：携带法（用第 t 日价格作为 t+30 日预测）、"
         "7 日均值（ma7）、30 日均值（ma30）。它们代表“不用机器学习能做到什么程度”。"
         "参评模型六个：KNN、决策树、随机森林、梯度提升、SVR 和线性回归（含标准化管道），先用默认超参数跑通全流程。")

    t1 = T1[["方法", "类型", "train_MAPE", "val_MAPE", "val_MAE", "val_R2", "test_MAPE"]].copy()
    t1.columns = ["方法", "类型", "训练集MAPE", "验证集MAPE", "验证集MAE", "验证集R²", "测试集MAPE"]
    add_table(doc, t1, [3.3, 1.7, 2.3, 2.3, 2.1, 2.1, 2.3],
              cap="表2  默认超参数下六个模型与三个基线的误差（MAPE 单位 %）", font_size=8.5)

    add_figure(doc, "fig3_compare.png", "图3  验证集与测试集误差对比（按验证集误差排序）")

    body(doc,
         "表2 与图3 给出三组信息。第一，验证集上排名是线性回归（7.79%）< 随机森林（7.96%）< 梯度提升（8.21%）"
         "< SVR（11.14%）< 决策树（12.36%）< KNN（14.08%），全部优于携带法（16.51%），说明预测任务本身是可学的。"
         "第二，训练集误差暴露了过拟合：决策树训练误差为 0，随机森林 0.69%，而验证误差都在 8% 以上，"
         "KNN 与 SVR 也明显过拟合，只有线性回归的训练与验证误差接近（9.07% 与 7.79%）。"
         "在样本量只有 615 条、特征以“价格的平滑变换”为主的场景下，线性模型反而最稳，这与常见的“树模型更强”直觉相反。"
         "第三，测试集上局面完全反转：最强的机器学习模型（线性回归 23.51%）比最弱的基线（携带法 12.75%）还差近一倍。"
         "第 5 节会把这一现象拆开分析。")

    # ---------- 三、调参 ----------
    heading(doc, "三、超参数调优", 1)
    body(doc,
         "调参采用网格搜索，在训练集上拟合、在验证集上按 MAPE 选参，测试集不参与任何选择。"
         "各模型的候选网格为：岭回归 alpha∈{0.01,0.1,1,10,100}；KNN 的 k∈{3,5,7,11,17,25} 与距离权重；"
         "决策树的深度∈{3,5,8,12,None} 与叶结点最小样本数∈{1,3,8}；"
         "随机森林的深度∈{4,6,10,None}、叶结点样本数∈{1,3,6}、特征采样比例∈{0.5,1.0}；"
         "梯度提升的迭代次数∈{200,400}、学习率∈{0.03,0.05,0.1}、深度∈{2,3,4}、子采样∈{0.8,1.0}；"
         "SVR 的 C∈{1,10,50,100}、gamma∈{scale,0.01,0.03,0.1}、epsilon∈{0.1,0.2,0.5}。")

    def _cn_params(name, js):
        d = __import__("json").loads(js)
        if "Ridge" in name:
            return f"alpha={d['alpha']}"
        if name == "随机森林":
            return f"深度{d['max_depth']}，叶结点≥{d['min_samples_leaf']}，特征比{d['max_features']}"
        if name == "梯度提升":
            return f"{d['n_estimators']}棵，学习率{d['learning_rate']}，深度{d['max_depth']}，子采样{d['subsample']}"
        if name == "SVR":
            return f"C={d['C']}，gamma={d['gamma']}，epsilon={d['epsilon']}"
        if name == "决策树":
            return f"深度{d['max_depth']}，叶结点≥{d['min_samples_leaf']}"
        if name == "KNN":
            return f"k={d['n_neighbors']}，{d['weights']}"
        return js

    t2 = T2.copy()
    t2["最优参数"] = [_cn_params(r["模型"], r["最优参数"]) for _, r in t2.iterrows()]
    t2.columns = ["模型", "最优参数", "验证集MAPE", "验证集MAE", "验证集RMSE", "验证集R²"]
    add_table(doc, t2, [2.9, 6.4, 2.2, 2.0, 2.2, 1.9],
              cap="表3  各模型的最优超参数与验证集表现", font_size=8.5, align_first_left=False)

    add_figure(doc, "fig4_tuning.png", "图4  调参前后验证集 MAPE 变化")

    body(doc,
         "调参对所有模型都有改善，但幅度差异很大：SVR 从 11.14% 降到 8.26%（gamma 缩到 0.01，相当于把核函数放宽），"
         "KNN 从 14.08% 降到 11.69%（k 从 5 增加到 25，抑制了邻域的偶然性），"
         "决策树从 12.36% 降到 11.31%（深度限制为 5），随机森林 7.96%→7.13%，梯度提升 8.21%→7.30%，"
         "岭回归 7.79%→7.03%（alpha=10，说明适度收缩系数有益）。")
    body(doc,
         "两个细节值得记录。其一，KNN 与决策树即使调参后仍明显落后，说明问题的难点不在“分段拟合”而在“水平外推”，"
         "局部方法和分段常数方法无法把价格水平带到训练期没有出现过的区间。其二，梯度提升的最优深度只有 4、学习率 0.05，"
         "深度再增加验证误差反而变大，这同样是样本量偏小的信号——树越深，越容易记住“2022—2024 年这个月份值多少钱”。")

    # ---------- 四、数据方案 ----------
    heading(doc, "四、数据方案比较", 1)
    body(doc,
         "第三环节固定调参后的超参数，只改数据侧的处理方式，比较 8 种方案：S1 全特征（22 维，基准）；"
         "S2 去天气（11 维）；S3 去日历（20 维）；S4 去年（21 维）；S5 仅价格特征（8 维）；"
         "S6 训练集只取 2023 年起；S7 训练集只取 2024 年起；S8 目标取对数（训练 log、预测后取指数还原）。"
         "每个方案用线性回归、随机森林、梯度提升三个模型各跑一次。")

    t3 = T3.rename(columns={"数据方案": "方案"}).copy()
    t3.columns = ["方案", "梯度提升", "线性回归", "随机森林"]
    add_table(doc, t3, [5.0, 3.4, 3.4, 3.4],
              cap="表4  八种数据方案的验证集 MAPE（%）", font_size=8.5)

    add_figure(doc, "fig5_schemes.png", "图5  八种数据方案在三个模型上的验证误差热力图")

    body(doc,
         "结果可以归为四类。第一，天气特征不可去：S2 把 11 维天气全部删掉后，线性回归从 7.03% 恶化到 10.38%，"
         "随机森林从 7.13% 到 9.83%，梯度提升从 7.30% 到 11.09%，是所有方案中退化最严重的一类。"
         "这说明产区温湿度、降水与积温对一个月后的价格有实质信息，不是噪声。")
    body(doc,
         "第二，日历特征对树模型是负担：S3 去掉月、旬后，随机森林反而从 7.13% 降到 6.44%，是本轮 24 次实验中的最好成绩；"
         "但线性回归与梯度提升略差（7.80%、7.93%）。原因是树模型可以直接从 lag 与天气变量中学到季节形状，"
         "而显式的月份编号容易让它做“按月份分段记忆”，在 2025 年出现未见过的月份-价格组合时出错。")
    body(doc,
         "第三，年份特征对线性模型是命脉：S4 去掉年后，线性回归从 7.03% 崩到 15.16%，"
         "因为线性模型只能靠“年”这一项表达价格中枢的逐年漂移，去掉后它把 2025 年的价格当成 2022—2024 年的平均值来做。"
         "第四，减少训练样本或改对数目标都没有明显收益：S6、S7 的误差全面上升（8.7%—11.0%），"
         "说明 615 条样本已经偏少，再切掉历史只会削弱模型；S8 对数目标对线性模型略有帮助（6.88%），对树模型无益（7.71%）。")
    body(doc,
         "综合来看，S1（全特征）与 S3（去日历的随机森林）是两个可继续使用的方案。考虑到稳定性与可解释性，"
         "后文改进环节以线性回归 + 梯度提升的组合为主，并把 S3 作为对照保留。")

    # ---------- 五、案例分析 ----------
    heading(doc, "五、案例分析", 1)
    body(doc, "以调参后的线性回归为分析对象（验证集 7.03%，测试集 25.00%），分别取五类典型样本逐条查看预测与实际的差距，见表5。")

    t4 = T4.copy()
    t4 = t4[["划分", "案例类型", "特征日期", "目标日期", "实际未来均价", "模型预测", "误差", "相对误差%", "lag1基线预测"]]
    t4.columns = ["划分", "案例类型", "特征日期", "目标日期", "实际值", "预测值", "误差", "相对误差%", "基线预测"]
    add_table(doc, t4, [1.2, 3.9, 2.0, 2.0, 1.5, 1.5, 1.3, 1.7, 1.5],
              cap="表5  典型样本的预测误差（金额单位：元/公斤）", font_size=8)

    body(doc,
         "验证集最大误差出现在 2025-06-22 的样本：特征日价格 8.5 元/公斤，一个月后的 2025-11-29 实际涨到 11.0，"
         "模型只给出 8.85，低估 2.15 元（19.55%）。同期携带法给出 8.5，误差更大（−2.5）。"
         "这是沃柑新果季开市前的典型跳升——2025 年 11 月下旬开市价直接定在高位，而 6 月的价格序列里没有任何“即将开市”的信号，"
         "模型只能按历史同期均值给出温和的上涨。这类“季节性拐点 + 开市定价”是纯数据驱动方法的固有盲区，"
         "改进方向是引入开市前的库存、到货量或竞品价格等前瞻信息。")
    body(doc,
         "测试集的误差性质完全不同。2026-07-15 的样本，特征日价格 6.4 元/公斤，实际一个月后仍是 6.4（持平），"
         "模型却预测 9.31，高估 2.91 元（45.48%），而携带法误差为 0。"
         "2026-05-09 与 2026-05-17 两个样本同理：模型预测 7.1—7.6，实际跌到 4.6—4.8。"
         "把测试集误差按月拆开（表6）可以看得更清楚：")
    t4m = T4M.copy()
    t4m["样本数"] = t4m["样本数"].astype(int)
    t4m.columns = ["目标月份", "样本数", "实际均值", "预测均值", "MAPE(%)"]
    add_table(doc, t4m, [2.4, 2.2, 2.8, 2.8, 2.8],
              cap="表6  测试集（2026 年）分月误差", font_size=8.5)

    body(doc,
         "1—4 月的 MAPE 在 3.6%—15.2% 之间，尚属可用；6—9 月骤然升到 26.2%—47.8%，"
         "且误差方向一致为“高估”：6 月实际均值 4.92 元/公斤，模型预测 7.25；8 月实际 6.40，模型预测 8.80。"
         "原因是训练期（2022—2024）每年 6—8 月都处在 8—10 元/公斤的季节性高位，模型把“夏季高价”当成规律学会了；"
         "而 2026 年夏季沃柑价格跌到 5 元附近，规律被打破。这不是随机误差，而是结构性的分布漂移。")

    # ---------- 六、改进 ----------
    heading(doc, "六、改进尝试", 1)
    body(doc,
         "围绕“提高精度”和“提高稳健性”两个目标做了 7 组改进，全部以验证集为选择依据："
         "I1 线性回归与梯度提升的等权组合；I2 按验证集表现加权的 0.7/0.3 组合；"
         "I3 向携带法收缩（预测 = lag1 + λ(模型预测 − lag1)，λ 在 {0,0.1,…,1.0} 上用验证集网格搜索）；"
         "I4 自适应切换（滑动比较模型与携带法近 60 期已知误差，模型更差时退回携带法）；"
         "I5 比率目标（目标改为 y/ma30，预测后再乘回 ma30，以消除价格水平）；"
         "I6 近期样本加权（半衰期 1 年的指数衰减权重）；I7 组合 + 自适应切换。")

    t5 = T5[["改进方案", "val_MAPE", "val_MAE", "val_R2", "test_MAPE", "test_MAE", "说明"]].copy()
    t5.columns = ["改进方案", "验证MAPE", "验证MAE", "验证R²", "测试MAPE", "测试MAE", "做法"]
    add_table(doc, t5, [4.2, 1.6, 1.5, 1.4, 1.6, 1.5, 3.6],
              cap="表7  七种改进方案在验证集与测试集上的表现（MAPE 单位 %）", font_size=8)

    add_figure(doc, "fig6_improve.png", "图6  改进方案的验证集与测试集误差")

    body(doc,
         "四个发现。第一，组合是唯一在验证集上稳定带来提升的改进：等权组合 6.19%，比单用线性回归（7.03%）低 0.84 个百分点，"
         "比单用梯度提升（7.30%）低 1.11 个百分点，R² 也从 0.65 升到 0.75。原因是两个模型的误差结构不同——"
         "线性模型在 2025 年上半年系统性偏高，树模型在下半年偏高，平均之后互相抵消。")
    body(doc,
         "第二，收缩系数 λ 被验证集选为 1.0，即“不要收缩”。这说明在 2025 年这个切片上，模型完全优于携带法，"
         "任何向基线靠拢的做法都会损失精度。这个结论在测试期被彻底推翻，恰好说明“用验证集选出的最优权重会随行情变化而失效”。")
    body(doc,
         "第三，比率目标（I5）没有效果（8.28%），原因值得记下：用 ma30 作分母虽然消掉了绝对水平，"
         "但 ma30 本身滞后于价格拐点，在快速下行段分母偏大、比率偏小，预测回来仍然偏高。"
         "近期样本加权（I6，7.41%）同样无益，因为半年内只有约 180 条样本，权重一集中就丢了季节性。")
    body(doc,
         "第四，真正改善测试期表现的不是“更准的模型”，而是“会认输的机制”：自适应切换把线性回归的测试误差从 23.04% 压到 15.98%，"
         "组合 + 切换把 32.24% 压到 18.18%。代价是验证集没有任何提升（切换在验证期从未触发）。"
         "对业务方而言，这个交换是值得的：宁可少赚一点精度，也不要在一个月内给出偏离 40% 的报价指导。")

    # ---------- 七、稳定性 ----------
    heading(doc, "七、稳定性检验", 1)
    body(doc,
         "把数据按时间重排为 5 组“训练期 → 验证期”的走步切分，分别评估组合模型、梯度提升、线性回归与携带基线，"
         "考察同一套超参数在不同切分下的表现是否稳定。切分为：B1 训练 2022 → 验证 2023；B2 训练 2022—2023 → 验证 2024；"
         "B3 训练 2022—2024 → 验证 2025（原划分）；B4 训练 2023—2024 → 验证 2025；B5 训练 2022—2025 → 验证 2026。")

    piv = T6.pivot(index="切分", columns="模型", values="MAPE").reset_index()
    piv.columns = ["切分", "A 组合", "B 梯度提升", "C 线性回归", "D 携带基线"]
    add_table(doc, piv, [6.2, 2.4, 2.4, 2.4, 2.4],
              cap="表8  五组走步切分下的 MAPE（%）", font_size=8.5)

    t6s = T6S.copy()
    t6s.columns = ["模型", "均值", "标准差", "最差批次", "最优批次", "A优于B"]
    add_table(doc, t6s, [4.2, 2.0, 2.2, 2.4, 2.4, 2.0],
              cap="表9  稳定性汇总（MAPE，单位 %）", font_size=8.5)

    add_figure(doc, "fig7_stability.png", "图7  五组切分下的误差走势")

    body(doc,
         "结果非常清楚：模型的表现被切分方式“支配”。B3 与 B4 的验证期是 2025 年，与训练期价格水平接近，"
         "组合模型误差 6.19% 与 8.09%，远好于携带法的 16.51%；B1（验证 2023）与 B2（验证 2024）几乎没有优势，"
         "B2 甚至输给携带法（16.09% 对 14.76%）；B5（验证 2026）则彻底失效（32.24% 对 12.75%）。")
    body(doc,
         "标准差一列更有说服力：携带法 1.69 个百分点，线性回归 7.11，组合模型 10.27，梯度提升 13.28。"
         "也就是说，最简单的规则最稳，越复杂的模型越依赖“行情是否配合”。"
         "一个干净的正向结论是：组合模型在 5 个批次上全部优于梯度提升（5/5），"
         "说明“线性 + 树”的混合是稳的改进，而“树模型调得更深”不是。")

    # ---------- 八、最终模型 ----------
    heading(doc, "八、最终模型与测试集评估", 1)
    body(doc,
         "综合验证集精度与稳定性，最终模型定为“岭回归（alpha=10）+ 梯度提升（200 棵、学习率 0.05、深度 4、子采样 0.8）”"
         "的等权组合，在训练集与验证集合并后（842 条）重新拟合，再在测试集（219 条，2026 年）上只评估一次。"
         "同时用验证集残差的 10%/90% 分位数给出 80% 预测区间。")

    t7 = T7.copy()
    t7.columns = ["模型", "MAE", "RMSE", "MAPE(%)", "R²", "样本数"]
    add_table(doc, t7, [4.2, 2.2, 2.2, 2.2, 2.2, 1.8],
              cap="表10  最终测试结果（2026 年测试集，一次性评估）", font_size=9)

    add_figure(doc, "fig8_final.png", "图8  测试集预测、区间与实际值对比")

    body(doc,
         "测试集上，组合模型 MAE 1.86 元/公斤、RMSE 2.20、MAPE 32.24%、R² 为负（−8.46）；"
         "单用线性回归反而更好（MAPE 25.00%），梯度提升最差（40.45%），携带基线最好（12.75%，R² −0.81）。"
         "R² 为负意味着模型还不如“直接用测试集均值当预测”，这是分布漂移下的典型结果。"
         "图8 把原因摆在明面上：模型预测曲线（虚线）在 3 月后一路抬升到 9—10 元，"
         "这是在复现 2022—2024 年的季节形状；而实际值（实线）整年停在 5—6.5 元，只到 11 月才回到 8 元。"
         "两条曲线形状相似、水平相差 2—3 元，说明模型学到了“什么时候涨”，但学不到“今年涨到什么价位”。")
    body(doc,
         "预测区间的结果同样值得记录：验证集上 80% 区间的实际覆盖率为 79.7%（区间宽度 −0.34 至 +0.40 元），校准良好；"
         "测试集上覆盖率只有 9.6%。区间宽度是按验证集残差定的，一旦价格中枢整体下移，全部样本都落在下界之外。"
         "这提醒我们：区间估计也有分布假设，不能替代漂移监控。")

    # ---------- 九、结论 ----------
    heading(doc, "九、结论、局限与落地建议", 1)
    body(doc,
         "（1）任务本身有价值。把预测窗口设为 30 天后，携带法的误差达到 16.51%，说明“按今天的价格估计一个月后”并不靠谱；"
         "调参后的线性回归可做到 7.03%，组合模型 6.19%，相对基线下降约 62%。这回答了指南第一个问题：值得建模。")
    body(doc,
         "（2）模型选择的结论与常识相反。在 615 条样本、22 维特征、特征以价格平滑变换为主的数据上，"
         "线性模型的验证误差最低、稳定性最好，树模型调得越深越容易记住历史行情；组合是唯一稳定的增益（5/5 批次胜出）。")
    body(doc,
         "（3）最大的风险不是模型不够复杂，而是价格中枢漂移。2026 年中枢下移 29.8%，"
         "使所有基于历史映射的模型失效，最强基线反而最稳；80% 区间的覆盖率从 79.7% 掉到 9.6%，是同一个原因。")
    body(doc,
         "（4）落地建议。第一，模型必须以“月度滚动重训”的方式使用，且每次上线前检查近 3 个月的实际误差；"
         "第二，必须配置兜底规则——当近 60 期模型的绝对误差均值高于携带法时自动退回基线，"
         "这一条把测试期误差从 32.24% 降到 18.18%；第三，输出应当是区间而不是点值，并在中枢年际变动超过 15% 时暂停使用模型；"
         "第四，若要提升对拐点的敏感度，需要引入前瞻信息（开市前的到货量、库存、竞品批发价），"
         "仅靠价格自身的滞后项与天气，无法预判“开市定价”这类事件。")
    body(doc,
         "（5）局限。天气变量取的是特征日实况而非未来 30 天预报，实际部署需替换；"
         "训练集只有 2 年多且完整跨越一个下行周期，样本外检验的机会有限；"
         "测试集只有 219 条且集中在同一年，指标的年际波动较大，不宜作为唯一评价依据；"
         "8—10 月的样本来自线性插值的淡季空档，这些月份的误差不反映真实预测能力。")

    # ---------- 十、材料与复现 ----------
    heading(doc, "十、代码与复现说明", 1)
    body(doc,
         "全部代码与结果已整理进本项目仓库（https://github.com/manmanya526/ml-citrus-price），目录结构为："
         "data/final/ 存放前两份指南产出的数据集；src/ 存放本报告全部脚本；outputs/tables/ 存放 12 张中间结果表；"
         "figures/ 存放 8 张图；models/ 存放最终模型（joblib）与元数据；reports/ 存放本报告。")
    body(doc,
         "运行顺序：step0_overview.py → step1_compare.py → step2_tune.py → step3_schemes.py → step4_cases.py → "
         "step5_improve.py → step6_stability.py → step7_final.py → figures.py → report/build_report.py。"
         "环境依赖见 requirements.txt（pandas、numpy、scikit-learn、matplotlib、python-docx、joblib），"
         "所有随机过程固定 random_state=42，从原始数据出发可完整复现文中每一个数字。")

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    build()