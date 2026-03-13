---
title: Smart Scholars India
emoji: 🎓
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---
# SmartScholar India 🎓

AI-powered Indian scholarship discovery platform.

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Migrate scholarship data to SQLite
python data/init_db.py

# 3. Start the FastAPI backend (Terminal 1)
python backend/server.py

# 4. Start the Streamlit frontend (Terminal 2)
streamlit run frontend/app.py
```

Open **http://localhost:8501** in your browser.

## 📁 Project Structure

```
SmartScholar/
├── backend/
│   ├── server.py              # FastAPI app (routes, AI chat)
│   ├── database.py            # SQLAlchemy models + connection
│   ├── models.py              # Pydantic schemas
│   ├── auth.py                # JWT tokens + password hashing
│   └── notification_service.py # Twilio SMS/WhatsApp + SMTP
├── frontend/
│   ├── app.py                 # Streamlit UI
│   └── api_client.py          # HTTP wrapper for backend
├── data/
│   ├── init_db.py             # CSV → SQLite migrator
│   └── scholarships.db        # SQLite database (auto-created)
├── .env                       # Environment variables
├── requirements.txt
└── README.md
```

## ⚙️ Environment Variables (.env)

| Variable | Description |
|---|---|
| `SECRET_KEY` | JWT secret key |
| `MOCK_TWILIO` | `true` to print SMS to console |
| `MOCK_SMTP` | `true` to print emails to console |
| `TWILIO_ACCOUNT_SID` | Real Twilio SID (optional) |
| `SMTP_USERNAME` | Gmail address (optional) |

## ☁️ Cloud Deployment

**Backend** → Render/Railway: `uvicorn backend.server:app --host 0.0.0.0 --port $PORT`

**Frontend** → Streamlit Cloud: point to `frontend/app.py`, update `API` in `api_client.py` to your live backend URL.
