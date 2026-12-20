# Budget Tracker

A personal budget management application with real-time analytics.

## Features

- Track personal expenses
- Categorize spending
- View analytics with charts
- Web interface with HTMX and Tailwind CSS

## Tech Stack

**Backend:**
- Python 3.12
- FastAPI (async)
- SQLAlchemy 2
- SQLite

**Frontend:**
- HTML
- Tailwind CSS (CDN)
- HTMX 2
- Alpine.js 3
- Cytoscape.js + dagre

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd budget
```

2. Create a virtual environment:
```bash
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

```bash
uvicorn src.main:app --reload
```

The application will be available at http://localhost:8000

## API Documentation

Visit http://localhost:8000/docs for interactive API documentation.

## Project Structure

```
budget/
├── src/                 # Source code
│   ├── main.py          # FastAPI application
│   ├── models/          # Database models
│   ├── schemas/         # Pydantic schemas
│   ├── database.py      # Database configuration
│   └── api/             # API routes
├── static/              # Static files
├── templates/           # HTML templates
├── tests/               # Test files
├── requirements.txt     # Python dependencies
└── README.md            # This file
```