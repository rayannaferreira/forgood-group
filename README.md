# ForGood

ForGood is a web application designed to connect donors
and beneficiaries through a donation management platform.

## Technologies

### Backend

•⁠  ⁠Python
•⁠  ⁠Django
•⁠  ⁠Django REST Framework
•⁠  ⁠PostgreSQL

### Frontend

- React
- JavaScript
- Vite

## Project Structure

- `backend/` — REST API and database management.
- `frontend/` — Web application and user interface.

## Getting Started

### Database Setup

This project uses PostgreSQL as its relational database.

Create a local PostgreSQL user and database:

```sql
CREATE ROLE forgood_user WITH LOGIN;
```

Set the user password using psql:

```text
\password forgood_user
```

Create the database:

```sql
CREATE DATABASE forgood_group OWNER forgood_user;
```

Configure the following environment variables in the
backend `.env` file:

```dotenv
DB_NAME=forgood_group
DB_USER=forgood_user
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

Keep your database credentials private and never commit
the `.env` file to version control.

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