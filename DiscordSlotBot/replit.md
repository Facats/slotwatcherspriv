# Overview

This is a Discord Slot Bot designed to manage shop slots in Discord servers. The bot provides a comprehensive slot management system that allows administrators to create time-limited slots for users with specific permissions and ping limits. Users receive dedicated channel access with controlled messaging capabilities, and the bot automatically enforces rules around slot duration, ping limits, and permissions. The system includes automated termination processes, manual administrative controls, and real-time notifications to ensure proper slot usage and management.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Bot Framework
- Built on discord.py with the commands extension for slash command support
- Asynchronous architecture using asyncio for concurrent operations
- Modular design with separate components for database management, slot operations, and utilities

## Database Design
- SQLite database with aiosqlite for async operations
- Three main tables:
  - `slots`: Core slot data including user, guild, channel, level, timestamps, and status
  - `pings`: Tracking ping usage with timestamps for rate limiting
  - `slot_roles`: Managing special roles created for slot users
- Database abstraction layer through the Database class for clean separation of concerns

## Slot Management System
- Five configurable slot levels (1-4 and partnered) with different durations and ping limits
- Level-based permissions and time restrictions:
  - Levels 1-3: Temporary slots (1 week to 1 month)
  - Level 4 & Partnered: Lifetime slots with enhanced privileges
- Automated role creation and permission management per user
- Dynamic channel name updates to reflect slot status

## Permission Management
- Special role creation for each slot user to enable granular permission control
- Channel-specific permission overrides for typing access
- Automatic role assignment and removal based on slot status
- Permission restoration when slots are terminated

## Background Task System
- Automated slot expiration checking and cleanup
- Scheduled tasks for expired slot termination
- Real-time ping limit monitoring and enforcement

## Command Structure
- `/slotcreate` - Administrative slot creation with user, level, and channel parameters
- `/removeslot` - Manual slot termination with reason tracking
- Automatic ping detection and response system for @everyone/@here usage

## Notification System
- Real-time ping usage feedback showing remaining daily allowances
- Automated termination notifications with detailed reasons
- Embed-based messaging with consistent styling and color coding

# External Dependencies

## Discord API
- discord.py library for Discord bot functionality
- Requires bot token and appropriate Discord permissions
- Needs message content intent, member intent, and guild intent

## Database
- SQLite for local data persistence
- aiosqlite for asynchronous database operations
- No external database server required

## Python Libraries
- Standard library modules: datetime, timedelta, logging, os, re, asyncio
- No additional third-party dependencies beyond discord.py and aiosqlite

## Discord Server Requirements
- Bot needs administrator permissions or specific permission set including:
  - Manage roles
  - Manage channels
  - Send messages
  - Use slash commands
  - Read message history