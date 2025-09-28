import discord
from datetime import datetime, timedelta
import re

def create_embed(title: str, description: str = None, fields: list = None, color: int = 0x0099ff, footer: str = None) -> discord.Embed:
    """Create a formatted embed with consistent styling"""
    embed = discord.Embed(title=title, description=description, color=color)
    
    if fields:
        for field in fields:
            if len(field) >= 3:
                embed.add_field(name=field[0], value=field[1], inline=field[2])
            else:
                embed.add_field(name=field[0], value=field[1], inline=False)
    
    if footer:
        embed.set_footer(text=f"{footer} • Support: https://discord.gg/vexii")
    else:
        embed.set_footer(text=f"Slot Bot • {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')} • Support: https://discord.gg/vexii")
    
    return embed

def format_duration(seconds: float) -> str:
    """Format duration in seconds to human readable format"""
    if seconds == -1:  # Lifetime duration
        return "Lifetime"
    
    if seconds <= 0:
        return "Expired"
    
    if seconds >= 365 * 24 * 3600 * 10:  # More than 10 years
        return "Lifetime"
    
    duration = timedelta(seconds=int(seconds))
    
    days = duration.days
    hours, remainder = divmod(duration.seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    
    parts = []
    
    if days > 0:
        if days == 1:
            parts.append(f"{days} day")
        else:
            parts.append(f"{days} days")
    
    if hours > 0:
        if hours == 1:
            parts.append(f"{hours} hour")
        else:
            parts.append(f"{hours} hours")
    
    if minutes > 0 and days == 0:  # Only show minutes if no days
        if minutes == 1:
            parts.append(f"{minutes} minute")
        else:
            parts.append(f"{minutes} minutes")
    
    if not parts:
        return "Less than a minute"
    
    return ", ".join(parts)

def validate_channel_name(name: str) -> str:
    """Validate and format channel name according to Discord rules"""
    # Remove invalid characters and convert to lowercase
    name = re.sub(r'[^a-zA-Z0-9\-_]', '-', name.lower())
    
    # Remove consecutive dashes
    name = re.sub(r'-+', '-', name)
    
    # Remove leading/trailing dashes
    name = name.strip('-')
    
    # Ensure name is not empty
    if not name:
        name = "unnamed"
    
    # Limit length
    if len(name) > 90:  # Leave room for prefix/suffix
        name = name[:90]
    
    return name

def parse_mention(mention: str) -> int:
    """Parse user ID from mention string"""
    if not mention:
        return None
    
    # Remove mention formatting
    mention = mention.strip('<@!>')
    
    try:
        return int(mention)
    except ValueError:
        return None

def get_level_display_name(level: str) -> str:
    """Get display name for a level"""
    level_names = {
        "1": "Level 1",
        "2": "Level 2", 
        "3": "Level 3",
        "4": "Level 4",
        "partnered": "Partnered"
    }
    
    return level_names.get(level.lower(), level.title())

def format_ping_usage(current: int, limit: int) -> str:
    """Format ping usage display"""
    if current > limit:
        return f"⚠️ {current}/{limit} (EXCEEDED)"
    elif current == limit:
        return f"🟡 {current}/{limit} (AT LIMIT)"
    else:
        return f"🟢 {current}/{limit}"

def is_mention_ping(content: str) -> bool:
    """Check if message content contains @everyone or @here pings"""
    return '@everyone' in content or '@here' in content

def sanitize_input(text: str, max_length: int = 2000) -> str:
    """Sanitize user input to prevent injection and limit length"""
    if not text:
        return ""
    
    # Remove potential markdown that could break formatting
    text = text.replace('`', '\\`').replace('*', '\\*').replace('_', '\\_')
    
    # Limit length
    if len(text) > max_length:
        text = text[:max_length-3] + "..."
    
    return text

def get_ordinal(n: int) -> str:
    """Get ordinal suffix for a number (1st, 2nd, 3rd, etc.)"""
    if 10 <= n % 100 <= 20:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return f"{n}{suffix}"
