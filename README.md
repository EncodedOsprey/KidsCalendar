# 🌙 Kids' Weeknight Bedtime Routine

Monday–Friday, 4:30–8:00 PM. Lights out at **7:00 PM for the 2-year-old** and **8:00 PM for the 5-year-old**.

![Weeknight bedtime routine chart](bedtime-routine.png)

## Add it to your iPhone

Subscribing gives the routine its own calendar that you can color, hide, or remove in one step. It also updates by itself whenever the calendar file here changes.

1. Copy this link:

   ```text
   https://raw.githubusercontent.com/EncodedOsprey/KidsCalendar/main/bedtime-routine.ics
   ```

2. In the Calendar app, tap **Calendars → Add Calendar → Add Subscription Calendar**.
3. Paste the link and tap **Find** (**Subscribe** on iOS 18 and earlier).
4. Name it **Bedtime** and pick a color. If you see **Account**, choose **iCloud** so it also shows up on your iPad and Mac.
5. If you see **Remove Alerts** (sometimes under **Subscription Details**), turn it off to get 5-minute alerts before screens off and each lights out. Then save.

Every step repeats Monday–Friday starting Monday, December 7, 2026. The times have no time zone attached, so 4:30 PM stays 4:30 PM wherever you are. To remove the routine, tap **Calendars**, tap ⓘ next to **Bedtime**, then tap **Unsubscribe**.

Using a different calendar app? Import [bedtime-routine.ics](bedtime-routine.ics).

## Print it

Download [bedtime-routine.pdf](bedtime-routine.pdf) and print it. It's one landscape page sized for Letter paper. On iPhone, open the downloaded file in the Files app, then tap **Share → Print**.

## Change it

Edit the `ROUTINE` list in [build_calendar.py](build_calendar.py), then run `python3 build_calendar.py` on a computer. It rebuilds the calendar file, the chart (`bedtime-routine.html`), the PDF, and the preview image; the PDF and image need Google Chrome or Chromium. Once the new files are pushed here, a subscribed iPhone picks up the change by itself.
