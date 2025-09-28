import discord
from discord.ext import commands, tasks
import asyncio
import logging
import os
from datetime import datetime, timedelta
import re

from database import Database
from slot_manager import SlotManager
from config import Config
from utils import create_embed, format_duration

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SlotBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            activity=discord.Activity(type=discord.ActivityType.watching, name="slots")
        )
        
        self.db = Database()
        self.slot_manager = SlotManager(self.db)
        self.config = Config()
        
    async def setup_hook(self):
        """Called when the bot is starting up"""
        await self.db.init_db()
        logger.info("Database initialized")
        
        # Start background tasks
        self.check_expired_slots.start()
        logger.info("Background tasks started")
        
        # Sync commands
        try:
            synced = await self.tree.sync()
            logger.info(f"Synced {len(synced)} command(s)")
        except Exception as e:
            logger.error(f"Failed to sync commands: {e}")

    async def on_ready(self):
        logger.info(f'{self.user} has connected to Discord!')
        logger.info(f'Bot is in {len(self.guilds)} guilds')

    async def on_message(self, message):
        """Monitor messages for @everyone and @here pings"""
        if message.author.bot:
            return
            
        # Check if message contains @everyone or @here
        if '@everyone' in message.content or '@here' in message.content:
            logger.info(f"Detected ping from user {message.author.id} in guild {message.guild.id}")
            # Check if user has an active slot
            slot = await self.db.get_active_slot(message.author.id, message.guild.id)
            logger.info(f"Active slot for user {message.author.id}: {slot}")
            if slot:
                # Record the ping
                success = await self.db.record_ping(slot['id'])
                if success:
                    # Get updated ping count for today
                    pings_today = await self.db.get_pings_today(slot['id'])
                    level_info = self.config.SLOT_LEVELS[slot['level']]
                    
                    # Create response message
                    embed = discord.Embed(
                        title="📊 Ping Usage",
                        description=f"{pings_today}/{level_info['ping_limit']} pings used",
                        color=0x00ff00 if pings_today <= level_info['ping_limit'] else 0xff0000
                    )
                    embed.set_footer(text=f"Slot Bot • {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')} • Support: https://discord.gg/vexii")
                    
                    await message.reply(embed=embed, delete_after=10)
                    
                    # Check if ping limit exceeded
                    if pings_today > level_info['ping_limit']:
                        await self.terminate_slot(
                            slot['user_id'], 
                            slot['guild_id'], 
                            "Ping limit exceeded",
                            automated=True
                        )

    @tasks.loop(minutes=5)
    async def check_expired_slots(self):
        """Check for expired slots and terminate them"""
        try:
            expired_slots = await self.db.get_expired_slots()
            for slot in expired_slots:
                await self.terminate_slot(
                    slot['user_id'],
                    slot['guild_id'],
                    "Slot duration expired",
                    automated=True
                )
        except Exception as e:
            logger.error(f"Error checking expired slots: {e}")

    async def terminate_slot(self, user_id: int, guild_id: int, reason: str, automated: bool = False):
        """Terminate a slot and clean up permissions"""
        try:
            guild = self.get_guild(guild_id)
            if not guild:
                logger.error(f"Guild {guild_id} not found")
                return
                
            user = guild.get_member(user_id)
            slot = await self.db.get_active_slot(user_id, guild_id)
            
            if not slot:
                logger.warning(f"No active slot found for user {user_id} in guild {guild_id}")
                return
                
            # Remove slot from database
            await self.db.deactivate_slot(slot['id'])
            
            # Clean up permissions
            await self.slot_manager.cleanup_slot(guild, user, slot['channel_id'])
            
            # Send notification
            channel = guild.get_channel(slot['channel_id'])
            if channel and hasattr(channel, 'send'):
                embed = create_embed(
                    title="🚫 Slot Terminated",
                    description=f"Slot for {user.mention if user else f'<@{user_id}>'} has been terminated.",
                    fields=[
                        ("Reason", reason, False),
                        ("Type", "Automatic" if automated else "Manual", True),
                        ("Terminated At", datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC"), True)
                    ],
                    color=0xff0000
                )
                await channel.send(embed=embed)
                
            logger.info(f"Terminated slot for user {user_id} in guild {guild_id}: {reason}")
            
        except Exception as e:
            logger.error(f"Error terminating slot: {e}")

bot = SlotBot()

@bot.tree.command(name="slotcreate", description="Create a new slot for a user")
@discord.app_commands.describe(
    user="The user to create a slot for",
    level="The slot level (1-4 or partnered)",
    channel="The channel for the slot"
)
async def slotcreate(interaction: discord.Interaction, user: discord.Member, level: str, channel: discord.TextChannel):
    """Create a new slot for a user"""
    try:
        # Check if user has permission (admin or manage_guild)
        if not hasattr(interaction.user, 'guild_permissions') or not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.manage_guild):
            await interaction.response.send_message("❌ You don't have permission to create slots!", ephemeral=True)
            return
            
        # Validate level
        if level.lower() not in bot.config.SLOT_LEVELS:
            valid_levels = ", ".join(bot.config.SLOT_LEVELS.keys())
            await interaction.response.send_message(f"❌ Invalid level! Valid levels: {valid_levels}", ephemeral=True)
            return
            
        # Check if user already has an active slot
        existing_slot = await bot.db.get_active_slot(user.id, interaction.guild.id if interaction.guild else 0)
        if existing_slot:
            await interaction.response.send_message(f"❌ {user.mention} already has an active slot!", ephemeral=True)
            return
            
        # Create the slot
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
        
        await interaction.response.defer()
            
        slot_id = await bot.slot_manager.create_slot(
            user=user,
            level=level.lower(),
            channel=channel,
            guild=interaction.guild
        )
        
        if slot_id:
            level_info = bot.config.SLOT_LEVELS[level.lower()]
            duration_text = format_duration(level_info['duration'])
            
            embed = create_embed(
                title="✅ Slot Created Successfully",
                description=f"Shop slot created for {user.mention}",
                fields=[
                    ("Level", level.title(), True),
                    ("Duration", duration_text, True),
                    ("Channel", channel.mention, True),
                    ("Ping Allowance", f"{level_info['ping_limit']} every {level_info['ping_cooldown']} hours", False),
                    ("Created By", interaction.user.mention, True),
                    ("Created At", datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC"), True)
                ],
                color=0x00ff00
            )
            
            await interaction.followup.send(embed=embed)
            logger.info(f"Created {level} slot for {user.id} in channel {channel.id}")
        else:
            await interaction.followup.send("❌ Failed to create slot. Please try again.", ephemeral=True)
            
    except Exception as e:
        logger.error(f"Error in slotcreate command: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message("❌ An error occurred while creating the slot.", ephemeral=True)
        else:
            await interaction.followup.send("❌ An error occurred while creating the slot.", ephemeral=True)

@bot.tree.command(name="removeslot", description="Remove a user's slot")
@discord.app_commands.describe(
    user="The user whose slot to remove",
    reason="Reason for removal"
)
async def removeslot(interaction: discord.Interaction, user: discord.Member, reason: str):
    """Remove a user's slot manually"""
    try:
        # Check permissions
        if not hasattr(interaction.user, 'guild_permissions') or not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.manage_guild):
            await interaction.response.send_message("❌ You don't have permission to remove slots!", ephemeral=True)
            return
            
        # Check if user has an active slot
        slot = await bot.db.get_active_slot(user.id, interaction.guild.id if interaction.guild else 0)
        if not slot:
            await interaction.response.send_message(f"❌ {user.mention} doesn't have an active slot!", ephemeral=True)
            return
            
        await interaction.response.defer()
        
        # Terminate the slot
        if not interaction.guild:
            await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        await bot.terminate_slot(user.id, interaction.guild.id, f"{reason} (Removed by {interaction.user.display_name})")
        
        embed = create_embed(
            title="✅ Slot Removed",
            description=f"Slot for {user.mention} has been removed.",
            fields=[
                ("Reason", reason, False),
                ("Removed By", interaction.user.mention, True),
                ("Removed At", datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC"), True)
            ],
            color=0xff9900
        )
        
        await interaction.followup.send(embed=embed)
        logger.info(f"Manually removed slot for {user.id} by {interaction.user.id}: {reason}")
        
    except Exception as e:
        logger.error(f"Error in removeslot command: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message("❌ An error occurred while removing the slot.", ephemeral=True)
        else:
            await interaction.followup.send("❌ An error occurred while removing the slot.", ephemeral=True)

@bot.tree.command(name="slotinfo", description="Get information about a user's slot")
@discord.app_commands.describe(user="The user to check (optional)")
async def slotinfo(interaction: discord.Interaction, user: discord.Member = None):
    """Get information about a slot"""
    try:
        target_user = user or interaction.user
        
        slot = await bot.db.get_active_slot(target_user.id, interaction.guild.id if interaction.guild else 0)
        if not slot:
            await interaction.response.send_message(f"❌ {target_user.mention} doesn't have an active slot!", ephemeral=True)
            return
            
        level_info = bot.config.SLOT_LEVELS[slot['level']]
        pings_today = await bot.db.get_pings_today(slot['id'])
        
        # Calculate time remaining
        expires_at = datetime.fromisoformat(slot['expires_at'])
        time_remaining = expires_at - datetime.now()
        
        embed = create_embed(
            title="📋 Slot Information",
            description=f"Slot details for {target_user.mention}",
            fields=[
                ("Level", slot['level'].title(), True),
                ("Channel", f"<#{slot['channel_id']}>", True),
                ("Pings Today", f"{pings_today}/{level_info['ping_limit']}", True),
                ("Time Remaining", format_duration(time_remaining.total_seconds()) if time_remaining.total_seconds() > 0 else "Expired", False),
                ("Created At", datetime.fromisoformat(slot['created_at']).strftime("%Y-%m-%d %H:%M:%S UTC"), True),
                ("Expires At", expires_at.strftime("%Y-%m-%d %H:%M:%S UTC"), True)
            ],
            color=0x0099ff
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error in slotinfo command: {e}")
        await interaction.response.send_message("❌ An error occurred while fetching slot information.", ephemeral=True)

@bot.tree.command(name="debugslots", description="Debug: Show all slots in database")
async def debugslots(interaction: discord.Interaction):
    """Debug command to check database contents"""
    try:
        # Check if user has permission (admin only)
        if not hasattr(interaction.user, 'guild_permissions') or not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Admin only command!", ephemeral=True)
            return
            
        # Get all slots
        import aiosqlite
        async with aiosqlite.connect(bot.db.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM slots ORDER BY created_at DESC LIMIT 10")
            slots = await cursor.fetchall()
            
            if not slots:
                await interaction.response.send_message("🔍 No slots found in database", ephemeral=True)
                return
            
            slot_list = []
            for slot in slots:
                slot_dict = dict(slot)
                user_mention = f"<@{slot_dict['user_id']}>"
                status = "🟢 Active" if slot_dict['is_active'] else "🔴 Inactive"
                slot_list.append(f"{user_mention} - Level {slot_dict['level']} - {status}")
            
            embed = discord.Embed(
                title="🔍 Database Debug - Recent Slots",
                description="\n".join(slot_list[:10]),
                color=0x0099ff
            )
            embed.set_footer(text=f"Slot Bot • {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')} • Support: https://discord.gg/vexii")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
                
    except Exception as e:
        logger.error(f"Error in debugslots command: {e}")
        await interaction.response.send_message(f"❌ Debug error: {str(e)}", ephemeral=True)

if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        logger.error("DISCORD_TOKEN environment variable not set!")
        exit(1)
    
    try:
        bot.run(token)
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")
