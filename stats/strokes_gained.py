"""Strokes Gained calculations."""

from typing import Optional
from .baselines import get_expected_strokes, get_distance_bucket, DISTANCE_BUCKETS, PUTTING_BUCKETS


def calculate_shot_strokes_gained(
    distance_before: float,
    distance_after: float,
    lie_before: str,
    lie_after: str,
    baseline: str = 'pga',
    holed: bool = False
) -> float:
    """
    Calculate strokes gained for a single shot.

    SG = Expected strokes before - Expected strokes after - 1

    Args:
        distance_before: Distance to pin before shot (yards, or feet for putting)
        distance_after: Distance to pin after shot (yards, or feet for putting)
        lie_before: Lie type before shot
        lie_after: Lie type after shot (or 'holed')
        baseline: 'pga' or 'scratch'
        holed: Whether the shot was holed

    Returns:
        Strokes gained value (positive = better than baseline)
    """
    expected_before = get_expected_strokes(distance_before, lie_before, baseline)

    if holed or distance_after == 0:
        expected_after = 0
    else:
        expected_after = get_expected_strokes(distance_after, lie_after, baseline)

    # SG = what was expected - what happened
    # If expected 2.5 strokes, took shot, now expect 1.4 strokes
    # SG = 2.5 - 1.4 - 1 = 0.1 (gained 0.1 strokes on field)
    return expected_before - expected_after - 1


def calculate_round_strokes_gained(holes: list, baseline: str = 'pga') -> dict:
    """
    Calculate strokes gained breakdown for a round.

    Args:
        holes: List of Hole objects with shots
        baseline: 'pga' or 'scratch'

    Returns:
        Dictionary with sg_ott, sg_app, sg_arg, sg_putt, sg_total
    """
    sg_by_category = {
        'OTT': 0.0,
        'APP': 0.0,
        'ARG': 0.0,
        'PUTT': 0.0,
    }

    for hole in holes:
        for shot in hole.shots:
            if shot.strokes_gained is not None:
                sg = shot.strokes_gained
            else:
                # Calculate SG for this shot
                distance_after = shot.result_distance_to_pin or 0
                lie_after = 'green' if shot.category == 'PUTT' or distance_after < 1 else 'fairway'
                holed = distance_after == 0

                sg = calculate_shot_strokes_gained(
                    distance_before=shot.distance_to_pin or 0,
                    distance_after=distance_after,
                    lie_before=shot.lie_type or 'fairway',
                    lie_after=lie_after,
                    baseline=baseline,
                    holed=holed
                )

            if shot.category in sg_by_category:
                sg_by_category[shot.category] += sg

    return {
        'sg_ott': round(sg_by_category['OTT'], 2),
        'sg_app': round(sg_by_category['APP'], 2),
        'sg_arg': round(sg_by_category['ARG'], 2),
        'sg_putt': round(sg_by_category['PUTT'], 2),
        'sg_total': round(sum(sg_by_category.values()), 2),
    }


def calculate_sg_by_distance_bucket(shots: list, baseline: str = 'pga') -> dict:
    """
    Calculate strokes gained breakdown by distance bucket.

    Args:
        shots: List of Shot objects
        baseline: 'pga' or 'scratch'

    Returns:
        Dictionary keyed by bucket label with SG stats
    """
    buckets = {}

    for shot in shots:
        if shot.category == 'PUTT':
            continue  # Handle putting separately

        distance = shot.distance_to_pin or 0
        bucket = get_distance_bucket(distance, is_putting=False)

        if bucket not in buckets:
            buckets[bucket] = {'total_sg': 0.0, 'count': 0, 'by_lie': {}}

        # Get or calculate SG
        if shot.strokes_gained is not None:
            sg = shot.strokes_gained
        else:
            distance_after = shot.result_distance_to_pin or 0
            holed = distance_after == 0
            lie_after = 'green' if holed or distance_after < 1 else 'fairway'

            sg = calculate_shot_strokes_gained(
                distance_before=distance,
                distance_after=distance_after,
                lie_before=shot.lie_type or 'fairway',
                lie_after=lie_after,
                baseline=baseline,
                holed=holed
            )

        buckets[bucket]['total_sg'] += sg
        buckets[bucket]['count'] += 1

        # Track by lie type
        lie = shot.lie_type or 'fairway'
        if lie not in buckets[bucket]['by_lie']:
            buckets[bucket]['by_lie'][lie] = {'total_sg': 0.0, 'count': 0}
        buckets[bucket]['by_lie'][lie]['total_sg'] += sg
        buckets[bucket]['by_lie'][lie]['count'] += 1

    # Calculate averages
    for bucket_data in buckets.values():
        if bucket_data['count'] > 0:
            bucket_data['sg_per_shot'] = round(bucket_data['total_sg'] / bucket_data['count'], 3)
        else:
            bucket_data['sg_per_shot'] = 0.0

        for lie_data in bucket_data['by_lie'].values():
            if lie_data['count'] > 0:
                lie_data['sg_per_shot'] = round(lie_data['total_sg'] / lie_data['count'], 3)
            else:
                lie_data['sg_per_shot'] = 0.0

    return buckets


