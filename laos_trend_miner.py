import csv
from datetime import datetime
import json
import os
import random
import time
import urllib.parse
import requests

# 1. คำตั้งต้นหลัก (Core Seeds)
CORE_SEEDS = [
    # การเงิน / โอน / เติมเงิน
    "ອັດຕາແລກປ່ຽນ",
    "ໂອນເງິນ",
    "ເຕີມເງິນ",
    "เรทเงินกีบ",
    "โอนเงินไปลาว",
    # ขนส่ง / สั่งของข้ามแดน
    "ຝາກເຄື່ອງ",
    "ຂົນສົ່ງ",
    "เช็คพัสดุ",
    "สั่งของจากไทย",
    # งาน / รายได้ / ไอที
    "ຊອກວຽກ",
    "ຫາເງິນ",
    "ວິທີ",
    "หางานลาว",
    "วิธีสมัคร",
    # หาคู่ / ความสัมพันธ์
    "ຫາຄູ່",
    "ຫາແຟນ",
    "ແອັບຫາຄູ່",
    "หาคู่ ลาว",
    "หาแฟน ลาว",
    "สาวลาว",
    # บันเทิง / หวย / กีฬา
    "ຫວຍລາວ",
    "ເບິ່ງໜັງ",
    "ຂ່າວ",
    "หวยลาว",
    "ดูบอล",
    # เจาะเทรนด์โซเชียลทางอ้อม (ไม่ผิดกฎแพลตฟอร์ม)
    "tiktok ລາວ",
    "tiktok ลาว",
    "กลุ่ม ลาว",
    "pantip ลาว",
]

# คำขยายกิ่งอัตโนมัติ (Deep Modifiers) เพื่อขุดคำค้นหาเชิงลึก
MODIFIERS_LO = ["", " 2026", " ວິທີ", " ແອັບ", " ລາຄາ", " ຟຣີ", " ຢູ່ໃສ"]
MODIFIERS_TH = ["", " 2026", " ยังไง", " ที่ไหน", " แอป", " ราคา", " ฟรี"]

# รายชื่อเบราว์เซอร์สำหรับสุ่มพรางตัว (User-Agent Rotation)
USER_AGENTS = [
    (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)"
        " AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148"
        " Safari/604.1"
    ),
    (
        "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/129.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15"
        " (KHTML, like Gecko) Version/17.6 Safari/605.1.15"
    ),
]


def get_random_headers(lang="lo-LA,lo;q=0.9,th;q=0.8"):
  return {
      "User-Agent": random.choice(USER_AGENTS),
      "Accept-Language": lang,
      "Accept": "application/json, text/plain, */*",
  }


def fetch_google_suggest_deep(session, query, gl="la", hl="lo"):
  """ดึงคำค้นหาพร้อมระบบป้องกันการโดนบล็อกและ Retry อัตโนมัติ"""
  encoded_kw = urllib.parse.quote(query)
  url = f"http://suggestqueries.google.com/complete/search?client=firefox&gl={gl}&hl={hl}&q={encoded_kw}"

  for attempt in range(2):
    try:
      res = session.get(url, headers=get_random_headers(), timeout=10)
      if res.status_code == 200:
        data = json.loads(res.text)
        return data[1]
      elif res.status_code == 429:
        print(f"⚠️ ตรวจพบการจำกัดความเร็ว พัก 15 วินาที... ({query})")
        time.sleep(15)
    except Exception:
      time.sleep(2)
  return []


