from datetime import timedelta

class Config:
    """Configuration class for slot bot settings"""
    
    # Slot level configurations
    SLOT_LEVELS = {
        "1": {
            "duration": 7 * 24 * 3600,  # 1 week in seconds
            "ping_limit": 1,
            "ping_cooldown": 72  # hours
        },
        "2": {
            "duration": 14 * 24 * 3600,  # 2 weeks in seconds
            "ping_limit": 1,
            "ping_cooldown": 48  # hours
        },
        "3": {
            "duration": 30 * 24 * 3600,  # 1 month in seconds
            "ping_limit": 1,
            "ping_cooldown": 24  # hours
        },
        "4": {
            "duration": -1,  # Lifetime (handled specially)
            "ping_limit": 2,
            "ping_cooldown": 24  # hours
        },
        "partnered": {
            "duration": -1,  # Lifetime (handled specially)
            "ping_limit": 1,
            "ping_cooldown": 24  # hours
        }
    }
    
    # Bot settings
    BOT_STATUS = "Watching slots"
    
    # Role ID for slot users - SET THIS TO YOUR SERVER'S ROLE ID
    SLOT_ROLE_ID = None  # Replace with your server's slot role ID
    
    # Channel settings
    OPEN_SLOT_NAME = "🛒│open-slot"
    
    # Colors for embeds
    COLORS = {
        "success": 0x00ff00,
        "error": 0xff0000,
        "warning": 0xff9900,
        "info": 0x0099ff,
        "neutral": 0x808080
    }
    
    # Log settings
    LOG_LEVEL = "INFO"
    LOG_FILE = "bot.log"
    
    # Database settings
    DATABASE_PATH = "slots.db"
    
    # Task intervals
    SLOT_CHECK_INTERVAL = 5  # minutes
    
    def get_level_info(self, level: str) -> dict:
        """Get level information safely"""
        return self.SLOT_LEVELS.get(level.lower(), {})
    
    def is_valid_level(self, level: str) -> bool:
        """Check if a level is valid"""
        return level.lower() in self.SLOT_LEVELS
    
    def get_all_levels(self) -> list:
        """Get all available levels"""
        return list(self.SLOT_LEVELS.keys())