def calculate_putting_by_distance(shots: list, baseline: str = 'pga') -> dict:
    """
    Calculate putting strokes gained by distance bucket.

    Args:
        shots: List of Shot objects (putts only)
        baseline: 'pga' or 'scratch'

    Returns:
        Dictionary keyed by putting distance bucket
    """
    buckets = {}

    putts = [s for s in shots if s.category == 'PUTT']

    for putt in putts:
        # Convert yards to feet for putting
        distance_feet = (putt.distance_to_pin or 0) * 3

        bucket = get_distance_bucket(distance_feet, is_putting=True)

        if bucket not in buckets:
            buckets[bucket] = {
                'total_sg': 0.0,
                'count': 0,
                'holed': 0,
            }

        # Calculate SG
        result_feet = (putt.result_distance_to_pin or 0) * 3
        holed = result_feet == 0

        if putt.strokes_gained is not None:
            sg = putt.strokes_gained
        else:
            sg = calculate_shot_strokes_gained(
                distance_before=distance_feet,
                distance_after=result_feet,
                lie_before='green',
                lie_after='green',
                baseline=baseline,
                holed=holed
            )

        buckets[bucket]['total_sg'] += sg
        buckets[bucket]['count'] += 1
        if holed:
            buckets[bucket]['holed'] += 1

    # Calculate averages and make %
    for bucket_data in buckets.values():
        if bucket_data['count'] > 0:
            bucket_data['sg_per_putt'] = round(bucket_data['total_sg'] / bucket_data['count'], 3)
            bucket_data['make_pct'] = round(bucket_data['holed'] / bucket_data['count'] * 100, 1)
        else:
            bucket_data['sg_per_putt'] = 0.0
            bucket_data['make_pct'] = 0.0

    return buckets


def calculate_sg_by_hole(rounds: list, baseline: str = 'pga') -> dict:
    """
    Calculate average strokes gained by hole number across rounds.

    Args:
        rounds: List of Round objects
        baseline: 'pga' or 'scratch'

    Returns:
        Dictionary with hole numbers 1-18 and their average SG
    """
    hole_sg = {i: {'total_sg': 0.0, 'count': 0} for i in range(1, 19)}

    for round_obj in rounds:
        for hole in round_obj.holes:
            hole_num = hole.hole_number
            if hole_num < 1 or hole_num > 18:
                continue

            # Sum SG for all shots in this hole
            hole_total_sg = 0.0
            for shot in hole.shots:
                if shot.strokes_gained is not None:
                    hole_total_sg += shot.strokes_gained

            hole_sg[hole_num]['total_sg'] += hole_total_sg
            hole_sg[hole_num]['count'] += 1

    # Calculate averages
    result = {}
    for hole_num, data in hole_sg.items():
        if data['count'] > 0:
            result[hole_num] = round(data['total_sg'] / data['count'], 2)
        else:
            result[hole_num] = 0.0

    # Add front/back/total
    front_9 = sum(result.get(i, 0) for i in range(1, 10))
    back_9 = sum(result.get(i, 0) for i in range(10, 19))

    result['front_9'] = round(front_9, 2)
    result['back_9'] = round(back_9, 2)
    result['total'] = round(front_9 + back_9, 2)

    return result
