# Build Plan: City Planner (phased)

## Context
spec.md defines a Python + Tkinter desktop sim with a pause/save menu, growth visuals, 2D/3D isometric map, budget/happiness/population formulas, and 22 validation cases. This plan builds the app in 8 phases. Each phase ends with steps the team can run to check it works before it is pushed.

Decisions made with the user:
- Automated tests use Python's built-in `unittest` (nothing to install).
- The app must run on both Mac (`python3 app.py`) and teammates' Windows machines (`python app.py`).

## How "both commands work"
The command depends on the computer, not the app. Python is named `python3` on Mac and `python` (or `py`) on Windows. The app only needs to be plain Python 3 that runs on both:
- Target **Python 3.10+**. Your Mac has 3.15 and Tk 9.0; teammates may have older versions and Tk 8.6. Avoid newer-only syntax and Tk 9-only widgets.
- Use `pathlib` paths relative to `app.py`, so `saves/` works from any folder on any OS.
- Add `#!/usr/bin/env python3` at the top of app.py.
- Phase 1 updates spec.md: "started with `python app.py` (Windows) or `python3 app.py` (Mac)", and the same for validation case 1.
- Optional, Mac only: add `alias python=python3` to `~/.zshrc` so `python app.py` also works for you.
- Every check step below lists both commands. Shown as `py3 app.py` = `python3 app.py` (Mac) / `python app.py` (Windows).

## Code layout (logic separate from UI so it can be tested without opening windows)
```
app.py                  entry point; parses dev flags; starts Tk
game/                   pure Python, no tkinter imports
  state.py              GameState, Zone, Road, Infrastructure, Staff (dataclasses)
  sim.py                monthly tick: happiness, population rate, budget
  catalog.py            infrastructure types: cost $, lifetime years, upkeep, cheap/expensive, staff-unlocked
  todo.py               generates to-do items (needs) with map locations
  growth.py             city tiers + per-zone development level
  saves.py              JSON save/load, 3 slots + autosave, error handling
  units.py              formatting helpers: $1,000,000 / 1,234 people / 5.0% per month / 0.25 miles / 2.5 acres
ui/
  theme.py              dark/light palettes, fonts (spec VISUAL STYLE)
  title_screen.py, game_screen.py, stats_panel.py, todo_panel.py
  map_2d.py, map_iso.py, pause_menu.py, save_load_screen.py, tooltips.py
tests/                  test_sim.py, test_growth.py, test_saves.py, ... (unittest)
.gitignore              saves/, __pycache__/
```
**Dev flags for testing** (keep them out of the normal game): `--fast` (1 month = 2 seconds instead of 60), `--population N` (start with N people), `--budget N`. These make the 12-month autosave and the skyscraper checks testable in seconds.

## Routine at the end of every phase
1. Run the unit tests: `python3 -m unittest -v` (Mac) / `python -m unittest -v` (Windows). All tests must pass.
2. Run the app and work through the phase's checklist below.
3. Run every spec.md validation case that the phase makes possible (listed per phase; earlier ones too).
4. Ask one Windows teammate to pull and run the same checks.
5. Commit + push (per AGENTS.md), with the prompt-log entry in the same commit.

---

## Phase 1: Skeleton and title screen
Build: folder layout, `.gitignore`, `ui/theme.py` (dark palette), skyline background image on the title screen (`assets/title_background.png`), collapsible to-do and statistics panels with preview cards on the map, `app.py` window (about 1280×800 pixels, resizable), title screen with New City / Continue / Load. Continue and Load are greyed out until a save exists. New City opens an empty game screen: top bar (menu button, date), left quarter (to-do list), center half (blank map canvas), right quarter (stats). spec.md run-command update.
Tests: `tests/test_smoke.py` checks that every `game/` module imports.
Check:
- [ ] `py3 app.py` opens a dark title screen reading "City Planner".
- [ ] Continue and Load are disabled; New City opens the 3-column game screen.
- [ ] Resize the window: the panels keep their 1/4, 1/2, 1/4 widths.
- [ ] Click each panel's arrow: the map widens and a preview card appears in its top corner. Click the card: the panel comes back. Collapse both: the map fills the width.
- [ ] A Windows teammate gets the same result with `python app.py`.
Validation cases: 1, 17.

## Phase 2: Simulation core and stats
Build: `state.py`, `sim.py`, `units.py`. New city: random 100–1,000 people, 100% happiness, $25,000,000. A Tk `after()` clock ticks once a month (every 60 seconds; every 2 seconds with `--fast`). The stats panel shows budget ($), happiness, population (people), rate (% per month), income and expenses ($ per month), city tier, and the date (month and year). A simple pause toggle on the Esc key (the full menu comes in Phase 5).
Tests: `test_sim.py` covers the happiness formula and its 0–100% limits, rate at 100/50/0% happiness (+5 / 0 / −5% per month), population rounding, income example ($150,000 per month at 1,000 people and 100% happiness), and negative budget dropping happiness 5 percentage points per month.
Check:
- [ ] Start 5 new cities: population is always 100–1,000 people; happiness 100%; budget $25,000,000.
- [ ] Wait 60 seconds (real time): the date moves forward 1 month and the stats change.
- [ ] `py3 app.py --fast --population 1000`: monthly income is $150,000 before upkeep in the first month.
- [ ] Press Esc: the date stops changing. Press Esc again: it resumes.
Validation cases: 1–3, 8, 9.

