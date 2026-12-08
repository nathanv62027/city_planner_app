# City Planner

City Planner is an educational city-building game for your computer. You run a small town's budget and infrastructure: you lay out zones and roads, choose between cheaper and longer-lasting construction, and repair what wears out. Each month you see how those choices change the city's **budget (US $)**, **happiness (%)**, and **population (people)**.

**Who it is for:** English-speaking adults who want to learn how cities are planned, built, and paid for. You don't need any background in construction, civil engineering, or civics.

The game teaches *how infrastructure decisions affect a city as a whole*. It does not teach step-by-step construction methods or politics.

![Title screen with the New City, Continue, and Load buttons over a wireframe city skyline](docs/screenshots/title-screen.png)

---

## How to use it

### 1. Start a city
On the title screen:
- **New City** starts a small town in the middle of a 40 × 40 mile map.
- **Continue** opens your most recent save.
- **Load** lets you pick a save slot.

A new city starts with 100–1,000 people, 100% happiness, and a $25,000,000 budget.

### 2. Read the game screen

![Game screen: the to-do list on the left, the city map in the middle, and city statistics on the right](docs/screenshots/game-screen.png)

- **Top bar:** the Menu button, the in-game date (month and year), and a countdown to the next month. One month passes every 60 seconds of real time.
- **City To-do List (left):** repair tasks for infrastructure that has worn out, such as "Repair Asphalt road near Main St." Each task also shows as a red pin (!) on the map. **Review repair options** to choose a fix. You can also hire or fire public works staff here ($7,000 per staff member per month). More staff unlocks better options, such as concrete roads.
- **City map (middle):** your city, with color-coded zones:

  | Letter | Zone |
  |---|---|
  | **R** | Residential (green) |
  | **C** | Commercial (blue) |
  | **I** | Industrial (amber) |
  | **P** | Park (dark green) |

  Roads are gray. The line at the top of the map shows total road length (miles) and zoned land (acres).
- **City Statistics (right):** budget remaining ($), happiness (%), population (people), growth rate (% per month), monthly income and expenses ($ per month), city tier, and staff count.
- **Arrow buttons (❮ ❯)** collapse either side panel to give the map more room. A collapsed panel becomes a small preview card on the map; click the card to open the panel again.

### 3. Build and edit
Use the tools in the bottom-left corner of the map:

| Tool | What it does |
|---|---|
| **Select** | Click a zone or road to select it and see its size (acres) or length (miles). Then drag it to move it, or drag its handles to resize it. Dragging anything that isn't selected pans the map instead. |
| **Residential / Commercial / Industrial / Park** | Drag a rectangle to draw a zone. The outline is blue if the zone fits and red if it doesn't. Zones can't overlap each other or roads. |
| **Road** | Drag a straight line (horizontal or vertical, at least 660 feet long). Roads can cross other roads. |
| **Bulldoze** | Click a zone or road to remove it. This is free and instant. The Delete key does the same for a selected item. |

When you finish drawing, a **project proposal** shows the cost ($), construction time (months), and lifetime (years). Press **Build** to pay up front, or **Cancel** to pay nothing. New work shows "Building · N months" on the map until it is done. You can't start a project that costs more than your remaining budget.

Example: a 60-acre residential zone costs about $2,400,000 and takes about 13 months to build.

### 4. Move around the map

| Action | How |
|---|---|
| Zoom | Two-finger scroll on a trackpad, the mouse wheel, the **+ / −** buttons (bottom-right), or the + and − keys |
| Pan | Click and drag the map, right-drag with any tool, or the arrow keys |

### 5. Watch the trade-offs
- **Cheap vs. expensive:** asphalt roads cost about $3,000,000 per mile and last about 15 years. Concrete roads cost about $5,000,000 per mile and last about 30 years, but need 2 staff members.
- **Disrepair:** infrastructure older than its lifetime is in disrepair. That lowers happiness, doubles its upkeep, and adds a repair task.
- **Happiness drives growth:** above 50% happiness the population grows (up to +5% per month); below 50% it shrinks (down to −5% per month).
- **Going broke hurts:** if the budget drops below $0, no new projects can start and happiness falls 5 percentage points each month.

### 6. Pause, save, and settings
Press **Menu** (top-left) or **Esc** to pause the game. The clock stops while paused. From the menu you can:
- **Resume** the game.
- **Save Game** or **Load Game:** 3 save slots plus an autosave every 12 in-game months.
- Change **Settings:** dark or light theme, and autosave on or off.
- **Quit to Title.**

---

## How to run it

City Planner is a desktop app, not a website, so there is no GitHub Pages address. You run it with Python on your own computer.

### What you need
- **Python 3.10 or newer**, with **Tkinter** (Python's built-in window toolkit).
  - **Mac and Windows:** the installer from [python.org](https://www.python.org/downloads/) includes Tkinter. On Windows, check "Add python.exe to PATH" during install.
  - **Linux:** you may need to install Tkinter separately, for example `sudo apt install python3-tk`.
- **No other packages.** There is nothing to `pip install`.

To check your version, run `python3 --version` (Mac) or `python --version` (Windows).

### Download and start
```bash
git clone https://github.com/nathanv62027/city_planner_app.git
cd city_planner_app
```

Then start the game:

| Computer | Command |
|---|---|
| Mac / Linux | `python3 app.py` |
| Windows | `python app.py` |

The window opens to the title screen. Your saves are stored as JSON files in a `saves/` folder next to `app.py`.

### Testing options (for developers)
These options make it quicker to test the game:

| Option | Effect |
|---|---|
| `--fast` | 1 month passes every 2 seconds instead of 60 seconds |
| `--population N` | Start the new city with N people |
| `--budget N` | Start the new city with N US dollars |

Example: `python3 app.py --fast --population 300000`

To run the automated tests:
- Mac / Linux: `python3 -m unittest -v`
- Windows: `python -m unittest -v`

---

## Project files
- [spec.md](spec.md): full game rules, formulas, and validation cases
- [PLAN.md](PLAN.md): the phase-by-phase build plan
- `game/`: simulation logic (no window code)
- `ui/`: screens and the map
- `tests/`: unit tests

Built by Nathan, Easton, and Alex for CCE 270.
