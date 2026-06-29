# Gamma Exposure Indicator

**Gamma Exposure Indicator** is a Python tool that automates the download of options chain data from CBOE, calculates dealer Gamma Exposure (GEX) metrics, and displays results as an interactive web chart. It supports any CBOE-listed asset: equities (AAPL, TSLA), indices (SPX), ETFs (SPY), and more.

---

## Interfaces

| Interface | Description |
|-----------|-------------|
| **Web App** | Interactive browser UI — works on PC and phone |
| **Desktop GUI** | Local Tkinter app (`python gui.py`) |
| **CLI** | Scriptable command-line (`python app.py`) |
| **Telegram Bot** | Remote via Telegram chat |

---

## Installation

### Prerequisites

| | Windows | macOS |
|---|---|---|
| Python 3.11 | [Anaconda](https://www.anaconda.com/) or [Miniconda](https://docs.conda.io/en/latest/miniconda.html) | Homebrew (`brew install python@3.11`) |
| Node.js 18+ | [nodejs.org](https://nodejs.org/) | Homebrew (`brew install node`) |

**Install Homebrew on macOS** (if not already installed):
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```
Then add it to your PATH (follow the instructions printed at the end of the install).

---

### Setup — Windows

1. Clone the repository:
```bash
git clone https://github.com/YOUR_USERNAME/gamma-exposure-indicator.git
cd gamma-exposure-indicator
```

2. Create and activate the conda environment:
```bash
conda create -n finance python=3.11 -y
conda activate finance
```

3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

4. Install Playwright browser:
```bash
playwright install chromium
```

5. Install frontend dependencies:
```bash
cd web/frontend
npm install
cd ../..
```

6. (Optional) Copy environment file:
```bash
copy src\env.sample src\.env
```

---

### Setup — macOS

1. Clone the repository:
```bash
git clone https://github.com/YOUR_USERNAME/gamma-exposure-indicator.git
cd gamma-exposure-indicator
```

2. Create and activate a virtual environment:
```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

> You need to run `source .venv/bin/activate` every time you open a new terminal before running the app.

3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

4. Install Playwright browser:
```bash
playwright install chromium
```

5. Install frontend dependencies:
```bash
cd web/frontend && npm install && cd ../..
```

6. Make the launch script executable (one time only):
```bash
chmod +x run_web.sh
```

7. (Optional) Copy environment file:
```bash
cp src/env.sample src/.env
```

---

## Web App (Recommended)

### Starting the App

**Windows — one-click:**
```
Double-click  run_web.bat
```

**macOS — one-click:**
```bash
./run_web.sh
```

Both scripts start the API server and frontend automatically and open your browser at `http://localhost:5173`. Press **Ctrl+C** to stop both servers.

---

### Manual Start (any platform)

Terminal 1 — API server:

```bash
# Windows
conda activate finance
uvicorn web.api:app --host 127.0.0.1 --port 8001 --reload

# macOS
source .venv/bin/activate
uvicorn web.api:app --host 127.0.0.1 --port 8001 --reload
```

Terminal 2 — Frontend:
```bash
cd web/frontend
npm run dev
# Opens at http://localhost:5173
```

---

### What You Can Do in the Web App

- Select any ticker from the preset chips or type your own
- Edit the **QUICK ADD** preset list — add or remove tickers, changes are saved automatically
- Configure expiration type, flip point calculation, and split visualization
- Interactive chart with hover tooltips, zoom, and pan
- Key level cards: Call Wall, Put Wall, Gamma Flip Point, Top Calls, Top Puts
- Copy-ready Pine Script for TradingView overlay

### Production Deployment (Linux Server)

See [Deployment](#deployment) at the bottom of this file.

---

## Desktop GUI

```bash
python gui.py
# Windows: double-click run_gui.bat
```

The GUI opens the interactive Plotly chart in your default browser after each analysis.

---

## CLI

```bash
python app.py --urls "https://www.cboe.com/delayed_quotes/spx/quote_table" --flip_point
```

| Flag | Description |
|------|-------------|
| `--flip_point` | Calculate gamma flip zero-crossing |
| `--zero_dte` | Only 0DTE options |
| `--split_visualization` | Separate calls/puts bars |
| `--expiration_type` | all / standard / weekly / monthly / quarterly |
| `--expiration_month` | Month filter (e.g. janeiro, agosto) or "all" |

---

## Telegram Bot

1. Set `WEBHOOK_DOMAIN` and `GEX_INDICATOR_TELEGRAM_BOT_TOKEN` in `src/.env`
2. Start ngrok: `ngrok http 5000`
3. Paste the forwarding URL into `WEBHOOK_DOMAIN`
4. Run: `python run_webhook.py`
5. Open [@GEXIndicatorBot](http://t.me/GEXIndicatorBot) on Telegram

---

## Architecture

```
CBOE (Playwright download)
    ↓ CSV  →  data/raw/
CBOEParser
    ↓ JSON →  data/processed/
GEX Calculator
    ↓ metrics dict
Plotly Chart Builder
    ↓ chart_json (interactive)
FastAPI  →  React Frontend  →  Browser
```

### Key Metrics

| Metric | Description |
|--------|-------------|
| **Call Wall** | Strike with highest positive GEX — resistance level |
| **Put Wall** | Strike with highest negative GEX — support level |
| **Gamma Flip** | Zero-crossing where dealer hedging behavior inverts |
| **Top Calls/Puts** | Next 3 highest-gamma strikes after the wall |

### GEX Formula
```
GEX = Gamma × Open_Interest × Multiplier × Last_Price
  Calls: Multiplier = +100
  Puts:  Multiplier = -100
```

---

## Deployment

### Requirements
- Linux server with Nginx + certbot already configured
- A domain name pointed at the server (`A record → server IP`)
- conda installed on the server

### Steps

```bash
# 1. Build frontend locally before deploying
cd web/frontend && npm run build && cd ../..

# 2. Push to GitHub and clone on the server
git clone https://github.com/YOUR_USERNAME/gamma-exposure-indicator.git
cd gamma-exposure-indicator

# 3. On the server — install dependencies
conda create -n finance python=3.11 -y
conda activate finance
pip install -r requirements.txt
playwright install chromium --with-deps
```

**Nginx config** (`/etc/nginx/sites-available/yourdomain.com`):
```nginx
server {
    server_name yourdomain.com www.yourdomain.com;

    location / {
        root /path/to/gamma-exposure-indicator/web/frontend/build;
        try_files $uri /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8002;
        proxy_set_header Host $host;
        proxy_read_timeout 300s;
    }
}
```

**Systemd service** (`/etc/systemd/system/gex.service`):
```ini
[Unit]
Description=GEX Indicator API
After=network.target

[Service]
User=YOUR_USER
WorkingDirectory=/path/to/gamma-exposure-indicator
ExecStart=/path/to/conda/envs/finance/bin/uvicorn web.api:app --host 127.0.0.1 --port 8002
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable gex && sudo systemctl start gex
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

---

## Notes

- CBOE downloads use Playwright with stealth settings to avoid bot detection
- Analysis typically takes 5–15 seconds per ticker (optimized Playwright waits + vectorized GEX calculation)
- The web app uses a subprocess-based worker to avoid asyncio/Playwright conflicts
- Designed to be modular — adding new data sources or analytics is straightforward

---

## GEX Theory — Market Maker Scenarios

### Positive GEX (Volatility Compression)
Market Makers are long options → they stabilize the market by trading against price moves.

- Price rises → MM sells the underlying
- Price falls → MM buys the underlying

### Negative GEX (Volatility Expansion)
Market Makers are short options → they amplify market movements.

- Price rises → MM buys the underlying
- Price falls → MM sells the underlying

The **Gamma Flip Point** is where the market transitions between these two regimes.

---

## Credits

This project is based on the original work by [VandersonTorres](https://github.com/VandersonTorres/gamma-exposure-indicator). Extended with a web interface, macOS support, speed optimisations, and improved GEX calculations.