def fetch_youtube_deep(session, query):
  """ดึงวิดีโอยอดนิยมบน YouTube สูงสุด 8 อันดับต่อคำค้นหา"""
  encoded_q = urllib.parse.quote(query)
  url = f"https://www.youtube.com/results?search_query={encoded_q}&sp=CAM%253D"
  titles = []
  try:
    res = session.get(url, headers=get_random_headers(), timeout=12)
    start = res.text.find("var ytInitialData = ") + len("var ytInitialData = ")
    end = res.text.find(";</script>", start)
    if start > 20 and end > start:
      raw_json = json.loads(res.text[start:end])
      contents = raw_json["contents"]["twoColumnSearchResultsRenderer"][
          "primaryContents"
      ]["sectionListRenderer"]["contents"][0]["itemSectionRenderer"]["contents"]
      for item in contents:
        if "videoRenderer" in item:
          title = item["videoRenderer"]["title"]["runs"][0]["text"]
          views = (
              item["videoRenderer"]
              .get("viewCountText", {})
              .get("simpleText", "N/A")
          )
          titles.append((title, views))
          if len(titles) >= 8:
            break
  except Exception:
    pass
  return titles


def classify_topic(topic, seed):
  """จัดหมวดหมู่คำค้นหาอย่างละเอียด"""
  text = (topic + " " + seed).lower()
  if any(
      k in text
      for k in [
          "ເງິນ",
          "เงิน",
          "เรท",
          "ແລກປ່ຽນ",
          "bcel",
          "ldb",
          "st bank",
          "paypal",
          "ເຕີມເກມ",
          "unitel",
          "m money",
      ]
  ):
    return "การเงิน / โอน / เติมเงิน"
  elif any(
      k in text
      for k in [
          "ຫວຍ",
          "หวย",
          "ບານ",
          "บอล",
          "ເພງ",
          "เพลง",
          "ເສບສົດ",
          "ຂ່າວ",
          "ເບິ່ງໜັງ",
          "live",
          "mv",
          "tiktok",
      ]
  ):
    return "บันเทิง / หวย / โซเชียล"
  elif any(
      k in text
      for k in [
          "ເນັດ",
          "เน็ต",
          "ຕັ້ງ",
          "สมัคร",
          "gmail",
          "email",
          "1688",
          "pdf",
          "vk",
          "play store",
          "ແອັບ",
      ]
  ):
    return "ตั้งค่าเน็ต / ไอที"
  elif any(
      k in text
      for k in [
          "ຂົນສົ່ງ",
          "พัสดุ",
          "สั่งของ",
          "ຝາກເຄື່ອງ",
          "anousith",
          "flash",
          "j&t",
          "spx",
          "kex",
          "ไปรษณีย์",
      ]
  ):
    return "ขนส่ง / สั่งของข้ามแดน"
  elif any(
      k in text
      for k in ["ຄູ່", "ແຟນ", "คู่", "แฟน", "ໂສດ", "โสด", "ສາວລາວ", "สาวลาว"]
  ):
    return "หาคู่ / ความสัมพันธ์"
  else:
    return "หางาน / หารายได้"


def load_existing_data(filename):
  """โหลดฐานข้อมูลเดิมขึ้นมาเพื่อทำ Incremental Insert (ไม่ทับของเก่า)"""
  existing = {}
  if os.path.exists(filename):
    with open(filename, mode="r", encoding="utf-8-sig") as f:
      reader = csv.DictReader(f)
      for row in reader:
        topic = row.get("discovered_topic", "").strip()
        if topic:
          existing[topic] = row
  return existing


