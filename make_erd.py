# -*- coding: utf-8 -*-
"""產生 ERD 圖檔（PNG）。
GitHub 上的 Mermaid 圖是瀏覽器即時渲染的向量圖，無法直接右鍵存成圖片，
所以這支程式用 Pillow 直接畫一張可以放進報告的點陣圖。
設計成黑白列印也清楚：用線條粗細與底色深淺區分，不倚賴顏色。
"""
from PIL import Image, ImageDraw, ImageFont

import os
import sys

# --clean：給簡報用的乾淨版，只留標題與圖，不畫下方說明
CLEAN = "--clean" in sys.argv

# 中文字型：專案內建的那份有 16MB、沒進版控，換一台電腦就會找不到，
# 所以依序嘗試幾個常見位置，全都沒有才報錯。
_FONT_CANDIDATES = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "data", "fonts", "NotoSansCJKtc-Regular.otf"),
    "/mnt/c/Windows/Fonts/msjh.ttc",                       # WSL 可直接用 Windows 的微軟正黑體
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/msjh.ttc",
]
FONT = next((f for f in _FONT_CANDIDATES if os.path.exists(f)), None)
if FONT is None:
    raise SystemExit("找不到中文字型，請確認下列任一路徑存在：\n  " + "\n  ".join(_FONT_CANDIDATES))
W, H = 2600, (1330 if CLEAN else 1560)
BG, INK, GREY = "#FFFFFF", "#1B211E", "#6B736E"
HDR, HDR_HI = "#2F3A34", "#8A6D1F"      # 一般表頭 / 重點表(positions)表頭
ROW_A, ROW_B = "#FFFFFF", "#F5F6F5"

f_title = ImageFont.truetype(FONT, 44)
f_sub   = ImageFont.truetype(FONT, 24)
f_tbl   = ImageFont.truetype(FONT, 30)
f_col   = ImageFont.truetype(FONT, 23)
f_rel   = ImageFont.truetype(FONT, 25)
f_note  = ImageFont.truetype(FONT, 21)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

ROW_H, PAD = 40, 14

def table(x, y, w, name, note, cols, hi=False):
    """畫一張表，回傳 (左,上,右,下) 方便拉線。"""
    head_h = 62
    h = head_h + len(cols) * ROW_H
    d.rectangle([x, y, x + w, y + h], fill="#FFFFFF", outline=INK, width=3)
    d.rectangle([x, y, x + w, y + head_h], fill=HDR_HI if hi else HDR)
    d.text((x + PAD, y + 12), name, font=f_tbl, fill="#FFFFFF")
    if not CLEAN:
        tw = d.textlength(note, font=f_note)
        d.text((x + w - PAD - tw, y + 22), note, font=f_note, fill="#D8DCD9")
    for i, (c, kind) in enumerate(cols):
        ry = y + head_h + i * ROW_H
        d.rectangle([x + 1, ry, x + w - 1, ry + ROW_H], fill=ROW_A if i % 2 == 0 else ROW_B)
        # 查不到就原樣輸出，之後要加新標記（例如 UQ）不必再改這裡
        tag = {"PK": "PK", "FK": "FK", "PKFK": "PK,FK", "UQ": "UQ"}.get(kind, kind)
        d.text((x + PAD, ry + 8), c, font=f_col, fill=INK)
        if tag:
            twd = d.textlength(tag, font=f_col)
            d.text((x + w - PAD - twd, ry + 8), tag, font=f_col, fill=HDR_HI)
        d.line([x + 1, ry, x + w - 1, ry], fill="#E2E5E3", width=1)
    # 外框最後再描一次：先畫框再填色會被最後一列的底色蓋掉下緣
    d.rectangle([x, y, x + w, y + h], outline=INK, width=3)
    return (x, y, x + w, y + h)

# ---- 標題 ----
d.text((60, 44), "黃金避險決策系統 — 資料庫關聯圖（ERD）", font=f_title, fill=INK)
d.text((62, 104), "PostgreSQL / Supabase　·　auth schema 由平台管理，public schema 為本系統自建",
       font=f_sub, fill=GREY) if not CLEAN else None

# ---- 父表 ----
users = table(1010, 170, 580, "auth.users", "Supabase 內建", [
    ("id", "PK"), ("email", ""), ("encrypted_password", ""),
    ("last_sign_in_at", ""), ("created_at", ""),
])
sess = table(2060, 170, 480, "auth.sessions", "Supabase 內建", [
    ("id", "PK"), ("user_id", "FK"), ("not_after", ""),
])

