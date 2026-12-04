# ewenesu-carwash

Ewenesu Car Wash Register — an offline-first PWA for recording daily sales, expenses, attendance and pay at Ewenesu Carwash, Port Vila, Vanuatu.

Live app: https://natsongkiri2-wq.github.io/ewenesu-carwash/

## What it does

- **New Entry** — log each vehicle with service line items, plate auto-fill, payments and notes.
- **Attendance & Pay** — mark attendants present, salary defaults, automatic bonus (VT100 per vehicle from the 15th vehicle of the day). The bonus updates by itself as more cars are saved; a bonus typed in by hand is left alone. Attendants can be renamed (Edit), hidden when no longer working (Hide / Unhide), or removed.
- **Expenses** — one-tap recurring expenses (asks for the amount the first time), custom expenses, stats and category breakdown.
- **Revenue** — permanent history dashboard by date range, service and vehicle type; search any sale from the past year to edit or delete it.
- **Reports** — weekly payout check, monthly Excel and PDF reports, money owed, overpaid & unpaid checker, full backup export/import, storage meter, Owner PIN, activity log.

### Weekly payout lock

In Reports → Check a Week, **This Week All Paid** locks every sales entry, attendance/pay record and expense in the From–To dates. **Edit Week (special access)** reopens a locked week; it needs a written reason (kept on record) and the Owner PIN — or the app PIN if no Owner PIN has been set.

### Owner PIN

Reports → Owner PIN. Optional and off until set. Once set, reopening a paid week, removing an attendant and importing a backup need it instead of the shared app PIN. Setting it needs the app PIN; forgotten → reset it with the app's recovery code.

### Activity Log

Reports → Activity Log records every change (sales, payments, expenses, attendance and pay, bonus updates, team changes, paid weeks, commission rate, backups) with the date and time. Read-only, keeps the most recent 8,000 changes (about 9 months), included in the full backup, and can be downloaded as CSV for a permanent copy.

### Backups and storage

- **Export Full Backup** saves everything to a `.json` file; **Import** restores it on this or another device. Import only accepts Ewenesu backups, downloads a safety copy of the current data first, and puts the device's own data back if the backup doesn't fit.
- The storage line on Reports shows how full the phone's storage is (it turns red at 80%) and whether the browser has agreed to keep the data.
- If storage is ever full, nothing is half-saved: the change is undone and a red bar says it was NOT saved, with an Export button.

## Money logic

Gross Sales − Tithe (10%) − Commission (editable %, on sales after tithe) − Expenses − Salaries & Bonus = Net.

- Reports → Check a Week also shows **Total Cash** = Net + Expenses − Water & Electricity for the From–To dates (water/electricity = expense categories whose name contains "water" or "electric").
- A new commission rate applies from the day it's set; earlier dates and paid weeks keep the rate they had.
- Outstanding is the sum of what each sale still owes — an overpayment on one car doesn't hide another car's debt.
- Unpaid sales stay on Money Owed until paid, however old.

## Technical notes

- Two files: `index.html` (the whole app) and `sw.js` (offline cache). See `HANDOFF.md` before changing code.
- All data is stored in the device's `localStorage` under keys starting with `ewenesu_`; there is no server. Use **Export Full Backup** regularly.
- **Every deploy must bump `CACHE_NAME` in `sw.js`** (currently `ewenesu-carwash-v15`), otherwise devices keep the old version. After a deploy a green "New version ready — tap to update" bar appears (closing and reopening the app also works).
- The app page loads from the network when it can, and from the saved copy after 3 seconds on weak or no signal.
- Dates use the device's local calendar date (never `toISOString()`), so early-morning entries land on the right day in Vanuatu time.
