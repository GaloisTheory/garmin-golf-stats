# Garmin Golf Stats

A Python/Flask application to import golf data from Garmin Connect, calculate strokes gained statistics, and track your golf performance over time.

## Features

- **Garmin Connect Integration**: Import rounds directly from your Garmin golf watch
- **Strokes Gained Analysis**: Calculate SG for Off-the-Tee, Approach, Around Green, and Putting
- **Traditional Stats**: Track fairways hit, greens in regulation, putts per round, scrambling
- **Import Preview & Edit**: Review and correct shot data before saving (Garmin can be buggy)
- **Rolling Averages**: View stats across career, season, and recent rounds (5/10/20)
- **Distance Buckets**: Analyze performance by distance ranges
- **Handicap Tracking**: Calculate differentials and handicap index
- **Interactive Dashboard**: Visualize trends with Chart.js

## Quick Start

1. **Clone and install dependencies**
   ```bash
   cd ~/garmin-golf-stats
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure Garmin credentials**
   ```bash
   cp .env.example .env
   # Edit .env with your Garmin Connect email/password
   ```

3. **Run the app**
   ```bash
   python run.py
   ```

4. **Open browser**
   Navigate to http://localhost:5000

## Project Structure

```
garmin-golf-stats/
├── app/                    # Flask application
│   ├── models.py          # SQLAlchemy database models
│   ├── routes.py          # Web routes
│   ├── templates/         # Jinja2 templates
│   └── static/            # CSS and JavaScript
├── garmin/                 # Garmin Connect integration
│   ├── client.py          # API wrapper
│   └── parser.py          # Data parsing
├── stats/                  # Statistics calculations
│   ├── baselines.py       # PGA/scratch baselines
│   ├── strokes_gained.py  # SG calculations
│   └── traditional.py     # Traditional golf stats
├── data/                   # SQLite database
├── config.py              # Configuration
└── run.py                 # Entry point
```

## Strokes Gained Baselines

Uses Mark Broadie's research from "Every Shot Counts" for PGA Tour baselines. Scratch golfer baselines are derived with a ~1.15x multiplier.

## Configuration

Environment variables (in `.env`):
- `GARMIN_EMAIL`: Your Garmin Connect email
- `GARMIN_PASSWORD`: Your Garmin Connect password
- `SECRET_KEY`: Flask secret key for sessions

## License

MIT
