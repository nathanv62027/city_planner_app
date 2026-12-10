# City Planner

City Planner is an educational city-building game for your computer. You run a small town's budget and infrastructure: you lay out zones and roads, choose between cheaper and longer-lasting construction, and repair what wears out. Each month you see how those choices change the city's **budget (US $)**, **happiness (%)**, and **population (people)**.

**Who it is for:** English-speaking adults who want to learn how cities are planned, built, and paid for. You don't need any background in construction, civil engineering, or civics.

The game teaches *how infrastructure decisions affect a city as a whole*. It does not teach step-by-step construction methods or politics.

![Title screen with the New City, Continue, and Load buttons over a wireframe city skyline](docs/screenshots/title-screen.png)

---

## How to use it

### 1. Start a city
On the title screen:
- **New City** starts a small town in the middle of a 40 × 40 mile map, with a short tutorial (see below).
- **Continue** opens your most recent save.
- **Load** lets you pick a save slot.

A new city starts with 100–1,000 people, 100% happiness, a $8,000,000 budget, and a 100% tax rate.

**Tutorial:** the town starts with Main St, shops (C), a park (P), and factories (I), but no homes. A card at the top of the City Actions panel asks you to:
1. Build a residential zone. The card says how many acres it takes to house everyone (25 people per 2.5-acre cell).
2. Build a road.

These first two projects cost the usual amount but are built right away. The clock doesn't run until you finish both steps and press **Start the clock**.

![New city tutorial: a tutorial card at the top of the City Actions panel, and a town with shops, a park, and factories but no homes](docs/screenshots/tutorial.png)

### 2. Read the game screen

![Game screen: the City Actions panel on the left, the city map in the middle with a selected residential zone under construction, and city statistics on the right including housing capacity](docs/screenshots/game-screen.png)

- **Top bar:** the Menu button, the in-game date (month and year), a countdown to the next month, and **speed buttons**. One month passes every 30 seconds of real time at 1×; choose ½× (60 seconds), 2× (15 seconds), or 3× (10 seconds) to slow down or speed up.
- **City Actions (left):** repair tasks for infrastructure that has worn out, such as "Repair Asphalt road near Main St." Each task also shows as a red pin (!) on the map. **Review repair options** to choose a fix. You can also hire or fire public works staff here ($7,000 per staff member per month). More staff unlocks better options, such as concrete roads.
  Below the staff buttons are the **budget tools**: the **tax rate** (− / + buttons, 50% to 150%) and **Borrow with a bond…**.
- **City map (middle):** your city, with color-coded zones:

  | Letter | Zone |
  |---|---|
  | **R** | Residential (green) |
  | **C** | Commercial (blue) |
  | **I** | Industrial (amber) |
  | **P** | Park (dark green) |

  Roads are gray. The line at the top of the map shows total road length (miles) and zoned land (acres).
- **City Statistics (right):** budget remaining ($), happiness (%), population (people), **housing capacity** (your population vs. how many people your homes can hold, with a bar showing how full they are), **jobs** (filled vs. total jobs), the **demand meter** for homes (R), shops (C), and industry (I), growth rate (% per month), monthly income (property tax + business tax) and expenses (upkeep, staff, and bond payments) in $ per month, **debt** ($ owed on bonds), city tier, and staff count. Scroll the panel to see every row.
- **Arrow buttons (❮ ❯)** collapse either side panel to give the map more room. A collapsed panel becomes a small preview card on the map; click the card to open the panel again.

### 3. Build and edit
Use the tools in the bottom-left corner of the map:

| Tool | What it does |
|---|---|
| **Select** | Click a zone or road to select it and see its size (acres) or length (miles). Then drag it to move it, or drag its handles to resize it. Dragging anything that isn't selected pans the map instead. |
| **Residential / Commercial / Industrial / Park** | Drag a rectangle to draw a zone. The outline is blue if the zone fits and red if it doesn't. Zones can't overlap each other or roads. |
| **Road** | Drag a straight line (horizontal or vertical, at least 660 feet long). Roads can cross other roads. |
| **Bulldoze** | Click a zone or road to remove it. This is free and instant. The Delete key does the same for a selected item. |

When you finish drawing, a **project proposal** shows the cost ($), construction time (months), and lifetime (years). Press **Build** to pay up front, or **Cancel** to pay nothing. Work in progress is drawn with a **dashed outline** until it is done. When you enlarge a finished zone, only the added area gets a dashed outline; the existing part stays in use. Select it to see "Under construction" and the months left. You can't start a project that costs more than your remaining budget.

Example: a 60-acre residential zone costs about $2,400,000 and takes about 13 months to build.

### 4. Move around the map

| Action | How |
|---|---|
| Zoom | Two-finger scroll on a trackpad, the mouse wheel, the **+ / −** buttons (bottom-right), or the + and − keys |
| Pan | Click and drag the map, right-drag with any tool, or the arrow keys |
| 2D / 3D | The **3D View** button (bottom of the map) or the V key. The 3D view shows buildings growing as the city grows; parks show trees. Editing happens in 2D. |

### 5. Watch the trade-offs
- **Cheap vs. expensive:** asphalt roads cost about $3,000,000 per mile and last about 15 years. Concrete roads cost about $5,000,000 per mile and last about 30 years, but need 2 staff members.
- **Disrepair:** infrastructure older than its lifetime is in disrepair. That lowers happiness, doubles its upkeep, and adds a repair task.
- **Homes limit growth:** each completed 2.5-acre residential cell houses 25 people. Residents over capacity lower happiness by the same share (for example, 20% of people without homes = −20 percentage points).
- **Homes cost more than they pay; jobs pay the bills:** each housed resident pays $18 per month in property tax, but a 2.5-acre residential cell (25 people, $450 per month) costs about $500 per month to keep up. Each filled job pays $130 per month in business tax, so a commercial cell (22 jobs) brings in $2,860 per month. Industrial cells give 15 jobs each. A city of only homes loses money.
- **Jobs need workers:** half of your residents work. Unemployed workers lower happiness (0.5 points per 1% unemployed); jobs with no workers sit empty and pay nothing. Follow the **demand meter**: "High" means build more of that zone, "Too much" means you have more than the city can use.
- **Tax rate:** raising taxes above 100% brings in more money but costs 0.3 happiness points per point (150% = −15 points), which slows growth. Lowering them does the opposite.
- **Municipal bonds:** borrow $1,000,000 to $10,000,000 now and repay it monthly over 10 years (4.0% interest per year) or 20 years (4.5%). Example: $1,000,000 for 10 years costs about $10,125 per month, about $214,942 in interest in total. You can owe up to 10 years (120 months) of your current tax income.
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
| `--fast` | 1 month passes every 2 seconds instead of 30 seconds |
| `--population N` | Start the new city with N people |
| `--budget N` | Start the new city with N US dollars |
| `--skip-tutorial` | Start new cities as the full starter town, without the tutorial |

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
