"""数据源二：广西柑橘主产市历史气象（Open-Meteo 历史气象接口）

接口：https://archive-api.open-meteo.com/v1/archive
参数：latitude/longitude + start_date/end_date + daily 变量列表
说明：选取广西柑橘主产 6 市，按市级日值采集，后续按产量权重合成产区气象指数。

用法：python src/collect_weather.py
输出：data/raw/weather_raw.csv
"""
import os
import time
import csv
import requests

BASE = "https://archive-api.open-meteo.com/v1/archive"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "weather_raw.csv")

START, END = "2021-10-01", "2026-12-07"

# 城市：柑橘主产区（桂林/南宁/柳州/梧州/贺州/来宾）
CITIES = [
    ("南宁", 22.817, 108.366),
    ("柳州", 24.326, 109.428),
    ("桂林", 25.274, 110.290),
    ("梧州", 23.477, 111.279),
    ("贺州", 24.404, 111.567),
    ("来宾", 23.752, 109.221),
]

DAILY_VARS = [
    "temperature_2m_mean", "temperature_2m_max", "temperature_2m_min",
    "precipitation_sum", "relative_humidity_2m_mean",
    "shortwave_radiation_sum", "wind_speed_10m_max", "et0_fao_evapotranspiration",
]
FIELDS = ["城市", "日期"] + DAILY_VARS


def fetch(city, lat, lon):
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": START, "end_date": END,
        "daily": ",".join(DAILY_VARS),
        "timezone": "Asia/Shanghai",
    }
    for attempt in range(3):
        try:
            r = requests.get(BASE, params=params, timeout=60)
            r.raise_for_status()
            return r.json().get("daily", {})
        except Exception as exc:
            print(f"  [warn] {city} 第{attempt + 1}次失败: {exc}")
            time.sleep(3)
    return {}


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    rows = []
    for city, lat, lon in CITIES:
        daily = fetch(city, lat, lon)
        dates = daily.get("time", [])
        for i, d in enumerate(dates):
            rows.append([city, d] + [daily[v][i] for v in DAILY_VARS])
        print(f"{city}: {len(dates)} 天")
        time.sleep(1)

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    print(f"合计 {len(rows)} 条 -> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
