******** SPEC.MD *********
-----------------------------------

## PURPOSE:
The purpose of this app is to help people learn about urban development, civil construction, and city planning. At the end of the day, we want users to learn what goes into planning, designing, and constructing the infrastructure around them.
Players will plan out when and where to place infrastructure. They will then be able to see the consequences of their decisions including how they impact population growth, city budget, and population happiness.
Players should be able to explain how infrastructure choices affect city growth, public budgets, and residents’ well-being.

## INPUTS:
- City Actions: The User chooses how to use budget to address city infrastructure needs, those needs being generated and given as tasks in the City Actions panel (left side of the screen). City infrastructure needs is all encompassing, including utilities, storm/sewer, roads, etc. Each infrastructure to-do item also appears as a pin on the map at the place it affects. The citywide housing-shortage task is not pinned to one location; its action selects the Residential tool.
- City Map: The User can choose how to organize their city, which is separated into different color coded areas representing city zones, rather than individual buildings. The user can move, shrink, and expand city zones, as well as roads. Editing zones, roads, and infrastructure is done in the 2D map view (see MAP VIEWS).
- Trade-offs: Cheap infrastructure will deteriorate faster, Expensive infrastructure lasts longer, and hiring more city engineer/public works staff will open more efficient options of infrastructure to the user, at the cost of additional staff. The user chooses between these and balances budget when presented with challenges.
- Pause Menu: The user opens the pause menu with a menu button or the Esc key to pause the game, save, load, change settings, or quit (see SAVE AND PAUSE MENU).
- Map View Toggle: The user switches the map between 2D and 3D with a button on the map or the V key.
- Tax Rate: The user sets the city's tax rate from the City Actions panel with − and + buttons, from 50% to 150% of the standard rate in steps of 5%. A higher rate brings in more money but makes residents less happy, so the city grows more slowly.
- Municipal Bonds: The user can borrow money with a bond ("Borrow with a bond…" in the City Actions panel) to pay for big projects now: $1,000,000, $2,000,000, $5,000,000, or $10,000,000, repaid in equal monthly payments over 10 years (4.0% interest per year) or 20 years (4.5% interest per year). This is how real cities pay for infrastructure.
- Game Speed: Speed buttons in the top bar, next to the countdown, set how fast time passes: ½× (1 month every 60 seconds), 1× (every 30 seconds, the default), 2× (every 15 seconds), or 3× (every 10 seconds).

## CALCULATIONS:
- City Happiness: Is a percentage, starts at 100%, gets smaller by percent of infrastructure in disrepair and percent lack of utilities, gets bonuses from green spaces, green buildings, green infrastructure, etc.
    - Happiness (%) = 100% − (% of infrastructure in disrepair) − (% of zones without full utility service) + green bonus (up to +10%) − unemployment penalty − tax-rate effect, then subtract the percent of residents over residential capacity. Keep the final value between 0% and 100%.
    - Unemployment penalty: 0.5 percentage points for every 1% of workers without a job. Example: 1,000 people with no jobs at all (100% unemployed) lose 50 points.
    - Tax-rate effect: 0.3 percentage points lost for every point the tax rate is above the standard 100%, and gained for every point below it. Example: 150% costs 15 points; 80% adds 6 points.
- City Population: Is an integer (people), starts at a random number between 100 and 1,000 people, and changes each month by the population rate. Residential capacity is a soft limit: population can exceed it, but residents over capacity are affected.
- Residential Capacity: Each completed residential grid cell (2.5 acres) supports 25 people. Total capacity is 25 times the number of completed residential cells. The percent of residents affected is (population above capacity ÷ total population) × 100. A residential shortage creates a task in the City Actions panel; new residential capacity counts once construction is complete.
- Jobs: Each completed commercial grid cell (2.5 acres) provides 22 jobs and each completed industrial cell provides 15 jobs. Half of the population works (workers = 50% of population). Filled jobs = the smaller of workers and jobs. Workers without a job are unemployed; jobs without workers sit empty and pay no business tax. Jobs count once construction is complete.
- Demand (the RCI meter): Each zone type has a demand from −1 (too much) to +1 (badly needed), shown as a bar and a word ("High", "Some", "Balanced", or "Too much"). Demand = (needed − have) ÷ the larger of the two.
    - Homes (R): needed = the larger of the population and the workers all jobs could employ (jobs ÷ 0.5), plus 10% headroom; have = residential capacity (people).
    - Shops (C) and Industry (I): needed = 0.25 jobs of each kind per resident (using the larger of population and housing capacity); have = commercial or industrial jobs.
