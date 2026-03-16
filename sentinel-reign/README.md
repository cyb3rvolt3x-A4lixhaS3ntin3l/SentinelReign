# SentinelReign - AI-Driven Technology Intelligence Platform

## Overview
SentinelReign is a production-grade AI-driven technology intelligence and research platform capable of automatically researching, verifying, generating, and publishing content about cybersecurity, technology, science, electronics, and tutorials.

## Architecture

```
sentinel-reign/
├── backend/           # Python FastAPI backend
│   ├── api/          # REST API endpoints
│   ├── agents/       # AI agent modules
│   ├── crawler/      # Web crawling system
│   ├── ai/           # AI model integrations
│   └── utils/        # Utility functions
├── frontend/         # Static frontend files
│   ├── css/         # Stylesheets
│   ├── js/          # JavaScript modules
│   └── components/  # Reusable UI components
├── admin/            # Admin dashboard
│   ├── assets/      # Admin assets
│   └── includes/    # Admin PHP includes
├── ai_memory/        # AI personality & configuration
├── config/           # Configuration files
├── data/             # Database & cache
├── uploads/          # Media uploads
└── logs/             # System logs
```

## Quick Start

### Prerequisites
- Python 3.9+
- MySQL 5.7+
- PHP 7.4+ (for admin panel)
- Node.js (optional, for build tools)

### Installation

1. **Clone the repository**
```bash
cd sentinel-reign
```

2. **Install Python dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure database**
```bash
cp config/.env.example config/.env
# Edit config/.env with your database credentials
```

4. **Initialize database**
```bash
python backend/init_db.py
```

5. **Start the backend**
```bash
python backend/main.py
```

6. **Configure cron jobs**
```bash
crontab -e
# Add: */30 * * * * cd /path/to/sentinel-reign && python backend/crawler/run_crawler.py
```

## Features

- 🤖 AI-powered content generation
- 🔍 Automated web crawling
- 📊 Threat intelligence analysis
- 📚 Tutorial cluster system
- 🧠 Knowledge graph
- 🔐 Secure admin panel
- 📱 Mobile-first design
- ⚡ High-performance architecture

## Configuration

Edit `config/.env` to configure:
- Database connection
- NVIDIA API key
- Gemini OAuth settings
- Crawler settings
- SEO configuration

## License

Proprietary - All rights reserved
