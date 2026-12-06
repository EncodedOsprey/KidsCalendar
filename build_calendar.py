#!/usr/bin/env python3
"""Weeknight bedtime-routine calendar for two kids: ages 2 (lights out 7:00 PM) and 5 (8:00 PM).

The ROUTINE data below is the single source of truth. Running this script writes:
  bedtime-routine.ics   import into Google / Apple / Outlook Calendar (repeats every Mon-Fri)
  bedtime-routine.html  printable weekly chart (US Letter, landscape)
  bedtime-routine.pdf   print-ready chart  } rendered with headless Chrome/Chromium
  bedtime-routine.png   preview image      } when one is installed

To change times or activities, edit ROUTINE and run:  python3 build_calendar.py
"""

from __future__ import annotations

import datetime as dt
import html
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
BASENAME = "bedtime-routine"
DAYS = (("MO", "Monday"), ("TU", "Tuesday"), ("WE", "Wednesday"), ("TH", "Thursday"), ("FR", "Friday"))
WHO = {"both": "Both kids", "2yo": "2-year-old", "5yo": "5-year-old"}


@dataclass(frozen=True)
class Block:
    start: str                    # 24-hour "HH:MM"
    end: str
    who: str                      # "both", "2yo" or "5yo"
    emoji: str
    title: str                    # calendar event title
    details: str                  # calendar event description
    label: str = ""               # shorter title for the printed chart (defaults to title)
    note: str = ""                # small second line on the printed chart
    ideas: tuple[str, ...] = ()   # optional activity idea for each weekday, Mon-Fri
    alarm: bool = False           # 5-minute heads-up (Apple Calendar & Outlook honor it)
    lights_out: bool = False      # this block ends with lights out


ROUTINE = (
    # Together
    Block("16:30", "17:15", "both", "🤸", "Active play",
          "Burn off energy together: outside while it's light, inside once it's dark. "
          "Lots of movement now makes for an easier bedtime later.",
          ideas=("Freeze dance party", "Pillow obstacle course", "Scavenger hunt",
                 "Animal moves & Simon Says", "Balloon keep-up")),
    Block("17:15", "17:30", "both", "🧼", "Wash hands & set the table",
          "Little helpers: the 5-year-old sets out napkins, cups and spoons; "
          "the 2-year-old puts toys in the bin. Everyone washes hands.",
          label="Wash hands & set table", note="Little helpers!"),
    Block("17:30", "18:00", "both", "🍽️", "Family dinner",
          "Eat together with screens away. Conversation starter: \"What made you laugh today?\"",
          note="Screens away, chat about the day"),
    Block("18:00", "18:15", "both", "🧸", "Tidy up + screens off",
          "Clean-up song and toys away. TVs and tablets off for the rest of the night "
          "(no screens in the last hour before bed). Dim the lights to signal wind-down.",
          note="Dim the lights", alarm=True),
    Block("18:15", "18:35", "both", "🛁", "Bath time",
          "A warm, calm bath together. On non-bath nights, do a quick wash-up "
          "(face, hands, feet) instead.",
          note="or a quick wash-up"),
    # 2-year-old: lights out 7:00 PM
    Block("18:35", "18:45", "2yo", "🪥", "PJs, diaper & teeth",
          "Fresh diaper (or a potty try), pajamas, then brush teeth with a "
          "rice-grain-size smear of fluoride toothpaste."),
    Block("18:45", "19:00", "2yo", "📚", "Books, lullaby & lights out",
          "Dim room, 2 short books, the same lullaby every night, lovey and white noise. "
          "Lights out by 7:00 PM.",
          label="Books & lullaby", alarm=True, lights_out=True),
    # 5-year-old: lights out 8:00 PM
    Block("18:35", "18:45", "5yo", "👕", "PJs & lay out tomorrow's clothes",
          "Big-kid job: PJs on by yourself, dirty clothes in the hamper, "
          "and lay out tomorrow's outfit.",
          label="PJs & lay out clothes"),
    Block("18:45", "19:00", "5yo", "🧩", "Quiet play",
          "Goodnight hug for little sibling, then quiet play (puzzles, coloring or an "
          "audiobook) while the 2-year-old falls asleep.",
          note="Hug sibling goodnight"),
    Block("19:00", "19:30", "5yo", "⭐", "Special time",
          "One-on-one time with a parent: the big-kid perk for staying up later. "
          "Keep it calm and screen-free.",
          ideas=("LEGO / blocks", "Board or card game", "Draw together",
                 "Puzzle together", "Kid's choice!")),
    Block("19:30", "19:45", "5yo", "🪥", "Snack, potty & teeth",
          "Small snack if hungry (like a banana or milk), potty, then brush teeth with a "
          "pea-size amount of fluoride toothpaste.",
          label="Potty & teeth", note="Snack first if hungry"),
    Block("19:45", "20:00", "5yo", "📖", "Stories & lights out",
          "1-2 books or a chapter. Ask \"What was the best part of your day?\" "
          "Cuddles, nightlight on, lights out by 8:00 PM.",
          label="Stories & chat", alarm=True, lights_out=True),
)

