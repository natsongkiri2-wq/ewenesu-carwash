# Handoff — Ewenesu Car Wash Register

Last updated: 28 Nov 2026. Read this before changing anything.

## Where things stand

- Live at https://natsongkiri2-wq.github.io/ewenesu-carwash/ (GitHub Pages, deploys from `main`).
- Owner: Frank (GitHub `natsongkiri2-wq`). Used daily on a phone at the wash bay, offline.
- `main` is the source of truth. Service worker cache is `ewenesu-carwash-v13`.
- Everything below is deployed. Nothing is half-built.

### Added on 28 Nov 2026, third push (audit medium items)

| Change | Entry points in `index.html` / `sw.js` |
|---|---|
| Auto bonus follows the car count: adding, editing, deleting or undoing a sale moves the bonus of everyone present whose bonus is still at the automatic figure (hand-typed bonuses are left alone; paid weeks skipped). Logged. | `autoBonusSnapshot`, `syncAutoBonus` (called in `handleSave`, `deleteEntry` + undo) |
| Owner PIN (optional, off until Frank sets it on Reports → Owner PIN). When set, reopening a paid week, removing an attendant and importing data need it instead of the app PIN. Setting it needs the app PIN; changing needs the current Owner PIN; forgotten → reset with the app's recovery code. 5 wrong → 30 s wait. Key `ewenesu_owner_pin` = `{salt, hash}` (in backups). | `ownerGate`, `askPin`, `setupOwnerPin`, `resetOwnerPinWithRecovery`, `verifyOwnerPin`; login IIFE now also exports `lkHash`, `lkRandSalt`, `lkVerifyRecovery` |
| Editing a salary only changes the person's default when it's their most recent day. | `hasLaterAttendance`, `updateAttPay` |
| Quick-add expense with no amount on file asks for the amount instead of saving VT 0. | `toggleQuickExpense` |
| Excel keeps plates like 02408 as text (plain numbers stay numbers). | `buildAndDownload` |
| Activity log keeps 8,000 lines (was 3,000) and can be downloaded as CSV. | `ACTIVITY_LOG_MAX`, `downloadActivityLogCSV` |
| Green "New version ready — tap to update" bar after a deploy; update check whenever the app comes back on screen. SW: app page network-first with a 3 s limit (then the saved copy); CDN files cached one by one so one failure can't block an update. | SW registration block; `sw.js` |

**Rule:** any new code that adds, edits or deletes sales must take `autoBonusSnapshot(date…)` before and call `syncAutoBonus(snap)` after. Any new owner-only action goes through `ownerGate(action)`.

### Added on 28 Nov 2026, second push (audit high-priority items)

| Change | Entry points in `index.html` |
|---|---|
| Commission rate history: a rate change applies from today on (tomorrow if today is in a paid week); earlier dates keep their rate. All totals, Excel and PDF use each sale's own date's rate; a mixed range is labelled e.g. "Commission (10% / 20%)". Paid weeks with a stored `commissionRate` keep it. New key `ewenesu_commission_rate_history` = `[{from, percent}]` (first `from` is ''). | `commissionRateOn`, `computeCommission`, `updateCommissionRate` |
| Outstanding (Revenue tab, PDF) adds up what each sale owes; overpayments no longer cancel debts. | `amountOwed`, `renderRevenueTab`, `analyzeMonthlyPerformance` |
| Unpaid sales are never pruned from history, however old; an unpaid sale that had already dropped out is put back from the working list. | `pruneOldHistory` |
| All names, plates, notes, categories and dates are HTML-escaped; `escapeAttr` now escapes for JS-in-attribute (quotes, backslashes, < > &). | `escHtml`, `escapeAttr` |
| Asks the browser to keep the app's data (`navigator.storage.persist()`); result shown on the storage meter. | end of boot, `renderStorageMeter` |

**Rule:** any new commission figure must use `computeCommission(entries, netAfterTithe)`, never `commissionRatePercent` directly. Any user text put into `innerHTML` must go through `escHtml`; any value inside `onclick="…('…')"` through `escapeAttr`.