- Population Rate: Is a decimal (change per month), dependent on city happiness. If city happiness is above 50%, amongst other factors, decimal is positive, otherwise negative.
    - Starting formula: Population Rate = (Happiness − 50) ÷ 1,000 per month. At 100% happiness the city grows 5% per month; at 0% it shrinks 5% per month.
    - New Population = Population × (1 + Population Rate), rounded to a whole number of people.
- Time: Month to month basis, 1 month passes every 30 seconds (real time) at 1× speed (60 seconds at ½×, 15 seconds at 2×, 10 seconds at 3×), city happiness, city population, population rate, and budget adjust at the end of each month. The game clock stops while the game is paused, and does not start until the new-city tutorial is finished.
- Infrastructure Lifetime: All infrastructure that the User implements has a lifetime (in years) before it deteriorates and is considered in disrepair. Use real world examples, for example:
    - Asphalt road (cheaper): about 15 years. Concrete road (more expensive): about 30 years.
    - Bridge: about 50 years with regular upkeep.
    - Water main: about 50 years (cast iron) to 75 years (PVC).
    - Storm/sanitary sewer pipe: about 50 years.
    - Streetlights: about 20 years.
- Budget: Is a dollar amount (US $), starts at $8,000,000, and updates every month:
    - Monthly Income = property tax + business tax, both multiplied by (tax rate ÷ 100%). There is no minimum income: an unhappy, shrinking, or jobless city earns less.
    - Property tax = $18 per housed resident per month (housed residents = the smaller of population and residential capacity; residents over capacity pay nothing).
    - Business tax = $130 per filled job per month.
    - Example: 1,000 housed people with 500 filled jobs at the standard 100% tax rate = $18,000 + $65,000 = $83,000 per month. At 105% it is $87,150 per month.
    - Why homes pay less than they cost: a residential cell (25 people) pays $450 per month in property tax against about $500 per month in upkeep, while a commercial cell (22 jobs) pays $2,860 per month against about $750 per month. Real cities find the same thing in cost-of-community-services studies: homes need more services than they pay for, so a healthy tax base needs a mix of homes, shops, and industry.
    - Monthly Expenses = upkeep for all infrastructure (about 0.5% of each item's build cost per month, doubled for items in disrepair) + staff salaries ($7,000 per staff member per month, about $84,000 per year) + bond payments.
    - New Budget = Budget + Monthly Income − Monthly Expenses − cost of projects started that month.
    - The user cannot start a project that costs more than the budget remaining. If the budget drops below $0, no new projects can start and happiness drops 5 percentage points each month until the budget is back above $0.
    - Bonds: issuing a bond adds its amount to the budget right away. Monthly payment = P × r ÷ (1 − (1 + r)^−n), where P is the amount borrowed, r is the yearly interest rate ÷ 12, and n is the number of months. Example: $1,000,000 over 10 years at 4.0% per year = about $10,125 per month, about $214,942 in total interest. Each payment pays that month's interest first, then the rest lowers the amount owed. A bond is removed once it is paid off.
    - Debt limit: the total owed on all bonds cannot be more than 120 months (10 years) of current tax income. Example: at $83,000 per month the limit is $9,960,000.
    - These dollar values were tuned with 20-year simulated playtests: an idle starter town roughly breaks even and then loses money once its roads wear out, a city that builds only homes runs out of money, and a city that follows the demand meter grows and stays solvent.
- Construction costs and times are estimates, paid when a project starts. The project is shown as under construction until its duration passes; unfinished projects do not count for road access or utility service. Building a new road or zone, or adding road length or zone area, is construction. Moving a finished item is free. Shrinking a finished residential zone is immediate and costs $25,000 per removed 2.5-acre grid cell; shrinking other zone types is free. Bulldozing is free and instant.
    - During a zone expansion, the existing finished area remains in service. The proposed added area is visibly marked as under construction and counts for capacity only after completion. A zone or road cannot start another project while one of its projects is active; the game explains that construction must finish first.
    - Asphalt road: about $3,000,000 per mile; about 2 months plus 6 months per mile; 15-year lifetime.
    - Concrete road: about $5,000,000 per mile; about 3 months plus 8 months per mile; 30-year lifetime. Requires 2 public works staff members.
    - Residential zone: about $40,000 per acre ($100,000 per 2.5-acre grid cell added); 4 months plus 1 month per 7 acres.
    - Commercial zone: about $60,000 per acre; 6 months plus 1 month per 5 acres.
    - Industrial zone: about $50,000 per acre; 6 months plus 1 month per 6 acres.
    - Park: about $25,000 per acre; 3 months plus 1 month per 10 acres.
    - A 60-acre residential zone costs about $2,400,000 and takes about 13 months.
- Infrastructure upkeep is 0.5% of its build cost per month, doubled while in disrepair. Road work uses asphalt or concrete; water mains use cast iron (50 years) or PVC (75 years), with PVC requiring 1 public works staff member; sewer pipes last 50 years; streetlights last 20 years. Hiring staff costs $7,000 per staff member per month. A damaged asset creates a repair task with priced, timed Build options.
- Order of each month: (1) budget changes by income minus expenses (including bond payments), using the population and happiness at the start of the month, and each bond's amount owed and months remaining go down; (2) population changes by the population rate; (3) the negative-budget happiness penalty is applied or cleared; (4) happiness and next month's population rate are recalculated.
- Development Level (for map visuals): see CITY GROWTH VISUALS.

## OUTPUTS:
- City Happiness or Happiness of the Population is decided by having both enough utilities being supplied and having as little infrastructure listed as deteriorated as possible.
- Population growth based off size of infrastructure construction/upgrades. The better the infrastructure, the more people will want to move there.
- City Growth on the Map: the city's growth is shown visually on the city map. A small city shows one or two small shops in its business district; a large city with a large population shows skyscrapers. See CITY GROWTH VISUALS.
- Residential shortage: when population exceeds completed residential capacity, a task in the City Actions panel shows how many people and what share of the population are over capacity. The same share lowers happiness in percentage points. The task's action selects the Residential tool in the 2D map.
- Every number shown to the user has a unit label (for example: $, people, %, per month, years, miles, acres, stories).

## CITY GROWTH VISUALS:
Buildings on the map show how developed each zone is. Two things decide a zone's development level:
1. City size sets the highest level any zone can reach:

    | City Tier  | City Population           | Commercial zones look like        | Residential zones look like    | Industrial zones look like |
    |------------|---------------------------|-----------------------------------|--------------------------------|----------------------------|
    | Village    | under 2,500 people        | 1-2 small shops (1 story)         | single-family houses           | small workshops            |
    | Town       | 2,500 to 25,000 people    | strip malls, main street (2-4 stories) | townhomes, small apartments | warehouses                 |
    | City       | 25,000 to 250,000 people  | mid-rise offices (5-15 stories)   | apartment blocks               | factories                  |
    | Metropolis | over 250,000 people       | downtown skyscrapers (20+ stories) | high-rise apartments          | industrial parks           |

2. Each zone's own condition decides how close it gets to that limit: road access, utility service (water, power, sewer), and whether nearby infrastructure is in good repair.
- A well-served zone moves up one level at most every 6 months, until it reaches the city's limit.
- A zone whose nearby infrastructure is in disrepair or that lacks utilities for 6 months moves down one level, so neglect is visible on the map.
- In 3D view, development shows as taller and denser buildings. In 2D view, it shows as a darker zone color and a small building-level icon in the zone.

## MAP VIEWS:
The map can be shown in 2D or 3D. Both views show the same city and keep the same zoom and center point when switching.
- 2D view (top-down): flat zones, roads, and utility lines on a light grid. This is the editing view: drawing and moving roads, resizing zones, and placing utilities happen here. Road lengths are shown in miles and zone sizes in acres.
    - Map scale: the map is a grid of 640 x 640 cells (40 miles x 40 miles). Each cell is 330 feet (1/16 mile) on a side, so one cell is 2.5 acres.
    - A new city starts with the tutorial (see TUTORIAL): a small town in the middle of the map with Main St, one commercial zone, one industrial zone, and a park, but no homes. The full starter town (Main St and Center Ave crossing, two residential zones, one commercial, one industrial, and a park) is used with the `--skip-tutorial` testing option.
    - Tools (bottom-left corner of the map, opposite the zoom buttons): Select, Residential, Commercial, Industrial, Park, Road, Bulldoze.
    - Zones are drawn by dragging a rectangle. Zones cannot overlap each other or a road.
    - Editing (Select tool): click a zone or road first to select it. Once selected, drag it to move it, or drag its corner or end handles to resize a zone or lengthen/shorten a road. Dragging anything that isn't selected pans the map instead, so nothing moves by accident. Clicking empty map space clears the selection.
    - Roads are straight (horizontal or vertical) and at least 2 cells (660 feet) long. Roads can cross other roads but cannot go through zones or run along another road. New roads get street names (1st St, 2nd St for east-west; 1st Ave, 2nd Ave for north-south).
    - Bulldoze, or the Delete key on a selected item, removes a zone or road.
    - While drawing, an outline shows where the zone or road will go (blue if it fits, red if it doesn't) with its size in acres or length in miles.
    - Completing a drawing opens a project proposal with available construction choices, cost, duration, and Build/Cancel. The project cannot be started if its cost exceeds the remaining budget.
    - A zone or road under construction is drawn with a dashed outline and no label. Selecting it shows "Under construction" and the months left in its info card.
    - During a zone expansion, the completed footprint remains visible and the added area is shown only as a dashed outline in the zone's color (no fill) until the project completes; its info card shows "Expanding" and the months left.
    - Finished assets age monthly. Assets past their lifetime are marked in disrepair and get a repair task with a matching map pin. Selecting a task or pin highlights and centers its asset.
    - The top of the map shows total road length (miles) and zoned land (acres).
- 3D view (isometric 2.5D): the map is tilted and buildings are drawn as extruded blocks with shaded sides, like a modern dark-mode map app. This view shows city growth. Residential buildings represent one home per 50 people, distributed among completed residential zones in proportion to their area, with a mix of one- and two-story houses. Parks show trees. Zones have no letters in 3D; their colors and buildings show the type. Roads fill their whole grid cells, as in 2D, so crossings and roads that meet join without gaps. Clicking a zone or building shows its information but does not edit it.
- Both views: a compass/north arrow in the top-right corner. Roads are plain (no center lines, no labels) and are drawn underneath zones so zone outlines are never covered.
- Labels: in the 2D view each zone shows its initial (R = residential, C = commercial, I = industrial, P = park) in the same color as its outline. Selecting a zone or road shows a small card just above it with its full label: zone type and size in acres, or street name and length in miles, plus "Under construction" or "Expanding" and the months left while it is being built.
- Moving around works with a trackpad or a mouse:
    - Zoom: two-finger scroll on a trackpad (like Apple or Google Maps; gentle, about 0.4% per pixel scrolled), the mouse wheel, the + / − buttons (bottom-right corner), or the + and − keys. Zoomed all the way out, the whole map fits on screen.
    - Pan: click and drag the map (Select tool), right-drag with any tool, or the arrow keys.
    - No instructions are shown on the map itself (the tutorial appears in the City Actions panel).

## VISUAL STYLE:
The app looks simple and modern, like a dark-mode navigation map:
- Dark theme by default: dark navy/charcoal background, muted blue-gray city blocks, lighter gray roads, and white/light-gray text. A light theme is available in Settings.
- Muted, color-coded zones: residential = green, commercial = blue, industrial = amber, parks/green space = dark green, water = dark blue.
- One bright accent color (blue) for selected items, highlighted roads, and buttons.
- Round map pins with simple icons for to-do items (for example a pipe icon for a water main break).
- Clean sans-serif font, flat panels with rounded corners, plenty of spacing, and no clutter.

## SAVE AND PAUSE MENU:
- Opening the pause menu (menu button in the top-left corner, or Esc) pauses the game. While paused, the month timer stops and happiness, population, and budget do not change. A "Paused" label shows on screen.
- Menu options: Resume, Save Game, Load Game, Settings, Quit to Title.
- Save slots: 3 manual save slots plus 1 autosave slot. Each slot shows the city name, in-game date (month and year), population (people), budget ($), and the real date and time it was saved. Saving over a used slot asks for confirmation.
- Autosave: every 12 in-game months (6 minutes, real time, at 1× speed) and when quitting to the title screen.
- A save stores the whole game state: in-game date, budget, population, happiness, population rate, zones and their development levels, roads, infrastructure with its age, staff, and the to-do list.
- Saves are JSON files in a saves/ folder next to app.py. A missing or damaged save file shows an error message instead of crashing the app.
- Quit to Title asks to save first if there are unsaved changes.
- Settings: theme (dark/light), default map view (2D/3D), autosave on/off.

## TUTORIAL:
Every New City starts with a short tutorial. Loading a save does not (a city saved mid-tutorial resumes it).
- The town starts with Main St, a commercial zone, a park, and an industrial zone, but no homes, so housing capacity is 0 people.
- A tutorial card at the top of the City Actions panel asks the player to (1) build a residential zone and (2) build a road. It says how many acres (and 2.5-acre grid cells) it takes to house everyone (25 people per cell). Each step gets a check mark when done.
- The game clock does not run during the tutorial; the top bar says "Clock starts after the tutorial". Happiness stays at 100% until the tutorial ends.
- The tutorial's first residential zone and first road use the normal project proposal and cost, but are built right away instead of taking months. Later projects take their normal construction time.
- When both steps are done, a "Start the clock" button ends the tutorial, recalculates happiness (a zone too small for everyone lowers it), and starts the clock.

## OUT OF SCOPE:
- This app should not teach you how infrastructure is built (the step by step process of constructing a road for example). This is not to learn how infrastructure is constructed, it is supposed to teach how building infrastructure affects the city/population/etc as a whole.
- This app is not meant to teach you politics. Rather it's meant to teach you how infrastructure works and how you budget and build it.
- True 3D graphics (a free-rotating 3D camera or 3D engine). The 3D view is an isometric 2.5D drawing.


## USERS:
This app is an educational game. The audience will be English-speaking adults who want to learn about urban development, civil construction, and city planning. These adults are not knowledgeable about construction and have no previous experience with city planning or civics. Therefore, the app needs to be clear and understandable to people who don't know a lot about civil work.

## SCREENS:
- Title Screen: City Planner
    This screen will have buttons underneath the title: New City, Continue (opens the most recent save), and Load (choose a save slot).
    The background is a dark blue wireframe city skyline image (assets/title_background.png), with the title and buttons in the dark sky above the buildings.
- In-game screen:
    - A top bar with the menu button (top-left), the in-game date (month and year), a countdown to the next month ("Next month in 22 seconds"), a "Paused" label in place of the countdown when paused, and the game speed buttons (½×, 1×, 2×, 3×) right after the countdown. The selected speed is highlighted in blue. Changing speed rescales the time left in the current month (20 seconds left at 1× becomes 10 seconds at 2×). Speed is not saved with the city: each new or loaded city starts at 1×.
    - A map of the city that takes up half of the page, but centered in the middle of the screen, with the 2D/3D toggle, zoom buttons, and compass
    - On the left quarter of the screen there'll be the City Actions panel: staff, budget tools, and the city's tasks (repairs and housing needs)
    - On the right quarter of the screen there'll be the city statistics, such as budget remaining ($), happiness of the population (%), city population (people), housing capacity (current population vs. capacity in people, with a bar showing how full the city's homes are), current population increase rate (+/- % per month), jobs (filled vs. total jobs, with empty jobs or unemployed people), demand for homes, shops, and industry (the RCI meter), monthly income ($ per month, split into property tax and business tax) and expenses ($ per month, split into upkeep, staff, and bond payments; shown red when above income), debt ($ owed on bonds, monthly payment, and debt limit), city tier, etc. The statistics panel scrolls when it is taller than the window.
    - The City Actions panel also holds the budget tools: the tax rate (− and + buttons, with a note on its happiness effect) and the "Borrow with a bond…" button. The bond window lets the user pick an amount and a term and shows the monthly payment, total interest, and whether the bond fits under the debt limit before borrowing.
    - Public works staff can be hired or fired from the City Actions panel. Concrete roads and PVC water mains require a minimum staff count, shown with their project options.
    - Collapsible side panels: City Actions and City Statistics each have an arrow button that collapses the panel, so the map gets its width. With both collapsed, the map fills the whole screen width.
    - A collapsed panel becomes a small preview card floating in the map's top corner: the City Actions card shows the main task and how many tasks are waiting; the statistics card shows budget ($), happiness (%), population (people), and housing (population vs. capacity, people). During the tutorial the City Actions card shows the current tutorial step. Clicking a preview card opens the panel again.
- Pause Menu: a panel over the dimmed in-game screen with Resume, Save Game, Load Game, Settings, and Quit to Title.
- Save/Load Screen: shows the 3 manual slots and the autosave slot with their details.

## PLATFORM AND STRUCTURE:
Desktop App made with Python (3.10 or newer) and Tkinter, started with `python app.py` (Windows) or `python3 app.py` (Mac)
- Both map views (2D and isometric 3D) are drawn on a Tkinter Canvas. No 3D engine is used.
- Saves use Python's built-in json module.
- Images are PNG files in the assets/ folder, so Tkinter can show them without extra libraries.

## OTHER FEATURES:
- Hover tooltips explain civil terms in plain English (for example, "storm sewer: pipes that carry rainwater away from streets"), since users have no civil engineering background.

- Testing options (for the team, not normal play): `--fast` makes 1 month pass every 2 seconds instead of 30 seconds; `--population N` starts the new city with N people; `--budget N` starts it with N US dollars; `--skip-tutorial` starts new cities as the full starter town without the tutorial. Example: `python3 app.py --fast --population 300000 --skip-tutorial`.

## VALIDATION CASES:
Rerun these after every change.
1. Launch: `python app.py` (Windows) or `python3 app.py` (Mac) opens the title screen with "City Planner" and the New City, Continue, and Load buttons.
2. New city: population starts between 100 and 1,000 people, happiness starts at 100%, the tax rate starts at 100%, there is no debt, and budget starts at $8,000,000.
3. Time: after the tutorial, with the game unpaused for 30 seconds, the in-game date moves forward 1 month and the stats update.
4. Pause: opening the pause menu (button or Esc) stops the clock. After 2 minutes paused, the date, population, happiness, and budget are unchanged. Resume starts the clock again.
5. Save/Load: save to slot 1, make a change (for example, build a road), then load slot 1. The game state matches the save exactly.
6. Autosave: after 12 unpaused in-game months, the autosave slot updates.
7. Bad save: loading a damaged save file shows an error message and the app keeps running.
8. Population rate: at 100% happiness the rate is +5% per month; at 50% it is 0% per month; at 0% it is −5% per month.
9. Budget: with 1,000 housed people, 500 filled jobs, the standard 100% tax rate, no infrastructure, no staff, and no bonds, the budget goes up $83,000 after one month ($18,000 property tax + $65,000 business tax).
10. Spending limit: a project that costs more than the budget remaining cannot be started.
11. Disrepair: an item older than its lifetime shows as in disrepair, lowers happiness, and doubles its upkeep.
12. Growth (small city): with a population under 2,500 people, commercial zones show only 1-2 small shops.
13. Growth (big city): with a population over 250,000 people and well-served zones, commercial zones reach skyscrapers in the 3D view.
14. Growth (neglect): a zone in a large city whose infrastructure is in disrepair does not reach the top level, and moves down a level after 6 months of neglect.
15. Map views: the 2D/3D toggle (button or V key) switches views and keeps the same zoom and center. Roads and zones can be edited in 2D; clicking in 3D only shows information.
16. Units: every number shown on screen has a unit label.
17. Collapsible panels: collapsing the City Actions or City Statistics panel widens the map and shows its preview card (main task, or budget, happiness, and population). Clicking the card opens the panel again. With both collapsed, the map fills the screen width.
18. Construction: a 60-acre residential zone costs about $2,400,000 and takes about 13 months; Cancel charges nothing, Build pays up front, and the zone completes after 13 months. An over-budget project cannot start.
19. Infrastructure: a 15-year asphalt road enters disrepair after 180 months, doubles upkeep, lowers happiness, and creates a repair task with a matching map pin. Hiring 2 staff members unlocks concrete road work; staff salaries add $7,000 per staff member per month.
20. Residential capacity: the full starter town (`--skip-tutorial`) has 48 residential cells and supports 1,200 people. With a population of 1,500, the City Actions panel reports 300 people (20% of the population) over capacity and happiness is reduced by 20 percentage points. The task's action selects the Residential tool; completed residential construction raises capacity and updates the shortfall.
21. Residential resizing costs: expanding a finished residential zone by 1 grid cell (2.5 acres) costs $100,000 through the construction proposal. Shrinking it by 1 grid cell costs $25,000 upfront and happens immediately; canceling or lacking the budget leaves the zone and budget unchanged.
22. Zone expansion construction: expanding a completed zone keeps its existing footprint in service while the proposed added footprint is visible in both map views. A second project on that zone is blocked with an active-construction message until the first project completes; then the expanded area is applied.
23. Tutorial: New City starts with Main St plus commercial, park, and industrial zones, no residential zones, and the tutorial card in the City Actions panel. The clock does not advance. Building a residential zone and a road checks off both steps; both are paid for but finish right away. "Start the clock" ends the tutorial and months begin to pass. A later residential zone takes its normal construction time.
24. Housing capacity: the statistics panel shows population vs. capacity (for example "640 of 800 people", 80% full). With no homes it reads "No homes yet"; over capacity it turns red and shows how many people are without homes.
25. Construction display: a zone or road under construction is drawn with a dashed outline and no "Building" label on the map. Selecting it shows "Under construction" and the months left (or "Expanding" for a zone expansion) in its info card, in both the 2D and 3D views.
26. Game speed: the top bar shows ½×, 1×, 2×, and 3× buttons next to the countdown, with 1× selected for a new city. At 2× a month passes every 15 seconds and at 3× every 10 seconds; at ½× every 60 seconds. Switching speed mid-month rescales the time left, and the clock still stops while paused.
27. Jobs and taxes: 10 commercial and 10 industrial cells provide 370 jobs (22 and 15 per cell). With 1,000 people (500 workers) and 220 jobs, 220 jobs are filled and 280 people are unemployed, which lowers happiness by 28 points (0.5 points per 1% unemployed). Only housed residents pay the $18 property tax and only filled jobs pay the $130 business tax. With no jobs at all, 1,000 people are 100% unemployed and happiness drops to 50%. The full starter town has 504 jobs, so a city of up to 1,000 people starts at 100% happiness, and the statistics panel shows "500 of 504 jobs filled" with 1,000 people.
28. Demand: a city with homes but no jobs shows high demand for shops and industry and negative demand for homes; a city with many empty jobs shows high demand for homes and negative demand for shops and industry. Every demand value stays between −1 and +1.
29. Tax rate: the − and + buttons change the rate in 5% steps between 50% and 150%. At 150% income is 1.5 times the standard income and happiness is 15 points lower; at 80% income is 0.8 times standard and happiness is 6 points higher. Raising 100% to 105% in the starter town shows "$87,150 per month" income and a happiness note of −1.5 points.
30. Bonds: borrowing $2,000,000 for 10 years adds $2,000,000 to the budget and to the debt, and adds the monthly payment (about $20,249 per month) to expenses. After one month the bond has 119 months left and owes less than $2,000,000; after 120 payments it is gone. With $83,000 per month in tax income the debt limit is $9,960,000, so a second $5,000,000 bond is refused. Bonds and the tax rate are kept by Save/Load.
31. Budget pressure: an idle starter town (nothing built) gains less than 20% over its $8,000,000 starting budget in 15 years (before its roads wear out), and a city that only builds a new 60-acre residential zone every year has a negative budget within 10 years.
32. Map polish: the 3D view shows no zone letters (the 2D view still does), parks show trees, and a road that meets another road (crossing, T junction, or end to end) joins it with no gap in both views. A zone expansion shows only a dashed outline around the added area, with no fill, in both views. The left panel is titled "City Actions". The pause menu and dialogs open centered over the game window, and the task list shows a scrollbar only when its tasks don't fit.

## TEAM WORKFLOW:
- Nathan created the folders and the repository, worked on the purpose/out of scope/user portions of spec.md. When building the app implemented phases 4-5 as detailed in PLAN.md.
- Easton worked on inputs/calculations/outputs/screens portions of spec.md. When building the app implemented phases 6-8 plus additional refinements as detailed in PLAN.md.
- Alex worked on refining spec.md through claude. Added team workflow/validation cases in spec.md. When bulding the app implemented phases 1-3 as detailed in PLAN.md.