def build_dashboard_html(all_records, timestamp, new_count):
  """สร้างหน้าเว็บกราฟจากฐานข้อมูลสะสมทั้งหมด"""
  categories = {
      "การเงิน / โอน / เติมเงิน": 0,
      "บันเทิง / หวย / โซเชียล": 0,
      "ตั้งค่าเน็ต / ไอที": 0,
      "ขนส่ง / สั่งของข้ามแดน": 0,
      "หาคู่ / ความสัมพันธ์": 0,
      "หางาน / หารายได้": 0,
  }

  sorted_items = list(all_records.values())
  # เรียงเอาข้อมูลใหม่ล่าสุดขึ้นก่อน
  sorted_items.reverse()

  for item in sorted_items:
    cat = classify_topic(item["discovered_topic"], item["seed_keyword"])
    item["category"] = cat
    categories[cat] += 1

  labels_json = json.dumps(list(categories.keys()), ensure_ascii=False)
  values_json = json.dumps(list(categories.values()))
  total_unique = len(sorted_items)

  table_rows = ""
  for idx, item in enumerate(sorted_items[:500], 1):  # แสดงสูงสุด 500 รายการล่าสุดบนหน้าเว็บ
    table_rows += f"""
        <tr>
            <td>{idx}</td>
            <td><span class="badge">{item['category']}</span></td>
            <td>{item['discovered_topic']}</td>
            <td>{item.get('discovered_date', '-')}</td>
            <td>{item['metric']}</td>
        </tr>"""

  html = f"""<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Laos-Thai Deep Trend Analytics</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 16px; }}
        .container {{ max-width: 960px; margin: 0 auto; }}
        .header {{ text-align: center; padding: 16px 0; }}
        .header h2 {{ margin: 0 0 8px 0; color: #38bdf8; }}
        .header p {{ margin: 0; color: #94a3b8; font-size: 14px; }}
        .pill {{ display: inline-block; background: #0284c7; color: #fff; padding: 2px 10px; border-radius: 99px; font-size: 12px; margin-top: 6px; }}
        .grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; margin-top: 16px; }}
        @media (min-width: 768px) {{ .grid {{ grid-template-columns: 1.4fr 1fr; }} }}
        .card {{ background: #1e293b; border-radius: 12px; padding: 16px; box-shadow: 0 4px 6px rgba(0,0,0,0.2); }}
        .card h3 {{ margin: 0 0 12px 0; font-size: 16px; color: #e2e8f0; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13px; }}
        th, td {{ padding: 10px 8px; text-align: left; border-bottom: 1px solid #334155; }}
        th {{ color: #38bdf8; position: sticky; top: 0; background: #1e293b; }}
        .badge {{ background: #334155; color: #f8fafc; padding: 4px 8px; border-radius: 6px; font-size: 11px; white-space: nowrap; }}
        .table-wrap {{ overflow-x: auto; max-height: 500px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>📊 วิเคราะห์ความสนใจคนลาว-ไทย (Deep Mining)</h2>
            <p>อัปเดตล่าสุด: {timestamp} | ฐานข้อมูลสะสมทั้งหมด {total_unique} รายการ</p>
            <span class="pill">+ เพิ่มข้อมูลใหม่รอบนี้ {new_count} รายการ</span>
        </div>

        <div class="grid">
            <div class="card">
                <h3>จำนวนหัวข้อสะสมแยกตามหมวดหมู่</h3>
                <canvas id="barChart"></canvas>
            </div>
            <div class="card">
                <h3>สัดส่วนเปอร์เซ็นต์ (%)</h3>
                <canvas id="pieChart"></canvas>
            </div>
        </div>

        <div class="card" style="margin-top: 16px;">
            <h3>รายการคำค้นหาเชิงลึก (แสดง 500 รายการล่าสุด)</h3>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr><th>#</th><th>หมวดหมู่</th><th>หัวข้อที่คนค้นหา / ดูจริง</th><th>วันที่พบ</th><th>สถานะ / ยอดวิว</th></tr>
                    </thead>
                    <tbody>{table_rows}</tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        const labels = {labels_json};
        const dataValues = {values_json};
        const colors = ['#38bdf8', '#818cf8', '#34d399', '#fbbf24', '#f472b6', '#a78bfa'];

        new Chart(document.getElementById('barChart'), {{
            type: 'bar',
            data: {{
                labels: labels,
                datasets: [{{ data: dataValues, backgroundColor: colors, borderRadius: 6 }}]
            }},
            options: {{
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    y: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ color: '#334155' }} }},
                    x: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ display: false }} }}
                }}
            }}
        }});

        new Chart(document.getElementById('pieChart'), {{
            type: 'doughnut',
            data: {{
                labels: labels,
                datasets: [{{ data: dataValues, backgroundColor: colors, borderWidth: 0 }}]
            }},
            options: {{
                plugins: {{ legend: {{ position: 'bottom', labels: {{ color: '#cbd5e1', boxWidth: 12 }} }} }}
            }}
        }});
    </script>
</body>
</html>"""

  with open("index.html", "w", encoding="utf-8") as f:
    f.write(html)