### Added on 28 Nov 2026 (from the 28 Nov audit — the three "must fix" items)

| Change | Entry points in `index.html` |
|---|---|
| Safe saves: every write goes through `persist()`. If the phone's storage is full, all writes from that tap are undone, memory is reloaded from storage, a popup + red banner say the change was NOT saved. A failure during start-up never stops the script. | `persist`, `handleStorageFull`, `reloadAppState` (top of main script, `var`s on purpose) |
| Safe import: file must have `app: 'Ewenesu Car Wash Register'`; a safety copy of current data downloads first; if writing fails part-way the device's own data is put back. | `handleImportBackup`, `collectAppData`, `downloadBackupFile` |
| Less storage: working lists keep this month + last month only (older records that are in history are dropped from the working list at start-up); empty service amounts are no longer stored. One year at 25 cars/day went from ~5.3M to ~2.3M characters. | `trimWorkingLists`, `compactEntryField` |
| Storage meter on Reports (under the Import button). | `renderStorageMeter` |
| Sales entries that are only in history (older than last month) can now be deleted too, same as expenses. | `deleteEntry` |

Not yet confirmed by Frank on the phone.

### Added on 13 Nov 2026

| Feature | Where | Entry points in `index.html` |
|---|---|---|
| This Week All Paid (locks a date range) | Reports → Check a Week | `handleMarkWeekPaid`, `isDateLocked`, `blockIfLocked` |
| Edit Week (special access: app PIN + reason) | same card | `openWeekUnlock`, `confirmWeekUnlock`, `window.lkVerifyPin` |
| Edit attendant name | Attendance row → Edit | `renameAttendant` |
| Hide / Unhide attendant | Attendance row → Hide; "Hidden attendants" chip | `hideAttendant`, `unhideAttendant`, `renderHiddenStaffList` |
| Activity Log | Reports, above the download buttons | `logActivity`, `logAmountChange`, `renderActivityLog` |

These were tested with jsdom scripts only. **Not yet confirmed by Frank on the phone** — if he reports something odd, start there.

## Files

- `index.html` — the whole app (~4,950 lines): CSS, HTML for five tabs, one login IIFE, then one main script.
- `sw.js` — offline cache. `CACHE_NAME` must be bumped on every deploy.
- `manifest.json`, icons — PWA shell.
- `ewenesu-carwash-pwa.zip` — old bundle, not used by the app.

## How the code is laid out

Main script order matters: **constants → state (`let …`) → init/boot calls → functions**.

- Any `let`/`const` that a boot-time render touches must sit in the constants/state block at the top. Putting it lower causes a silent crash that kills the rest of boot (blank tabs). This has happened more than once.
- `refreshAll()` is the central re-render hook for the Reports tab.
- Data has two layers: **pending / working list** (`entries`, `expenses`, `attendance`) and **permanent history** (`historyEntries`, `historyExpenses`, `historyAttendance`). Every change writes both; reports read history. The working list is trimmed to this month + last month at start-up (`trimWorkingLists`); history older than about a year is pruned. Edit/delete must work for history-only records.
- **Never call `localStorage.setItem` directly for app data — use `persist(key, string)`.** It is what makes a full phone undo the whole tap instead of half-saving. (The login IIFE and the import keep their own handling.)
- The login/PIN screen is a self-contained IIFE at the top of the script. Its only export is `window.lkVerifyPin(pin)`.

## Storage (localStorage)

All app data uses the `ewenesu_` prefix, which is what Export/Import Full Backup copies. Any new key must use the prefix.

