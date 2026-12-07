"""数据源三：农业农村部重点农产品市场信息平台 农产品批发价格指数（日度）

接口：POST https://pfsc.agri.cn/price_portal/pi-info-day/getPortalPiInfoDay
返回：农产品批发价格200指数(agriculture)、粮油产品指数(grainAndOil)、
      "菜篮子"产品指数(vegetableBasket)，按日倒序，平台开放近 90 天。

用法：python src/collect_index.py
输出：data/raw/agri_index_raw.csv
"""
import os
import csv
import requests

BASE = "https://pfsc.agri.cn/price_portal/pi-info-day/getPortalPiInfoDay"
HEADERS = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "agri_index_raw.csv")


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    r = requests.post(BASE, json={}, headers=HEADERS, timeout=30)
    r.raise_for_status()
    content = r.json().get("content", [])
    rows = [[c["publishDate"], c.get("agriculture"), c.get("grainAndOil"), c.get("vegetableBasket")]
            for c in content]
    rows.sort(key=lambda x: x[0])

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["日期", "农产品批发价格200指数", "粮油产品批发价格指数", "菜篮子产品批发价格指数"])
        w.writerows(rows)
    print(f"合计 {len(rows)} 条，日期 {rows[0][0]} ~ {rows[-1][0]} -> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
