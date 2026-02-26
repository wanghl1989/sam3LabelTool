"""Session manager for SAM3 Label Tool Backend.

This module provides session management with automatic cleanup of expired sessions.
"""

import asyncio
import gc
import time
from threading import Lock
from typing import Any, Literal

from sam3.model.sam3_video_predictor import (
    Sam3VideoPredictor,
)
from utils.config import settings


class SessionManager:
    """Manages video and track sessions with automatic expiration cleanup."""

    _cleanup_interval = 60  # Run cleanup every 60 seconds

    def __init__(self, session_ttl: int = 600, max_sessions: int = 10):
        """
        Initialize session manager.

        Args:
            session_ttl: Session time-to-live in seconds (default: 600 = 10 minutes)
            max_sessions: Maximum number of concurrent sessions (default: 10)
        """
        self.track_sessions: dict[str, dict] = {}
        self.video_sessions: dict[str, dict] = Sam3VideoPredictor._ALL_INFERENCE_STATES

        self.session_ttl = session_ttl
        self.max_sessions = max_sessions

        self._lock = Lock()
        self._cleanup_task: asyncio.Task | None = None

    def start_background_cleanup(self) -> None:
        """Start the background cleanup task (must be called from async context)."""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def _cleanup_loop(self) -> None:
        """Background task loop that periodically cleans up expired sessions."""
        while True:
            try:
                await asyncio.sleep(self._cleanup_interval)
                self.cleanup_expired_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                # Log but don't stop the loop
                from loguru import logger
                logger.warning(f"Session cleanup error: {e}")

    def stop_background_cleanup(self) -> None:
        """Stop the background cleanup task."""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()

    def cleanup_expired_sessions(self) -> None:
        """
        Remove expired sessions from both track_sessions and video_sessions.

        A session is considered expired if:
            current_time - session['last_op_time'] > session_ttl

        This method is thread-safe and can be called from any context.
        """
        with self._lock:
            current_time = time.time()

            # Clean up track_sessions
            track_session_ids = list(self.track_sessions.keys())
            original_count = len(track_session_ids)
            for session_id in track_session_ids:
                session = self.track_sessions[session_id]
                if current_time - session.get('last_op_time', session.get('start_time', 0)) > self.session_ttl:
                    self.remove_track_session(session_id)
            cleaned_track = original_count - len(self.track_sessions)

            # Clean up video_sessions
            video_session_ids = list(self.video_sessions.keys())
            original_count = len(video_session_ids)
            for session_id in video_session_ids:
                session  = self.video_sessions[session_id]
                if current_time - session.get('last_op_time', session.get('start_time', 0)) > self.session_ttl:
                    self.remove_video_session(session_id)

            cleaned_video = original_count - len(self.video_sessions)

            if cleaned_track or cleaned_video:
                from loguru import logger
                logger.info(f"Cleaned {cleaned_track} track sessions and {cleaned_video} video sessions")

    def is_session_limit_exceeded(self) -> bool:
        """
        Check if the total number of sessions exceeds the maximum limit.

        Returns:
            True if total sessions (track + video) >= max_sessions, False otherwise
        """
        with self._lock:
            total_sessions = len(self.track_sessions) + len(self.video_sessions)
            return total_sessions >= self.max_sessions

    def get_session_count(self) -> dict[str, int]:
        """
        Get the current count of sessions by type.

        Returns:
            Dictionary with 'track', 'video', and 'total' session counts
        """
        with self._lock:
            return {
                'track': len(self.track_sessions),
                'video': len(self.video_sessions),
                'total': len(self.track_sessions) + len(self.video_sessions)
            }

    def update_last_op_time(self, session_type: Literal["track", "video"], session_id: str) -> None:
        """
        Update the last operation time for a session.

        Args:
            session_type: Either 'track' or 'video'
            session_id: The session identifier to update

        Returns:
            True if session was found and updated, False otherwise
        """
        with self._lock:
            sessions = self.track_sessions if session_type == 'track' else self.video_sessions
            session = sessions.get(session_id, None)
            if session is not None:
                session['last_op_time'] = time.time()


    def remove_track_session(self, session_id: str) -> None:
        """
        Remove a track session by ID.

        Args:
            session_id: The session identifier to remove

        Returns:
            True if session was found and removed, False otherwise
        """
        with self._lock:
            session = self.track_sessions.pop(session_id, None)
            if session is None:
                return
            del session
            gc.collect()


    def remove_video_session(self, session_id: str) -> bool:
        """
        Remove a video session by ID.

        Args:
            session_id: The session identifier to remove

        Returns:
            True if session was found and removed, False otherwise
        """
        with self._lock:
            session = self.video_sessions.pop(session_id, None)
            if session is None:
                return
            del session
            gc.collect()


    def get_track_session(self, session_id: str) -> dict[str, Any] | None:
        """
        Get a track session by ID.

        Args:
            session_id: The session identifier to look up

        Returns:
            The session dict if found, None otherwise
        """
        with self._lock:
            return self.track_sessions.get(session_id, None)

    def get_video_session(self, session_id: str) -> dict[str, Any] | None:
        """
        Get a video session by ID.

        Args:
            session_id: The session identifier to look up

        Returns:
            The session dict if found, None otherwise
        """
        with self._lock:
            return self.video_sessions.get(session_id, None)

    def add_track_session(self, session_id: str, **kwargs):
        self.track_sessions[session_id] = kwargs




# Global session manager instance
session_manager = SessionManager(
    session_ttl=settings.session_ttl,
    max_sessions=settings.max_sessions
)