- Sales: `ewenesu_entries`, `ewenesu_history_entries`, `ewenesu_revenue_log`, `ewenesu_vehicle_profiles`
- Expenses: `ewenesu_expenses`, `ewenesu_history_expenses`, `ewenesu_expense_categories`, `ewenesu_expense_category_amounts`
- Attendance: `ewenesu_attendance`, `ewenesu_history_attendance`, `ewenesu_staff`, `ewenesu_hidden_staff`, `ewenesu_attendant_salaries`
- Paid weeks: `ewenesu_paid_weeks` (`[{id, from, to, lockedAt, commissionRate, totals}]`), `ewenesu_paid_week_log` (`[{from, to, lockedAt, unlockedAt, reason}]`)
- Activity log: `ewenesu_activity_log` (`[{t, cat, text, k?, from?}]`, capped at 3,000)
- Settings: `ewenesu_commission_rate_percent` (current rate), `ewenesu_commission_rate_history`, `ewenesu_layout_mode`, `ewenesu_sun_mode`, backup reminder timestamps
- Owner PIN: `ewenesu_owner_pin` (`{salt, hash}`)
- Login (not in backups): `lk_auth`, `lk_auth_fail`

## Business rules

- Net = Gross Sales − Tithe (fixed 10%) − Commission (editable %, on sales after tithe) − Expenses − Salaries & Bonus.
- Bonus: VT100 per vehicle from the 15th vehicle of the day, per attendant present.
- One expense per category per day.
- One shared 4-digit PIN for the whole app; auto-locks after 5 minutes idle.

## Rules for the new features

**Paid-week lock**
- A date is locked if it falls inside any record in `ewenesu_paid_weeks`.
- Every function that adds, edits or deletes a sale, expense or attendance record checks the lock first. **Any new function that changes those records must call `blockIfLocked(date)` too.**
- Still allowed on locked dates: Add Payment (does not change sales or payout), renaming an attendant.
- Locking through today blocks further entries for today until reopened; the confirm dialog warns about it.
- Unlock uses the shared app PIN, so anyone with the PIN can unlock. Frank was offered a separate owner PIN and has not asked for it.

**Hide attendant**
- Hidden names stay in `ewenesu_staff`; they are only filtered out of the daily list. They still show on dates where they have a record.
- Remove is different: it deletes the person and their pending records (but never records inside a paid week).

**Activity log**
- Call `logActivity(category, text)` after any successful change. For inputs that save on every keystroke, use `logAmountChange` so a run of typing becomes one line.
- Read-only by design: no edit or clear in the UI.
- It cannot say who did something (one shared PIN).

## Known gotchas

1. **Timezone** — never use `toISOString()` for dates. Use `todayStr()` / `toLocalDateStr()`. Vanuatu is UTC+11, so UTC dates put morning entries on the previous day.
2. **Service worker** — forgetting to bump `CACHE_NAME` leaves phones on the old version. Since v13 a green "tap to update" bar appears after a deploy; closing and reopening still works too.
3. **Declaration order** — see "How the code is laid out".
4. **Names in `onclick`** — attendant and category names are injected into inline handlers through `escapeAttr`. Keep using it.

## Working with Frank

- Short, direct requests. Build exactly what was asked; he flags unrequested extras. Do not touch other parts of the app.
- If scope is truly unclear, ask one focused question first.
- He tests on the real phone and replies with screenshots.
- Deploy: he has asked for changes to be pushed straight to `main`. He can also upload files through GitHub's web editor.

## Change checklist

1. Start from current `main`, not an old copy.
2. Make the targeted edit.
3. Syntax-check the inline script (`new Function(...)` in Node).
4. Boot the page in jsdom and confirm no errors.
5. Run a test written for the feature, plus checks that existing features still work.
6. Bump `CACHE_NAME` in `sw.js`.
7. Commit, push to `main`, tell Frank to tap the green update bar (or close and reopen the app).

The jsdom test scripts are not stored in this repo; they are rewritten per session.

## Open items

- Phone confirmation of the 13 Nov features (see top).
- Phone confirmation of the 28 Nov changes.
- All audit "must fix", high and medium items are done. Low items left: one-expense-per-category-per-day rule, 4-digit app PIN strength, PDF assumes weekends closed, manifest icon purpose, old zip in repo.
- Bigger options from the audit, not started: cloud backup/sync (Supabase), attendant per car, end-of-day cash-up, Share backup button, CSV/multi-month P&L.
- Optional, only if Frank asks: lock indicator on entry cards.
