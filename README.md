# Polymarket Alert Bot

A Python bot that monitors Polymarket prediction markets and sends Telegram alerts when significant changes in liquidity occur.

## Features

- 🔍 Monitors the 500 busiest sports events on Polymarket every 30 minutes
- 🏆 Sports only (crypto, politics, pop culture and weather are ignored)
- 📊 Alerts when volume or liquidity grows by at least $5,000 between checks
- 📱 Sends Telegram messages in Bulgarian with the favourite, decimal odds and link
- 💾 Persists snapshots in SQLite

## Alert Format

```
🌊 СКОК В ОБЕМА: +$12,500
🏆 Мач: Thunder vs. Pelicans
👑 Водещ изход: Thunder
📊 Коефициент: 1.77
🔗 https://polymarket.com/event/nba-okc-nop-2026-12-23
```

A liquidity-only spike is headed `СКОК В ЛИКВИДНОСТТА`.

## Requirements

- Python 3.11+
- uv (package manager)
- Telegram bot token and chat ID
- Linux VM/Server

## Local Setup

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/polymarket-pool-alerts.git
cd polymarket-pool-alerts
```

### 2. Install dependencies
```bash
# Install uv 
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install project dependencies
uv sync
```

### 3. Configure Telegram

Create a `.env` file:
```bash
TELEGRAM_TOKEN=your_bot_token_here
TELEGRAM_CHAT=your_chat_id_here
```
### 4. Run locally
```bash
uv run main.py
```
### VM/Cloud Instance 

### 1. Connect and setup
```bash
# SSH into your instance
ssh -i your-key.key ubuntu@YOUR_IP

# Update system
sudo apt update
sudo apt install -y python3 python3-pip git

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.cargo/env
```

### 2. Deploy the bot
```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/polymarket-pool-alerts.git
cd polymarket-pool-alerts

# Install dependencies
uv sync

# Create .env file with your Telegram credentials
nano .env
```

### 3. Setup as a systemd service

Create service file:
```bash
sudo nano /etc/systemd/system/polymarket-bot.service
```

Configuration:
```ini
[Unit]
Description=Polymarket Alert Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/polymarket-pool-alerts
ExecStart=/home/ubuntu/polymarket-pool-alerts/.venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable polymarket-bot
sudo systemctl start polymarket-bot
```

### 4. Monitor the bot
```bash
# Check status
sudo systemctl status polymarket-bot

# View live logs
sudo journalctl -u polymarket-bot -f

# View bot log file
tail -f ~/polymarket-pool-alerts/bot.log
```

## Configuration

Edit `config.py` to customize:
```python
CHECK_INTERVAL_MINUTES = 30  # How often to check
SPIKE_THRESHOLD_USD = 5000  # Alert threshold in dollars
MARKETS_TO_FETCH = 500  # Number of sports events to monitor
```

## Project Structure
```
polymarket-pool-alerts/
├── main.py              # Entry point and monitoring loop
├── fetch_data.py        # Polymarket API integration
├── database.py          # SQLite operations
├── monitor.py           # Change detection logic
├── alerts.py            # Telegram integration
├── logger.py            # Logging configuration
├── test_monitor.py      # Monitor tests
├── test_database.py     # Database tests
├── markets.db           # SQLite database (created on first run)
├── bot.log              # Log file (created on first run)
└── .env                 # Telegram credentials (not in git)
```

## Testing

Run tests locally:
```bash
uv run pytest -v
```

## API Reference

**Polymarket Gamma API:**
- Endpoint: `https://gamma-api.polymarket.com/events`
- No authentication required
- Rate limits: Reasonable for personal use
- [Documentation](https://docs.polymarket.com/)

## What I Learned

- Working with REST APIs and pagination
- SQLite for persistent data storage
- Deploying to cloud infrastructure 
- Setting up systemd services
- Managing secrets with .env files

## Possible Future Improvements

- [ ] Configurable thresholds per category
- [ ] Daily summary instead of real-time alerts
- [ ] Web dashboard for monitoring


## License

MIT


## Acknowledgments

Built using:
- [Polymarket API](https://docs.polymarket.com/)
- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- [uv](https://github.com/astral-sh/uv) for dependency management
