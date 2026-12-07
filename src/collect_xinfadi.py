"""数据源一：北京新发地农产品批发市场每日价格（柑橘类品种）

接口：POST http://www.xinfadi.com.cn/getPriceData.html
参数：limit / current / prodName（品名模糊匹配）
返回：JSON，list 内每条为 某品种某日的 最低价/最高价/平均价（元/斤）

用法：python src/collect_xinfadi.py
输出：data/raw/xinfadi_citrus_raw.csv
"""
import os
import time
import csv
import requests

BASE = "http://www.xinfadi.com.cn/getPriceData.html"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "xinfadi_citrus_raw.csv")

# 柑橘类候选品名：既包含宽泛写法，也包含各地习称，采集后在清洗阶段归并
VARIETY_NAMES = [
    "沃柑", "砂糖橘", "沙糖桔", "蜜桔", "脐橙", "耙耙柑", "爱媛", "贡柑",
    "冰糖橙", "芦柑", "丑橘", "金桔", "柑橘", "椪柑", "不知火", "春见",
    "红美人", "茂谷柑", "南丰蜜桔", "温州蜜柑", "温柑",
]
FIELDS = ["品种名", "品类", "最低价", "最高价", "平均价", "产地", "规格", "单位", "发布日期"]


def fetch(name, limit=2000):
    payload = {"limit": limit, "current": 1, "prodName": name}
    for attempt in range(3):
        try:
            r = requests.post(BASE, data=payload, headers=HEADERS, timeout=30)
            r.raise_for_status()
            return r.json().get("list", [])
        except Exception as exc:  # 网络抖动重试
            print(f"  [warn] {name} 第{attempt + 1}次请求失败: {exc}")
            time.sleep(2)
    return []


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    rows, seen = [], set()
    for name in VARIETY_NAMES:
        items = fetch(name)
        kept = 0
        for it in items:
            key = it["id"]
            if key in seen:
                continue
            seen.add(key)
            rows.append([
                it.get("prodName", ""), it.get("prodCat", ""),
                it.get("lowPrice", ""), it.get("highPrice", ""), it.get("avgPrice", ""),
                it.get("place", ""), it.get("specInfo", ""), it.get("unitInfo", ""),
                it.get("pubDate", ""),
            ])
            kept += 1
        print(f"{name:<6} 抓取 {len(items):>5} 条，新增 {kept:>5} 条")
        time.sleep(1)

    rows.sort(key=lambda r: (r[0], r[-1]))
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    print(f"合计 {len(rows)} 条 -> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
