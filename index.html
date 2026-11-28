import csv
from datetime import datetime
import json
import time
import urllib.parse
import requests

# คำตั้งต้น (Seed Keywords) ทั้งภาษาลาวและไทยที่คนลาวใช้ค้นหาบ่อย
SEED_KEYWORDS = [
    # กลุ่มการเงิน / แลกเงิน / โอนเงิน
    "ອັດຕາແລກປ່ຽນ",
    "ໂອນເງິນ",
    "ເຕີມເງິນ",
    "เรทเงินกีบ",
    "โอนเงินไปลาว",
    # กลุ่มขนส่ง / ซื้อของข้ามแดน
    "ຝາກເຄື່ອງ",
    "ຂົນສົ່ງ",
    "เช็คพัสดุ",
    "สั่งของจากไทย",
    # กลุ่มงาน / รายได้ / วิธีแก้ปัญหา
    "ຊອກວຽກ",
    "ຫາເງິນ",
    "ວິທີ",
    "หางานลาว",
    "วิธีสมัคร",
    # กลุ่มหาคู่ / ความสัมพันธ์ / แชท
    "ຫາຄູ່",
    "ຫາແຟນ",
    "ແອັບຫາຄູ່",
    "ຄົນໂສດ",
    "หาคู่ ลาว",
    "หาแฟน ลาว",
    "สาวลาว หาคู่",
    "แอปหาคู่ ลาว",
    # กลุ่มบันเทิง / หวย / ข่าวสาร
    "ຫວຍລາວ",
    "ເບິ່ງໜັງ",
    "ຂ່າວ",
    "หวยลาว",
    "ดูบอล",
]


def get_google_suggestions(keyword, gl="la", hl="lo"):
  """ดึงคำค้นหายอดฮิตจาก Google Autocomplete ของฝั่งลาว (gl=la)"""
  encoded_kw = urllib.parse.quote(keyword)
  url = f"http://suggestqueries.google.com/complete/search?client=firefox&gl={gl}&hl={hl}&q={encoded_kw}"

  headers = {"User-Agent": "Mozilla/5.0"}
  try:
    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code == 200:
      data = json.loads(response.text)
      return data[1]  # รายการคำแนะนำที่คนค้นหาจริง
  except Exception as e:
    print(f"Error fetching '{keyword}': {e}")
  return []


def get_youtube_search_trends(query):
  """ดึงหัวข้อวิดีโอยอดนิยมจากหน้าค้นหา YouTube แบบไม่ใช้ API Key"""
  encoded_q = urllib.parse.quote(query)
  url = f"https://www.youtube.com/results?search_query={encoded_q}&sp=CAM%253D"  # เรียงตามยอดวิว (View Count)
  headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "lo-LA,lo;q=0.9"}
  titles = []
  try:
    res = requests.get(url, headers=headers, timeout=10)
    # สกัดเฉพาะส่วน ytInitialData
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


def main():
  timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
  results = []

  print(f"[{timestamp}] เริ่มดึงข้อมูลความสนใจฝั่งลาว (รวมหมวดหาคู่)...")

  # 1. ดึง Google Search Suggestions (เจาะจงพื้นที่ LA)
  for kw in SEED_KEYWORDS:
    # ดึงทั้งแบบภาษาลาว (hl=lo) และภาษาไทยในพื้นที่ลาว (hl=th)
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
      time.sleep(0.5)  # หน่วงเวลาป้องกันโดนบล็อก

  # 2. ดึงหัวข้อวิดีโอยอดวิวสูงสุดบน YouTube ที่เกี่ยวกับลาว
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
    time.sleep(1)

  # บันทึกเป็นไฟล์ CSV เพื่อนำไปวิเคราะห์ต่อ
  filename = "laos_market_insights.csv"
  with open(filename, mode="w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f, fieldnames=["source", "seed_keyword", "discovered_topic", "metric"]
    )
    writer.writeheader()
    writer.writerows(results)

  print(
      f"เสร็จสิ้น! เก็บข้อมูลได้ทั้งหมด {len(results)} รายการ -> บันทึกลงไฟล์ {filename}"
  )


if __name__ == "__main__":
  main()