TIPS = (
    ("🔁", "Same steps, same order, every night. Kids relax when they know what's next."),
    ("📵", "Screens off at 6:00 and dim lights after dinner help little bodies get sleepy."),
    ("🪥", "Toothpaste: a rice-grain smear for age 2, a pea-size dab for age 5."),
    ("⭐", "Stayed in bed all night? Add a sticker to the star row!"),
)


def to_time(hhmm: str) -> dt.time:
    hours, minutes = map(int, hhmm.split(":"))
    return dt.time(hours, minutes)


def clock(hhmm: str, suffix: bool = False) -> str:
    t = to_time(hhmm)
    text = f"{t.hour % 12 or 12}:{t.minute:02d}"
    if suffix:
        text += " PM" if t.hour >= 12 else " AM"
    return text


def minutes_between(start: str, end: str) -> int:
    a, b = to_time(start), to_time(end)
    return (b.hour * 60 + b.minute) - (a.hour * 60 + a.minute)


def next_monday(today: dt.date) -> dt.date:
    return today + dt.timedelta(days=(7 - today.weekday()) % 7)


# ---------------------------------------------------------------- calendar file (.ics)

def ics_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line: str) -> str:
    """Fold to 75-octet lines (RFC 5545 section 3.1) without splitting a UTF-8 character."""
    parts, current, size = [], "", 0
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > (74 if parts else 75):  # continuation lines start with a space
            parts.append(current)
            current, size = "", 0
        current += char
        size += width
    parts.append(current)
    return "\r\n ".join(parts)


def build_ics(first_monday: dt.date, stamp: dt.datetime) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Family//Kids Bedtime Routine//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Kids' Bedtime Routine",
        "X-WR-CALDESC:" + ics_text("Weeknight routine for ages 2 and 5: 4:30-8:00 PM, Monday-Friday. "
                                   "Lights out 7:00 PM (age 2) and 8:00 PM (age 5)."),
    ]
    for block in ROUTINE:
        if block.ideas:  # a separate weekly series per weekday so each day gets its own idea
            series = [(i, (code,), block.ideas[i]) for i, (code, _) in enumerate(DAYS)]
        else:
            series = [(0, tuple(code for code, _ in DAYS), "")]
        for day_offset, day_codes, idea in series:
            day = first_monday + dt.timedelta(days=day_offset)
            prefix = "" if block.who == "both" else f"{block.who}: "
            summary = f"{block.emoji} {prefix}{block.title}" + (f" – {idea}" if idea else "")
            description = f"{WHO[block.who]} · {clock(block.start)}–{clock(block.end, suffix=True)}\n"
            if idea:
                description += f"Today's idea: {idea}\n"
            description += f"\n{block.details}"
            uid = f"{block.who}-{block.start.replace(':', '')}-{'-'.join(day_codes).lower()}@kids-bedtime-routine"
            lines += [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{stamp:%Y%m%dT%H%M%SZ}",
                # No TZID ("floating" time): 4:30 PM means 4:30 PM in whatever time zone you're in.
                f"DTSTART:{day:%Y%m%d}T{to_time(block.start):%H%M%S}",
                f"DTEND:{day:%Y%m%d}T{to_time(block.end):%H%M%S}",
                f"RRULE:FREQ=WEEKLY;BYDAY={','.join(day_codes)}",
                f"SUMMARY:{ics_text(summary)}",
                f"DESCRIPTION:{ics_text(description)}",
                f"CATEGORIES:Bedtime routine,{ics_text(WHO[block.who])}",
            ]
            if block.alarm:
                lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{ics_text(summary)}",
                          "TRIGGER:-PT5M", "END:VALARM"]
            lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(line) for line in lines) + "\r\n"


# ---------------------------------------------------------------- printable chart (.html)

