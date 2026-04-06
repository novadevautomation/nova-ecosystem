# Nova Dev Automation — AI Monetization Ecosystem

A complete, integrated system for generating multiple income streams using Claude AI and automation.

## Overview

This ecosystem consists of four interconnected components:

1. **GitHub Scanner Agent** — Discovers top AI/automation repos on GitHub, extracts reusable skills, and stores them in a persistent knowledge base
2. **PDF Guide** — Generates a professional 8-chapter $47 ebook on making money with Claude AI
3. **Marketing Agent** — Autonomous email outreach system with lead scoring, pitch optimization, and revenue tracking
4. **Trading Bot** — Algorithmic trading system with rule-based consensus strategy, paper trading gate, and strict live-trading requirements
5. **Dashboard** — Unified web interface showing marketing MRR, trading P&L, and system status

## Project Structure

```
nova-ecosystem/
├── config/                          # Centralized settings & environment config
│   └── settings.py
├── shared/                          # Shared utilities (Claude API, database, logging)
│   ├── claude_client.py
│   ├── database.py
│   └── logger.py
├── github_scanner/                  # GitHub repo discovery & skill extraction
│   ├── scanner_agent.py
│   ├── repo_analyzer.py
│   ├── skill_extractor.py
│   ├── memory_writer.py
│   ├── activator.py
│   ├── scheduler.py
│   └── GITHUB_SKILLS_MEMORY.md
├── part1_pdf_guide/                 # 8-chapter AI monetization guide
│   ├── content/
│   ├── assets/
│   ├── claude_writer.py
│   └── generator.py
├── part2_marketing_agent/           # Autonomous email outreach & optimization
│   ├── agent_core.py
│   ├── lead_generator.py
│   ├── email_sender.py
│   ├── revenue_tracker.py
│   ├── pitch_optimizer.py
│   └── orchestrator.py
├── part3_trading_bot/               # Algorithmic trading system
│   ├── data/
│   ├── strategies/
│   ├── risk_manager.py
│   ├── performance_monitor.py
│   ├── backtesting/
│   └── bot_runner.py
├── dashboard/                       # Flask web dashboard
│   ├── app.py
│   └── templates/
├── tests/                           # Comprehensive test suite (51/51 passing)
├── .env.example                     # Template for environment variables
├── requirements.txt                 # Python dependencies
└── nova.db                         # SQLite database (auto-created)
```

## Quick Start

### 1. Setup

```bash
# Clone and enter directory
git clone <your-repo-url> nova-ecosystem
cd nova-ecosystem

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# or: source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and fill in your API keys:
# - ANTHROPIC_API_KEY (Claude API)
# - GITHUB_TOKEN (GitHub repo scanning)
# - ALPACA_API_KEY (paper/live trading)
# - SENDGRID_API_KEY (email marketing)
```

### 2. Initialize & Test

```bash
# Run all tests (51 comprehensive tests)
python -m pytest tests/ -v

# Verify setup
python -c "from shared.database import init_db; init_db()"
```

### 3. Run Components

```bash
# GitHub Scanner (discover top AI repos)
python -m github_scanner.scanner_agent

# Generate PDF Guide
python -m part1_pdf_guide.generator

# Marketing Agent (lead outreach)
DRY_RUN=True python -m part2_marketing_agent.orchestrator  # Test mode
python -m part2_marketing_agent.orchestrator               # Live mode

# Trading Bot (paper trading - live trading requires 65% win rate gate)
python -m part3_trading_bot.bot_runner

# Dashboard (web UI)
python -m dashboard.app  # Visit http://localhost:5050
```

## Key Features

### GitHub Scanner
- Scans 200k+ repos across AI/agent/automation topics
- Uses Claude to extract monetization angles and reusable patterns
- Maintains persistent `GITHUB_SKILLS_MEMORY.md` knowledge base
- Auto-activates promising repos by cloning and installing dependencies
- Weekly rescans detect trending repositories

### PDF Guide ($47 Product)
- 8 chapters: Opportunity, Freelancing, SaaS, Prompt Packs, **Nova Model Case Study**, Content, Agency, 30-Day Plan
- Brand-matched design (violet/cyan Nova Dev colors)
- ~50 pages, <10 MB, professional layout
- Generated via Claude + fpdf2

### Marketing Agent
- Autonomous email outreach to scored leads
- 3 pitch variants with A/B testing & optimization
- Tracks conversions: MRR, close rate, win rate
- DRY_RUN mode for testing without sending emails
- SendGrid or SMTP integration

### Trading Bot
- **Strategy**: RSI + MACD + Bollinger Bands (2-of-3 consensus vote)
- **ML Layer**: XGBoost confidence scoring on 13 technical features
- **Risk Management**: 2% max per trade, ATR-based stop-loss, 10% daily halt
- **Paper Trading Mandatory**: Must achieve 65% win rate + 200 trades + <15% drawdown before live
- **Backtesting**: Vectorized multi-symbol validation

### Dashboard
- Real-time MRR & revenue tracking
- Trading P&L, win rate, live-trading readiness status
- Recent trades & revenue events tables
- Dark theme, auto-refresh every 30 seconds

## Configuration

All configuration comes from `.env`:

```env
# Claude API
ANTHROPIC_API_KEY=sk-ant-...

# GitHub Scanner
GITHUB_TOKEN=ghp_...

# Trading (Alpaca Markets)
ALPACA_API_KEY=...
ALPACA_SECRET_KEY=...
ALPACA_BASE_URL=https://paper-api.alpaca.markets  # Paper trading

# Marketing (SendGrid or SMTP)
SENDGRID_API_KEY=SG.xxx
SMTP_HOST=smtp.sendgrid.net
SMTP_USER=apikey
SMTP_PASSWORD=SG.xxx

# Trading Thresholds
TRADING_WIN_RATE_THRESHOLD=65        # Minimum win rate for live trading
TRADING_MIN_TRADES=200                # Minimum trades before going live
TRADING_MAX_DRAWDOWN=15               # Maximum drawdown % threshold
```

## Testing

All components have comprehensive test coverage (51 tests):

```bash
python -m pytest tests/ -v
# Output: 51 passed in X.XXs
```

Tests validate:
- GitHub API search & repo analysis
- PDF generation & styling
- Lead scoring & email sending
- Trading indicators & signal consensus
- Performance monitor & live-trading gate
- Database operations & schema

## Database

SQLite with SQLAlchemy ORM. Auto-created on first run:

- **Lead** — Prospect businesses with scoring & outreach stage
- **PitchVariant** — Email pitch templates with send/conversion tracking
- **RevenueEvent** — Closed deals, calls booked, lost leads
- **Trade** — Executed trades with entry/exit, P&L, outcome

## Development Notes

- **Windows path handling**: Uses batch file launcher for directories with spaces
- **Environment isolation**: All secrets in `.env`, never in code
- **Logging**: Structured logs via loguru to `logs/nova.log`
- **API rate limits**: Built-in retry logic for Claude & GitHub APIs
- **Paper trading**: Enforced via `is_live_ready()` gate in bot_runner.py

## Author

Built for **Frank Gerv** — Nova Dev Automation AI agency

## License

All rights reserved. Proprietary system for Nova Dev Automation.
