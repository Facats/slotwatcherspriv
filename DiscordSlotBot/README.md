# 🎰 Discord Slot Bot — Easy Setup Guide  

This bot helps you manage **shop slots** in your Discord server with automated roles, permissions, time limits, and ping control.  

---

## ✨ Features
- **Slot Management** – Create slots with 5 levels (1–4 + Partnered)  
- **Role Control** – Automatically gives/removes slot roles  
- **Ping Monitoring** – Tracks `@everyone` / `@here` usage with limits  
- **Auto Cleanup** – Removes expired slots or overused pings  
- **Live Updates** – Get instant notifications about slot status  

---

## 🎚 Slot Levels

| Level      | Duration  | Ping Limit | Cooldown |
|------------|-----------|------------|-----------|
| **1**      | 1 week    | 1/day      | 72 hrs   |
| **2**      | 2 weeks   | 1/day      | 48 hrs   |
| **3**      | 1 month   | 1/day      | 24 hrs   |
| **4**      | Lifetime  | 2/day      | 24 hrs   |
| **Partner**| Lifetime  | 1/day      | 24 hrs   |

---

## 🚀 Setup Steps  

### 1️⃣ Create Your Bot  
1. Go to the [Discord Developer Portal](https://discord.com/developers/applications)  
2. Click **New Application** → name it  
3. Open the **Bot** tab → click **Add Bot**  
4. Copy the **Token** (keep this safe)  
5. Enable:  
   - Message Content Intent  
   - Server Members Intent  
   - Presence Intent  

---

### 2️⃣ Give Bot Permissions  
The bot needs either:  
- **Administrator** (easiest)  
- OR these specific permissions:  
  - Manage Roles  
  - Manage Channels  
  - Send Messages  
  - Use Slash Commands  
  - Read Message History  
  - View Channels  

---

### 3️⃣ Configure the Bot  

1. **Add Token** (Replit example):  
   - Open **Secrets** → add:  
     - Key: `DISCORD_TOKEN`  
     - Value: your bot token  

2. **Set Role ID**:  
   - Make a **Slot Role** in your Discord server  
   - Right-click → **Copy ID** (enable Developer Mode first)  
   - In `config.py`, replace with your role ID:  
     ```python
     SLOT_ROLE_ID = 1234567890123456789
     ```  

---

### 4️⃣ Invite Bot to Your Server  
1. Go to **Developer Portal → OAuth2 → URL Generator**  
2. Select scopes:  
   - `bot`  
   - `applications.commands`  
3. Add permissions (**Administrator recommended**)  
4. Copy the link → open it → invite bot to your server  

---

### 5️⃣ Run the Bot  

**Option A: Replit (24/7)**  
- Click **Deploy** → choose **Reserved VM Deployments**  

**Option B: Local PC**  
```bash
pip install discord.py aiosqlite
python main.py

🛠 Commands

/slotcreate – Create a slot

user: who gets it

level: 1–4 or partnered

channel: slot channel

/removeslot – End a slot

user: whose slot to remove

reason: optional

/slotinfo – View slot details

user: optional (defaults to yourself)

⚙️ How It Works

Slot Creation – Bot gives role, updates channel, starts timer

Ping Monitoring – Tracks daily @everyone/@here, enforces limits

Auto Cleanup – Every 5 mins expired slots are removed, channels reset

🧩 File Structure

main.py – Commands & events

database.py – Slot & ping data

slot_manager.py – Slot logic & cleanup

config.py – Settings & levels

utils.py – Helpers & formatting

🗄 Database

slots – Tracks slots

pings – Tracks ping usage

slot_roles – Role management (not active in this version)

❓ Troubleshooting

Bot Not Responding → Check token & permissions

Commands Missing → Bot needs Use Slash Commands

Permission Errors → Bot role must be above slot role

Role ID Issues → Use Developer Mode to copy IDs

🤝 Support

Re-check this guide

Confirm permissions & token

Review logs for errors