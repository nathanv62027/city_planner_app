******** SPEC.MD *********
-----------------------------------

## PURPOSE:
The purpose of this app is to help people learn about urban development, civil construction, and city planning. At the end of the day, we want users to learn what goes into planning, designing, and constructing the infrastructure around them.
Players will plan out when and where to place infrastructure. They will then be able to see the consequences of their decisions including how they impact population growth, city budget, and population happiness.
Players should be able to explain how infrastructure choices affect city growth, public budgets, and residents’ well-being.

## INPUTS:
- City To-do List: The User chooses how to use budget to address city infrastructure needs, those needs being generated and given as options under the City To-do List. City infrastructure needs is all encompassing, including utilities, storm/sewer, roads, etc.
- City Map: The User can choose how to organize their city, which is separated into different color coded areas representing city zones, rather than individual buildings. The user can move, shrink, and expand city zones, as well as roads.
- Trade-offs: Cheap infrastructure will deteriorate faster, Expensive infrastructure lasts longer, and hiring more city engineer/public works staff will open more efficient options of infrastructure to the user, at the cost of additional staff. The user chooses between these and balances budget when presented with challenges.

## CALCULATIONS:
- City Happiness: Is a percentage, starts at 100%, gets smaller by percent of infrastructure in disrepair and percent lack of utilities, gets bonuses from green spaces, green buildings, green infrastructure, etc.
- City Population: Is an integer, starts at a random number between 100 and 1000, increases by population increase rate
- Population Rate: Is a decimal, dependent on city happiness. If city happiness is above 50%, amongst other factors, decimal is positive, otherwise negative.
- Time: Month to month basis, 1 month passes every minute, city happiness, city population, and population rate adjust every month on that minute
- Infrastructure Lifetime: All infrastructure that the User implements has a lifetime before it deteriorates and is considered in disrepair. Use real world examples (like this bridge should last 20 years before it needs to be replaced/upgraded).
- Budget: 

## OUTPUTS:
- City Happiness or Happiness of the Population is decided by having both enough utilities being supplied and having as little infrastructure listed as deteriorated as possible.
- Population growth based off size of infrastructure construction/upgrades. The better the infrastructure, the more people will want to move there.


## OUT OF SCOPE:
- This app should not teach you how infrastructure is built (the step by step process of constructing a road for example). This is not to learn how infrastrucrure is constructed, it is supposed teach how building infrastructure affects the city/population/etc as a whole.
- This app is not meant to teach you politics. Rather it's meant to teach you how infrastrucure works and how you budget and built it.


## USERS:
This app is an educational game. The audience will be English-speaking adults who want to learn about urban development, civil construction, and city planning. These adults are not knowledgeable about construction and have no previous experience with city planning or civics. Therefore, the app needs to be clear and understandable to people who don't know a lot about civil work.

## SCREENS:
- Title Screen: City Planner
    This screen will have a play button or an open button underneath the title, which will open the user's city
- In-game screen:
    - A map of the city that takes up half of the page, but centered in the middle of the screen
    - On the left quarter of the screen there'll be the to-do list for the city and action buttons
    - On the right quarter of the screen there'll be the city statistics, such as budget remaining, happiness of the population, city population, current population increase rate (+/-), etc.

## PLATFORM AND STRUCTURE:
Desktop App started with python and Tkinter, started with python app.py

## Other Features/Descriptors