def main():
  now = datetime.now()
  timestamp = now.strftime("%Y-%m-%d %H:%M")
  today_str = now.strftime("%Y-%m-%d")
  csv_filename = "laos_market_insights.csv"

  # 1. โหลดข้อมูลเก่าขึ้นมาก่อน
  all_records = load_existing_data(csv_filename)
  initial_count = len(all_records)
  print(f"[{timestamp}] โหลดฐานข้อมูลเดิม: {initial_count} รายการ")

  session = requests.Session()

  # 2. ขุดข้อมูลเชิงลึกด้วย Deep Expansion
  for seed in CORE_SEEDS:
    # เลือกชุดคำขยายตามภาษาของคำตั้งต้น
    is_lao = any("\u0e80" <= ch <= "\u0eff" for ch in seed)
    modifiers = MODIFIERS_LO if is_lao else MODIFIERS_TH
    hl = "lo" if is_lao else "th"

    for mod in modifiers:
      full_query = seed + mod
      suggestions = fetch_google_suggest_deep(session, full_query, gl="la", hl=hl)
      for sug in suggestions:
        clean_sug = sug.strip()
        if clean_sug and clean_sug != full_query:
          if clean_sug not in all_records:
            all_records[clean_sug] = {
                "source": f"Google_Deep_{hl}",
                "seed_keyword": seed,
                "discovered_topic": clean_sug,
                "metric": "High Search Intent",
                "discovered_date": today_str,
            }
      # สุ่มหน่วงเวลา 0.6 - 1.4 วินาที ป้องกันโดนบล็อก
      time.sleep(random.uniform(0.6, 1.4))

  # 3. ดึงวิดีโอยอดวิวสูงสุดบน YouTube
  yt_queries = [
      "ລາວ 2026",
      "ວິທີ ລາວ",
      "ແອັບ ລາວ",
      "ຫາຄູ່ ລາວ",
      "tiktok ລາວ 2026",
      "หวยลาว",
      "โอนเงิน ลาว",
      "หาแฟน ลาว",
      "ส่งของไปลาว",
  ]
  for q in yt_queries:
    videos = fetch_youtube_deep(session, q)
    for title, views in videos:
      clean_title = title.strip()
      if clean_title not in all_records:
        all_records[clean_title] = {
            "source": "YouTube_TopViews",
            "seed_keyword": q,
            "discovered_topic": clean_title,
            "metric": views,
            "discovered_date": today_str,
        }
      else:
        # อัปเดตยอดวิวล่าสุดหากมีคลิปนี้อยู่แล้ว
        all_records[clean_title]["metric"] = views
    time.sleep(random.uniform(1.0, 2.0))

  # 4. บันทึกฐานข้อมูลสะสมลง CSV (Incremental Insert)
  fieldnames = [
      "source",
      "seed_keyword",
      "discovered_topic",
      "metric",
      "discovered_date",
  ]
  with open(csv_filename, mode="w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for row in all_records.values():
      # กรองเฉพาะคอลัมน์ที่กำหนดก่อนลง CSV
      clean_row = {k: row.get(k, "") for k in fieldnames}
      writer.writerow(clean_row)

  new_items_added = len(all_records) - initial_count
  build_dashboard_html(all_records, timestamp, new_items_added)
  print(
      f"เสร็จสิ้น! เพิ่มข้อมูลใหม่ได้ {new_items_added} รายการ (รวมสะสมทั้งหมด"
      f" {len(all_records)} รายการ)"
  )


if __name__ == "__main__":
  main()
