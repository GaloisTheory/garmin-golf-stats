"""Traditional golf statistics calculations."""

from typing import Optional
from datetime import datetime


def calculate_differential(score: int, course_rating: float, slope_rating: int) -> float:
    """
    Calculate handicap differential for a round.

    Formula: (Score - Course Rating) × (113 / Slope Rating)

    Args:
        score: Adjusted gross score (ESC applied)
        course_rating: Course rating
        slope_rating: Slope rating

    Returns:
        Handicap differential
    """
    if slope_rating == 0:
        return 0.0

    differential = (score - course_rating) * (113 / slope_rating)
    return round(differential, 1)


def calculate_handicap_index(differentials: list) -> float:
    """
    Calculate handicap index from differentials.

    Uses best N differentials based on count:
    - 3 rounds: lowest 1
    - 4 rounds: lowest 1
    - 5 rounds: lowest 1
    - 6 rounds: lowest 2
    - 7-8 rounds: lowest 2
    - 9-11 rounds: lowest 3
    - 12-14 rounds: lowest 4
    - 15-16 rounds: lowest 5
    - 17-18 rounds: lowest 6
    - 19 rounds: lowest 7
    - 20 rounds: lowest 8

    Args:
        differentials: List of differential values

    Returns:
        Handicap index (rounded to 1 decimal)
    """
    if not differentials:
        return 0.0

    count = len(differentials)
    sorted_diffs = sorted(differentials)

    # Determine how many to use
    if count <= 5:
        use_count = 1
    elif count <= 8:
        use_count = 2
    elif count <= 11:
        use_count = 3
    elif count <= 14:
        use_count = 4
    elif count <= 16:
        use_count = 5
    elif count <= 18:
        use_count = 6
    elif count == 19:
        use_count = 7
    else:
        use_count = 8

    best_diffs = sorted_diffs[:use_count]
    average = sum(best_diffs) / len(best_diffs)

    # Apply 0.96 multiplier
    handicap = average * 0.96

    return round(handicap, 1)


def apply_esc(gross_score: int, hole_par: int, course_handicap: int) -> int:
    """
    Apply Equitable Stroke Control to a hole score.

    Args:
        gross_score: Actual score on the hole
        hole_par: Par for the hole
        course_handicap: Player's course handicap

    Returns:
        ESC-adjusted score
    """
    # Maximum score based on course handicap
    if course_handicap <= 9:
        max_score = hole_par + 2
    elif course_handicap <= 19:
        max_score = 7
    elif course_handicap <= 29:
        max_score = 8
    elif course_handicap <= 39:
        max_score = 9
    else:
        max_score = 10

    return min(gross_score, max_score)


def calculate_round_stats(holes: list) -> dict:
    """
    Calculate traditional stats for a round.

    Args:
        holes: List of Hole objects

    Returns:
        Dictionary of stats
    """
    total_holes = len(holes)
    par_4_5_holes = [h for h in holes if h.par >= 4]

    # Fairways
    fairways_hit = sum(1 for h in par_4_5_holes if h.fairway_hit is True)
    fairways_total = len(par_4_5_holes)
    fairway_pct = (fairways_hit / fairways_total * 100) if fairways_total > 0 else 0

    # Greens in regulation
    gir_hit = sum(1 for h in holes if h.gir is True)
    gir_pct = (gir_hit / total_holes * 100) if total_holes > 0 else 0

    # Putts
    total_putts = sum(h.putts or 0 for h in holes)
    putts_per_hole = total_putts / total_holes if total_holes > 0 else 0

    # Putts per GIR (putting average when hitting green in regulation)
    gir_holes = [h for h in holes if h.gir is True]
    putts_per_gir = sum(h.putts or 0 for h in gir_holes) / len(gir_holes) if gir_holes else 0

    # Scrambling
    scramble_opps = sum(1 for h in holes if h.scramble_opportunity is True)
    scramble_success = sum(1 for h in holes if h.scramble_success is True)
    scramble_pct = (scramble_success / scramble_opps * 100) if scramble_opps > 0 else 0

    # Penalties
    total_penalties = sum(h.penalties or 0 for h in holes)

    # Driving distance
    driving_holes = [h for h in par_4_5_holes if h.driving_distance]
    avg_driving = sum(h.driving_distance for h in driving_holes) / len(driving_holes) if driving_holes else None

    # Score breakdown
    eagles = sum(1 for h in holes if h.score <= h.par - 2)
    birdies = sum(1 for h in holes if h.score == h.par - 1)
    pars = sum(1 for h in holes if h.score == h.par)
    bogeys = sum(1 for h in holes if h.score == h.par + 1)
    double_plus = sum(1 for h in holes if h.score >= h.par + 2)

    return {
        'fairways_hit': fairways_hit,
        'fairways_total': fairways_total,
        'fairway_pct': round(fairway_pct, 1),
        'gir_hit': gir_hit,
        'gir_total': total_holes,
        'gir_pct': round(gir_pct, 1),
        'total_putts': total_putts,
        'putts_per_hole': round(putts_per_hole, 2),
        'putts_per_gir': round(putts_per_gir, 2),
        'scramble_opportunities': scramble_opps,
        'scramble_conversions': scramble_success,
        'scramble_pct': round(scramble_pct, 1),
        'total_penalties': total_penalties,
        'avg_driving_distance': round(avg_driving, 1) if avg_driving else None,
        'eagles': eagles,
        'birdies': birdies,
        'pars': pars,
        'bogeys': bogeys,
        'double_bogeys_plus': double_plus,
    }


