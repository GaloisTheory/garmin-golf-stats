# Garmin Golf Stats Project Plan

## Overview
Create a Python application to import golf data from Garmin Connect, calculate strokes gained statistics, track traditional golf metrics, and display everything in a Flask web dashboard.

## Configuration Summary
- **Data Import**: garminconnect Python library (unofficial API)
- **Web Framework**: Flask with Jinja2 templates
- **Database**: SQLite
- **Users**: Single-user (no authentication)
- **Strokes Gained Baselines**: Both PGA Tour and scratch golfer data
- **9/18 Hole Support**: Both supported
- **Import Workflow**: Preview & edit shots before saving (Garmin can be buggy)

---

## Project Structure

```
~/garmin-golf-stats/
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── config.py
├── run.py                    # Flask app entry point
├── app/
│   ├── __init__.py           # Flask app factory
│   ├── models.py             # SQLAlchemy models
│   ├── routes.py             # Web routes
│   ├── templates/
│   │   ├── base.html
│   │   ├── overview.html        # Main dashboard with all stats
│   │   ├── round_detail.html    # Single round view
│   │   ├── import.html          # Garmin import interface
│   │   └── import_preview.html  # Edit shots before saving
│   └── static/
│       ├── css/
│       │   └── style.css
│       └── js/
│           └── charts.js
├── garmin/
│   ├── __init__.py
│   ├── client.py             # Garmin Connect API wrapper
│   └── parser.py             # Parse golf activity data
├── stats/
│   ├── __init__.py
│   ├── strokes_gained.py     # SG calculations
│   ├── baselines.py          # PGA/scratch baseline data
│   └── traditional.py        # FIR, GIR, putts calculations
├── data/
│   └── golf_stats.db         # SQLite database
└── tests/
    ├── __init__.py
    ├── test_garmin.py
    ├── test_stats.py
    └── test_models.py
```

---

## Database Schema

### Tables

**courses**
- id (PK)
- garmin_id (unique)
- name
- location
- par
- created_at

**rounds**
- id (PK)
- course_id (FK)
- garmin_activity_id (unique)
- date_played
- holes_played (9 or 18)
- tee_yardage (total yardage played)
- score (raw score)
- score_esc (equitable stroke control adjusted)
- score_to_par
- course_rating
- slope_rating
- differential (calculated from ESC score)
- handicap_index_at_time (handicap when round was played)
- notes (text, nullable)
- weather_conditions
- created_at

**holes**
- id (PK)
- round_id (FK)
- hole_number (1-18)
- par
- yardage (hole yardage)
- score
- fairway_hit (bool, nullable for par 3s)
- gir (bool)
- putts
- penalties
- scramble_opportunity (bool) - missed GIR and had chance to save par
- scramble_success (bool) - saved par after missed GIR
- driving_distance (yards, nullable)

**shots**
- id (PK)
- hole_id (FK)
- shot_number
- category (OTT, APP, ARG, PUTT)
- lie_type (tee, fairway, rough, sand, green, etc.)
- distance_to_pin (yards)
- result_distance_to_pin (yards)
- club_used (if available)
- latitude
- longitude
- manually_edited (bool) - tracks if user corrected this shot

**strokes_gained**
- id (PK)
- round_id (FK)
- baseline_type (pga, scratch)
- sg_ott
- sg_app
- sg_arg
- sg_putt
- sg_total

**handicap_history**
- id (PK)
- date_calculated
- handicap_index
- low_handicap_index
- differentials_used (JSON array of round_ids)

---

## Core Modules

### 1. Garmin Client (`garmin/client.py`)
- Authenticate with Garmin Connect
- Fetch golf activities list
- Fetch detailed activity data (shots, GPS coordinates)
- Handle rate limiting and errors

### 2. Data Parser (`garmin/parser.py`)
- Parse Garmin golf activity JSON
- Extract shots with GPS data
- Categorize shots by type (OTT, APP, ARG, PUTT)
- Determine lie types from shot sequence

### 3. Strokes Gained (`stats/strokes_gained.py`)
- Calculate expected strokes from distance/lie using baselines
- Compute SG for each shot
- Aggregate by category (OTT, APP, ARG, PUTT)
- Support both PGA and scratch baselines

### 4. Traditional Stats (`stats/traditional.py`)
- Fairways hit percentage
- Greens in regulation percentage
- Putts per round / putts per GIR
- Scoring average
- Up-and-down percentage

### 5. Baselines Data (`stats/baselines.py`)
- PGA Tour strokes gained baselines
- Scratch golfer baselines
- Lookup functions by distance and lie type

---

## Flask Web Dashboard

### Routes
- `/` - Overview page (main dashboard with round listing, stats, charts)
- `/rounds/<id>` - Detailed round view with shot-by-shot breakdown
- `/rounds/<id>/edit` - Edit existing round/shot data
- `/import` - Fetch available rounds from Garmin
- `/import/<garmin_id>/preview` - Preview & edit shots before saving
- `/import/<garmin_id>/save` - Commit edited round to database
- `/api/stats` - JSON endpoint for chart data

