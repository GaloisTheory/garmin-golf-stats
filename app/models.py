from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Course(db.Model):
    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    garmin_id = db.Column(db.String(100), unique=True, nullable=True)
    name = db.Column(db.String(200), nullable=False)
    location = db.Column(db.String(200))
    par = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    rounds = db.relationship('Round', backref='course', lazy=True)

    def __repr__(self):
        return f'<Course {self.name}>'


class Round(db.Model):
    __tablename__ = 'rounds'

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    garmin_activity_id = db.Column(db.String(100), unique=True, nullable=True)
    date_played = db.Column(db.Date, nullable=False)
    holes_played = db.Column(db.Integer, default=18)  # 9 or 18
    tee_yardage = db.Column(db.Integer)
    score = db.Column(db.Integer, nullable=False)
    score_esc = db.Column(db.Integer)  # Equitable Stroke Control adjusted
    score_to_par = db.Column(db.Integer)
    course_rating = db.Column(db.Float)
    slope_rating = db.Column(db.Integer)
    differential = db.Column(db.Float)
    handicap_index_at_time = db.Column(db.Float)
    notes = db.Column(db.Text)
    weather_conditions = db.Column(db.String(100))
    data_quality = db.Column(db.String(20), default='full')  # full, partial, scorecard_only
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    holes = db.relationship('Hole', backref='round', lazy=True, cascade='all, delete-orphan')
    strokes_gained = db.relationship('StrokesGained', backref='round', lazy=True, cascade='all, delete-orphan')

    @property
    def fairways_hit(self):
        """Count of fairways hit (excluding par 3s)."""
        return sum(1 for h in self.holes if h.fairway_hit is True)

    @property
    def fairways_total(self):
        """Total fairway opportunities (par 4s and 5s)."""
        return sum(1 for h in self.holes if h.par >= 4)

    @property
    def greens_hit(self):
        """Count of greens in regulation."""
        return sum(1 for h in self.holes if h.gir is True)

    @property
    def total_putts(self):
        """Total putts for the round."""
        return sum(h.putts or 0 for h in self.holes)

    @property
    def scramble_opportunities(self):
        """Count of scramble opportunities (missed GIR)."""
        return sum(1 for h in self.holes if h.scramble_opportunity is True)

    @property
    def scrambles_converted(self):
        """Count of successful scrambles."""
        return sum(1 for h in self.holes if h.scramble_success is True)

    @property
    def total_penalties(self):
        """Total penalty strokes."""
        return sum(h.penalties or 0 for h in self.holes)

    @property
    def avg_driving_distance(self):
        """Average driving distance for holes with data."""
        distances = [h.driving_distance for h in self.holes if h.driving_distance]
        return sum(distances) / len(distances) if distances else None

    def __repr__(self):
        return f'<Round {self.date_played} at {self.course.name if self.course else "Unknown"}>'


class Hole(db.Model):
    __tablename__ = 'holes'

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('rounds.id'), nullable=False)
    hole_number = db.Column(db.Integer, nullable=False)
    par = db.Column(db.Integer, nullable=False)
    yardage = db.Column(db.Integer)
    score = db.Column(db.Integer, nullable=False)
    fairway_hit = db.Column(db.Boolean)  # Nullable for par 3s
    gir = db.Column(db.Boolean)
    putts = db.Column(db.Integer)
    penalties = db.Column(db.Integer, default=0)
    scramble_opportunity = db.Column(db.Boolean, default=False)
    scramble_success = db.Column(db.Boolean, default=False)
    driving_distance = db.Column(db.Integer)

    shots = db.relationship('Shot', backref='hole', lazy=True, cascade='all, delete-orphan')

    @property
    def score_to_par(self):
        return self.score - self.par

    def __repr__(self):
        return f'<Hole {self.hole_number} - Score: {self.score}>'


class Shot(db.Model):
    __tablename__ = 'shots'

    id = db.Column(db.Integer, primary_key=True)
    hole_id = db.Column(db.Integer, db.ForeignKey('holes.id'), nullable=False)
    shot_number = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(10))  # OTT, APP, ARG, PUTT
    lie_type = db.Column(db.String(20))  # tee, fairway, rough, sand, green, recovery
    distance_to_pin = db.Column(db.Float)  # yards
    result_distance_to_pin = db.Column(db.Float)  # yards after shot
    club_used = db.Column(db.String(50))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    manually_edited = db.Column(db.Boolean, default=False)
    strokes_gained = db.Column(db.Float)  # SG value for this shot

    def __repr__(self):
        return f'<Shot {self.shot_number} - {self.category} from {self.lie_type}>'


class StrokesGained(db.Model):
    __tablename__ = 'strokes_gained'

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('rounds.id'), nullable=False)
    baseline_type = db.Column(db.String(20), nullable=False)  # pga, scratch
    sg_ott = db.Column(db.Float, default=0.0)
    sg_app = db.Column(db.Float, default=0.0)
    sg_arg = db.Column(db.Float, default=0.0)
    sg_putt = db.Column(db.Float, default=0.0)
    sg_total = db.Column(db.Float, default=0.0)

    def __repr__(self):
        return f'<StrokesGained {self.baseline_type} - Total: {self.sg_total}>'


class HandicapHistory(db.Model):
    __tablename__ = 'handicap_history'

    id = db.Column(db.Integer, primary_key=True)
    date_calculated = db.Column(db.Date, nullable=False)
    handicap_index = db.Column(db.Float, nullable=False)
    low_handicap_index = db.Column(db.Float)
    differentials_used = db.Column(db.JSON)  # Array of round IDs used

    def __repr__(self):
        return f'<HandicapHistory {self.date_calculated} - {self.handicap_index}>'
