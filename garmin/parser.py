"""Parser for Garmin golf activity data."""

from dataclasses import dataclass
from typing import Optional
import math


@dataclass
class ParsedShot:
    """Represents a single parsed shot."""
    shot_number: int
    category: str  # OTT, APP, ARG, PUTT
    lie_type: str  # tee, fairway, rough, sand, green, recovery
    distance_to_pin: float  # yards
    result_distance_to_pin: float  # yards
    club_used: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


@dataclass
class ParsedHole:
    """Represents a single parsed hole."""
    hole_number: int
    par: int
    yardage: Optional[int]
    score: int
    fairway_hit: Optional[bool]
    gir: bool
    putts: int
    penalties: int
    shots: list  # List of ParsedShot


@dataclass
class ParsedRound:
    """Represents a fully parsed round."""
    garmin_activity_id: str
    date_played: str  # YYYY-MM-DD
    course_name: str
    course_garmin_id: Optional[str]
    holes_played: int
    score: int
    tee_yardage: Optional[int]
    course_rating: Optional[float]
    slope_rating: Optional[int]
    holes: list  # List of ParsedHole
    has_shot_data: bool
    data_quality: str  # full, partial, scorecard_only


class GarminGolfParser:
    """Parser for Garmin golf activity JSON data."""

    # Distance threshold for ARG category (yards)
    ARG_THRESHOLD = 30

    def parse_activity(self, activity_data: dict) -> ParsedRound:
        """
        Parse a Garmin golf activity into structured data.

        Args:
            activity_data: Raw activity data from Garmin API

        Returns:
            ParsedRound with all extracted data
        """
        # Extract basic round info
        activity_id = str(activity_data.get('activityId', ''))
        date_played = activity_data.get('startTimeLocal', '')[:10]
        course_name = activity_data.get('activityName', 'Unknown Course')

        # Try to get scorecard data
        scorecard = activity_data.get('scorecard', {})
        shots_data = activity_data.get('shots', [])

        # Parse holes
        holes = self._parse_holes(scorecard, shots_data)

        # Determine data quality
        has_shot_data = bool(shots_data)
        if has_shot_data and all(h.shots for h in holes):
            data_quality = 'full'
        elif has_shot_data:
            data_quality = 'partial'
        else:
            data_quality = 'scorecard_only'

        # Calculate totals
        total_score = sum(h.score for h in holes)
        holes_played = len(holes)

        # Extract course info
        course_garmin_id = scorecard.get('courseId') if scorecard else None
        tee_yardage = self._extract_tee_yardage(scorecard)
        course_rating = scorecard.get('courseRating') if scorecard else None
        slope_rating = scorecard.get('slopeRating') if scorecard else None

        return ParsedRound(
            garmin_activity_id=activity_id,
            date_played=date_played,
            course_name=course_name,
            course_garmin_id=course_garmin_id,
            holes_played=holes_played,
            score=total_score,
            tee_yardage=tee_yardage,
            course_rating=course_rating,
            slope_rating=slope_rating,
            holes=holes,
            has_shot_data=has_shot_data,
            data_quality=data_quality,
        )

    def _parse_holes(self, scorecard: dict, shots_data: list) -> list:
        """Parse hole-by-hole data from scorecard and shots."""
        holes = []

        # Get hole data from scorecard
        hole_scores = scorecard.get('holeScores', []) if scorecard else []
        hole_details = scorecard.get('holes', []) if scorecard else []

        # Group shots by hole
        shots_by_hole = self._group_shots_by_hole(shots_data)

        for i, hole_score in enumerate(hole_scores):
            hole_num = i + 1

            # Get hole details (par, yardage)
            hole_detail = hole_details[i] if i < len(hole_details) else {}
            par = hole_detail.get('par', hole_score.get('par', 4))
            yardage = hole_detail.get('yards')

            # Get score
            score = hole_score.get('score', hole_score.get('strokes', par))

            # Get putting and penalties
            putts = hole_score.get('putts', 0)
            penalties = hole_score.get('penalties', 0)

            # Parse shots for this hole
            hole_shots = shots_by_hole.get(hole_num, [])
            parsed_shots = self._parse_shots(hole_shots, par, score)

            # Determine fairway hit (only for par 4s and 5s)
            if par >= 4:
                fairway_hit = hole_score.get('fairwayHit')
                if fairway_hit is None and parsed_shots:
                    fairway_hit = self._infer_fairway_hit(parsed_shots)
            else:
                fairway_hit = None  # Not applicable for par 3s

            # Determine GIR
            gir = hole_score.get('gir', hole_score.get('greenInRegulation'))
            if gir is None:
                gir = self._calculate_gir(score, putts, par)

            # Determine scramble
            scramble_opportunity = not gir if gir is not None else False
            scramble_success = scramble_opportunity and (score <= par)

            holes.append(ParsedHole(
                hole_number=hole_num,
                par=par,
                yardage=yardage,
                score=score,
                fairway_hit=fairway_hit,
                gir=gir,
                putts=putts,
                penalties=penalties,
                shots=parsed_shots,
            ))

        return holes

    def _group_shots_by_hole(self, shots_data: list) -> dict:
        """Group shots by hole number."""
        by_hole = {}
        for shot in shots_data:
            hole_num = shot.get('holeNumber', shot.get('hole', 0))
            if hole_num not in by_hole:
                by_hole[hole_num] = []
            by_hole[hole_num].append(shot)
        return by_hole

    def _parse_shots(self, shots: list, hole_par: int, hole_score: int) -> list:
        """Parse individual shots for a hole."""
        parsed = []

        for i, shot in enumerate(sorted(shots, key=lambda s: s.get('shotNumber', s.get('strokeNumber', i)))):
            shot_num = i + 1

            # Get lie type
            lie_type = self._determine_lie_type(shot, shot_num, parsed)

            # Get distances
            distance_to_pin = shot.get('distanceToPin', shot.get('distanceToHole', 0))
            result_distance = shot.get('resultDistanceToPin', shot.get('resultDistance', 0))

            # Convert to yards if in meters
            if shot.get('distanceUnit') == 'meters':
                distance_to_pin = distance_to_pin * 1.09361
                result_distance = result_distance * 1.09361

            # Determine category
            category = self._categorize_shot(shot_num, hole_par, distance_to_pin, lie_type)

            # Get club
            club = shot.get('club', shot.get('clubUsed'))

            parsed.append(ParsedShot(
                shot_number=shot_num,
                category=category,
                lie_type=lie_type,
                distance_to_pin=round(distance_to_pin, 1),
                result_distance_to_pin=round(result_distance, 1),
                club_used=club,
                latitude=shot.get('latitude', shot.get('startLat')),
                longitude=shot.get('longitude', shot.get('startLon')),
            ))

        return parsed

    def _determine_lie_type(self, shot: dict, shot_num: int, previous_shots: list) -> str:
        """Determine lie type from shot data or inference."""
        # Try to get from Garmin data
        lie = shot.get('strokeLieType', shot.get('lie', shot.get('terrainType')))

        if lie:
            # Normalize lie type names
            lie_lower = lie.lower()
            if 'tee' in lie_lower:
                return 'tee'
            elif 'fairway' in lie_lower:
                return 'fairway'
            elif 'rough' in lie_lower:
                return 'rough'
            elif 'sand' in lie_lower or 'bunker' in lie_lower:
                return 'sand'
            elif 'green' in lie_lower or 'putt' in lie_lower:
                return 'green'
            elif 'recovery' in lie_lower or 'penalty' in lie_lower:
                return 'recovery'

        # Inference fallback
        if shot_num == 1:
            return 'tee'

        # Check if on green (result of previous shot was very close)
        if previous_shots:
            last_result = previous_shots[-1].result_distance_to_pin
            if last_result is not None and last_result < 1:
                return 'green'
            # If previous shot was on green, this is too
            if previous_shots[-1].lie_type == 'green':
                return 'green'

        # Default to fairway (user can edit)
        return 'fairway'

    def _categorize_shot(self, shot_num: int, hole_par: int, distance: float, lie_type: str) -> str:
        """Categorize shot as OTT, APP, ARG, or PUTT."""
        # PUTT: On the green
        if lie_type == 'green':
            return 'PUTT'

        # OTT: First shot on par 4s and par 5s
        if shot_num == 1 and hole_par >= 4:
            return 'OTT'

        # ARG: Within threshold, not on green
        if distance <= self.ARG_THRESHOLD:
            return 'ARG'

        # APP: Everything else
        return 'APP'

    def _infer_fairway_hit(self, shots: list) -> Optional[bool]:
        """Infer fairway hit from shot data."""
        if len(shots) < 2:
            return None

        # Check if second shot was from fairway
        second_shot = shots[1] if len(shots) > 1 else None
        if second_shot and second_shot.lie_type == 'fairway':
            return True
        elif second_shot and second_shot.lie_type in ('rough', 'sand', 'recovery'):
            return False

        return None

    def _calculate_gir(self, score: int, putts: int, par: int) -> bool:
        """Calculate GIR from score and putts."""
        # GIR if reached green in (par - 2) strokes or fewer
        strokes_to_green = score - putts
        return strokes_to_green <= (par - 2)

    def _extract_tee_yardage(self, scorecard: dict) -> Optional[int]:
        """Extract total tee yardage from scorecard."""
        if not scorecard:
            return None

        holes = scorecard.get('holes', [])
        if holes:
            total = sum(h.get('yards', 0) for h in holes if h.get('yards'))
            return total if total > 0 else None

        return scorecard.get('totalYardage')


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two GPS coordinates in yards."""
    R = 6371000  # Earth's radius in meters

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    distance_meters = R * c
    return distance_meters * 1.09361  # Convert to yards
