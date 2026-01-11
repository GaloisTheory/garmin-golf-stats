"""Golf statistics calculations."""

from .baselines import get_expected_strokes, get_distance_bucket, PGA_BASELINE, SCRATCH_BASELINE
from .strokes_gained import (
    calculate_shot_strokes_gained,
    calculate_round_strokes_gained,
    calculate_sg_by_distance_bucket,
    calculate_putting_by_distance,
    calculate_sg_by_hole,
)
from .traditional import (
    calculate_differential,
    calculate_handicap_index,
    apply_esc,
    calculate_round_stats,
    calculate_aggregate_stats,
    get_stat_windows,
)

__all__ = [
    'get_expected_strokes',
    'get_distance_bucket',
    'PGA_BASELINE',
    'SCRATCH_BASELINE',
    'calculate_shot_strokes_gained',
    'calculate_round_strokes_gained',
    'calculate_sg_by_distance_bucket',
    'calculate_putting_by_distance',
    'calculate_sg_by_hole',
    'calculate_differential',
    'calculate_handicap_index',
    'apply_esc',
    'calculate_round_stats',
    'calculate_aggregate_stats',
    'get_stat_windows',
]
