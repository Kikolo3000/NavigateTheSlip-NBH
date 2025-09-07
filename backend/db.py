"""
Database integration module for Navigate the Slip game.
Handles Supabase client initialization and database operations.
"""

import os
import uuid
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime
import logging
from supabase import create_client, Client
from supabase.lib.client_options import ClientOptions

logger = logging.getLogger(__name__)

class DatabaseError(Exception):
    """Custom exception for database operations"""
    pass

class DatabaseClient:
    """Handles all database operations for the game"""
    
    def __init__(self):
        self.supabase: Client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Supabase client with error handling"""
        try:
            supabase_url = os.getenv('SUPABASE_URL')
            supabase_key = os.getenv('SUPABASE_KEY')
            
            if not supabase_url or not supabase_key:
                raise DatabaseError("Missing SUPABASE_URL or SUPABASE_KEY environment variables")
            
            # Configure client options for better error handling
            client_options = ClientOptions(
                auto_refresh_token=True,
                persist_session=True,
                timeout=30000  # 30 seconds timeout
            )
            
            self.supabase = create_client(
                supabase_url=supabase_url,
                supabase_key=supabase_key,
                options=client_options
            )
            
            logger.info("Supabase client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {str(e)}")
            raise DatabaseError(f"Database initialization failed: {str(e)}")
    
    async def create_session(self, topic: str) -> str:
        """
        Create a new game session.
        
        Args:
            topic: The secret topic for the game
            
        Returns:
            session_id: UUID string of the created session
            
        Raises:
            DatabaseError: If session creation fails
        """
        try:
            session_id = str(uuid.uuid4())
            
            session_data = {
                'id': session_id,
                'topic': topic,
                'current_room': 1,
                'spy_position': None,
                'is_complete': False,
                'created_at': datetime.utcnow().isoformat()
            }
            
            result = self.supabase.table('game_sessions').insert(session_data).execute()
            
            if not result.data:
                raise DatabaseError("Failed to create session - no data returned")
            
            logger.info(f"Created new game session: {session_id}")
            return session_id
            
        except Exception as e:
            logger.error(f"Failed to create session: {str(e)}")
            raise DatabaseError(f"Session creation failed: {str(e)}")
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve session data by ID.
        
        Args:
            session_id: UUID string of the session
            
        Returns:
            Session data dictionary or None if not found
            
        Raises:
            DatabaseError: If retrieval fails
        """
        try:
            result = self.supabase.table('game_sessions').select('*').eq('id', session_id).execute()
            
            if not result.data:
                logger.warning(f"Session not found: {session_id}")
                return None
            
            session_data = result.data[0]
            logger.info(f"Retrieved session: {session_id}")
            return session_data
            
        except Exception as e:
            logger.error(f"Failed to retrieve session {session_id}: {str(e)}")
            raise DatabaseError(f"Session retrieval failed: {str(e)}")
    
    async def save_images(self, session_id: str, images: List[Dict[str, Any]]) -> bool:
        """
        Save generated images for a session.
        
        Args:
            session_id: UUID string of the session
            images: List of image dictionaries with keys: player_number, image_data, is_spy
            
        Returns:
            True if successful
            
        Raises:
            DatabaseError: If save operation fails
        """
        try:
            # First, delete existing images for this session to avoid duplicates
            delete_result = self.supabase.table('game_images').delete().eq('session_id', session_id).execute()
            
            # Prepare image data for insertion
            image_records = []
            for image in images:
                image_record = {
                    'session_id': session_id,
                    'player_number': image['player_number'],
                    'image_data': image['image_data'],
                    'is_spy': image['is_spy'],
                    'created_at': datetime.utcnow().isoformat()
                }
                image_records.append(image_record)
            
            # Insert all images at once
            result = self.supabase.table('game_images').insert(image_records).execute()
            
            if not result.data:
                raise DatabaseError("Failed to save images - no data returned")
            
            logger.info(f"Saved {len(images)} images for session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save images for session {session_id}: {str(e)}")
            raise DatabaseError(f"Image save failed: {str(e)}")
    
    async def get_images(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve all images for a session.
        
        Args:
            session_id: UUID string of the session
            
        Returns:
            List of image dictionaries
            
        Raises:
            DatabaseError: If retrieval fails
        """
        try:
            result = self.supabase.table('game_images')\
                .select('*')\
                .eq('session_id', session_id)\
                .order('player_number')\
                .execute()
            
            if not result.data:
                logger.warning(f"No images found for session: {session_id}")
                return []
            
            logger.info(f"Retrieved {len(result.data)} images for session: {session_id}")
            return result.data
            
        except Exception as e:
            logger.error(f"Failed to retrieve images for session {session_id}: {str(e)}")
            raise DatabaseError(f"Image retrieval failed: {str(e)}")
    
    async def update_room(self, session_id: str, room: int, spy_position: Optional[int] = None) -> bool:
        """
        Update the current room for a session.
        
        Args:
            session_id: UUID string of the session
            room: Current room number (1, 2, or 3)
            spy_position: Position of the spy in the current room
            
        Returns:
            True if successful
            
        Raises:
            DatabaseError: If update fails
        """
        try:
            update_data = {
                'current_room': room,
                'updated_at': datetime.utcnow().isoformat()
            }
            
            if spy_position is not None:
                update_data['spy_position'] = spy_position
            
            result = self.supabase.table('game_sessions')\
                .update(update_data)\
                .eq('id', session_id)\
                .execute()
            
            if not result.data:
                raise DatabaseError("Failed to update room - no data returned")
            
            logger.info(f"Updated session {session_id} to room {room}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update room for session {session_id}: {str(e)}")
            raise DatabaseError(f"Room update failed: {str(e)}")
    
    async def mark_complete(self, session_id: str) -> bool:
        """
        Mark a game session as complete.
        
        Args:
            session_id: UUID string of the session
            
        Returns:
            True if successful
            
        Raises:
            DatabaseError: If update fails
        """
        try:
            update_data = {
                'is_complete': True,
                'completed_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat()
            }
            
            result = self.supabase.table('game_sessions')\
                .update(update_data)\
                .eq('id', session_id)\
                .execute()
            
            if not result.data:
                raise DatabaseError("Failed to mark complete - no data returned")
            
            logger.info(f"Marked session {session_id} as complete")
            return True
            
        except Exception as e:
            logger.error(f"Failed to mark session {session_id} as complete: {str(e)}")
            raise DatabaseError(f"Session completion update failed: {str(e)}")
    
    async def cleanup_old_sessions(self, hours_old: int = 24) -> int:
        """
        Clean up old game sessions and their associated images.
        
        Args:
            hours_old: Number of hours after which sessions are considered old
            
        Returns:
            Number of sessions cleaned up
            
        Raises:
            DatabaseError: If cleanup fails
        """
        try:
            cutoff_time = datetime.utcnow().replace(hour=datetime.utcnow().hour - hours_old)
            
            # First get the sessions to be deleted
            sessions_to_delete = self.supabase.table('game_sessions')\
                .select('id')\
                .lt('created_at', cutoff_time.isoformat())\
                .execute()
            
            if not sessions_to_delete.data:
                logger.info("No old sessions to clean up")
                return 0
            
            session_ids = [session['id'] for session in sessions_to_delete.data]
            
            # Delete associated images first
            for session_id in session_ids:
                self.supabase.table('game_images').delete().eq('session_id', session_id).execute()
            
            # Delete the sessions
            delete_result = self.supabase.table('game_sessions')\
                .delete()\
                .lt('created_at', cutoff_time.isoformat())\
                .execute()
            
            cleaned_count = len(session_ids)
            logger.info(f"Cleaned up {cleaned_count} old sessions")
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Failed to cleanup old sessions: {str(e)}")
            raise DatabaseError(f"Session cleanup failed: {str(e)}")
    
    async def health_check(self) -> bool:
        """
        Perform a basic health check on the database connection.
        
        Returns:
            True if connection is healthy
            
        Raises:
            DatabaseError: If health check fails
        """
        try:
            # Simple query to test connection
            result = self.supabase.table('game_sessions').select('count').limit(1).execute()
            logger.info("Database health check passed")
            return True
            
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            raise DatabaseError(f"Health check failed: {str(e)}")

# Singleton instance for the application
db_client = DatabaseClient()