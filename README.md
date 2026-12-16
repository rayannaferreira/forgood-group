# ForGood

ForGood is a web application designed to connect donors
and beneficiaries through a donation management platform.

## Technologies

### Backend

- Python
- Django
- Django REST Framework

### Frontend

- React
- JavaScript
- Vite

## Project Structure

- `backend/` — REST API and database management.
- `frontend/` — Web application and user interface.

## Getting Started

### Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a local environment file:

```bash
cp .env.example .env
```

Set a unique SECRET_KEY in the .env file.

Run the development server:

```bash
python manage.py runserver
```

### Frontend Setup

Navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm ci
```

Run the development server:

```bash
npm run dev
```

## Project Status

Under development.