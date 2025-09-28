import sqlite3
import aiosqlite
import asyncio
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str = "slots.db"):
        self.db_path = db_path
        
    async def init_db(self):
        """Initialize the database with required tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Slots table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    channel_id INTEGER NOT NULL,
                    level TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT 1,
                    created_by INTEGER NOT NULL
                )
            ''')
            
            # Pings table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS pings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slot_id INTEGER NOT NULL,
                    ping_time TEXT NOT NULL,
                    FOREIGN KEY (slot_id) REFERENCES slots (id)
                )
            ''')
            
            # Roles table (to track special roles created)
            await db.execute('''
                CREATE TABLE IF NOT EXISTS slot_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    role_id INTEGER NOT NULL,
                    role_name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            ''')
            
            await db.commit()
            logger.info("Database tables initialized")
    
    async def create_slot(self, user_id: int, guild_id: int, channel_id: int, level: str, duration_seconds: int, created_by: int) -> int:
        """Create a new slot"""
        try:
            created_at = datetime.now()
            expires_at = created_at + timedelta(seconds=duration_seconds)
            
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute('''
                    INSERT INTO slots (user_id, guild_id, channel_id, level, created_at, expires_at, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, guild_id, channel_id, level, created_at.isoformat(), expires_at.isoformat(), created_by))
                
                slot_id = cursor.lastrowid
                await db.commit()
                
                logger.info(f"Created slot {slot_id} for user {user_id}")
                return slot_id
                
        except Exception as e:
            logger.error(f"Error creating slot: {e}")
            return None
    
    async def get_active_slot(self, user_id: int, guild_id: int) -> dict:
        """Get active slot for a user in a guild"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute('''
                    SELECT * FROM slots 
                    WHERE user_id = ? AND guild_id = ? AND is_active = 1
                ''', (user_id, guild_id))
                
                row = await cursor.fetchone()
                return dict(row) if row else None
                
        except Exception as e:
            logger.error(f"Error getting active slot: {e}")
            return None
    
    async def deactivate_slot(self, slot_id: int):
        """Deactivate a slot"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    UPDATE slots SET is_active = 0 WHERE id = ?
                ''', (slot_id,))
                await db.commit()
                
                logger.info(f"Deactivated slot {slot_id}")
                
        except Exception as e:
            logger.error(f"Error deactivating slot: {e}")
    
    async def record_ping(self, slot_id: int) -> bool:
        """Record a ping for a slot"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO pings (slot_id, ping_time)
                    VALUES (?, ?)
                ''', (slot_id, datetime.now().isoformat()))
                await db.commit()
                
                return True
                
        except Exception as e:
            logger.error(f"Error recording ping: {e}")
            return False
    
    async def get_pings_today(self, slot_id: int) -> int:
        """Get number of pings for a slot today"""
        try:
            today = datetime.now().date()
            start_of_day = datetime.combine(today, datetime.min.time())
            
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute('''
                    SELECT COUNT(*) FROM pings 
                    WHERE slot_id = ? AND ping_time >= ?
                ''', (slot_id, start_of_day.isoformat()))
                
                result = await cursor.fetchone()
                return result[0] if result else 0
                
        except Exception as e:
            logger.error(f"Error getting pings today: {e}")
            return 0
    
    async def get_expired_slots(self) -> list:
        """Get all expired but active slots"""
        try:
            now = datetime.now()
            
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute('''
                    SELECT * FROM slots 
                    WHERE is_active = 1 AND expires_at <= ?
                ''', (now.isoformat(),))
                
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting expired slots: {e}")
            return []
    
    async def save_slot_role(self, guild_id: int, role_id: int, role_name: str):
        """Save a slot role for tracking"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO slot_roles (guild_id, role_id, role_name, created_at)
                    VALUES (?, ?, ?, ?)
                ''', (guild_id, role_id, role_name, datetime.now().isoformat()))
                await db.commit()
                
        except Exception as e:
            logger.error(f"Error saving slot role: {e}")
    
    async def get_slot_role(self, guild_id: int, role_name: str) -> int:
        """Get slot role ID by name"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute('''
                    SELECT role_id FROM slot_roles 
                    WHERE guild_id = ? AND role_name = ?
                ''', (guild_id, role_name))
                
                result = await cursor.fetchone()
                return result[0] if result else None
                
        except Exception as e:
            logger.error(f"Error getting slot role: {e}")
            return None
    
    async def get_pings_in_timeframe(self, slot_id: int, hours: int) -> int:
        """Get number of pings for a slot in the last X hours"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute('''
                    SELECT COUNT(*) FROM pings 
                    WHERE slot_id = ? AND ping_time >= ?
                ''', (slot_id, cutoff_time.isoformat()))
                
                result = await cursor.fetchone()
                return result[0] if result else 0
                
        except Exception as e:
            logger.error(f"Error getting pings in timeframe: {e}")
            return 0
