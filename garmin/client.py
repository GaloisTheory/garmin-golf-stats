"""Garmin Connect API client wrapper for golf activities."""

import json
import os
from datetime import datetime, timedelta
from garminconnect import Garmin, GarminConnectAuthenticationError, GarminConnectConnectionError


class GarminGolfClient:
    """Client for fetching golf data from Garmin Connect."""

    def __init__(self, email: str, password: str, session_file: str = None):
        self.email = email
        self.password = password
        self.session_file = session_file or os.path.expanduser('~/.garmin_session.json')
        self.client = None

    def login(self) -> bool:
        """
        Authenticate with Garmin Connect.
        Attempts to use saved session tokens first, falls back to fresh login.
        Returns True if successful, False otherwise.
        """
        self.client = Garmin(self.email, self.password)

        # Try to resume from saved session
        if os.path.exists(self.session_file):
            try:
                with open(self.session_file, 'r') as f:
                    session_data = json.load(f)
                self.client.login(session_data)
                return True
            except (json.JSONDecodeError, GarminConnectAuthenticationError, Exception):
                # Session expired or invalid, proceed with fresh login
                pass

        # Fresh login
        try:
            self.client.login()
            self._save_session()
            return True
        except GarminConnectAuthenticationError as e:
            raise AuthenticationError(f"Authentication failed: {e}")
        except GarminConnectConnectionError as e:
            raise ConnectionError(f"Connection failed: {e}")

    def _save_session(self):
        """Save session tokens for future use."""
        try:
            session_data = self.client.session_data
            with open(self.session_file, 'w') as f:
                json.dump(session_data, f)
        except Exception:
            pass  # Non-critical, continue without saving

    def get_golf_activities(self, start_date: datetime = None, limit: int = 50) -> list:
        """
        Fetch list of golf activities.

        Args:
            start_date: Earliest date to fetch (default: 1 year ago)
            limit: Maximum number of activities to return

        Returns:
            List of golf activity summaries
        """
        if not self.client:
            raise RuntimeError("Not logged in. Call login() first.")

        if start_date is None:
            start_date = datetime.now() - timedelta(days=365)

        try:
            # Fetch activities of type 'golf'
            activities = self.client.get_activities_by_date(
                start_date.strftime('%Y-%m-%d'),
                datetime.now().strftime('%Y-%m-%d'),
                'golf'
            )
            return activities[:limit] if activities else []
        except Exception as e:
            raise GarminApiError(f"Failed to fetch activities: {e}")

    def get_golf_activity_details(self, activity_id: str) -> dict:
        """
        Fetch detailed data for a specific golf activity.

        Args:
            activity_id: Garmin activity ID

        Returns:
            Dictionary with full activity details including shots
        """
        if not self.client:
            raise RuntimeError("Not logged in. Call login() first.")

        try:
            # Get basic activity details
            activity = self.client.get_activity(activity_id)

            # Try to get golf-specific details (scorecard, shots)
            try:
                scorecard = self.client.get_activity_golf_scorecard(activity_id)
                activity['scorecard'] = scorecard
            except Exception:
                activity['scorecard'] = None

            # Try to get shot-level details
            try:
                shots = self.client.get_activity_golf_shots(activity_id)
                activity['shots'] = shots
            except Exception:
                activity['shots'] = None

            return activity
        except Exception as e:
            raise GarminApiError(f"Failed to fetch activity details: {e}")

    def get_available_rounds(self, days_back: int = 90) -> list:
        """
        Get list of golf rounds available for import.

        Args:
            days_back: How many days back to search

        Returns:
            List of round summaries with key info for display
        """
        start_date = datetime.now() - timedelta(days=days_back)
        activities = self.get_golf_activities(start_date=start_date)

        rounds = []
        for activity in activities:
            rounds.append({
                'garmin_id': str(activity.get('activityId')),
                'date': activity.get('startTimeLocal', '')[:10],
                'course_name': activity.get('activityName', 'Unknown Course'),
                'score': activity.get('score', activity.get('summarizedScoreDTO', {}).get('score')),
                'holes_played': activity.get('holes', 18),
                'duration_minutes': int(activity.get('duration', 0) / 60),
            })
        return rounds


class AuthenticationError(Exception):
    """Raised when Garmin authentication fails."""
    pass


class ConnectionError(Exception):
    """Raised when connection to Garmin fails."""
    pass


class GarminApiError(Exception):
    """Raised when a Garmin API call fails."""
    pass
