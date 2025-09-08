#!/usr/bin/env python3
import os, re, requests, datetime as dt
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

MILNERTON_YR   = "https://www.yr.no/en/forecast/daily-table/2-3364059/Republic%20of%20South%20Africa/Western%20Cape/City%20of%20Cape%20Town/Milnerton"
MILNERTON_SURF = "https://www.surf-forecast.com/breaks/Milnerton/forecasts/latest/six_day"

def get_yr_wind():
    """Returns list[(date,17h-dir,17h-kmh)] for next 8 days."""
    r = requests.get(MILNERTON_YR, timeout=15)
    r.raise_for_status()
    rows = re.findall(r'<tr class="time-row">(.*?)</tr>', r.text, re.S)
    out = []
    for row in rows:
        day = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', row).group(1)
        h17 = re.search(r'<td class="hour-17".*?<span class="speed".*?>(\d+).*?</span>.*?<span.*?>([A-Z]+)</span>', row, re.S)
        if h17:
            spd, dire = int(h17.group(1)), h17.group(2)
            out.append((day, dire, spd))
    return out[-8:]   # today + 7

def get_surf_data():
    """Returns dict{date:(H,T,energy)]}."""
    r = requests.get(MILNERTON_SURF, timeout=15)
    r.raise_for_status()
    data = {}
    for m in re.finditer(r'<td class="table-cell">\s*(\d+) Sept.*?(\d\.\d)m.*?(\d+)s.*?energy.*?(\d+)', r.text, re.S):
        day, h, t, en = int(m.group(1)), float(m.group(2)), int(m.group(3)), int(m.group(4))
        data[f"2025-09-{day:02d}"] = (h, t, en)
    return data

def build_report():
    wind = get_yr_wind()
    surf = get_surf_data()
    lines = ["*DWD report* – Milnerton 17-19 h SAST\n`GO ≥25 km/h  150-200°  energy<1700`\n"]
    for day, dire, kmh in wind:
        h, t, en = surf.get(day, (0, 0, 9999))
        ok = "✅" if (150 <= {"SSE":167,"S":180,"SE":135,"ESE":112}.get(dire,999) <=200 and kmh>=25) else "❌"
        lines.append(f"{day}  {dire} {kmh} km/h  {h} m @ {t} s  {en}  {ok}")
    return "\n".join(lines)

async def dwd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(build_report(), parse_mode="Markdown")

def main():
    app = ApplicationBuilder().token(os.getenv("BOT_TOKEN")).build()
    app.add_handler(CommandHandler("dwd", dwd))
    app.run_polling()

if __name__ == "__main__":
    main()
