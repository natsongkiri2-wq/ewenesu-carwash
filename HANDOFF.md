# Handoff — Ewenesu Car Wash Register

Last updated: 16 Dec 2026. Read this before changing anything.

## Where things stand

- Live at https://natsongkiri2-wq.github.io/ewenesu-carwash/ (GitHub Pages, deploys from `main`).
- Owner: Frank (GitHub `natsongkiri2-wq`). Used daily on a phone at the wash bay, offline.
- `main` is the source of truth. Service worker cache is `ewenesu-carwash-v31`.
- Everything below is deployed. Nothing is half-built.
- **Nothing from 13 Nov or 28 Nov has been confirmed by Frank on the phone yet.** If he reports something odd, start with the most recent changes.

## 28 Nov 2026 audit and fixes

A full audit was done on 28 Nov 2026 (Claude doc: "Ewenesu Car Wash Register — App Audit (28 Nov 2026)", https://claude.ai/artifact/PRx7ym5xgbqKh3dtWaefvR). All "must fix", high and medium items were fixed the same day in three pushes (`0a101b1`, `07334b7`, `0e80d68`):

| Change | Entry points (`index.html` unless noted) |
|---|---|
| **Safe saves.** Every app write goes through `persist()`. If storage is full, all writes from that tap are undone, memory is reloaded from storage, and a popup + red banner say the change was NOT saved. A failure during start-up never stops the script. | `persist`, `handleStorageFull`, `reloadAppState` (top of main script, `var`s on purpose) |
| **Safe import.** File must have `app: 'Ewenesu Car Wash Register'`; a safety copy of current data downloads first; if writing fails part-way the device's own data is put back. Needs the Owner PIN when one is set. | `handleImportBackup`, `importBackupData`, `collectAppData`, `downloadBackupFile` |
| **Less storage.** Working lists keep this month + last month only (older records already in history are dropped from the working list at start-up); empty service amounts are not stored. One year at 25 cars/day: ~5.3M → ~2.3M characters. Storage meter on Reports. | `trimWorkingLists`, `compactEntryField`, `renderStorageMeter` |
| History-only sales (older than last month) can be edited and deleted. | `deleteEntry`, `renderEntryList` |
| **Commission rate history.** A rate change applies from today on (tomorrow if today is in a paid week); earlier dates keep their rate. All totals, Excel and PDF use each sale's own date's rate; a mixed range is labelled e.g. "Commission (10% / 20%)". Paid weeks with a stored numeric `commissionRate` keep it. | `commissionRateOn`, `computeCommission`, `updateCommissionRate` |
| **Outstanding** (Revenue tab, PDF) adds up what each sale owes; overpayments no longer cancel debts. | `amountOwed`, `renderRevenueTab`, `analyzeMonthlyPerformance` |
| **Unpaid sales are never pruned** from history, however old; one that had already dropped out is put back from the working list. | `pruneOldHistory` |
| **Escaping.** All names, plates, notes, categories and dates shown in the page go through `escHtml`; `escapeAttr` escapes for JS-inside-attribute (quotes, backslashes, `< > &`). | `escHtml`, `escapeAttr` |
| Asks the browser to keep the data (`navigator.storage.persist()`); result shown on the storage meter. | end of boot |
| **Auto bonus follows the car count.** Adding, editing, deleting or undoing a sale moves the bonus of everyone present whose bonus is still at the automatic figure. Hand-typed bonuses are left alone; paid weeks skipped. Logged. | `autoBonusSnapshot`, `syncAutoBonus` |
| **Owner PIN** (optional, off until Frank sets it on Reports → Owner PIN). When set, reopening a paid week, removing an attendant and importing need it instead of the app PIN. Setting needs the app PIN; changing needs the current Owner PIN; forgotten → reset with the app's recovery code. Must differ from the app PIN. 5 wrong → 30 s wait. | `ownerGate`, `askPin`, `setupOwnerPin`, `resetOwnerPinWithRecovery`, `verifyOwnerPin`, `renderOwnerPinCard` |
| Editing a salary only changes the person's default when it's their most recent day. | `hasLaterAttendance`, `updateAttPay` |
| Quick-add expense with no amount on file asks for it instead of saving VT 0. | `toggleQuickExpense` |
| Excel keeps plates like 02408 as text (plain numbers stay numbers). | `buildAndDownload` |
| Activity log keeps 8,000 lines (was 3,000) and downloads as CSV. | `ACTIVITY_LOG_MAX`, `downloadActivityLogCSV` |
| **Update bar.** Green "New version ready — tap to update" after a deploy (not on first install); update check whenever the app comes back on screen. | SW registration block |
| **Service worker.** App page network-first with a 3 s limit, then the saved copy. CDN files cached one by one so one failure can't block an update. | `sw.js` |

## Added 18 Dec 2026 (sixteenth push, cache v31): known vehicles are highlighted
- Typing a plate that was washed before now fills type, brand and model AS YOU TYPE (before: only when leaving the plate box) and highlights them green: plate box, the selected vehicle type chip (with a tick), Brand and Model, plus a note "Already in the system: Van · Toyota · Hiace (N past washes, last DATE)". Code: `onPlateInput`, `markKnownVehicle`, `unmarkKnownVehicle`, `unmarkKnownField`, state `knownVehicle`. Changing a field by hand removes only that field's highlight; if the plate stops matching (still typing a longer plate) the untouched automatic values are cleared again; reset and edit clear everything. Editing an existing sale never auto-fills or highlights from typing.

## Added 18 Dec 2026 (fifteenth push, cache v30): Money received / Not paid yet share a full row
- In tablet layout the stat grid has 3 columns, so the two new boxes only filled 2 of 3. They now sit in a full-width 2-column wrapper, so they split the row evenly in phone and tablet layouts.

## Added 18 Dec 2026 (fourteenth push, cache v29): Tire Clean retired
- Frank said Wheel Polish and Tire Clean are the same job, so `tire_clean` is now `legacy` ("Tire Clean (old)"): hidden on a new entry, still shown and editable on old sales. Wheel Polish keeps 300/600/900 (assumed "right price" meant it already has them).

## Added 18 Dec 2026 (thirteenth push, cache v27): services redone as Wash types and Add-ons
- New Entry services are now two groups. **Wash (one per car)** is a single row whose price chips follow the vehicle type: Car 500/700/800, Van/SUV/Pickup-Truck/Bus 1000, Motorbike 200/500, no type or Other 500/800/1000 (`WASH_PRESETS_BY_TYPE`, `renderWashPresets`, called from `syncVehicleTypeChips`). **Add-ons**: Vacuum 300/500, Wheel Polish 300/600/900 (not changed by Frank), Interior Polish 500/800/1200. Every row ends with an "Other" chip that jumps to the amount box, so any amount can be typed.
- Keys are unchanged so old data keeps working: the Wash row IS the old `exterior_wash`; Tire Clean IS the old `tire_clean`. `full_wash` ("Full Wash & Interior Clean (old)") and `interior_clean` ("Interior Clean Only (old)") are `legacy: true`: hidden on a new entry, still shown on old sales, in reports and exports, and revealed only while an old sale that used them is edited (`syncLegacyRows`, called from `updateTotal`). Past numbers do not change. The monthly Excel export keeps its fixed columns.
- Assumptions Frank did not answer: old sales kept as they are (not merged); Wheel Polish prices kept.

## Added 16 Dec 2026 (twelfth push, cache v26): Date moved to the top of New Entry
- The Date field (`#entryDate`, with the Today chip) is now a slim row at the very top of the form, above the Vehicle card. The Vehicle details card now holds Brand, Model, Time (with Now) and Notes. Ids unchanged.

## Added 16 Dec 2026 (eleventh push, cache v25): vehicle details are visible again
- Frank wanted Date, Time, Brand, Model and Notes back on screen, so the "More details" fold from the third push is gone. They are now a card "Vehicle details" between the Vehicle card and Services (Date and Time share a row, Brand and Model share a row; "Today" and "Now" are small chips beside the labels). All element ids are unchanged. Removed `openMoreDetails`, `updateMoreSummary` and the `moreSummary` element. The faster-entry parts of the third push stay (time set at Save unless edited, vehicle type buttons, compact header, preset chips).

## Added 16 Dec 2026 (tenth push, no app change): tests live in the repo
- `tests/` holds the automatic browser checks (Playwright + Chrome, made-up data). Run `python3 tests/run_all.py` before every push; setup and what each file covers are in `tests/README.md`. When you add a feature, add or extend a `tests/test_*.py`. The service worker, real internet and the real Supabase upload are NOT covered (see README "Known limits").

## Added 16 Dec 2026 (ninth push, cache v24): automatic daily cloud backup (Cloud backup)
- Lives in Frank's existing Supabase project `islandbiz-bookings` (ref `tuasnguxmrtihcdnntwo`, org Terima Digital, Pro plan, so no extra cost). Chosen because it only holds test data and a new project would cost about $10/mo. Nothing existing was touched.
- Server side (migration `ewenesu_carwash_cloud_backup`): table `public.ewenesu_carwash_backups` (one row per day, RLS on, NO policies, no grants, so it cannot be read or written through the API) and function `public.ewenesu_carwash_backup_put(p_day, p_device, p_payload)` (security definer, executable by `anon` only). The function checks the payload is an Ewenesu backup, size 200 B to 8 MB, day within 2 days of now; upserts today's row; deletes rows older than 30 days.
- The app can ADD backups but cannot read them back. To restore, read the latest row with SQL (Supabase dashboard or Claude via the Supabase connector), save the `payload` as a .json file and use the app's Import. The key in index.html is the project's public publishable key: it only reaches that one function.
- App side: `cloudBackupNow(manual)`, constants `CLOUD_BACKUP_*`, state `cloudBackupBusy`. Runs 6 s after start, on return to the foreground and on the `online` event, at most once per local day; a failed attempt is retried at the next trigger. A successful upload also calls `recordBackupDone`, which clears the file-backup reminder. Reports tab shows the status plus a "Back up to cloud now" button. Storage keys `ewenesu_cloud_backup_day` / `_at` are excluded from the uploaded copy.
- Verified with a mocked server (verify9.py) and the SQL function directly. NOT verified over the real network from the build machine (it blocks supabase.co), so check that a row appears after Frank first opens v24: `select day, taken_at, bytes from public.ewenesu_carwash_backups`.

## Added 16 Dec 2026 (eighth push, cache v23): harder-to-miss backup reminder
- Backup reminder now also shows at the top of New Entry (`#backupBannerHome`), not just Reports. Due after 7 days without a backup (or never). "Later" now hides it for 1 day only (`BACKUP_SNOOZE_DAYS`; it used to be 7). After 14 days (`BACKUP_URGENT_DAYS`) both banners and the Reports dot turn red. Re-checked every time the app comes back to the foreground. Cloud backup (Supabase) was discussed and postponed: his Supabase org is on Pro, so a new project costs about $10/mo; free option would be a table inside an existing project. Revisit when budget allows.

## Added 16 Dec 2026 (seventh push, cache v22): repeated-expense reminder
- `repeatExpenseWarning(exp)`: after a NEW expense is saved (manual form or quick row), if the same category and same amount were saved on each of the 2 previous days and the expense has no note, an info message says so and suggests adding a note. It never blocks the save. Edits do not trigger it. The Notes field already existed, so no new field was added.

## Added 16 Dec 2026 (sixth push, cache v21): Total Cash label + Money received / Not paid yet
- Total Cash maths is unchanged (it counts full sale prices). Its label now says so. Two new boxes under it: "Money received" (sales minus unpaid) and "Not paid yet" (sum of total_services minus paid per sale). `computeRangeTotals` also returns `received` and `unpaid`.

## Added 16 Dec 2026 (fifth push, cache v20): "Show more" lists and attendance tidy-up
- Sales and Expenses lists draw 30 cards at a time (`LIST_PAGE`, declared with the constants because lists render at boot). A "Show N more (M older not shown)" button adds the next 30. Search and date filters reset the limit. State: `salesListLimit`, `expListLimit`.
- Attendance: the Save Attendance button is gone (taps already saved instantly). `handleSaveAttendance()` is left in the file but unused. Help text is short, with the full text under "How pay works". The Remove button is boxed red.

## Added 16 Dec 2026 (fourth push, cache v19): vehicle type buttons

| Change | Where | Entry points |
|---|---|---|
| Vehicle Type is now a row of buttons (Car, Van, SUV, Pickup/Truck, Motorbike, Bus, Other); tap again to clear. The old `<select id="vehicleType">` is still the stored value, now hidden; `setFieldValue`, `resetDropdown` and the select's `onchange` keep the buttons in step, so autofill, edit, reset and save are unchanged. "Other" still opens the text box. | New Entry | `renderVehicleTypeChips`, `syncVehicleTypeChips` |

## Added 16 Dec 2026 (third push, cache v18): faster New Entry

| Change | Where | Entry points |
|---|---|---|
| New Entry order is now Vehicle (plate + type) → Services → Total / Paid → "More details" fold → Save. Date, Brand, Model, Time and Notes sit in the fold (`<details id="moreDetails">`); element ids are unchanged. The fold opens by itself when editing a sale, when the date is on an earlier day (summary line shows it), or when a save is refused because of the date (locked or future). | New Entry | `openMoreDetails`, `updateMoreSummary`, `resetForm`, `editEntry` |
| A new sale's time is the moment of Save unless someone types a time (`timeEdited`). Before, it was the moment the form last reset. | `handleSave` | `timeEdited` (declared in the state block) |
| Slimmer phone header: brand badge hidden, Tablet / Sun / Lock buttons in one row. Tablet View keeps the badge. | Header | `.header-actions`, `body:not(.tablet-mode)` CSS |
| Bigger preset chips (full-width, 40px tall) and larger amount boxes. | Services | `.preset-chip`, `.svc-input` |

## Added 16 Dec 2026 (second push, cache v17)

| Change | Where | Entry points |
|---|---|---|
| No future dates: date pickers stop at today; saving a sale, expense or quick-add expense dated after today is refused. | New Entry, Expenses | `isFutureDate`, `applyDateMax`, `handleSave`, `handleSaveExpense`, `toggleQuickExpense` |
| Share Backup button (phone share sheet: WhatsApp, email, Drive). Falls back to a file download with a notice when sharing isn't available. Cancelling the share sheet is not recorded as a backup. | Reports; backup reminder banner | `shareBackup`, `recordBackupDone`, `backupJSONText` |
| Readability: hint text colour `--text3` is now #4F6D5D (4.7:1); pinch-zoom allowed (viewport no longer blocks it); inputs 16px so iPhones don't auto-zoom; double-tap zoom off. | Whole app | CSS `--text3`, `.input`, viewport meta |
| Reports tab no longer shows the pending-record count; only the orange backup dot remains. | Tab bar | `updateDashboard`, `.backup-dot` |

## Added 16 Dec 2026 (first push, cache v16)

| Change | Where | Entry points |
|---|---|---|
| Total Cash water & electricity categories are now chosen by the owner (tick list). Until he saves a list, names matching water / electric / power count. Key `ewenesu_utility_categories` (array of category names, in backups). | Reports → Check a Week, under the stat boxes | `isUtilityCategory`, `loadUtilityCats`, `openUtilityPicker`, `saveUtilityPicker` |
| VT 1,600 preset chip on Full Wash & Interior Clean. | New Entry → Services | `SERVICES` |
| Vehicle type required for new sales. Editing an old sale that never had a type is still allowed; a typed sale cannot be blanked. | New Entry → Save | `handleSave` |

## Added 4 Dec 2026

| Feature | Where | Entry points |
|---|---|---|
| Total Cash card = Net + Expenses − Water & Electricity for the range. Water/electricity = expenses whose category matches `/water\|electric/i`. | Reports → Check a Week (`#rangeTotalCash`) | `computeRangeTotals` (returns `utilities`, `totalCash`), `renderRangeStats` |

## Earlier features (13 Nov 2026)

| Feature | Where | Entry points |
|---|---|---|
| This Week All Paid (locks a date range) | Reports → Check a Week | `handleMarkWeekPaid`, `isDateLocked`, `blockIfLocked` |
| Edit Week (special access: reason + Owner PIN, or app PIN if none set) | same card | `openWeekUnlock`, `confirmWeekUnlock` |
| Edit attendant name | Attendance row → Edit | `renameAttendant` |
| Hide / Unhide attendant | Attendance row → Hide; "Hidden attendants" chip | `hideAttendant`, `unhideAttendant`, `renderHiddenStaffList` |
| Activity Log | Reports | `logActivity`, `logAmountChange`, `renderActivityLog` |

## Files

- `index.html` — the whole app (~5,500 lines): CSS, HTML for five tabs, one login IIFE, then one main script.
- `sw.js` — offline cache. `CACHE_NAME` must be bumped on every deploy.
- `manifest.json`, icons — PWA shell.
- `ewenesu-carwash-pwa.zip` — old May bundle, not used by the app.

## How the code is laid out

Main script order matters: **safe-storage `var`s → constants → state (`let …`) → init/boot calls → functions → BOOT**.

- Any `let`/`const` that a boot-time render or write touches must sit in the constants/state block at the top. Putting it lower causes a silent crash that kills the rest of boot (blank tabs). This has happened more than once.
- `storageBooting` is `true` until the BOOT section; while it is, a failed write only shows the banner and never throws.
- `refreshAll()` is the central re-render hook for the Reports tab.
- Data has two layers: **working list** (`entries`, `expenses`, `attendance`) and **permanent history** (`historyEntries`, `historyExpenses`, `historyAttendance`). Every change writes both; reports read history. The working list is trimmed to this month + last month at start-up; paid history older than about a year is pruned (unpaid sales never are). Edit/delete must work for history-only records.
- The login/PIN screen is a self-contained IIFE at the top of the script. It exports `window.lkVerifyPin(pin)`, `lkHash(salt, pin)`, `lkRandSalt()` and `lkVerifyRecovery(code)`.

## Rules for any change

- **Never call `localStorage.setItem` directly for app data — use `persist(key, string)`.** It is what makes a full phone undo the whole tap instead of half-saving. (Only the login IIFE and the import keep their own handling.)
- Any function that adds, edits or deletes a sale, expense or attendance record must call `blockIfLocked(date)` first.
- Any code that adds, edits or deletes sales must take `autoBonusSnapshot(date…)` before the change and call `syncAutoBonus(snap)` after.
- Any commission figure must use `computeCommission(entries, netAfterTithe)`, never `commissionRatePercent` directly.
- Any user text put into `innerHTML` must go through `escHtml`; any value inside `onclick="…('…')"` through `escapeAttr`; ids in handlers as `${Number(e.id)}`.
- Any new owner-only action goes through `ownerGate(action)`.
- Call `logActivity(category, text)` after any successful change; for inputs that save on every keystroke use `logAmountChange`.
- New storage keys must use the `ewenesu_` prefix (that is what backups copy).

## Storage (localStorage)

- Sales: `ewenesu_entries`, `ewenesu_history_entries`, `ewenesu_revenue_log`, `ewenesu_vehicle_profiles`
- Expenses: `ewenesu_expenses`, `ewenesu_history_expenses`, `ewenesu_expense_categories`, `ewenesu_expense_category_amounts`
- Attendance: `ewenesu_attendance`, `ewenesu_history_attendance`, `ewenesu_staff`, `ewenesu_hidden_staff`, `ewenesu_attendant_salaries`
- Paid weeks: `ewenesu_paid_weeks` (`[{id, from, to, lockedAt, commissionRate (number or null), totals}]`), `ewenesu_paid_week_log` (`[{from, to, lockedAt, unlockedAt, reason}]`)
- Activity log: `ewenesu_activity_log` (`[{t, cat, text, k?, from?}]`, capped at 8,000)
- Commission: `ewenesu_commission_rate_percent` (current rate), `ewenesu_commission_rate_history` (`[{from, percent}]`, first `from` is '')
- Owner PIN: `ewenesu_owner_pin` (`{salt, hash}`; included in backups)
- Other settings: `ewenesu_layout_mode`, `ewenesu_sun_mode`, backup reminder timestamps
- Login (not in backups): `lk_auth`, `lk_auth_fail`
- The phone's browser allows about 5M characters for the whole site.

## Business rules

- Net = Gross Sales − Tithe (fixed 10%) − Commission (editable %, on sales after tithe) − Expenses − Salaries & Bonus.
- Total Cash (Check a Week) = Net + Expenses − Water & Electricity expenses in the range (categories ticked by the owner).
- Bonus: VT100 per vehicle from the 15th vehicle of the day, per attendant present.
- One expense per category per day.
- One shared 4-digit app PIN; auto-locks after 5 minutes idle. Optional Owner PIN for owner-only actions.

### Paid-week lock

- A date is locked if it falls inside any record in `ewenesu_paid_weeks`.
- Still allowed on locked dates: Add Payment (does not change sales or payout), renaming an attendant.
- Locking through today blocks further entries for today until reopened; the confirm dialog warns about it.
- A commission rate change made on a locked day starts the next day.

### Hide vs remove attendant

- Hidden names stay in `ewenesu_staff`; they are only filtered out of the daily list and still show on dates where they have a record.
- Remove deletes the person and their pending records (never records inside a paid week), and needs the Owner PIN when set.

### Activity log

- Read-only by design: no edit or clear in the UI. Importing a backup replaces it with the backup's log (plus an "imported" line).
- It cannot say who did something (one shared PIN).

## Known gotchas

1. **Timezone** — never use `toISOString()` for dates. Use `todayStr()` / `toLocalDateStr()`. Vanuatu is UTC+11, so UTC dates put morning entries on the previous day.
2. **Service worker** — forgetting to bump `CACHE_NAME` leaves phones on the old version. Since v13 a green "tap to update" bar appears after a deploy.
3. **Declaration order** — see "How the code is laid out".
4. **Storage full** — `persist()` throws an error with `storageFull: true` to stop the rest of a tap; a global error listener keeps it out of the console. Don't swallow it in new code unless the tap must carry on (see `exportBackup`, which uses `storageQuiet`).

## Working with Frank

- Short, direct requests. Build exactly what was asked; he flags unrequested extras. Do not touch other parts of the app.
- If scope is truly unclear, ask one focused question first.
- He tests on the real phone and replies with screenshots.
- Deploy: he has asked for changes to be pushed straight to `main`. He can also upload files through GitHub's web editor.

## Change checklist

1. Start from current `main`, not an old copy.
2. Make the targeted edit, following "Rules for any change".
3. Syntax-check the inline scripts and `sw.js` (`new Function(...)` in Node).
4. Boot the page in jsdom and confirm no errors.
5. Run a test written for the feature, plus checks that existing features still work.
6. Bump `CACHE_NAME` in `sw.js`.
7. Run `python3 tests/run_all.py` (all must pass). Commit, push to `main`, tell Frank to tap the green update bar (or close and reopen the app).

The jsdom test scripts are not stored in this repo; they are rewritten per session.

## Open items

- Phone confirmation of the 13 Nov and 28 Nov changes.
- Frank to set his Owner PIN (Reports → Owner PIN).
- Low audit items left: one-expense-per-category-per-day rule, 4-digit app PIN strength, PDF assumes weekends closed, manifest `"any maskable"` icon purpose, old zip in repo.
- Bigger options from the audit, not started (only if Frank asks): cloud backup/sync (Supabase), attendant per car, end-of-day cash-up, Share backup button, CSV export and multi-month P&L.
- Optional, only if Frank asks: lock indicator on entry cards.
