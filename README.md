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

### Database Migrations

After configuring the PostgreSQL connection, apply
the database migrations:

⁠ bash
python manage.py migrate
 ⁠

### Accounts Module

The accounts module manages user information and
role-specific profiles.

It includes three models:

•⁠  ⁠*User:* Custom user model that extends Django's
  AbstractUser and uses email for authentication.
•⁠  ⁠*Beneficiary:* Stores beneficiary-specific information,
  verification status and receiving statistics.
•⁠  ⁠*Donor:* Stores donor-specific information, privacy
  preferences and donation statistics.

Both Beneficiary and Donor have a one-to-one
relationship with the User model.

### Donations Module

The donations module manages beneficiary wishlists,
requested items, donations, delivery tracking and
communication between donors and beneficiaries.

The module includes four models:

•⁠  ⁠*Wishlist:* Represents a collection of items requested
  by a beneficiary.

•⁠  ⁠*WishlistItem:* Represents an individual requested item,
  including its description, estimated value, product link,
  image and availability status.

•⁠  ⁠*Donation:* Represents a donation made by a donor,
  including its value, delivery information and
  confirmation of receipt.

•⁠  ⁠*Comment:* Represents messages and thank-you notes
  associated with a donation.

#### Wishlist Status

•⁠  ⁠Active
•⁠  ⁠Completed
•⁠  ⁠Inactive

#### Wishlist Item Status

•⁠  ⁠Available
•⁠  ⁠Reserved
•⁠  ⁠Donated
•⁠  ⁠Delivered

#### Donation Status

•⁠  ⁠Pending
•⁠  ⁠Purchased
•⁠  ⁠Shipped
•⁠  ⁠Delivered
•⁠  ⁠Cancelled

#### Database Relationships

•⁠  ⁠A beneficiary can create multiple wishlists.
•⁠  ⁠A wishlist can contain multiple items.
•⁠  ⁠A donor can make multiple donations.
•⁠  ⁠Each donation is associated with a wishlist item.
•⁠  ⁠A donation can have multiple comments.
•⁠  ⁠Each comment is associated with a user.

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

### Django Admin

The ForGood backend provides an administrative interface
through Django Admin.

Administrators can manage the following models:

#### Accounts

•⁠  ⁠Users
•⁠  ⁠Beneficiaries
•⁠  ⁠Donors

#### Donations

•⁠  ⁠Wishlists
•⁠  ⁠Wishlist Items
•⁠  ⁠Donations
•⁠  ⁠Comments

The administrative interface includes search functionality,
filters and customized list displays.

#### Creating a Superuser

Navigate to the backend directory and activate the virtual
environment.

Run the following command:

⁠ bash
python manage.py createsuperuser
 ⁠

Provide the required information and select ⁠ admin ⁠ as
the user role.

#### Accessing the Admin Panel

Start the development server:

⁠ bash
python manage.py runserver
 ⁠

Open the following URL:

http://127.0.0.1:8000/admin/

Log in using the superuser email and password.

Each developer should create their own local superuser.
Credentials must never be committed to version control.