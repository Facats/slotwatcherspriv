import discord
from discord.ext import commands
import logging
from datetime import datetime, timedelta
from config import Config

logger = logging.getLogger(__name__)

class SlotManager:
    def __init__(self, database):
        self.db = database
        self.config = Config()
        # Get the slot role ID from config
        global SLOT_ROLE_ID
        SLOT_ROLE_ID = self.config.SLOT_ROLE_ID
    
    async def create_slot(self, user: discord.Member, level: str, channel: discord.TextChannel, guild: discord.Guild) -> int:
        """Create a new slot with proper permissions"""
        try:
            level_info = self.config.SLOT_LEVELS[level]
            
            # Get or create the special role for this user
            role = await self.get_or_create_slot_role(guild, user)
            if not role:
                logger.error(f"Failed to create role for user {user.id}")
                return None
            
            # Assign role to user
            await user.add_roles(role, reason=f"Slot created - Level {level}")
            
            # Set channel permissions for the user specifically
            await self.set_channel_permissions(channel, user, True)
            
            # Update channel name to show it's occupied
            await self.update_channel_name(channel, user, level)
            
            # Create slot in database
            duration_seconds = level_info['duration']
            if duration_seconds == -1:  # Lifetime
                duration_seconds = 365 * 24 * 3600 * 100  # 100 years as "lifetime"
            
            slot_id = await self.db.create_slot(
                user_id=user.id,
                guild_id=guild.id,
                channel_id=channel.id,
                level=level,
                duration_seconds=duration_seconds,
                created_by=user.id  # This should be the admin who created it
            )
            
            return slot_id
            
        except Exception as e:
            logger.error(f"Error creating slot: {e}")
            return None
    
    async def get_or_create_slot_role(self, guild: discord.Guild, user: discord.Member) -> discord.Role:
        """Get the slot role for users"""
        try:
            # Use the role ID from config - you need to set this in config.py
            slot_role_id = SLOT_ROLE_ID
            role = guild.get_role(slot_role_id)
            
            if role:
                logger.info(f"Found slot role {role.id} for user {user.id}")
                return role
            else:
                logger.error(f"Slot role {slot_role_id} not found in guild {guild.id}")
                return None
            
        except Exception as e:
            logger.error(f"Error getting slot role: {e}")
            return None
    
    async def set_channel_permissions(self, channel: discord.TextChannel, user: discord.Member, grant: bool):
        """Set or remove typing permissions for a user in a channel"""
        try:
            if grant:
                # Grant typing permissions
                await channel.set_permissions(
                    user,
                    send_messages=True,
                    read_messages=True,
                    mention_everyone=True,
                    reason="Slot created - granting typing permissions"
                )
            else:
                # Remove typing permissions
                await channel.set_permissions(
                    user,
                    send_messages=False,
                    mention_everyone=False,
                    reason="Slot terminated - removing typing permissions"
                )
                
            logger.info(f"{'Granted' if grant else 'Removed'} permissions for user {user.id} in channel {channel.id}")
            
        except Exception as e:
            logger.error(f"Error setting channel permissions: {e}")
    
    async def update_channel_name(self, channel: discord.TextChannel, user: discord.Member = None, level: str = None):
        """Update channel name to reflect slot status"""
        try:
            if user and level:
                # Slot is occupied - replace "open" with username
                new_name = f"🛒│{user.display_name.lower().replace(' ', '-')}-slot"
            else:
                # Slot is available
                new_name = "🛒│open-slot"
            
            # Limit name length (Discord channel name limit is 100 chars)
            if len(new_name) > 100:
                new_name = new_name[:97] + "..."
            
            await channel.edit(name=new_name, reason="Slot status update")
            logger.info(f"Updated channel {channel.id} name to: {new_name}")
            
        except Exception as e:
            logger.error(f"Error updating channel name: {e}")
    
    async def cleanup_slot(self, guild: discord.Guild, user: discord.Member, channel_id: int):
        """Clean up slot permissions and channel"""
        try:
            channel = guild.get_channel(channel_id)
            
            if user:
                # Remove user permissions from channel
                if channel and hasattr(channel, 'set_permissions'):
                    await self.set_channel_permissions(channel, user, False)
                
                # Remove the slot role from the user
                slot_role_id = SLOT_ROLE_ID
                role = guild.get_role(slot_role_id)
                if role and role in user.roles:
                    try:
                        await user.remove_roles(role, reason="Slot terminated - removing slot role")
                        logger.info(f"Removed slot role {role.id} from user {user.id}")
                    except Exception as e:
                        logger.error(f"Error removing role from user: {e}")
            
            # Reset channel name
            if channel and hasattr(channel, 'edit'):
                await self.update_channel_name(channel)
            
            logger.info(f"Cleaned up slot for user {user.id if user else 'unknown'}")
            
        except Exception as e:
            logger.error(f"Error cleaning up slot: {e}")
    
    async def check_ping_limits(self, slot_id: int, level: str) -> bool:
        """Check if ping limits are exceeded for a slot"""
        try:
            level_info = self.config.SLOT_LEVELS[level]
            cooldown_hours = level_info['ping_cooldown']
            ping_limit = level_info['ping_limit']
            
            # Get pings in the cooldown timeframe
            pings_in_timeframe = await self.db.get_pings_in_timeframe(slot_id, cooldown_hours)
            
            return pings_in_timeframe <= ping_limit
            
        except Exception as e:
            logger.error(f"Error checking ping limits: {e}")
            return False
