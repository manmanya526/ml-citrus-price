# -*- coding: utf-8 -*-
"""生成《数据集报告》DOCX（学术规范排版：A4、2.5cm 页边距、三线表、动态目录、页码）"""
import os
import json
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/home/user/Doubao/chats/38458804593059074/数据集报告_广西柑橘批发价预测.docx"

CN_BODY, CN_HEI, CN_KAI = "宋体", "黑体", "楷体"
LATIN = "Times New Roman"


# ---------------- 基础格式工具 ----------------
def set_font(run, cn=CN_BODY, size=10.5, bold=False, color=(0, 0, 0)):
    run.font.name = LATIN
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), LATIN)
    rfonts.set(qn("w:hAnsi"), LATIN)
    rfonts.set(qn("w:eastAsia"), cn)


def para(doc, text="", cn=CN_BODY, size=10.5, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         first_indent=True, before=0, after=0, line=1.5, keep_next=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if first_indent:
        pf.first_line_indent = Pt(size * 2)
    pf.keep_with_next = keep_next
    if text:
        set_font(p.add_run(text), cn=cn, size=size, bold=bold)
    return p


def h1(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(0)
    pf.keep_with_next = True
    set_font(p.add_run(text), cn=CN_HEI, size=12, bold=True)
    return p


def h2(doc, text):
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(0)
    pf.keep_with_next = True
    set_font(p.add_run(text), cn=CN_HEI, size=10.5, bold=True)
    return p


def caption(doc, text, above=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.line_spacing = 1.0
    pf.space_before = Pt(4) if above else Pt(3)
    pf.space_after = Pt(3) if above else Pt(8)
    pf.keep_with_next = above
    set_font(p.add_run(text), cn=CN_HEI, size=9)
    return p


def _set_cell_margins(table, left=0.19, right=0.19):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, v in (("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(int(v * 567)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def _three_line(table, header_rows=1):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side, sz in (("top", "12"), ("bottom", "12"), ("insideH", "0"), ("insideV", "0"), ("left", "0"), ("right", "0")):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single" if sz != "0" else "none")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)
    # 表头下横线
    for cell in table.rows[header_rows - 1].cells:
        tcPr = cell._tc.get_or_add_tcPr()
        tcb = OxmlElement("w:tcBorders")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "0")
        bottom.set(qn("w:color"), "000000")
        tcb.append(bottom)
        tcPr.append(tcb)


def add_table(doc, header, rows, widths=None, aligns=None, font_size=9, header_rows=1):
    table = doc.add_table(rows=1, cols=len(header))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    _set_cell_margins(table)

    for j, h in enumerate(header):
        cell = table.rows[0].cells[j]
        cell.paragraphs[0].text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = Pt(0)
        pf.space_before = Pt(2)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.0
        set_font(p.add_run(str(h)), cn=CN_BODY, size=font_size, bold=True)
        tcPr = cell._tc.get_or_add_tcPr()
        va = OxmlElement("w:vAlign")
        va.set(qn("w:val"), "center")
        tcPr.append(va)

    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    cs = OxmlElement("w:cantSplit")
    cs.set(qn("w:val"), "true")
    trPr.append(cs)

    for r in rows:
        cells = table.add_row().cells
        trPr = table.rows[-1]._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        trPr.append(cs)
        for j, v in enumerate(r):
            cells[j].text = ""
            p = cells[j].paragraphs[0]
            al = WD_ALIGN_PARAGRAPH.LEFT
            if aligns and j < len(aligns):
                al = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER,
                      "r": WD_ALIGN_PARAGRAPH.RIGHT}[aligns[j]]
            p.alignment = al
            pf = p.paragraph_format
            pf.first_line_indent = Pt(0)
            pf.space_before = Pt(2)
            pf.space_after = Pt(2)
            pf.line_spacing = 1.0
            set_font(p.add_run(str(v)), cn=CN_BODY, size=font_size)
            tcPr = cells[j]._tc.get_or_add_tcPr()
            va = OxmlElement("w:vAlign")
            va.set(qn("w:val"), "center")
            tcPr.append(va)

    if widths:
        total = sum(widths)
        widths = [w * 15.6 / total for w in widths]  # 版心 16cm，留少量余量
        for row in table.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Cm(w)
        table.autofit = False
    _three_line(table)
    return table


def add_figure(doc, path, width_cm=14.5, cap=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(6)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    if cap:
        caption(doc, cap)


def add_page_number_footer(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run()
    set_font(run, cn=CN_BODY, size=9)
    fldChar = OxmlElement("w:fldChar"); fldChar.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar); run._r.append(instr); run._r.append(end)


def clear_footer(section):
    section.footer.is_linked_to_previous = False
    for p in section.footer.paragraphs:
        for r in list(p.runs):
            r._r.getparent().remove(r._r)


def add_toc(doc):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run()
    set_font(run, cn=CN_BODY, size=10.5)
    fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t"); txt.text = "（右键“更新域”生成目录）"
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr, sep, txt, end):
        run._r.append(el)


# ---------------- 文档主体 ----------------
def main():
    raw_px = pd.read_csv(os.path.join(ROOT, "data/raw/xinfadi_citrus_raw.csv"))
    raw_px.columns = ["品种名", "品类", "最低价", "最高价", "平均价", "产地", "规格", "单位", "日期"]
    qual = pd.read_csv(os.path.join(ROOT, "data/interim/quality_checks.csv"))
    audit = json.load(open(os.path.join(ROOT, "data/interim/merge_audit.json"), encoding="utf-8"))
    cand = pd.read_csv(os.path.join(ROOT, "reports/candidates_table.csv"))
    schema = pd.read_csv(os.path.join(ROOT, "data/final/schema_main.csv"))
    summary = json.load(open(os.path.join(ROOT, "data/final/dataset_summary.json"), encoding="utf-8"))

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = LATIN
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), CN_BODY)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for s in (sec,):
        s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Cm(2.5)

    # ===== 封面 =====
    for _ in range(3):
        para(doc, "", first_indent=False)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    set_font(p.add_run("《机器学习实战》项目实践（二）"), cn=CN_HEI, size=18, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    set_font(p.add_run("数据集报告"), cn=CN_HEI, size=18, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(48)
    set_font(p.add_run("——广西柑橘批发价预测的数据构建与探索性分析"), cn=CN_KAI, size=12)

    for line in ["姓    名：蓝海鲜", "学    号：2415070155", "专    业：计算机科学与技术",
                 "学    院：人工智能学院", "完成日期：2026 年 12 月 7 日"]:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.5
        set_font(p.add_run(line), cn=CN_KAI, size=12)

    clear_footer(sec)

    # ===== 目录 =====
    s2 = doc.add_section(WD_SECTION.NEW_PAGE)
    s2.top_margin = s2.bottom_margin = s2.left_margin = s2.right_margin = Cm(2.5)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    set_font(p.add_run("目　　录"), cn=CN_HEI, size=14, bold=True)
    add_toc(doc)
    clear_footer(s2)

    # ===== 正文 =====
    s3 = doc.add_section(WD_SECTION.NEW_PAGE)
    s3.top_margin = s3.bottom_margin = s3.left_margin = s3.right_margin = Cm(2.5)
    pg = OxmlElement("w:pgNumType"); pg.set(qn("w:start"), "1"); s3._sectPr.append(pg)
    add_page_number_footer(s3)

    # ---- 1 引言 ----
    h1(doc, "1　任务回顾与数据概况")
    para(doc, "指南一确定的题目是“广西柑橘批发价预测”，目标是利用公开可采集的多源数据，"
              "构建能够支撑柑橘批发价格预测的样本集，并做初步的建模可行性验证。指南一已明确三条数据线索："
              "价格（被预测量）、产区气象（外生环境）、以及全国农产品批发价格大盘（景气参照）。"
              "本阶段不再改动题目，而是把“数据能不能用、怎么清洗、怎么合、怎么切”这四个问题逐项做实，"
              "并在同一任务下构造多套候选数据集，用统一口径比较后确定后续建模使用的版本。")
    para(doc, "采集工作在 2026 年 12 月 7 日一次性完成，三个数据源合计 20061 条原始记录。"
              "经盘点与清洗，价格部分形成 7896 条“品种组×日期”面板记录，覆盖 12 个柑橘品种组、"
              "1760 个有报价的日期；气象部分覆盖广西 6 个主产市的 1894 个连续日期；"
              "全国批发价格指数仅取得近 90 天数据。最终入选的主数据集包含 1091 条样本、26 个特征，"
              "按时间顺序划分为训练集 615 条、验证集 227 条、测试集 249 条。")

    # ---- 2 数据质量与整合 ----
    h1(doc, "2　数据质量与整合")
    h2(doc, "2.1　原始数据盘点")
    para(doc, "三个数据源的分工不同：价格是唯一的目标量来源，必须逐日、逐品种可得；"
              "气象提供产区环境信息，价值在于解释相邻产季之间的价格差异；"
              "全国批发价格指数刻画整体行情，用于判断某品种的价格变动是自身供需还是大盘带动。"
              "表 1 汇总了三个数据源的实际取得情况。")
    caption(doc, "表 1　三个数据源的记录数量、覆盖范围与关键字段", above=True)
    add_table(doc,
              ["编号", "数据源", "记录数", "覆盖范围", "关键字段", "在本任务中的用途"],
              [["S1", "北京新发地批发市场柑橘类日度价格", "8607", "2022-01-01 至 2026-12-07\n（12 个品种组）",
                "品名、最低价、最高价、平均价、单位、发布日期", "目标变量（批发均价）"],
               ["S2", "广西 6 个主产市历史气象（Open-Meteo）", "11364\n（6 市 × 1894 天）",
                "2021-10-01 至 2026-12-07", "平均/最高/最低气温、降水、湿度、辐射、风速、蒸散",
                "产区环境解释变量"],
               ["S3", "农业农村部重点农产品平台批发价格指数", "90", "2026-09-09 至 2026-12-07",
                "农产品批发价格200指数、粮油指数、菜篮子指数", "全国大盘控制变量"]],
              widths=[1.2, 4.4, 2.2, 3.4, 4.4, 3.0], aligns=["c", "l", "c", "l", "l", "l"], font_size=8.5)
    para(doc, "需要说明的是，指南一原计划从农业农村部平台直接采集广西产地批发价明细。"
              "在本轮复核中，该明细接口（priceQuotationController/pageList）已要求图形验证码校验，"
              "无法通过脚本稳定、合规地取得，其余公开接口也仅返回指数级别的汇总数据。"
              "为保证数据可复现，主价格序列改用新发地市场（全国交易量最大的销地批发市场）的柑橘类日度报价，"
              "产区侧以广西主产市气象补充。这一替换的代价是价格不再等于广西田头价，"
              "但保留了“广西主栽品种 + 广西产区环境”的对应关系，仍能支撑同一预测任务；"
              "该缺口列为后续数据补充的第一优先项。", first_indent=True)

    h2(doc, "2.2　与开题任务需求的对照")
    para(doc, "按开题报告的任务设定，建模需要“逐日的价格序列 + 品种标识 + 可用于解释波动的外生变量”，"
              "并且要求至少三个可独立采集的数据源。逐项核对结果如下：")
    para(doc, "（1）价格序列：沃柑可得 1119 个报价日，跨 5 个产季，日均调价幅度与季节性形态清晰，满足时序建模的基本长度要求；"
              "但报价并非全年连续，6—9 月为明显淡季，需要以“是否有报价”和“距上次报价天数”两个字段显式表达。")
    para(doc, "（2）品种标识：原始 22 种写法归并为 12 个品种组，其中沃柑、砂糖橘、蜜桔、脐橙为广西主栽或主销品种，"
              "构成单品种与多品种两条建模路线的基础。")
    para(doc, "（3）外生变量：气象数据完整无缺日，可直接按日期对齐；全国批发价格指数只覆盖近 90 天，"
              "不能进入长周期模型，只能用于短窗口对照。")
    para(doc, "（4）产地维度：新发地记录的“产地”字段对国产柑橘几乎全部为空（8607 条中仅 24 条进口果填了国别），"
              "无法按产地筛选广西货源，这是本轮最重要的数据缺口，也是后续需要补充广西本地批发市场报价的原因。")

    h2(doc, "2.3　质量检查规则与结果")
    para(doc, "质量检查共设置 39 条规则，覆盖完整性、重复性、格式与单位一致性、取值合理性、"
              "时间范围与口径一致性六类，逐条记录命中数量与处理方式，完整清单见仓库中的 "
              "data/interim/quality_checks.csv。表 2 摘录了影响后续处理的关键规则。")
    caption(doc, "表 2　关键质量检查规则与处理结果", above=True)
    key_rules = ["关键字段非空（品种名）", "辅助字段非空（品类）", "产地字段非空", "整行完全重复",
                 "品种名+日期重复（同品种同日多次报价）", "计量单位可识别（取值：斤）",
                 "价格区间自洽（低≤均价≤高）", "均价异常值（IQR×3 上限 11.38 元/斤）",
                 "品种名写法统一（原始 22 种写法 -> 12 个品种组）", "日期不晚于采集日（2026-12-07）"]
    rows = []
    for rule in key_rules:
        r = qual[qual["检查规则"].str.startswith(rule[:8])].head(1)
        if len(r):
            rows.append([r.iloc[0]["数据源"], r.iloc[0]["检查规则"], int(r.iloc[0]["问题记录数"]),
                         r.iloc[0]["处理方式"]])
    rows.append(["批发价格指数", "覆盖区间（平台仅开放近 90 天）", "—", "仅构建短窗口数据集，不进入全期数据集"])
    add_table(doc, ["数据源", "检查规则", "问题记录数", "处理方式"], rows,
              widths=[2.6, 7.6, 2.2, 6.2], aligns=["c", "l", "c", "l"], font_size=8.5)
    para(doc, "几处需要说明的判断：其一，价格的计量单位全部为“元/斤”，没有混用公斤，"
              "因此只需一次性乘以 2 折算，不需要按记录判断单位；"
              "其二，按 IQR×3 规则有 47 条记录的价格高于 11.38 元/斤，逐条核对后确认集中在"
              "砂糖橘、金桔的上市初期与礼品果规格，区间自洽且连续多日出现，属于真实季节性高价，予以保留；"
              "其三，整行重复 28 条为采集时的分页重复，直接去重；"
              "其四，“品类”字段缺失 9 条，因品种组已能唯一确定品类，用“水果”回填而不剔除记录。")

    h2(doc, "2.4　典型问题的处理与前后对照")
    para(doc, "品种名口径不一致是最影响后续建模的问题。同一品种在原始表中有多种写法，"
              "既有加规格后缀的“赣南脐橙Ф65-Ф95”，也有把两个品种写在一起的“耙耙柑、丑橘”，"
              "还有把商品名与品种名并列的“沃柑(贵妃柑)”。若不归并，同一品种会被拆成多个互不相干的序列。"
              "处理办法是建立“原始写法→品种组”的映射规则，以品种本名为准，规格、产地前缀、"
              "并列写法一律剥离。表 3 展示了四条真实记录的处理前后变化。")
    caption(doc, "表 3　品种名归并与单位折算的处理前后对照（实际记录）", above=True)
    samples = []
    for name in ["沃柑(贵妃柑)", "金秋沙糖桔", "耙耙柑、丑橘", "赣南脐橙Ф65-Ф95"]:
        sub = raw_px[raw_px["品种名"] == name].head(1)
        if len(sub):
            x = sub.iloc[0]
            group = {"沃柑(贵妃柑)": "沃柑", "金秋沙糖桔": "砂糖橘", "耙耙柑、丑橘": "耙耙柑",
                     "赣南脐橙Ф65-Ф95": "脐橙"}[name]
            samples.append([name, x["日期"][:10], f'{x["平均价"]:.2f}', group, f'{x["平均价"] * 2:.2f}'])
    add_table(doc, ["品种名（原始）", "日期", "平均价（元/斤）", "归并后的品种组", "单价（元/公斤）"],
              samples, widths=[5.2, 3.4, 3.4, 3.6, 3.4], aligns=["l", "c", "r", "c", "r"])
    para(doc, "除品种名外，还有三类处理需要留痕。第一类是同一品种组同日出现多条报价，"
              "例如 2023 年 1 月 9 日砂糖橘同时有“砂糖橘”与“金秋沙糖桔”两条记录，"
              "均价分别为 3.4 与 8.5 元/斤，前者为统货、后者为精品小果，差异来自规格而非错误，"
              "处理上取两者中位数并保留“价格区间宽度”字段，把规格差异转成可用的波动信息。"
              "第二类是前向填充的边界：报价断档超过 10 天即不再填充，避免把上一产季的价格拖进新产季。"
              "第三类是滞后特征的起点，每个产季开头的 28 天因缺少 lag28 与 ma30 被剔除，全期共损失约 28 天。")

    h2(doc, "2.5　多源整合与结果核查")
    para(doc, "整合以价格面板为主表，气象与指数均按“日期”左连接，匹配关系为多对一，"
              "并在合并前后核对行数，确认没有因一对多连接而重复生成样本。匹配规则与结果见表 4。")
    caption(doc, "表 4　多源匹配规则与匹配结果", above=True)
    add_table(doc, ["左表", "右表", "匹配键", "匹配关系", "匹配成功", "未匹配"],
              [["价格面板 7896 条", "产区气象 1894 条", "日期", "多对一", "7896", "0"],
               ["价格面板 7896 条", "批发价格指数 90 条", "日期", "多对一", "336", "7560"]],
              widths=[4.6, 4.6, 2.2, 2.6, 2.6, 2.4], aligns=["l", "l", "c", "c", "r", "r"])
    para(doc, "气象未匹配记录为 0，原因是气象覆盖起点（2021-10-01）早于价格起点（2022-01-01），"
              "价格涉及的全部日期都在气象范围内。指数未匹配 7560 条，占价格面板的 95.8%，"
              "并非匹配方法有误，而是平台只开放近 90 天的指数数据；这类“覆盖范围不匹配”无法通过清洗解决，"
              "只能通过调整数据集范围来容纳，因此它直接决定了后文 C4 方案的样本窗口。")
    para(doc, "为验证整合链条没有错位，抽取样本 S01290（2025-01-15，沃柑）回溯到三个数据源的原始记录。"
              "价格侧当天只有一条“沃柑(贵妃柑)”报价，最低 4.0、最高 6.0、均价 5.0 元/斤，"
              "折算后为 10.00 元/公斤，与整合表中的数值一致；气象侧 6 个主产市当天均温 12.0—16.5 ℃、"
              "仅贺州与来宾有 0.2 mm 降水，等权合成后产区均温 14.38 ℃、降水 0.07 mm、"
              "最低温 8.5 ℃，据此判定无霜冻风险；指数侧因该日期早于平台开放窗口而未匹配到记录，"
              "字段为空，这与表 4 的统计一致，也说明全期数据集不能包含指数字段。")

    # ---- 3 EDA ----
    h1(doc, "3　探索性数据分析")
    para(doc, "分析围绕一个实际问题展开：这套数据能不能支撑“按日预测沃柑批发价”，"
              "以及在什么样本范围和特征组合下才成立。据此设计了六个问题，分别从样本分布、"
              "组间差异、时间变化、季节结构、变量关系和数据覆盖六个角度给出答案，见表 5。")
    caption(doc, "表 5　六个分析问题与分析口径", above=True)
    add_table(doc, ["编号", "分析问题", "分析方法"],
              [["Q1", "各品种组的样本量与时间覆盖是否均衡", "分组计数、覆盖天数统计、横向条形图"],
               ["Q2", "不同品种组的价格水平是否存在实质差异", "箱线图、Kruskal-Wallis 检验"],
               ["Q3", "价格随时间如何变化，趋势与波动有多大", "日度序列（按断档分段）、年度中位价"],
               ["Q4", "季节结构如何，各品种的上市窗口是否一致", "月份×品种的样本量与中位价热力图"],
               ["Q5", "产区气象与价格之间是什么关系，是否需要滞后", "Spearman 相关矩阵、0—60 天滞后相关"],
               ["Q6", "数据覆盖是否存在缺口，第三个数据源能用多少", "月度堆叠面积图、日样本数、窗口占比"]],
              widths=[1.4, 8.6, 8.6], aligns=["c", "l", "l"])

    h2(doc, "3.1　样本分布与组间差异")
    para(doc, "Q1 统计各品种组的样本量与覆盖天数。全部 7896 条样本分布在 12 个品种组、"
              "1760 个有报价的日期上。脐橙样本最多（1234 条），沃柑次之（1119 条），"
              "金桔、耙耙柑、爱媛均在 850 条以上；而贡柑只有 41 条、柑橘（通用）只有 24 条。"
              "最大值与最小值相差 51.4 倍，说明品种之间的可用性极不均衡，"
              "直接合并会让样本量小的品种在训练中几乎不起作用。")
    add_figure(doc, os.path.join(ROOT, "figures/q1_品种样本分布.png"), 14.5,
               "图 1　各品种组样本量与覆盖天数")
    para(doc, "Q2 进一步检验价格水平是否真的存在组间差异。按中位价排序，柑橘（通用）17.00、"
              "金桔 14.00、耙耙柑 9.70、砂糖橘与爱媛 8.50、沃柑 7.50、脐橙 6.10、蜜桔 5.10、芦柑 4.30 元/公斤，"
              "最高与最低相差 4.0 倍。Kruskal-Wallis 检验的 H 统计量为 4874.8（p 值远小于 0.001），"
              "组间差异显著。这意味着把不同品种混在一条序列里，价格跳变主要来自“品种切换”而不是市场变化，"
              "必须用品种哑变量或按品种分组建模来吸收。")
    add_figure(doc, os.path.join(ROOT, "figures/q2_品种价格差异.png"), 14.5,
               "图 2　各品种组批发均价分布")

    h2(doc, "3.2　时间变化与季节结构")
    para(doc, "Q3 观察价格的长期走势。沃柑的年度中位价从 2022、2023 年的 9.00 元/公斤，"
              "降至 2024 年 7.30、2025 年 7.50，2026 年为 6.40 元/公斤，五年累计下降约 29%；"
              "年内最高与最低价之比平均为 1.90 倍。图 3 按报价断档分段绘制，"
              "可以看到每个产季内部价格先高后低、季末快速回落的形态相当稳定，"
              "而产季之间的连接处则出现明显跳空。")
    add_figure(doc, os.path.join(ROOT, "figures/q3_价格时间走势.png"), 15.2,
               "图 3　主要柑橘品种批发均价走势（淡季断档不连线）")
    para(doc, "Q4 把价格放到月份维度。11 月至次年 4 月集中了 72.4% 的样本，6—9 月合计只占 13.0%。"
              "沃柑的月均价在 11 月达到峰值 10.50 元/公斤，在 8 月降到谷值 6.40 元/公斤，峰谷比 1.64 倍；"
              "砂糖橘、耙耙柑的峰值更靠前，蜜桔的旺季则集中在 9—11 月。"
              "各品种上市窗口错位，是决定“按品种分别建模”还是“合并建模”的关键证据。")
    add_figure(doc, os.path.join(ROOT, "figures/q4_季节结构.png"), 15.2,
               "图 4　各品种各月的报价条数与批发均价")

    h2(doc, "3.3　变量关系与数据覆盖")
    para(doc, "Q5 检验气象与价格的关系。同期看，沃柑价格与产区均温的 Spearman 相关系数为 −0.27，"
              "与产区降水为 −0.20，与 7 日价格变化率为 0.27；把气象前移 0—60 天后，"
              "相关系数的绝对值始终在 0.3 附近，没有出现随滞后天数推移而显著上升的形态（图 5b）。"
              "这说明气象与价格之间的原始相关被季节趋势掩盖：冬季气温低、价格高，二者同时受季节驱动，"
              "因此气象变量只有与季节、滞后价格组合，才可能提供增量信息，单独使用价值有限。")
    add_figure(doc, os.path.join(ROOT, "figures/q5_气象关系.png"), 15.2,
               "图 5　沃柑价格与产区气象的相关性及滞后关系")
    para(doc, "Q6 检查覆盖缺口。60 个月全部有报价，但月度样本量随季节起伏："
              "11 月至次年 4 月中位数为 192 条，6—9 月仅 46 条，相差 4.2 倍；"
              "单日样本数中位数为 4 条、最多 10 条。最关键的缺口来自第三个数据源——"
              "批发价格指数只覆盖 2026-09-09 之后的 90 天，仅占全部有报价日期的 5.1%，"
              "也就是说它无法覆盖 95% 的样本。")
    add_figure(doc, os.path.join(ROOT, "figures/q6_覆盖缺口.png"), 15.5,
               "图 6　月度样本量、品种构成与第三数据源覆盖窗口")

    h2(doc, "3.4　分析发现对候选数据集设计的影响")
    para(doc, "上述六个问题中，有四项直接改变了对数据集的设计判断，汇总于表 6。"
              "其中两项具有决定性：季节结构决定了样本范围，覆盖缺口决定了第三个数据源的去留。")
    caption(doc, "表 6　EDA 发现与候选数据集设计的对应关系", above=True)
    add_table(doc, ["发现", "证据", "对候选数据集设计的影响"],
              [["价格水平在品种间差异显著（相差 4 倍，检验 p<0.001）",
                "图 2、Q2 检验结果",
                "要么只用单品种（消除品种效应），要么在合并样本中加入品种哑变量，两条路线都要做成候选方案"],
               ["上市窗口集中于 11 月—次年 4 月，淡季样本仅占 13.0%",
                "图 4、Q4 统计",
                "需要一套“仅上市季”的样本方案，检验剔除淡季稀疏样本后模型是否更稳"],
               ["气象与价格同期相关仅 −0.27，且滞后 0—60 天无改善",
                "图 5",
                "气象必须以累积量、霜冻日数等衍生形式进入，并与滞后价格同时使用；需设置“仅价格”与“价格+气象”两套对照"],
               ["第三数据源仅覆盖 90 天（占 5.1%）",
                "图 6b、表 4",
                "指数不能进入全期数据集，只能单独构建一套近 90 天的短窗口方案，用于判断大盘信息的边际价值"]],
              widths=[6.6, 4.6, 9.4], aligns=["l", "l", "l"], font_size=8.5)

    # ---- 4 候选 ----
    h1(doc, "4　候选数据集的构建与比较")
    para(doc, "六套方案围绕同一预测任务（预测当日批发均价）构造，差异体现在三个方面："
              "样本范围（单品种/多品种/上市季/近 90 天）、输入信息（仅价格历史/加气象/加大盘指数）、"
              "以及目标定义（连续价格/急跌预警）。特征工程口径统一：只使用当日及以前的信息，"
              "滞后价格取 1、7、14、28 天，滑动统计取 7 日与 30 日均值与标准差，"
              "气象取当日值、7 日与 30 日累积值及 90 日积温。")
    caption(doc, "表 7　六套候选数据集的比较", above=True)
    crow = []
    short = {"C1": "C1 沃柑·全期·价格", "C2": "C2 多品种·全期·价格", "C3": "C3 沃柑·全期·价格气象",
             "C4": "C4 多品种·90天·价格气象指数", "C5": "C5 沃柑·上市季·价格气象",
             "C6": "C6 沃柑·全期·急跌预警"}
    for _, x in cand.iterrows():
        key = x["方案"][:2]
        crow.append([short.get(key, x["方案"]), int(x["样本数"]), int(x["特征数"]),
                     f'{x["目标均值"]:.2f}', f'{x["目标标准差"]:.2f}',
                     f'{x["覆盖起点"]} 至 {x["覆盖终点"]}',
                     str(x["覆盖品种数"]), x["目标类别比例"] if key == "C6" else "—",
                     x["说明"]])
    add_table(doc, ["方案", "样本数", "特征数", "目标均值", "目标标准差", "覆盖区间", "品种数", "正类比例", "调整内容"],
              crow, widths=[3.6, 1.3, 1.2, 1.4, 1.5, 3.6, 1.2, 1.5, 6.0],
              aligns=["l", "r", "r", "r", "r", "c", "c", "c", "l"], font_size=7.5)
    para(doc, "从表 7 可以读出三点：其一，样本量最大的是 C2（7603 条），"
              "但它的目标标准差（3.84）明显大于单品种方案（1.82），差异主要来自品种间的价格水平差，"
              "而不是时间波动；其二，C3 与 C1 样本完全一致，两者的差别只在是否加入气象特征，"
              "构成一对干净的对照；其三，C4 只有 265 条样本、6 个品种，虽然特征最多（36 个），"
              "但样本量不足以支撑稳定估计，只能用于判断指数信息的边际价值。"
              "C5 剔除了淡季样本后剩 667 条，目标均值略升、标准差略降，说明淡季样本确实带来了额外噪声。"
              "C6 更换目标定义后正类比例为 17%，是不平衡但可用的分类任务。")

    # ---- 5 最终数据集 ----
    h1(doc, "5　最终数据集与使用说明")
    h2(doc, "5.1　选择结果与理由")
    para(doc, "确定 C3（沃柑·全期·价格+气象）为主数据集，用于回答“明天/下周沃柑批发价是多少”；"
              "保留 C2（多品种）为辅助数据集，用于回答“在品种间可迁移的价格形成机制是什么”。"
              "选择 C3 的理由有三条。第一，单品种消除了图 2 所示的品种效应，"
              "目标序列的波动来自同一品种的供需与季节，模型学到的东西更集中；"
              "第二，它保留了完整的 5 个产季，样本量（1091 条）足以支撑时间序列划分与滞后特征；"
              "第三，它在价格历史之外补充了气象与霜冻、积温等衍生变量，"
              "为检验“产区环境是否有增量信息”留出了空间——这正是指南一提出的外生变量假设，需要在本阶段的数据准备中留好接口。")
    para(doc, "没有选择 C4 作为主数据集，是因为 265 条样本、6 个品种的结构既不够长也不够纯，"
              "指数信息的作用只能在它的窗口内讨论；没有选择 C5，是因为剔除淡季虽然降低了噪声，"
              "却使模型无法应对 6—9 月的真实预测需求，淡季样本更适合通过“是否有报价”“距上次报价天数”两个特征显式处理。")

    h2(doc, "5.2　保存形式与文件内容")
    para(doc, "数据集以 CSV（UTF-8 带 BOM，兼容 Excel 与 pandas）保存，"
              "考虑到后续建模脚本可能反复读取，同时保留了中间层与候选层的全部文件，便于复现任一步骤。"
              "最终目录的文件构成见表 8。")
    caption(doc, "表 8　最终数据集的文件构成", above=True)
    add_table(doc, ["文件", "内容", "用途"],
              [["data/final/citrus_price_main.csv", "主数据集，1091 条样本 × 32 列（含标识、标记与划分）", "后续建模直接读取"],
               ["data/final/citrus_price_multi_variety.csv", "辅助数据集，7603 条样本、12 个品种", "品种效应与迁移性分析"],
               ["data/final/schema_main.csv", "主数据集字段说明（字段、含义、单位、来源）", "字段口径核对"],
               ["data/final/split_main.csv", "样本ID、日期、品种组、目标值、划分标签", "划分可追溯、可复现"],
               ["data/final/dataset_summary.json", "样本数、日期范围、各组样本量与目标均值", "记录划分结果"],
               ["data/interim/merged_dataset.csv", "整合后的全量面板（7896 条），含原始报价与气象、指数", "回溯原始记录"]],
              widths=[6.6, 8.0, 6.0], aligns=["l", "l", "l"], font_size=8.5)

    h2(doc, "5.3　字段说明")
    para(doc, "主数据集共 32 列，其中 26 列作为特征、1 列为目标，其余 5 列为标识、报价标记与划分标签。"
              "表 9 列出核心字段，完整字段说明见 schema_main.csv。")
    caption(doc, "表 9　主数据集核心字段说明", above=True)
    pick = ["样本ID", "日期", "品种组", "均价_公斤", "lag1", "lag7", "lag28", "ma7", "ma30",
            "sd30", "趋势_7v30", "距上次报价天数", "产区均温", "产区降水", "产区霜冻风险",
            "产区均温_30d", "积温_生长期", "划分"]
    srows = []
    for k in pick:
        r = schema[schema["字段"] == k].head(1)
        if len(r):
            srows.append([r.iloc[0]["字段"], r.iloc[0]["含义"], r.iloc[0]["单位/取值"], r.iloc[0]["来源"]])
    add_table(doc, ["字段", "含义", "单位/取值", "来源"], srows,
              widths=[3.4, 8.4, 4.2, 4.4], aligns=["l", "l", "c", "l"], font_size=8)

    h2(doc, "5.4　数据划分与各组样本量")
    para(doc, "价格具有明显的时间趋势与季节性，随机划分会让同一产季的信息同时进入训练与测试，"
              "造成乐观偏差。因此按时间顺序切分：2022-01-29 至 2024-12-31 为训练集，"
              "2025 全年为验证集，2026 年为测试集，三段的日期范围互不重叠。各组样本量见表 10。")
    caption(doc, "表 10　主数据集的时间划分与样本量", above=True)
    m = summary["主数据集"]
    add_table(doc, ["划分", "日期范围", "样本数", "占比", "目标均值（元/公斤）"],
              [["训练集", "至".join(m["分组日期范围"]["train"]), str(m["分组样本数"]["train"]),
                f'{m["分组样本数"]["train"] / m["样本数"]:.1%}', f'{m["分组目标均值"]["train"]:.2f}'],
               ["验证集", "至".join(m["分组日期范围"]["val"]), str(m["分组样本数"]["val"]),
                f'{m["分组样本数"]["val"] / m["样本数"]:.1%}', f'{m["分组目标均值"]["val"]:.2f}'],
               ["测试集", "至".join(m["分组日期范围"]["test"]), str(m["分组样本数"]["test"]),
                f'{m["分组样本数"]["test"] / m["样本数"]:.1%}', f'{m["分组目标均值"]["test"]:.2f}'],
               ["合计", "至".join(m["日期范围"]), str(m["样本数"]), "100.0%", f'{m["目标"]["均值"]:.2f}']],
              widths=[2.6, 6.4, 2.6, 2.4, 4.6], aligns=["c", "lc"[1], "r", "r", "r"])
    para(doc, "三组的目标均值依次为 8.32、7.65、6.11 元/公斤，呈逐年下行的趋势，"
              "与图 3 的年度中位价变化一致。这也提醒后续建模：测试集整体价格水平低于训练集，"
              "绝对误差指标（如 MAE）会被系统性低估，评估时应同时报告相对误差与基线对比。")

    h2(doc, "5.5　运行与读取说明")
    para(doc, "环境依赖见 requirements.txt（pandas、numpy、requests、matplotlib、scipy、tabulate），"
              "Python 3.10 及以上版本。按采集、检查、整合、分析、候选、定稿的顺序执行七个脚本即可完整复现，"
              "采集脚本按记录 id 去重、可重复运行，清洗与分析脚本只依赖上游的中间文件。"
              "读取主数据集只需一行：“pd.read_csv('data/final/citrus_price_main.csv', parse_dates=['日期'])”，"
              "用“划分”列切片即可得到三组样本；特征列可用“去掉 样本ID、日期、品种组、均价_公斤、划分、是否有报价”的方式取到。"
              "仓库根目录的 README.md 给出了完整命令序列与文件清单。代码与数据已上传至 GitHub："
              "https://github.com/manmanya526/ml-citrus-price 。")

    # ---- 6 结论 ----
    h1(doc, "6　结论与后续工作")
    para(doc, "本轮工作把“能不能建模”的问题拆成了可检验的若干步。数据层面，三条数据线索中两条可用、"
              "一条受限：价格序列长度足够但非全年连续，气象完整且可对齐，指数只有 90 天。"
              "清洗层面，主要工作量集中在品种名归并、单位折算与重复报价聚合，"
              "这些处理不改变价格的量级，却决定了同一品种能否形成连续序列。"
              "整合层面，一对多的左连接没有重复生成样本，气象匹配率 100%，指数匹配率仅 4.2%，"
              "这一差距不是匹配方法的问题，而是数据可得性的边界。")
    para(doc, "探索性分析给出四条对建模直接有用的结论：品种间价格差异显著，必须单品种建模或引入品种哑变量；"
              "上市窗口集中在 11 月至次年 4 月，淡季样本稀疏但不应剔除，宜用覆盖类特征表达；"
              "气象与价格的原始相关较弱且滞后结构不明显，需以累积与极端事件形式进入；"
              "大盘指数只覆盖 5.1% 的样本，无法承担全期控制变量的角色。"
              "据此确定的主数据集为单品种、全期、价格加气象的 1091 条样本，按时间划分为 615/227/249。")
    para(doc, "仍有三处不足需要在指南三之前解决。第一，缺少广西产地批发价明细，"
              "当前价格来自销地市场，若后续能取得产地价，应作为新的候选方案纳入比较；"
              "第二，气象按 6 市等权合成，未按各市柑橘产量加权，产量数据可从广西统计年鉴补采；"
              "第三，每个产季开头的 28 天因滞后特征不足被剔除，若改用“上一产季末价格 + 断档天数”的滞后定义，"
              "可把这部分样本找回，代价是滞后特征的含义不再严格对应日历天。")

    # ---- 参考文献 ----
    h1(doc, "参考文献")
    refs = [
        "[1] 北京新发地农产品批发市场. 价格行情[EB/OL]. [2026-12-07]. http://www.xinfadi.com.cn/.",
        "[2] Open-Meteo. Historical Weather API[EB/OL]. [2026-12-07]. https://open-meteo.com/en/docs/historical-weather-api.",
        "[3] 农业农村部. 重点农产品市场信息平台[EB/OL]. [2026-12-07]. https://pfsc.agri.cn/.",
        "[4] 国家市场监督管理总局, 国家标准化管理委员会. 学术论文编写规则: GB/T 7713.2—2022[S]. 北京: 中国标准出版社, 2022.",
    ]
    for r in refs:
        p = para(doc, r, size=9, first_indent=False, line=1.5)
        p.paragraph_format.left_indent = Pt(0)

    # ---- 附录 ----
    doc.add_page_break()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    set_font(p.add_run("附录 A　代码仓库与文件清单"), cn=CN_HEI, size=12, bold=True)
    para(doc, "代码仓库地址：https://github.com/manmanya526/ml-citrus-price ，仓库根目录即项目根目录。"
              "该目录采用“采集—检查—整合—分析—候选—定稿”的流水线组织，"
              "每个脚本可独立运行，输出固定落到 data/ 与 reports/ 下。表 A.1 列出脚本与产物的对应关系。")
    caption(doc, "表 A.1　脚本与产物的对应关系", above=True)
    add_table(doc, ["脚本", "输入", "输出"],
              [["src/collect_xinfadi.py", "新发地价格接口", "data/raw/xinfadi_citrus_raw.csv（8607 条）"],
               ["src/collect_weather.py", "Open-Meteo 历史气象接口", "data/raw/weather_raw.csv（11364 条）"],
               ["src/collect_index.py", "农业农村部平台指数接口", "data/raw/agri_index_raw.csv（90 条）"],
               ["src/quality_check.py", "三个原始 CSV", "quality_checks.csv、quality_before_after.md"],
               ["src/merge_data.py", "原始 CSV", "merged_dataset.csv、merge_audit.json"],
               ["src/eda.py", "merged_dataset.csv", "figures/q1—q6.png、eda_findings.md"],
               ["src/build_candidates.py", "merged_dataset.csv", "data/processed/C1—C6.csv、candidates_table.md"],
               ["src/finalize_dataset.py", "C3、C2", "data/final/*、sample_trace.md"]],
              widths=[5.6, 4.6, 10.4], aligns=["l", "l", "l"], font_size=8.5)

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
