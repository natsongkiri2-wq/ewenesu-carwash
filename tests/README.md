# Tests

Automatic checks that open the real app in Chrome with made-up data (no real
customer data) and confirm it still behaves. Run them **before every push**.

## One-time setup

1. Python 3 with Playwright: `pip install playwright` (it uses the Chrome you already have).
2. Google Chrome installed. If it is not at `/usr/bin/google-chrome`, set the `CHROME` environment variable to its path.
3. In this folder: `npm install` (downloads the report libraries the tests serve offline).

## Run

```
python3 tests/run_all.py                          # everything, about 3 minutes
python3 tests/test_cloud_backup.py                # just one
```

Every file prints `PASS` / `FAIL` per check and ends with `ALL PASS` or `SOME FAIL`.

## What each file covers

| File | Covers |
|---|---|
| `test_settings_and_entry_rules.py` | Water/electricity categories for Total Cash, the 1,600 preset, vehicle type required on a new sale |
| `test_readability_dates_backup_share.py` | Text contrast, zoom, 16px inputs, no future dates, Share Backup paths |
| `test_new_entry_layout.py` | New Entry screen order and height, "More details", time auto-filled |
| `test_vehicle_type_buttons.py` | One-tap vehicle type buttons |
| `test_lists_and_attendance.py` | "Show more" on Sales and Expenses lists, attendance tidy-up and auto-save |
| `test_total_cash_received_unpaid.py` | Total Cash label, "Money received" and "Not paid yet" maths |
| `test_expense_repeat_reminder.py` | Reminder when the same expense repeats 3 days in a row |
| `test_backup_reminder.py` | File-backup reminder on New Entry and Reports, snooze, turns red after 14 days |
| `test_cloud_backup.py` | Daily cloud upload (against a pretend server): once a day, retry, offline, manual button |
| `test_scale_year_of_data.py` | A very busy year of data: start-up time, page heights, save speed |

## Adding a test

Copy the smallest existing file, change the checks, name it `test_<what>.py`. Use `seed(days)` from `common.py` for data. Keep each test starting from fresh data (the browser is new every run).

## Known limits

- Tests run on `file://`, so the service worker (offline caching) and the real internet are not exercised. Check an update by opening the live app and tapping the green update bar.
- The real cloud upload is checked separately by looking at the `ewenesu_carwash_backups` table in Supabase after the app has run on a real phone.
- If a test that reloads the page right after saving fails once, re-run it: headless Chrome sometimes drops the last write if the page reloads within a few milliseconds.