## Phase 3: 2D map and editing
Build: `map_2d.py`. Grid scale: 1 cell = 330 feet (1/16 mile) per side, so 1 cell ≈ 2.5 acres; map is 640 × 640 cells (40 × 40 miles). Pan and zoom work with a trackpad (Tk 9 `<TouchpadScroll>`) and a mouse. Draw zones (residential green, commercial blue, industrial amber, park dark green) by dragging. Select a zone to move or resize it by its corner handles. Draw roads cell to cell. Zoom with the mouse wheel, pan by dragging empty space (or right-drag), compass in the top-right corner. Labels show zone size in acres and road length in miles.
Tests: `test_map_geometry.py` covers cell↔acres/miles conversion, zone overlap rejection, and road length.
Check:
- [ ] Draw one zone of each type: correct colors, size label in acres.
- [ ] Move and resize a zone; zones can't overlap.
- [ ] Draw a road 16 cells long: the label reads 1.00 miles.
- [ ] Zoom and pan stay smooth with about 50 zones and roads (no visible lag).
Validation cases: 1–3, 8, 9.

## Phase 4: Infrastructure, to-do list, trade-offs
Build: `catalog.py` with real-world lifetimes from spec (asphalt road 15 years vs concrete 30 years, bridge 50 years, water main 50–75 years, sewer 50 years, streetlights 20 years) and cheap/expensive options with costs ($) and upkeep (0.5% of cost per month). `todo.py` generates needs (for example "water main break on W 3rd St") shown as cards on the left and as round pins on the map; clicking either highlights both. Build/repair actions with a spending limit. Infrastructure ages each month; when its age passes its lifetime it is in disrepair (upkeep doubles, it shows red on the map, happiness drops). Utility coverage per zone feeds happiness. Hire/fire staff ($7,000 per staff member per month); more staff unlocks better options.
**Construction cost and time (added Dec 4):** building a zone or road is no longer instant.
- When the user finishes drawing a zone or road, a notice shows what it will cost ($) and how long it will take (months), with Build and Cancel. Build pays the cost right away (spending limit applies).
- While under construction, the zone or road shows on the map with an "Under construction" look and the months left; it doesn't count for growth, utilities, or road access until it's done. The to-do preview can show the next project to finish.
- Use realistic costs and times (user's choice), and raise the starting budget and income to match, e.g. starting budget $25,000,000 and tax per resident closer to real city revenue (about $150 per resident per month). Update spec.md CALCULATIONS and validation cases 2 and 9 when these change. Starting estimates to check during Phase 4:

    | Project | Cost | Time |
    |---|---|---|
    | Road (2-lane, asphalt) | about $3,000,000 per mile | about 2 months + 6 months per mile |
    | Road (2-lane, concrete, lasts longer) | about $5,000,000 per mile | about 3 months + 8 months per mile |
    | Residential zone (grading, local streets, water/sewer hookups) | about $40,000 per acre | about 4 months + 1 month per 7 acres |
    | Commercial zone | about $60,000 per acre | about 6 months + 1 month per 5 acres |
    | Industrial zone | about $50,000 per acre | about 6 months + 1 month per 6 acres |
    | Park | about $25,000 per acre | about 3 months + 1 month per 10 acres |

  Example: a 60-acre residential zone costs about $2,400,000 and takes about 13 months (13 minutes of play at normal speed).
- Moving a finished zone or road remains free. Adding zone area is charged at the normal construction rate; shrinking a finished residential zone costs $25,000 per removed 2.5-acre grid cell and is immediate. Shrinking other zone types and bulldozing remain free and instant.
- A zone expansion leaves the completed area in service and marks only the planned new footprint as under construction in both map views. A target with active construction cannot start another project until its current project completes.
- The starter town is already built.
Tests: `test_catalog.py` (lifetimes, upkeep), `test_disrepair.py` (aging, doubled upkeep, happiness drop), and spending limit refused.
Tests also: `test_construction.py` (cost and time formulas for each type and size, cost paid on Build, nothing charged on Cancel, project finishes after the right number of months, unfinished projects don't count).
Check:
- [ ] To-do items appear as cards and as matching pins on the map.
- [ ] Fix an item with the cheap option and then the expensive one: costs and lifetimes differ and are labeled ($, years).
- [ ] `--budget 1000`: an expensive project can't be started (the button is disabled with a message).
- [ ] `--fast`: a 15-year asphalt road goes into disrepair after 180 months (about 6 minutes at `--fast`). Happiness drops and expenses rise.
- [ ] Hiring staff unlocks a new option and adds $7,000 per month to expenses.
- [ ] Draw a 60-acre residential zone: a notice shows about $2,400,000 and about 13 months; Cancel adds nothing and charges nothing; Build charges the cost.
- [ ] `--fast`: the new zone shows "Under construction" and finishes after its months have passed.
Validation cases: 1–3, 8–11.

## Phase 5: Pause menu, saves, settings
Build: `pause_menu.py` (menu button and Esc open it; the game screen dims; "Paused" label; the clock stops), Resume / Save Game / Load Game / Settings / Quit to Title. `saves.py`: 3 slots plus autosave as JSON in `saves/`. Each slot shows city name, date, population, budget, and real save time. Overwriting asks for confirmation. Autosave every 12 in-game months and on Quit to Title. Quit asks to save if there are unsaved changes. A damaged or missing file shows an error dialog. Title screen Continue/Load now work. Settings: theme, default map view, autosave on/off (stored in `saves/settings.json`).
The selected 3D default is persisted in settings; it takes effect when Phase 7 adds the isometric view.
Tests: `test_saves.py` covers a save→load round trip giving an identical GameState, a damaged JSON raising a friendly error, slot metadata, and autosave timing.
Check:
- [ ] Open the menu and wait 2 minutes: nothing changes; Resume restarts the clock.
- [ ] Save to slot 1, build a road, load slot 1: the road is gone and the stats match.
- [ ] `--fast`: after 12 months (about 24 seconds) the autosave slot shows a new time.
- [ ] Open a save file in a text editor, delete half of it, then load it: an error message appears and the app keeps running.
- [ ] Quit to Title, then Continue: the latest save opens.
Validation cases: 1–11.

## Phase 6: City growth (logic + 2D visuals)
Build: `growth.py`. City tier from population: Village (under 2,500 people), Town (2,500 to 25,000 people), City (25,000 to 250,000 people), Metropolis (over 250,000 people). Zone score from road access, utilities, and nearby repair. A zone moves up at most one level per 6 months, capped by the tier, and moves down after 6 months of neglect. In 2D the zone gets a darker color and a building-level icon. The stats panel shows the tier.
Tests: `test_growth.py` covers tier boundaries, the cap, the 6-month step limit, and moving down after neglect.
Check:
- [ ] `--fast --population 1000`: commercial zones stay at level 1 (small shops).
- [ ] `--fast --population 300000`, well-served zone: it climbs one level about every 12 seconds (6 months) up to the top.
- [ ] Same city, let a zone's roads fall into disrepair: it stops climbing and then drops a level.
Validation cases: 1–12, 14.

## Phase 7: 3D isometric view
Build: `map_iso.py` uses an isometric projection of the same grid. Each zone is drawn as buildings: extruded boxes with 3 shaded faces, height from development level (1 story → 20+ stories), drawn back to front so nearer buildings cover farther ones. Residential buildings represent one home per 50 people, allocated across completed residential zones by area, and vary between 1- and 2-story houses. A toggle button on the map and the V key switch views and keep the same zoom and center. Clicking in 3D opens an info popup only, with no editing. Settings "default map view" is applied.
Tests: `test_iso.py` covers grid↔screen projection round trip and draw-order sorting.
Check:
- [ ] Press V: the 3D view shows the same city at the same zoom and center. Press V again: back to 2D.
- [ ] `--population 300000` with developed zones: skyscrapers show in commercial zones. `--population 1000`: only 1–2 small shops.
- [ ] `--population 1000`: residential zones show 20 homes total, with a mix of 1- and 2-story houses.
- [ ] Clicking in 3D shows info; dragging doesn't move zones.
- [ ] Zoom and pan stay smooth with about 50 zones.
Validation cases: 1–15.

## Phase 8: Polish, tooltips, balance, final validation
Build: `tooltips.py` adds plain-English hover tips for civil terms. Finish the light theme. Visual pass to match spec VISUAL STYLE (rounded panels, spacing, one blue accent). Check every on-screen number goes through `units.py`. Balance pass on starting dollar values (spec says to tune them in playtesting); any value changes go back into spec.md.
Tests: `test_units.py` covers every formatter adding its unit label; `test_tooltips.py` covers glossary matching and hover display.
Check:
- [ ] Hover over "storm sewer" and other terms: a tooltip appears.
- [ ] Switch between light and dark themes in Settings; the choice is kept after restart.
- [ ] Go through every screen: every number has a unit (case 16).
- [ ] Play 20 minutes at normal speed: the city can grow without the budget running out right away.
- [ ] Run all 22 validation cases on Mac AND on a Windows machine.
Validation cases: 1–22.

---

## Team workflow
After each phase, stop for review. The team runs the phase's checks (Mac and Windows), then commits and pushes and starts the next phase.
