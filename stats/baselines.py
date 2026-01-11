"""
Strokes Gained baseline data.

Data sourced from Mark Broadie's "Every Shot Counts" research.
Values represent expected strokes to hole out from given distance/lie.
"""

# PGA Tour baseline - expected strokes from distance (yards) and lie type
# Interpolation is used for distances between data points
PGA_BASELINE = {
    'tee': {
        # Par 4/5 tee shots - expected strokes from tee by hole length
        600: 4.70,
        550: 4.55,
        500: 4.40,
        475: 4.30,
        450: 4.20,
        425: 4.10,
        400: 3.99,
        375: 3.92,
        350: 3.86,
        325: 3.79,
        300: 3.71,
        275: 3.63,
        250: 3.54,
        225: 3.45,
        200: 3.35,
        175: 3.22,
        150: 3.08,
        125: 2.92,
        100: 2.75,
    },
    'fairway': {
        275: 3.60,
        250: 3.45,
        225: 3.28,
        200: 2.99,
        190: 2.92,
        180: 2.85,
        170: 2.78,
        160: 2.72,
        150: 2.66,
        140: 2.58,
        130: 2.50,
        120: 2.43,
        110: 2.36,
        100: 2.30,
        90: 2.24,
        80: 2.18,
        70: 2.13,
        60: 2.08,
        50: 2.04,
        40: 2.01,
        30: 1.98,
        20: 1.94,
        10: 1.87,
    },
    'rough': {
        250: 3.60,
        225: 3.45,
        200: 3.20,
        190: 3.12,
        180: 3.04,
        170: 2.96,
        160: 2.88,
        150: 2.80,
        140: 2.72,
        130: 2.64,
        120: 2.56,
        110: 2.48,
        100: 2.40,
        90: 2.34,
        80: 2.28,
        70: 2.22,
        60: 2.17,
        50: 2.12,
        40: 2.08,
        30: 2.05,
        20: 2.02,
        10: 1.95,
    },
    'sand': {
        # Fairway bunkers
        200: 3.40,
        175: 3.20,
        150: 3.00,
        125: 2.85,
        100: 2.70,
        # Greenside bunkers
        80: 2.60,
        60: 2.53,
        50: 2.48,
        40: 2.43,
        30: 2.38,
        25: 2.33,
        20: 2.27,
        15: 2.20,
        10: 2.12,
        5: 2.02,
    },
    'recovery': {
        # Penalty situations, trees, etc.
        200: 3.80,
        175: 3.60,
        150: 3.40,
        125: 3.20,
        100: 3.00,
        75: 2.80,
        50: 2.60,
        25: 2.40,
    },
    'green': {
        # Putting - expected putts from distance in feet
        # Note: stored as feet, not yards
        90: 2.60,
        80: 2.50,
        70: 2.40,
        60: 2.30,
        50: 2.18,
        45: 2.10,
        40: 2.04,
        35: 1.98,
        30: 1.93,
        25: 1.87,
        20: 1.80,
        18: 1.76,
        16: 1.72,
        14: 1.67,
        12: 1.62,
        10: 1.56,
        9: 1.53,
        8: 1.50,
        7: 1.46,
        6: 1.42,
        5: 1.37,
        4: 1.30,
        3: 1.20,
        2: 1.08,
        1: 1.00,
        0: 0.00,
    }
}

# Scratch golfer baseline - approximately 1.15x PGA expected strokes
# Represents a 0-handicap amateur player
SCRATCH_BASELINE = {}
SCRATCH_MULTIPLIER = 1.15

def _build_scratch_baseline():
    """Build scratch baseline from PGA baseline with multiplier."""
    for lie_type, distances in PGA_BASELINE.items():
        SCRATCH_BASELINE[lie_type] = {}
        for distance, expected in distances.items():
            if lie_type == 'green':
                # Putting multiplier is slightly higher for amateurs
                SCRATCH_BASELINE[lie_type][distance] = round(expected * 1.18, 2)
            else:
                SCRATCH_BASELINE[lie_type][distance] = round(expected * SCRATCH_MULTIPLIER, 2)

_build_scratch_baseline()


def get_expected_strokes(distance: float, lie_type: str, baseline: str = 'pga') -> float:
    """
    Get expected strokes to hole out from given distance and lie.

    Args:
        distance: Distance to hole in yards (or feet for putting)
        lie_type: One of 'tee', 'fairway', 'rough', 'sand', 'recovery', 'green'
        baseline: 'pga' or 'scratch'

    Returns:
        Expected strokes to complete the hole
    """
    baseline_data = PGA_BASELINE if baseline == 'pga' else SCRATCH_BASELINE

    # Normalize lie type
    lie_type = lie_type.lower()
    if lie_type not in baseline_data:
        # Default to rough for unknown lies
        lie_type = 'rough'

    distances = baseline_data[lie_type]

    # Handle putting (convert yards to feet if needed)
    if lie_type == 'green':
        # Assume input is in yards for non-green, feet for green
        # If distance seems like yards (>10), convert to feet
        if distance > 30:  # Likely in yards
            distance = distance * 3  # Convert to feet

    # Find interpolated value
    return _interpolate(distance, distances)


def _interpolate(distance: float, lookup: dict) -> float:
    """
    Interpolate expected strokes for a given distance.

    Args:
        distance: Distance value
        lookup: Dictionary of distance -> expected strokes

    Returns:
        Interpolated expected strokes
    """
    sorted_distances = sorted(lookup.keys())

    # Handle edge cases
    if distance <= sorted_distances[0]:
        return lookup[sorted_distances[0]]
    if distance >= sorted_distances[-1]:
        return lookup[sorted_distances[-1]]

    # Find surrounding values
    for i in range(len(sorted_distances) - 1):
        d1, d2 = sorted_distances[i], sorted_distances[i + 1]
        if d1 <= distance <= d2:
            # Linear interpolation
            ratio = (distance - d1) / (d2 - d1)
            v1, v2 = lookup[d1], lookup[d2]
            return v1 + ratio * (v2 - v1)

    # Fallback
    return lookup[sorted_distances[-1]]


# Distance buckets for analysis (in yards)
DISTANCE_BUCKETS = [
    (10, 24, '10-24y'),
    (25, 49, '25-49y'),
    (50, 74, '50-74y'),
    (75, 99, '75-99y'),
    (100, 124, '100-124y'),
    (125, 149, '125-149y'),
    (150, 174, '150-174y'),
    (175, 199, '175-199y'),
    (200, 249, '200-249y'),
    (250, 299, '250-299y'),
    (300, 399, '300-399y'),
    (400, 499, '400-499y'),
    (500, 999, '500+y'),
]

# Putting distance buckets (in feet)
PUTTING_BUCKETS = [
    (3, 5, '3-5ft'),
    (6, 9, '6-9ft'),
    (10, 14, '10-14ft'),
    (15, 19, '15-19ft'),
    (20, 29, '20-29ft'),
    (30, 49, '30-49ft'),
    (50, 999, '50+ft'),
]


def get_distance_bucket(distance: float, is_putting: bool = False) -> str:
    """
    Get the bucket label for a given distance.

    Args:
        distance: Distance in yards (or feet for putting)
        is_putting: Whether this is a putting distance

    Returns:
        Bucket label string
    """
    buckets = PUTTING_BUCKETS if is_putting else DISTANCE_BUCKETS

    for min_d, max_d, label in buckets:
        if min_d <= distance <= max_d:
            return label

    # Handle edge cases
    if is_putting:
        return '3-5ft' if distance < 3 else '50+ft'
    else:
        return '10-24y' if distance < 10 else '500+y'