CSS = """
@page { size: 11in 8.5in; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; background: #fffaf2; }
body {
  font-family: "Nunito", "Trebuchet MS", "Segoe UI", system-ui, sans-serif,
               "Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji";
  color: #2b2950;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
.page { width: 11in; height: 8.5in; padding: 0.3in 0.34in 0.28in; display: flex;
        flex-direction: column; gap: 10px; overflow: hidden; }
header { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; }
h1 { margin: 0; font-size: 28px; font-weight: 900; line-height: 1.05; }
.sub { margin-top: 4px; font-size: 13px; font-weight: 700; color: #6a6794; }
.legend { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 6px; max-width: 480px; }
.chip { display: inline-flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 800;
        padding: 3px 10px 3px 4px; border-radius: 999px; background: #fff; border: 1px solid #e7e2f3; }
.chip i { width: 14px; height: 14px; border-radius: 50%; }
.cal { flex: 1; min-height: 0; display: grid; column-gap: 3px; row-gap: 4px; }
.card { z-index: 0; margin: -5px; background: #fff; border: 1px solid #ebe6f5; border-radius: 14px; }
.dayhead { z-index: 1; display: grid; grid-template-columns: 1fr 1fr; column-gap: 3px; row-gap: 3px;
           align-content: center; text-align: center; }
.dayhead b { grid-column: 1 / -1; font-size: 15px; font-weight: 900; }
.lane { font-size: 9px; font-weight: 900; border-radius: 999px; padding: 1px 0; }
.time { font-size: 12px; font-weight: 900; color: #6a6794; text-align: right; padding: 3px 6px 0 0; line-height: 1; }
.time small { display: block; margin-top: 2px; font-size: 9px; }
.blk { z-index: 1; min-width: 0; display: flex; flex-direction: column; justify-content: center;
       padding: 3px 6px; border-radius: 9px; border-left: 4px solid; }
.blk .t { font-size: 11px; font-weight: 800; line-height: 1.12; }
.blk .n { margin-top: 1px; font-size: 9.5px; font-weight: 700; line-height: 1.15; opacity: .8; }
.both { background: #eeeaff; border-color: #8b7cf6; }
.k2 { background: #dcf5ec; border-color: #2fae86; }
.k5 { background: #ffecd9; border-color: #f2913f; }
.sleep { background: #2e2c5e; border-color: #2e2c5e; color: #eeeaff; align-items: center; text-align: center; }
.sleep .t { font-size: 12px; }
.badge { align-self: flex-start; margin-top: 3px; padding: 1px 6px 1px 4px; border-radius: 999px;
         background: #2e2c5e; color: #fff; font-size: 9px; font-weight: 900; white-space: nowrap; }
.night { z-index: 1; display: flex; align-items: center; justify-content: center; border-radius: 9px;
         background: #2e2c5e; color: #fff; font-size: 11px; font-weight: 900; }
.star { z-index: 1; display: flex; align-items: center; justify-content: center; }
.star span { width: 38px; height: 38px; border-radius: 50%; border: 2px dashed #c9c2e6; display: flex;
             align-items: center; justify-content: center; font-size: 9px; font-weight: 900; color: #a39dc8; }
.tips { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.tip { display: flex; gap: 6px; align-items: center; padding: 6px 9px; border-radius: 10px; background: #fff;
       border: 1px solid #ebe6f5; font-size: 10px; font-weight: 700; line-height: 1.25; color: #4b4878; }
.tip span { font-size: 15px; }
"""


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def build_html() -> str:
    bounds = sorted({b.start for b in ROUTINE} | {b.end for b in ROUTINE})
    slots = list(zip(bounds, bounds[1:]))
    row_of = {t: i + 2 for i, t in enumerate(bounds)}  # grid row 1 holds the day names
    night_row, star_row = len(slots) + 2, len(slots) + 3
    columns = "46px " + " 10px ".join(["1fr 1fr"] * len(DAYS))
    # Taller rows for longer blocks; rows still grow to fit their text.
    rows = "40px " + " ".join(f"{minutes_between(a, b) + 12}fr" for a, b in slots) + " 26px 48px"
    lane_offset = {"2yo": 0, "5yo": 1}
    asleep = []  # (kid, from, until): a kid whose part of the routine ends early is asleep after it
    for kid in lane_offset:
        kid_end = max(b.end for b in ROUTINE if b.who in (kid, "both"))
        if kid_end < bounds[-1]:
            asleep.append((kid, kid_end, bounds[-1]))

    cells = ['<div class="time" style="grid-row:1"></div>']
    for i, (start, _) in enumerate(slots):
        suffix = "<small>PM</small>" if i == 0 else ""
        cells.append(f'<div class="time" style="grid-row:{row_of[start]}">{clock(start)}{suffix}</div>')
    cells.append(f'<div class="time" style="grid-row:{night_row}">{clock(bounds[-1])}</div>')
    cells.append(f'<div class="time" style="grid-row:{star_row};padding-top:14px">⭐</div>')

    for d, (_, day_name) in enumerate(DAYS):
        col = 2 + 3 * d  # each day = two lanes (age 2, age 5) plus a spacer column
        cells.append(f'<div class="card" style="grid-column:{col} / span 2;grid-row:1 / -1"></div>')
        cells.append(f'<div class="dayhead" style="grid-column:{col} / span 2;grid-row:1"><b>{day_name}</b>'
                     '<span class="lane k2">age 2</span><span class="lane k5">age 5</span></div>')
        for b in ROUTINE:
            if b.who == "both":
                where, css = f"{col} / span 2", "both"
            else:
                where, css = str(col + lane_offset[b.who]), "k" + b.who[0]
            note = b.ideas[d] if b.ideas else b.note
            body = f'<div class="t">{b.emoji} {esc(b.label or b.title)}</div>'
            if note:
                body += f'<div class="n">{esc(note)}</div>'
            if b.lights_out:
                body += '<div class="badge">🌙 Lights out</div>'
            cells.append(f'<div class="blk {css}" style="grid-column:{where};'
                         f'grid-row:{row_of[b.start]} / {row_of[b.end]}">{body}</div>')
        for kid, start, end in asleep:
            cells.append(f'<div class="blk sleep" style="grid-column:{col + lane_offset[kid]};'
                         f'grid-row:{row_of[start]} / {row_of[end]}"><div class="t">💤 Asleep</div>'
                         '<div class="n">sweet dreams ✨</div></div>')
        cells.append(f'<div class="night" style="grid-column:{col} / span 2;grid-row:{night_row}">'
                     '🌙 Goodnight, everyone!</div>')
        for kid, offset in lane_offset.items():
            cells.append(f'<div class="star" style="grid-column:{col + offset};grid-row:{star_row}">'
                         f'<span>age {kid[0]}</span></div>')

    legend = "".join(
        f'<span class="chip"><i style="background:{color}"></i>{esc(text)}</span>'
        for color, text in (("#8b7cf6", "Both kids"), ("#2fae86", "Age 2 · lights out 7:00"),
                            ("#f2913f", "Age 5 · lights out 8:00"), ("#2e2c5e", "Asleep"))
    )
    tips = "".join(f'<div class="tip"><span>{icon}</span>{esc(text)}</div>' for icon, text in TIPS)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Weeknight Bedtime Routine</title>