### Import Workflow (Key Feature)
1. User clicks "Import Round" → fetches available rounds from Garmin
2. User selects a round → shows preview with all shots
3. **Full round table editor** - Single scrollable table with inline editing:
   - Columns: Hole#, Shot#, Category, Lie, Distance, Result Distance, Club, Penalty, Actions
   - Inline editing for all fields
   - Row delete button for erroneous shots
   - Add shot button per hole
   - Auto-recalculates fairway hit/GIR based on edits
4. User clicks "Save" → round saved to database with corrections

### Overview Page (Main Dashboard)
The overview page is the primary dashboard matching your spreadsheet layout:

**1. Round Listing Table**
Columns:
- Course, Date, Yardage, Rating, Slope
- Score (ESC), Par, Differential, Score to Par
- Handicap Index (at time of round), Notes
- Fairways (hit/total), Greens (hit/total), Putts
- Scrambling Chances, Successful Scrambles
- Extra Shots Onto Green, Extra Shots Near Green
- Putting After Full Approach, Penalty Strokes, Driving Distance
- SG: OTT, SG: APP, SG: ARG, SG: PUTT, SG: TOT, SG: Raw

**2. Summary Stat Board**
Rolling averages across multiple time windows:
- Career (all rounds)
- Season (current year)
- Last 5 rounds
- Last 10 rounds
- Last 20 rounds

Stats shown for each window:
- Rounds played, Scoring average, Score to par
- FIR %, GIR %, Putts/round
- Scramble %, Driving distance
- SG: OTT, SG: APP, SG: ARG, SG: PUTT, SG: Total

**3. Hole-by-Hole SG Breakdown**
Table showing average SG for holes 1-18:
- Front 9 (holes 1-9) with subtotal
- Back 9 (holes 10-18) with subtotal
- Total (all 18)

**4. Strokes Gained by Distance & Shot Type**
Interactive tables showing SG breakdown:
- By distance bucket (columns): 10-24y, 25-49y, 50-74y, etc.
- By lie type (rows): Tee, Fairway, Rough, Sand
- Metrics: Total SG, Shot count, SG per shot

**5. Putting Analysis**
By distance: 3-5ft, 6-9ft, 10-14ft, 15-19ft, 20-29ft, 30-49ft, 50+ft
- Total SG, Shot count, SG per putt, Make %

**6. Track Stats Over Time**
Line charts showing trends:
- SG categories over time (rolling averages)
- Scoring average over time
- Handicap index progression
- Selectable date ranges (season, all-time)

**7. Stat Correlation Section**
Insights showing relationships between metrics:
- Which SG category has biggest impact on score
- Correlation between driving distance and scoring

### Charts (Chart.js via CDN)
- Line charts: SG trends, scoring trends, handicap progression
- Bar charts: SG by category comparison
- Data tables with sorting/filtering

---

## Files to Create

### 1. requirements.txt
```
flask>=3.0.0
flask-sqlalchemy>=3.1.0
garminconnect>=0.2.0
python-dotenv>=1.0.0
chart.js (CDN in templates)
```

### 2. .gitignore
```
__pycache__/
*.py[cod]
.env
data/*.db
venv/
.DS_Store
```

### 3. .env.example
```
GARMIN_EMAIL=your_email@example.com
GARMIN_PASSWORD=your_password
SECRET_KEY=change_this_to_random_string
```

---

## Implementation Steps

1. **Create project directory and structure**
   - Create all directories
   - Initialize empty `__init__.py` files

2. **Create configuration files**
   - README.md with project vision
   - requirements.txt
   - .gitignore
   - .env.example
   - config.py

3. **Set up database models**
   - Create SQLAlchemy models in `app/models.py`
   - Database initialization script

4. **Build Garmin integration**
   - `garmin/client.py` - API wrapper
   - `garmin/parser.py` - Data parsing

5. **Implement statistics calculations**
   - `stats/baselines.py` - Baseline data
   - `stats/strokes_gained.py` - SG calculations
   - `stats/traditional.py` - Traditional metrics

6. **Create Flask app**
   - App factory in `app/__init__.py`
   - Routes in `app/routes.py`
   - Templates and static files

7. **Initialize Git and push to GitHub**
   - `git init`
   - Initial commit
   - Create GitHub repo with `gh repo create`
   - Push to remote

---

## Verification

1. **Project structure**: Verify all files/directories created
2. **Dependencies**: Run `pip install -r requirements.txt`
3. **Database**: Run Flask app and verify SQLite DB created
4. **Git**: Confirm repo created on GitHub and code pushed
5. **App startup**: Run `python run.py` and verify Flask starts on localhost:5000
