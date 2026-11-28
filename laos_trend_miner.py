import csv
from datetime import datetime
import json
import time
import urllib.parse
import requests

# คำตั้งต้น (Seed Keywords) ทั้งภาษาลาวและไทย
SEED_KEYWORDS = [
    # 1. การเงิน / แลกเงิน / โอนเงิน / เติมเงิน
    "ອັດຕາແລກປ່ຽນ",
    "ໂອນເງິນ",
    "ເຕີມເງິນ",
    "เรทเงินกีบ",
    "โอนเงินไปลาว",
    # 2. ขนส่ง / สั่งของข้ามแดน
    "ຝາກເຄື່ອງ",
    "ຂົນສົ່ງ",
    "เช็คพัสดุ",
    "สั่งของจากไทย",
    # 3. หางาน / หารายได้ / วิธีแก้ปัญหาไอที
    "ຊອກວຽກ",
    "ຫາເງິນ",
    "ວິທີ",
    "หางานลาว",
    "วิธีสมัคร",
    # 4. หาคู่ / ความสัมพันธ์
    "ຫາຄູ່",
    "ຫາແຟນ",
    "ແອັບຫາຄູ່",
    "ຄົນໂສດ",
    "หาคู่ ลาว",
    "หาแฟน ลาว",
    "สาวลาว หาคู่",
    "แอปหาคู่ ลาว",
    # 5. บันเทิง / หวย / กีฬา / ข่าวสาร
    "ຫວຍລາວ",
    "ເບິ່ງໜັງ",
    "ຂ່າວ",
    "หวยลาว",
    "ดูบอล",
]


def get_google_suggestions(keyword, gl="la", hl="lo"):
  """ดึงคำค้นหายอดฮิตจาก Google Autocomplete ของฝั่งลาว"""
  encoded_kw = urllib.parse.quote(keyword)
  url = f"http://suggestqueries.google.com/complete/search?client=firefox&gl={gl}&hl={hl}&q={encoded_kw}"
  headers = {"User-Agent": "Mozilla/5.0"}
  try:
    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code == 200:
      data = json.loads(response.text)
      return data[1]
  except Exception as e:
    print(f"Error fetching '{keyword}': {e}")
  return []


def get_youtube_search_trends(query):
  """ดึงหัวข้อวิดีโอยอดนิยมจาก YouTube"""
  encoded_q = urllib.parse.quote(query)
  url = f"https://www.youtube.com/results?search_query={encoded_q}&sp=CAM%253D"
  headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "lo-LA,lo;q=0.9"}
  titles = []
  try:
    res = requests.get(url, headers=headers, timeout=10)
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
          if len(titles) >= 5:
            break
  except Exception as e:
    print(f"YouTube parse error for '{query}': {e}")
  return titles


def classify_topic(topic, seed):
  """จัดหมวดหมู่คำค้นหาอัตโนมัติ"""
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
      ]
  ):
    return "บันเทิง / หวย / กีฬา"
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
  elif any(k in text for k in ["ຄູ່", "ແຟນ", "คู่", "แฟน", "ໂສດ", "โสด"]):
    return "หาคู่ / ความสัมพันธ์"
  else:
    return "หางาน / หารายได้"


