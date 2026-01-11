"""Flask routes for the golf stats application."""

from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from .models import db, Course, Round, Hole, Shot, StrokesGained, HandicapHistory
from garmin.client import GarminGolfClient, AuthenticationError, GarminApiError
from garmin.parser import GarminGolfParser
from stats.strokes_gained import calculate_round_strokes_gained, calculate_sg_by_distance_bucket, calculate_putting_by_distance, calculate_sg_by_hole
from stats.traditional import calculate_round_stats, calculate_differential, get_stat_windows

bp = Blueprint('main', __name__)


@bp.route('/')
def overview():
    """Main overview/dashboard page."""
    rounds = Round.query.order_by(Round.date_played.desc()).all()

    # Get stat windows
    stat_windows = get_stat_windows(rounds) if rounds else {}

    # Get hole-by-hole SG breakdown
    hole_sg = calculate_sg_by_hole(rounds) if rounds else {}

    # Collect all shots for distance analysis
    all_shots = []
    for round_obj in rounds:
        for hole in round_obj.holes:
            all_shots.extend(hole.shots)

    sg_by_distance = calculate_sg_by_distance_bucket(all_shots) if all_shots else {}
    putting_by_distance = calculate_putting_by_distance(all_shots) if all_shots else {}

    return render_template('overview.html',
                           rounds=rounds,
                           stat_windows=stat_windows,
                           hole_sg=hole_sg,
                           sg_by_distance=sg_by_distance,
                           putting_by_distance=putting_by_distance)


@bp.route('/rounds/<int:round_id>')
def round_detail(round_id):
    """Detailed view of a single round."""
    round_obj = Round.query.get_or_404(round_id)

    # Calculate round-specific stats
    round_stats = calculate_round_stats(round_obj.holes)

    # Get SG data
    sg_pga = StrokesGained.query.filter_by(round_id=round_id, baseline_type='pga').first()
    sg_scratch = StrokesGained.query.filter_by(round_id=round_id, baseline_type='scratch').first()

    return render_template('round_detail.html',
                           round=round_obj,
                           stats=round_stats,
                           sg_pga=sg_pga,
                           sg_scratch=sg_scratch)