# ---- 子表 ----
prof = table(50, 800, 540, "profiles", "風險偏好 · 1:1", [
    ("user_id", "PKFK"), ("risk_profile", ""), ("hedge_months", ""),
    ("hedge_vol", ""), ("hedge_rate", ""), ("updated_at", ""),
])
uip = table(640, 800, 520, "ui_prefs", "介面偏好 · 1:1", [
    ("user_id", "PKFK"), ("price_unit", ""), ("timeframe", ""),
    ("chart_type", ""), ("qty_unit", ""),
])
pos = table(1210, 800, 600, "positions", "持有部位 ★", [
    ("id", "PK"), ("user_id", "FK"), ("label", ""), ("kind", ""),
    ("qty", ""), ("unit", ""), ("cost_per_oz", ""), ("bought_at", ""),
], hi=True)
plog = table(1870, 800, 680, "prediction_log", "預測紀錄 ★", [
    ("id", "PK"), ("user_id", "FK"), ("logged_on", "UQ"), ("horizon", ""),
    ("price_at_log", ""), ("pred_return", ""), ("prob_down", ""),
    ("hedge_ratio", ""), ("capital", ""), ("note", ""),
], hi=True)

# ---- 關聯線 ----
BUS = 700
ucx, uby = (users[0] + users[2]) // 2, users[3]
d.line([ucx, uby, ucx, BUS], fill=INK, width=3)

def crow(x, y, many):
    """在子表上緣畫記號：多的一端畫鳥爪，一的一端畫短橫線。"""
    if many:
        d.line([x, y, x - 22, y - 26], fill=INK, width=3)
        d.line([x, y, x + 22, y - 26], fill=INK, width=3)
        d.line([x, y, x, y - 26], fill=INK, width=3)
    else:
        d.line([x - 18, y - 20, x + 18, y - 20], fill=INK, width=3)

for box, many, label in ((prof, False, "1 : 1"), (uip, False, "1 : 1"),
                         (pos, True, "1 : N"), (plog, True, "1 : N")):
    cx = (box[0] + box[2]) // 2
    d.line([ucx, BUS, cx, BUS], fill=INK, width=3)
    d.line([cx, BUS, cx, box[1]], fill=INK, width=3)
    crow(cx, box[1], many)
    tw = d.textlength(label, font=f_rel)
    d.rectangle([cx - tw // 2 - 10, BUS + 16, cx + tw // 2 + 10, BUS + 54], fill=BG)
    d.text((cx - tw // 2, BUS + 18), label, font=f_rel, fill=HDR_HI if many else INK)

# auth.users → auth.sessions（1:N，畫在右上）
d.line([users[2], 250, sess[0], 250], fill=GREY, width=3)
d.line([sess[0], 250, sess[0] - 22, 250 - 20], fill=GREY, width=3)
d.line([sess[0], 250, sess[0] - 22, 250 + 20], fill=GREY, width=3)
d.text((users[2] + 24, 206), "1 : N", font=f_rel, fill=GREY)

# ---- 說明（乾淨版不畫）----
y0 = 1290
if not CLEAN:
    d.line([60, y0 - 22, W - 60, y0 - 22], fill="#D8DCD9", width=2)
    for i, t in enumerate([
        "★ positions 與 prediction_log 為一對多：前者因為一人可同時持有金條（台錢）、存摺（公克）、ETF（股），各有數量與成本；後者因為一人可記錄多筆預測。",
        "所有 user_id 皆為 references auth.users(id) on delete cascade —— 刪除帳號時相關資料自動清除。",
        "四張 public 表均啟用 Row Level Security，條件為 auth.uid() = user_id；prediction_log 刻意不開放 UPDATE，紀錄寫入後不可修改，到期驗證才有意義。",
        "UQ：prediction_log 有唯一索引 (user_id, logged_on)，同一位使用者同一天只會保留一筆。",
    ]):
        d.text((60, y0 + i * 36), t, font=f_note, fill=GREY if i else INK)

out = "docs/ERD_clean.png" if CLEAN else "docs/ERD.png"
img.save(out)                     # 放 docs/ 才會進版控（.gitignore 排除 outputs/*.png）
if not CLEAN:
    img.resize((W // 2, H // 2), Image.LANCZOS).save("outputs/ERD_small.png")
print("已產生 %s (%dx%d)" % (out, W, H))