def build_dashboard_html(results, timestamp):
  """สร้างไฟล์ index.html แสดงกราฟวิเคราะห์ข้อมูลอัตโนมัติ"""
  unique_items = {}
  for r in results:
    key = r["discovered_topic"].strip()
    if key not in unique_items:
      cat = classify_topic(key, r["seed_keyword"])
      unique_items[key] = {
          "topic": key,
          "category": cat,
          "source": r["source"],
          "metric": r["metric"],
      }

  categories = {
      "การเงิน / โอน / เติมเงิน": 0,
      "บันเทิง / หวย / กีฬา": 0,
      "ตั้งค่าเน็ต / ไอที": 0,
      "ขนส่ง / สั่งของข้ามแดน": 0,
      "หาคู่ / ความสัมพันธ์": 0,
      "หางาน / หารายได้": 0,
  }

  for item in unique_items.values():
    categories[item["category"]] += 1

  labels_json = json.dumps(list(categories.keys()), ensure_ascii=False)
  values_json = json.dumps(list(categories.values()))
  total_unique = len(unique_items)

  # สร้างแถวตารางสำหรับแสดงข้อมูลทั้งหมดในหน้าเว็บ
  table_rows = ""
  for idx, item in enumerate(unique_items.values(), 1):
    table_rows += f"""
        <tr>
            <td>{idx}</td>
            <td><span class="badge">{item['category']}</span></td>
            <td>{item['topic']}</td>
            <td>{item['metric']}</td>
        </tr>"""

  html = f"""<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Laos-Thai Trend Analytics</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 16px; }}
        .container {{ max-width: 900px; margin: 0 auto; }}
        .header {{ text-align: center; padding: 16px 0; }}
        .header h2 {{ margin: 0 0 8px 0; color: #38bdf8; }}
        .header p {{ margin: 0; color: #94a3b8; font-size: 14px; }}
        .grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; margin-top: 16px; }}
        @media (min-width: 768px) {{ .grid {{ grid-template-columns: 1.4fr 1fr; }} }}
        .card {{ background: #1e293b; border-radius: 12px; padding: 16px; box-shadow: 0 4px 6px rgba(0,0,0,0.2); }}
        .card h3 {{ margin: 0 0 12px 0; font-size: 16px; color: #e2e8f0; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 14px; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #334155; }}
        th {{ color: #38bdf8; }}
        .badge {{ background: #334155; color: #f8fafc; padding: 4px 8px; border-radius: 6px; font-size: 12px; white-space: nowrap; }}
        .table-wrap {{ overflow-x: auto; max-height: 450px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>📊 วิเคราะห์ความสนใจคนลาว-ไทย (Real Data)</h2>
            <p>อัปเดตล่าสุด: {timestamp} | ข้อมูลไม่ซ้ำทั้งหมด {total_unique} รายการ</p>
        </div>

        <div class="grid">
            <div class="card">
                <h3>จำนวนหัวข้อที่ค้นพบแยกตามหมวดหมู่</h3>
                <canvas id="barChart"></canvas>
            </div>
            <div class="card">
                <h3>สัดส่วนเปอร์เซ็นต์ (%)</h3>
                <canvas id="pieChart"></canvas>
            </div>
        </div>

        <div class="card" style="margin-top: 16px;">
            <h3>รายการคำค้นหาและกระแสทั้งหมด ({total_unique} รายการ)</h3>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr><th>#</th><th>หมวดหมู่</th><th>หัวข้อที่คนค้นหา / ดูจริง</th><th>สถานะ / ยอดวิว</th></tr>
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
  timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
  results = []
  print(f"[{timestamp}] เริ่มดึงข้อมูลและสร้างหน้าเว็บกราฟ...")

  for kw in SEED_KEYWORDS:
    for lang in ["lo", "th"]:
      suggestions = get_google_suggestions(kw, gl="la", hl=lang)
      for sug in suggestions:
        if sug != kw:
          results.append({
              "source": f"Google_Suggest_{lang}",
              "seed_keyword": kw,
              "discovered_topic": sug,
              "metric": "High Search Intent",
          })
      time.sleep(0.4)

  yt_queries = [
      "ລາວ 2026",
      "ວິທີ ລາວ",
      "ແອັບ ລາວ",
      "ຫາຄູ່ ລາວ",
      "หวยลาว",
      "โอนเงิน ลาว",
      "หาแฟน ลาว",
  ]
  for q in yt_queries:
    videos = get_youtube_search_trends(q)
    for title, views in videos:
      results.append({
          "source": "YouTube_TopViews",
          "seed_keyword": q,
          "discovered_topic": title,
          "metric": views,
      })
    time.sleep(0.8)

  with open(
      "laos_market_insights.csv", mode="w", newline="", encoding="utf-8-sig"
  ) as f:
    writer = csv.DictWriter(
        f, fieldnames=["source", "seed_keyword", "discovered_topic", "metric"]
    )
    writer.writeheader()
    writer.writerows(results)

  build_dashboard_html(results, timestamp)
  print("เสร็จสมบูรณ์! อัปเดตไฟล์ CSV และสร้างหน้าเว็บกราฟ index.html เรียบร้อย")


if __name__ == "__main__":
  main()
