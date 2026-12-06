# 🌙 Kids' Weeknight Bedtime Routine

Monday–Friday, 4:30–8:00 PM. Lights out at **7:00 PM for the 2-year-old** and **8:00 PM for the 5-year-old**.

![Weeknight bedtime routine chart](bedtime-routine.png)

## Add it to your iPhone

1. In the Calendar app, tap **Calendars → Add Calendar → Add Calendar**, name it **Bedtime**, and tap **Done**. Keeping the routine in its own calendar lets you color it, hide it, or remove it in one step.
2. On your iPhone, open this link in Safari: <https://encodedosprey.github.io/KidsCalendar/bedtime-routine.ics>
3. At the bottom of the list, choose the **Bedtime** calendar, then tap **Add All**.

Every step repeats Monday–Friday starting Monday, December 7, 2026, with 5-minute alerts before screens off and each lights out. The times have no time zone attached, so 4:30 PM stays 4:30 PM wherever you are.

**Prefer a subscription?** It updates by itself when this file changes, but you can't edit the events. Copy the link above (press and hold it, then tap **Copy Link**). In Calendar, tap **Calendars → Add Calendar → Add Subscription Calendar**, paste the link, and tap **Find** (**Subscribe** on iOS 18 and earlier). To keep the alerts, turn off **Remove Alerts** (under **Subscription Details**) before you tap **Add**.

Using a different calendar app? Import [bedtime-routine.ics](bedtime-routine.ics).

## Print it

On your iPhone, open <https://encodedosprey.github.io/KidsCalendar/bedtime-routine.pdf>, tap **Share**, then **Print**. It's one landscape page sized for Letter paper.

## Change it

Edit the `ROUTINE` list in [build_calendar.py](build_calendar.py), then run `python3 build_calendar.py` on a computer. It rebuilds the calendar file, the chart (`bedtime-routine.html`), the PDF, and the preview image; the PDF and image need Google Chrome or Chromium. After the new files are pushed here, a subscribed iPhone updates by itself. If you added the events instead, delete the **Bedtime** calendar and add the new file again.