<style>{CSS}</style>
</head>
<body>
<div class="page">
  <header>
    <div>
      <h1>🌙 Weeknight Bedtime Routine</h1>
      <div class="sub">Monday – Friday · {clock(bounds[0])} – {clock(bounds[-1], suffix=True)} · Lights out: age 2 at 7:00, age 5 at 8:00</div>
    </div>
    <div class="legend">{legend}</div>
  </header>
  <main class="cal" style="grid-template-columns:{columns};grid-template-rows:{rows}">
    {"".join(cells)}
  </main>
  <footer class="tips">{tips}</footer>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- PDF + PNG via headless Chrome

def render(html_path: Path) -> list[Path]:
    browser = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome"))), None)
    if not browser:
        print("Chrome/Chromium not found: open the .html file in a browser and print it (landscape).")
        return []
    pdf, png = html_path.with_suffix(".pdf"), html_path.with_suffix(".png")
    with tempfile.TemporaryDirectory() as profile:
        base = [browser, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                f"--user-data-dir={profile}", "--virtual-time-budget=3000"]
        subprocess.run(base + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", html_path.as_uri()],
                       check=True, capture_output=True)
        subprocess.run(base + ["--window-size=1056,816", "--force-device-scale-factor=3",
                               f"--screenshot={png}", html_path.as_uri()],
                       check=True, capture_output=True)
    return [pdf, png]


def main() -> None:
    first_monday = next_monday(dt.date.today())
    stamp = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    ics_path = OUT_DIR / f"{BASENAME}.ics"
    html_path = OUT_DIR / f"{BASENAME}.html"
    ics_path.write_bytes(build_ics(first_monday, stamp).encode("utf-8"))
    html_path.write_text(build_html(), encoding="utf-8")
    written = [ics_path, html_path, *render(html_path)]
    print(f"Routine repeats Monday-Friday starting {first_monday:%A, %B %-d, %Y}.")
    for path in written:
        print(f"  wrote {path}")


if __name__ == "__main__":
    main()