def calculate_aggregate_stats(rounds: list, limit: int = None) -> dict:
    """
    Calculate aggregate stats across multiple rounds.

    Args:
        rounds: List of Round objects
        limit: Optional limit on number of rounds (most recent)

    Returns:
        Dictionary of aggregate stats
    """
    if limit:
        rounds = sorted(rounds, key=lambda r: r.date_played, reverse=True)[:limit]

    if not rounds:
        return {}

    total_rounds = len(rounds)

    # Aggregate values
    total_score = 0
    total_score_to_par = 0
    total_fairways_hit = 0
    total_fairways = 0
    total_gir = 0
    total_holes = 0
    total_putts = 0
    total_scramble_opps = 0
    total_scramble_success = 0
    total_penalties = 0
    driving_distances = []
    differentials = []

    # SG totals
    sg_ott_total = 0.0
    sg_app_total = 0.0
    sg_arg_total = 0.0
    sg_putt_total = 0.0
    sg_count = 0

    for round_obj in rounds:
        total_score += round_obj.score
        total_score_to_par += round_obj.score_to_par or 0

        if round_obj.differential:
            differentials.append(round_obj.differential)

        for hole in round_obj.holes:
            total_holes += 1
            total_putts += hole.putts or 0
            total_penalties += hole.penalties or 0

            if hole.gir is True:
                total_gir += 1
            if hole.fairway_hit is True:
                total_fairways_hit += 1
            if hole.par >= 4:
                total_fairways += 1
            if hole.scramble_opportunity:
                total_scramble_opps += 1
            if hole.scramble_success:
                total_scramble_success += 1
            if hole.driving_distance:
                driving_distances.append(hole.driving_distance)

        # SG data
        for sg in round_obj.strokes_gained:
            if sg.baseline_type == 'pga':
                sg_ott_total += sg.sg_ott or 0
                sg_app_total += sg.sg_app or 0
                sg_arg_total += sg.sg_arg or 0
                sg_putt_total += sg.sg_putt or 0
                sg_count += 1

    return {
        'rounds_played': total_rounds,
        'scoring_avg': round(total_score / total_rounds, 1) if total_rounds > 0 else 0,
        'score_to_par_avg': round(total_score_to_par / total_rounds, 1) if total_rounds > 0 else 0,
        'fairway_pct': round(total_fairways_hit / total_fairways * 100, 1) if total_fairways > 0 else 0,
        'gir_pct': round(total_gir / total_holes * 100, 1) if total_holes > 0 else 0,
        'putts_per_round': round(total_putts / total_rounds, 1) if total_rounds > 0 else 0,
        'scramble_pct': round(total_scramble_success / total_scramble_opps * 100, 1) if total_scramble_opps > 0 else 0,
        'avg_driving_distance': round(sum(driving_distances) / len(driving_distances), 1) if driving_distances else None,
        'penalties_per_round': round(total_penalties / total_rounds, 1) if total_rounds > 0 else 0,
        'handicap_index': calculate_handicap_index(differentials) if differentials else None,
        'sg_ott_avg': round(sg_ott_total / sg_count, 2) if sg_count > 0 else 0,
        'sg_app_avg': round(sg_app_total / sg_count, 2) if sg_count > 0 else 0,
        'sg_arg_avg': round(sg_arg_total / sg_count, 2) if sg_count > 0 else 0,
        'sg_putt_avg': round(sg_putt_total / sg_count, 2) if sg_count > 0 else 0,
        'sg_total_avg': round((sg_ott_total + sg_app_total + sg_arg_total + sg_putt_total) / sg_count, 2) if sg_count > 0 else 0,
    }


def get_stat_windows(rounds: list) -> dict:
    """
    Get stats for different time windows (career, season, 5/10/20 rounds).

    Args:
        rounds: List of Round objects sorted by date

    Returns:
        Dictionary with stats for each window
    """
    current_year = datetime.now().year
    season_rounds = [r for r in rounds if r.date_played.year == current_year]

    return {
        'career': calculate_aggregate_stats(rounds),
        'season': calculate_aggregate_stats(season_rounds),
        'last_5': calculate_aggregate_stats(rounds, limit=5),
        'last_10': calculate_aggregate_stats(rounds, limit=10),
        'last_20': calculate_aggregate_stats(rounds, limit=20),
    }