@bp.route('/rounds/<int:round_id>/edit', methods=['GET', 'POST'])
def round_edit(round_id):
    """Edit an existing round."""
    round_obj = Round.query.get_or_404(round_id)

    if request.method == 'POST':
        # Handle form submission
        try:
            _update_round_from_form(round_obj, request.form)
            db.session.commit()
            flash('Round updated successfully!', 'success')
            return redirect(url_for('main.round_detail', round_id=round_id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating round: {str(e)}', 'error')

    return render_template('import_preview.html',
                           round=round_obj,
                           is_edit=True)


@bp.route('/import')
def import_rounds():
    """Show available rounds to import from Garmin."""
    email = current_app.config.get('GARMIN_EMAIL')
    password = current_app.config.get('GARMIN_PASSWORD')

    if not email or not password:
        flash('Garmin credentials not configured. Please set GARMIN_EMAIL and GARMIN_PASSWORD in .env', 'error')
        return render_template('import.html', rounds=[], error=True)

    try:
        client = GarminGolfClient(
            email=email,
            password=password,
            session_file=current_app.config.get('GARMIN_SESSION_FILE')
        )
        client.login()
        available_rounds = client.get_available_rounds(days_back=90)

        # Filter out already imported rounds
        imported_ids = {r.garmin_activity_id for r in Round.query.all()}
        available_rounds = [r for r in available_rounds if r['garmin_id'] not in imported_ids]

        return render_template('import.html', rounds=available_rounds, error=False)

    except AuthenticationError as e:
        flash(f'Authentication failed: {str(e)}. Check your credentials or try again later.', 'error')
        return render_template('import.html', rounds=[], error=True)
    except Exception as e:
        flash(f'Error connecting to Garmin: {str(e)}', 'error')
        return render_template('import.html', rounds=[], error=True)


@bp.route('/import/<garmin_id>/preview')
def import_preview(garmin_id):
    """Preview round data before importing."""
    email = current_app.config.get('GARMIN_EMAIL')
    password = current_app.config.get('GARMIN_PASSWORD')

    try:
        client = GarminGolfClient(
            email=email,
            password=password,
            session_file=current_app.config.get('GARMIN_SESSION_FILE')
        )
        client.login()

        # Fetch detailed activity data
        activity_data = client.get_golf_activity_details(garmin_id)

        # Parse the data
        parser = GarminGolfParser()
        parsed_round = parser.parse_activity(activity_data)

        return render_template('import_preview.html',
                               parsed_round=parsed_round,
                               garmin_id=garmin_id,
                               is_edit=False)

    except Exception as e:
        flash(f'Error fetching round data: {str(e)}', 'error')
        return redirect(url_for('main.import_rounds'))


@bp.route('/import/<garmin_id>/save', methods=['POST'])
def import_save(garmin_id):
    """Save imported round to database."""
    try:
        # Get form data
        form = request.form

        # Create or get course
        course_name = form.get('course_name', 'Unknown Course')
        course = Course.query.filter_by(name=course_name).first()
        if not course:
            course = Course(
                name=course_name,
                garmin_id=form.get('course_garmin_id'),
                par=int(form.get('course_par', 72))
            )
            db.session.add(course)
            db.session.flush()

        # Create round
        round_obj = Round(
            course_id=course.id,
            garmin_activity_id=garmin_id,
            date_played=datetime.strptime(form.get('date_played'), '%Y-%m-%d').date(),
            holes_played=int(form.get('holes_played', 18)),
            tee_yardage=int(form.get('tee_yardage')) if form.get('tee_yardage') else None,
            score=int(form.get('total_score', 0)),
            score_esc=int(form.get('score_esc')) if form.get('score_esc') else None,
            course_rating=float(form.get('course_rating')) if form.get('course_rating') else None,
            slope_rating=int(form.get('slope_rating')) if form.get('slope_rating') else None,
            notes=form.get('notes'),
            data_quality=form.get('data_quality', 'full'),
        )

        # Calculate differential if we have rating/slope
        if round_obj.course_rating and round_obj.slope_rating:
            score_for_diff = round_obj.score_esc or round_obj.score
            round_obj.differential = calculate_differential(
                score_for_diff,
                round_obj.course_rating,
                round_obj.slope_rating
            )

        round_obj.score_to_par = round_obj.score - (course.par or 72)

        db.session.add(round_obj)
        db.session.flush()

        # Create holes and shots
        hole_count = int(form.get('hole_count', 18))
        for h in range(1, hole_count + 1):
            hole = Hole(
                round_id=round_obj.id,
                hole_number=h,
                par=int(form.get(f'hole_{h}_par', 4)),
                yardage=int(form.get(f'hole_{h}_yardage')) if form.get(f'hole_{h}_yardage') else None,
                score=int(form.get(f'hole_{h}_score', 4)),
                fairway_hit=form.get(f'hole_{h}_fairway') == 'true' if form.get(f'hole_{h}_fairway') else None,
                gir=form.get(f'hole_{h}_gir') == 'true',
                putts=int(form.get(f'hole_{h}_putts', 2)),
                penalties=int(form.get(f'hole_{h}_penalties', 0)),
            )

            # Determine scramble
            if not hole.gir:
                hole.scramble_opportunity = True
                hole.scramble_success = hole.score <= hole.par

            db.session.add(hole)
            db.session.flush()

            # Add shots for this hole
            shot_count = int(form.get(f'hole_{h}_shot_count', 0))
            for s in range(1, shot_count + 1):
                shot = Shot(
                    hole_id=hole.id,
                    shot_number=s,
                    category=form.get(f'hole_{h}_shot_{s}_category', 'APP'),
                    lie_type=form.get(f'hole_{h}_shot_{s}_lie', 'fairway'),
                    distance_to_pin=float(form.get(f'hole_{h}_shot_{s}_distance', 0)),
                    result_distance_to_pin=float(form.get(f'hole_{h}_shot_{s}_result', 0)),
                    club_used=form.get(f'hole_{h}_shot_{s}_club'),
                    manually_edited=form.get(f'hole_{h}_shot_{s}_edited') == 'true',
                )
                db.session.add(shot)

        # Calculate and save strokes gained
        db.session.flush()
        _calculate_and_save_sg(round_obj)

        db.session.commit()
        flash('Round imported successfully!', 'success')
        return redirect(url_for('main.round_detail', round_id=round_obj.id))

    except Exception as e:
        db.session.rollback()
        flash(f'Error saving round: {str(e)}', 'error')
        return redirect(url_for('main.import_rounds'))


@bp.route('/api/stats')
def api_stats():
    """JSON endpoint for chart data."""
    rounds = Round.query.order_by(Round.date_played.desc()).all()

    # Prepare data for charts
    chart_data = {
        'dates': [],
        'scores': [],
        'sg_ott': [],
        'sg_app': [],
        'sg_arg': [],
        'sg_putt': [],
        'sg_total': [],
        'handicap': [],
    }

    for round_obj in reversed(rounds):  # Chronological order for charts
        chart_data['dates'].append(round_obj.date_played.isoformat())
        chart_data['scores'].append(round_obj.score)

        sg = StrokesGained.query.filter_by(round_id=round_obj.id, baseline_type='pga').first()
        if sg:
            chart_data['sg_ott'].append(sg.sg_ott)
            chart_data['sg_app'].append(sg.sg_app)
            chart_data['sg_arg'].append(sg.sg_arg)
            chart_data['sg_putt'].append(sg.sg_putt)
            chart_data['sg_total'].append(sg.sg_total)
        else:
            chart_data['sg_ott'].append(None)
            chart_data['sg_app'].append(None)
            chart_data['sg_arg'].append(None)
            chart_data['sg_putt'].append(None)
            chart_data['sg_total'].append(None)

        chart_data['handicap'].append(round_obj.differential)

    return jsonify(chart_data)


@bp.route('/rounds/<int:round_id>/delete', methods=['POST'])
def round_delete(round_id):
    """Delete a round."""
    round_obj = Round.query.get_or_404(round_id)
    try:
        db.session.delete(round_obj)
        db.session.commit()
        flash('Round deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting round: {str(e)}', 'error')

    return redirect(url_for('main.overview'))


def _calculate_and_save_sg(round_obj):
    """Calculate strokes gained and save to database."""
    # Calculate for both baselines
    for baseline in ['pga', 'scratch']:
        sg_data = calculate_round_strokes_gained(round_obj.holes, baseline=baseline)

        sg = StrokesGained(
            round_id=round_obj.id,
            baseline_type=baseline,
            sg_ott=sg_data['sg_ott'],
            sg_app=sg_data['sg_app'],
            sg_arg=sg_data['sg_arg'],
            sg_putt=sg_data['sg_putt'],
            sg_total=sg_data['sg_total'],
        )
        db.session.add(sg)


def _update_round_from_form(round_obj, form):
    """Update round object from form data."""
    round_obj.notes = form.get('notes')
    round_obj.course_rating = float(form.get('course_rating')) if form.get('course_rating') else None
    round_obj.slope_rating = int(form.get('slope_rating')) if form.get('slope_rating') else None

    # Recalculate differential
    if round_obj.course_rating and round_obj.slope_rating:
        score_for_diff = round_obj.score_esc or round_obj.score
        round_obj.differential = calculate_differential(
            score_for_diff,
            round_obj.course_rating,
            round_obj.slope_rating
        )

    # Update holes
    for hole in round_obj.holes:
        h = hole.hole_number
        hole.score = int(form.get(f'hole_{h}_score', hole.score))
        hole.putts = int(form.get(f'hole_{h}_putts', hole.putts))
        hole.penalties = int(form.get(f'hole_{h}_penalties', hole.penalties or 0))

        if form.get(f'hole_{h}_fairway'):
            hole.fairway_hit = form.get(f'hole_{h}_fairway') == 'true'
        if form.get(f'hole_{h}_gir'):
            hole.gir = form.get(f'hole_{h}_gir') == 'true'

        # Update scramble
        if not hole.gir:
            hole.scramble_opportunity = True
            hole.scramble_success = hole.score <= hole.par
        else:
            hole.scramble_opportunity = False
            hole.scramble_success = False

    # Recalculate totals
    round_obj.score = sum(h.score for h in round_obj.holes)
    round_obj.score_to_par = round_obj.score - (round_obj.course.par or 72)

    # Recalculate SG
    StrokesGained.query.filter_by(round_id=round_obj.id).delete()
    _calculate_and_save_sg(round_obj)
