# ForGood

ForGood connects beneficiaries who need specific items with donors who want to help. A beneficiary can have several wishlists. Each donation links a donor to one item, and each comment belongs to a donation.

**Current scope** — The API supports donor and beneficiary registration, email login, JWT renewal, email verification and authenticated profile viewing and editing. Django Admin exposes all seven models. Approved beneficiaries can create wishlists and manage items. The public catalog shows active lists and their items. Donors reserve items and report shipments. Beneficiaries confirm receipt and can attach a photo or a thank-you note. Participants can exchange private comments and review their histories. Visitors can browse public beneficiary histories and the donor ranking. The React frontend is ready for integration.

[Local setup](#local-setup) · [Run the project](#run-the-project) · [API reference](#api-reference) · [My profile](#my-profile) · [Wishlists and items](#wishlists-and-items) · [Donations and delivery](#donations-and-delivery) · [Comments](#comments-and-thank-you-notes) · [Histories and ranking](#histories-and-ranking) · [Data model](#data-model) · [Troubleshooting](#troubleshooting)

<details>
<summary>Implementation milestones · Commits 01–15</summary>

| Commit | Delivered functionality |
| --- | --- |
| 01 | Django backend and React frontend in one repository |
| 02 | PostgreSQL connection and environment configuration |
| 03 | Custom user, donor and beneficiary models |
| 04 | Wishlist, wishlist item, donation and comment models |
| 05 | Django Admin configuration for all seven models |
| 06 | Django REST Framework, JWT authentication settings and CORS |
| 07 | OpenAPI schema, Swagger UI and ReDoc |
| 08 | Donor registration |
| 09 | Beneficiary registration and shared registration validation |
| 10 | Email login, profile identifiers and access token renewal |
| 11 | Single-use email verification codes with expiry, resend limits and SMTP support |
| 12 | View and edit the signed-in user’s profile with JWT authentication |
| 13 | Wishlist creation and browsing, item management and optional product photos |
| 14 | Donation creation, item reservation, shipment tracking and receipt confirmation |
| 15 | Comments, editable thank-you notes, private histories, public beneficiary history and donor ranking |

</details>

## Project structure

| Location | Contents |
| --- | --- |
| [backend/](backend/) | Django project, `manage.py`, Python dependencies and environment template |
| [backend/backend/](backend/backend/) | Project settings, API settings, CORS, authentication and root URLs |
| [backend/accounts/](backend/accounts/) | Registration, authentication, email verification and profile management |
| [backend/donations/](backend/donations/) | Wishlist, item and donation APIs, tracking, receipts, conversations, histories, ranking and admin configuration |
| [frontend/](frontend/) | React application using JavaScript, Vite and npm |

The backend uses Django REST Framework, PostgreSQL, Simple JWT, django-cors-headers and drf-spectacular. Pillow supports image fields. Install the versions recorded in [requirements.txt](backend/requirements.txt) and [package-lock.json](frontend/package-lock.json).

## Local setup

The commands below use macOS or Linux. Open the cloned repository in VS Code and start at the root, where `backend/` and `frontend/` are siblings.

**Suggested local environment** — Python 3.12 or 3.13, PostgreSQL 16 with `psql`, Node.js 24 with npm, and Git. You can run the frontend independently by following [Frontend](#frontend).

### 1. Install the backend dependencies

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

In VS Code, use **Python: Select Interpreter** and select `backend/venv/bin/python`. Keep this terminal in the directory containing `manage.py` for the rest of the backend setup.

### 2. Create a local PostgreSQL database

Start PostgreSQL. If you already have a development database and role for this checkout, reuse them and continue to step 3. Otherwise, connect as a PostgreSQL administrator. Replace `postgres` with your local administrator role if needed.

```bash
psql -h localhost -p 5432 -U postgres -d postgres
```

At the `psql` prompt, enter the following commands one at a time. The password prompt sets the password for the application role.

```sql
CREATE ROLE forgood_user WITH LOGIN;
\password forgood_user
CREATE DATABASE forgood_group OWNER forgood_user;
\q
```

### 3. Configure the environment

For a new checkout, copy [the environment template](backend/.env.example). The `-n` option preserves an existing `.env`.

```bash
cp -n .env.example .env
```

Generate two independent keys once for your local environment. Copy the output into the matching entries in `backend/.env`. Keep any existing keys you already use.

```bash
python -c 'import secrets; print("SECRET_KEY=" + secrets.token_urlsafe(50))'
python -c 'import secrets; print("JWT_SIGNING_KEY=" + secrets.token_urlsafe(48))'
```

Your local file should contain the following entries. Replace the three placeholders with your own values.

```dotenv
SECRET_KEY=<generated-django-key>
JWT_SIGNING_KEY=<generated-jwt-key>
DB_NAME=forgood_group
DB_USER=forgood_user
DB_PASSWORD=<local-postgresql-password>
DB_HOST=localhost
DB_PORT=5432
EMAIL_MODE=console
```

Keep the real values in `backend/.env`. The shared `.env.example` should contain blank entries for secrets. Changing the JWT signing key invalidates tokens issued with the old key.

#### Choose how to deliver verification emails

For local development with `DEBUG=True`, use `EMAIL_MODE=console`. The Django server terminal displays the message. Nothing is sent to a real inbox. Avoid sharing the terminal output. With `DEBUG=False`, the console backend is disabled.

For live delivery, use a provider that supports authenticated SMTP with STARTTLS. Update the email entries in `backend/.env` and restart Django. Replace the sample host and sender with provider-approved values. Never put real credentials in `.env.example`.

```dotenv
EMAIL_MODE=smtp
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=<smtp-username>
EMAIL_HOST_PASSWORD=<smtp-secret>
DEFAULT_FROM_EMAIL=ForGood <noreply@example.com>
```

### 4. Apply migrations and create an administrator

The project uses `accounts.User` as its custom user model. Apply the committed migrations to the development database configured above.

```bash
python manage.py check
python manage.py migrate
python manage.py showmigrations accounts donations
```

Look for `[X]` beside `accounts.0001_initial`, `accounts.0002_email_verification`, `donations.0001_initial` and `donations.0002_donation_received_picture`.

To use Django Admin, create a local superuser. This step is optional for API development.

```bash
python manage.py createsuperuser
```

Enter a lowercase email address, username, first and last names, phone, address, `admin` for the role, and a local password. Sign in to [Django Admin](http://127.0.0.1:8000/admin/) with the email address and password after starting the server. The superuser command grants administrative permissions. The application role alone does not grant staff access.

## Run the project

### Backend

In a new terminal at the repository root, run the following commands. If you just completed setup, your environment is already active and you only need the last line.

```bash
cd backend
source venv/bin/activate
python manage.py runserver
```

| Local service | URL |
| --- | --- |
| Django Admin | [Manage records](http://127.0.0.1:8000/admin/) |
| Swagger UI | [Try API requests](http://127.0.0.1:8000/api/docs/) |
| ReDoc | [Read the API documentation](http://127.0.0.1:8000/api/redoc/) |
| OpenAPI 3 schema | [YAML](http://127.0.0.1:8000/api/schema/) · [JSON](http://127.0.0.1:8000/api/schema/?format=json) |

With `DEBUG=True`, Django serves Swagger UI, ReDoc and the schema without a login. These three routes are disabled when `DEBUG=False`. The API routes remain registered. The Swagger UI and ReDoc scripts are served locally by drf-spectacular-sidecar.

### Frontend

Open a second terminal at the repository root. Install dependencies on the first run and whenever the lockfile changes.

```bash
cd frontend
npm ci
npm run dev
```

Open the **Local** address printed by Vite, usually [http://localhost:5173](http://localhost:5173). Run `npm run lint` and `npm run build` from `frontend/` to check the code and build the application.

For browser requests under `/api/`, the backend allows `http://localhost:5173` and `http://127.0.0.1:5173`. If Vite chooses a different port, free port 5173 or update `CORS_ALLOWED_ORIGINS` in [api_settings.py](backend/backend/api_settings.py). For protected requests, send bearer tokens without cross-origin cookies. On another computer, `localhost` points to that computer's own backend.

Use **Ctrl+C** in each terminal to stop the servers. Run `deactivate` in the backend terminal to leave the virtual environment.

## API reference

The local API base URL is `http://127.0.0.1:8000/api/`. Send JSON with `Content-Type: application/json`. The paths below include the `/api/` prefix and the trailing slash. The table below covers accounts. See [Wishlists and items](#wishlists-and-items) for the catalog endpoints and image uploads.

### Account endpoints

The seven account POST operations are public. The two profile operations require a JWT access token.

| Method | Path | Success | Purpose |
| --- | --- | --- | --- |
| POST | `/api/accounts/register/donor/` | 201 | Create a user and donor profile |
| POST | `/api/accounts/register/beneficiary/` | 201 | Create a user and pending beneficiary profile |
| POST | `/api/accounts/login/` | 200 | Return a token pair and account details |
| POST | `/api/accounts/token/refresh/` | 200 | Issue a new access token |
| POST | `/api/accounts/send-verification-code/` | 200 | Request a six-digit email code |
| POST | `/api/accounts/verify-code/` | 200 | Confirm the email address |
| POST | `/api/accounts/verify-email/` | 200 | Compatibility alias for email confirmation |
| GET | `/api/accounts/me/` | 200 | Read the authenticated account (JWT) |
| PUT | `/api/accounts/update-profile/` | 200 | Edit the authenticated account (JWT) |

**First request** — Open [Swagger UI](http://127.0.0.1:8000/api/docs/), expand **Accounts → Register a donor**, select **Try it out**, and click **Execute**. After a 201 response, open **Authentication → Log in with email and password** and use the same credentials. Copy the `refresh` value from the actual server response into **Refresh an access token**.

### Registration

Use only fictional data for local development. Both registration endpoints require the following six fields. The beneficiary endpoint also requires `driver_license`.

| Field | Validation |
| --- | --- |
| `first_name`, `last_name` | Nonblank strings, up to 150 characters each |
| `email` | Valid address up to 150 characters, stored in lowercase and also used as the username. Must be available across both roles. |
| `password` | Write-only. Must pass the configured Django password validators. |
| `phone` | Nonblank string, up to 20 characters |
| `address` | Nonblank string, up to 255 characters |
| `driver_license` | Beneficiaries only. Nonblank string, up to 100 characters. The API checks the field's length and presence. |

#### Register a donor

`POST /api/accounts/register/donor/`

```json
{
  "first_name": "Jordan",
  "last_name": "Miller",
  "email": "jordan.miller@example.com",
  "password": "DemoOnly!7BlueRiver",
  "phone": "+12025550147",
  "address": "123 Example Street, Seattle, WA"
}
```

**201 Created**

```json
{"message": "Donor account created successfully."}
```

#### Register a beneficiary

`POST /api/accounts/register/beneficiary/`

```json
{
  "first_name": "Emma",
  "last_name": "Wilson",
  "email": "emma.wilson@example.com",
  "password": "DemoOnly!8GreenLake",
  "phone": "+12025550148",
  "address": "456 Example Avenue, Seattle, WA",
  "driver_license": "DEMO-000123"
}
```

**201 Created**

```json
{"message": "Beneficiary account created successfully."}
```

Each endpoint assigns the role and saves the user and linked profile in one transaction. New users have `is_verified=false`. A beneficiary profile starts with `verified_status="pending"`. Registration returns a message only. Request an email verification code separately. Document approval is handled outside this registration flow.

A **400 Bad Request** groups validation errors by field. For example, repeating a registration with the same email returns the following response.

```json
{"email": ["This email address is unavailable."]}
```

### Login

`POST /api/accounts/login/`

Use an existing active account. The example matches the donor above.

```json
{
  "email": "jordan.miller@example.com",
  "password": "DemoOnly!7BlueRiver"
}
```

**200 OK** — IDs are illustrative. The server generates actual token strings.

```json
{
  "message": "Login successful.",
  "access": "<access-token>",
  "refresh": "<refresh-token>",
  "user": {
    "user_id": 12,
    "first_name": "Jordan",
    "last_name": "Miller",
    "email": "jordan.miller@example.com",
    "phone": "+12025550147",
    "address": "123 Example Street, Seattle, WA",
    "role": "donor",
    "is_verified": false,
    "donor_id": 5,
    "beneficiary_id": null
  }
}
```

Use `user.role` to choose the frontend interface. The backend enforces access permissions. Profile IDs are nullable and can differ from `user_id`. A beneficiary normally has a `beneficiary_id` and a null `donor_id`. Active users can sign in while email verification or profile approval is pending.

Invalid credentials and inactive accounts return **400** with `{"error":"Invalid email or password."}`. Missing fields return field-specific errors.

### Token renewal

`POST /api/accounts/token/refresh/`

Send the raw refresh token from the login response. Omit the `Bearer` prefix in the JSON body.

```json
{"refresh": "<refresh-token-from-login>"}
```

**200 OK**

```json
{"access": "<new-access-token>"}
```

| Token | Lifetime | How to use it |
| --- | --- | --- |
| Access | 60 minutes | Send `Authorization: Bearer <access-token>` on protected requests. |
| Refresh | 7 days | Submit it to the renewal endpoint and keep it until it expires. Only the access token is replaced. |

If an access token expires, refresh it and retry the original protected request at most once. Exclude login and refresh from that retry logic. A **400** on renewal indicates a missing or malformed input field. A **401** indicates an invalid token or an unavailable account. Clear the local session and prompt for login again after a 401 on renewal.

### Email verification

Registration and verification are separate actions. Request a code after registration or when a signed-in user with `is_verified=false` asks to verify their address. These requests do not require a JWT.

#### Request a code

`POST /api/accounts/send-verification-code/`

```json
{"email": "emma.wilson@example.com"}
```

**200 OK** — A valid request receives the same response for unknown, inactive, already verified and eligible addresses. This acknowledgement does not guarantee delivery.

```json
{"message": "If this account is eligible, a verification code will be sent."}
```

Only active, unverified accounts receive a code. In local console mode, look in the terminal running Django. With SMTP enabled, check the registered inbox. Wait at least 60 seconds before requesting another code. A successful reissue invalidates the previous code.

#### Confirm the code

`POST /api/accounts/verify-code/`

Replace the sample digits with the latest code. Send exactly six digits as a string to preserve leading zeros.

```json
{
  "email": "emma.wilson@example.com",
  "verification_code": "012345"
}
```

**200 OK**

```json
{"message": "Account verified successfully."}
```

Confirmation sets `User.is_verified` to `true` and clears the verification state. Call `GET /api/accounts/me/` with the current access token to refresh the frontend state without signing in again. Beneficiary approval is independent and can remain `pending`.

| Case | Behavior |
| --- | --- |
| Code lifetime | 10 minutes from issue. The code can be used once. |
| Five incorrect six-digit attempts | The code becomes unusable. Request another after the original 10-minute window ends. |
| Invalid, expired or reused code | HTTP 400 with `{"error":"Invalid or expired verification code."}` |
| Malformed input | HTTP 400 with messages grouped by field |
| Request rate exceeded | HTTP 429. Respect `Retry-After` when present. |

The original `POST /api/accounts/verify-email/` route remains available for existing clients. It uses the same payload and limits, and returns `{"message":"Email verified successfully."}` on success. Use only one confirmation route per code.

The API stores a keyed digest for each new code. Sending and confirmation also have separate DRF cache limits of 10 and 30 requests per minute per client IP. The two confirmation routes share the same attempt counter. For a deployment with multiple processes, use a shared cache and configure proxy handling. Mail delivery runs synchronously after the database transaction. Monitor SMTP errors and avoid logging messages, tokens and codes.

### My profile

Both routes use the active account identified by the access token. They work for donors and beneficiaries, including accounts with pending email verification. Send this header from the frontend.

```http
Authorization: Bearer <access-token>
```

In [Swagger UI](http://127.0.0.1:8000/api/docs/), log in and copy the value of `access` from the **Server response**. Click **Authorize**, paste the raw token into **jwtAuth**, click **Authorize** and then **Close**. Swagger adds the bearer prefix. Only use a refresh token at the renewal endpoint.

#### Get my profile

`GET /api/accounts/me/`

Send no body or ID. The server returns the same account fields as the login response's `user` object, directly at the top level. IDs below are examples.

**200 OK**

```json
{
  "user_id": 12,
  "first_name": "Jordan",
  "last_name": "Miller",
  "email": "jordan.miller@example.com",
  "phone": "+12025550147",
  "address": "123 Example Street, Seattle, WA",
  "role": "donor",
  "is_verified": false,
  "donor_id": 5,
  "beneficiary_id": null
}
```

#### Update my profile

`PUT /api/accounts/update-profile/`

Send at least one of `first_name`, `last_name`, `phone` and `address`. This PUT accepts partial updates for compatibility with the original client. Omitted fields keep their values. Each submitted field must be nonblank and follow the length limits in [Registration](#registration).

```json
{
  "phone": "+12025550199",
  "address": "789 Example Road, Seattle, WA"
}
```

**200 OK**

```json
{
  "message": "Profile updated successfully.",
  "user": {
    "first_name": "Jordan",
    "last_name": "Miller",
    "phone": "+12025550199",
    "address": "789 Example Road, Seattle, WA"
  }
}
```

**Frontend integration** — Merge the four returned fields into the current user or fetch `GET /api/accounts/me/` again. Replacing the entire user with the PUT response's `user` object would discard the role, email, verification flag and profile IDs.

The API ignores extra fields such as `role`, `email`, `password`, `is_verified` and profile IDs. Omit `user_id`. A matching ID is tolerated for older clients, and a different ID rejects the entire update.

| Status | Meaning |
| --- | --- |
| 400 | No editable field was submitted, or a field failed validation. No changes were saved. |
| 401 | The access token is missing, invalid or expired. |
| 403 | The submitted `user_id` differs from the signed-in user's ID. No changes were saved. |

### Wishlists and items

The base path for the following operations is `/api/donations/`. In Swagger UI, open **Wishlists** and **Wishlist items**. Use **Authorize** as described in [My profile](#my-profile) before writing data.

| Method | Relative path | Success | Purpose |
| --- | --- | --- | --- |
| POST | `create-wishlist/` | 201 | Create an active wishlist for the signed-in beneficiary |
| GET | `wishlists/` | 200 | Browse visible wishlists, including their items |
| GET | `wishlists/{id}/` | 200 | Get one wishlist and its items |
| POST | `create-wishlist-item/` | 201 | Add an available item to an active wishlist |
| GET | `wishlist-items/` | 200 | Browse visible items, optionally filtered by wishlist |
| GET | `wishlist-items/{id}/` | 200 | Get one item |
| PATCH | `wishlist-items/{id}/` | 200 | Edit selected fields |
| PUT | `wishlist-items/{id}/` | 200 | Supply all four editable text and price fields |
| DELETE | `wishlist-items/{id}/` | 204 | Remove an available item with no donation history |

#### Visibility and ownership

Visitors and donors can browse active wishlists belonging to approved beneficiaries with active accounts. The responses include the beneficiary's public name, biography, story, profile photo reference, approval status and impact totals. The API excludes the driver's license, email, address and phone number. Keep personal contact information out of public text and product pictures.

Beneficiaries can also see their own inactive and completed lists. Use `GET /api/donations/wishlists/?mine=true` with a beneficiary access token to display only that user's lists. Filter by category with `?category=education` or combine both filters with `?mine=true&category=education`. Collection responses are JSON arrays.

All writes require a JWT and an approved beneficiary profile. For local development, sign in to [Django Admin](http://127.0.0.1:8000/admin/accounts/beneficiary/), open a fictional beneficiary and set **Verified status** to **Approved**. The email flag `User.is_verified` is independent of `Beneficiary.verified_status`. Email verification alone does not approve a beneficiary.

#### Create a wishlist

`POST /api/donations/create-wishlist/`

```json
{
  "title": "Back to school",
  "description": "Supplies for the new school year.",
  "category": "education"
}
```

Use a nonblank title of at most 150 characters and a nonblank description. Choose one category from `education`, `food`, `health`, `clothing`, `home`, `baby`, `pets`, `work` or `other`. The server sets the owner and status. Add items after saving the list.

**201 Created** — IDs and timestamps in the examples are illustrative.

```json
{
  "message": "Wishlist created successfully.",
  "wishlist": {
    "id": 42,
    "beneficiary": 7,
    "title": "Back to school",
    "description": "Supplies for the new school year.",
    "category": "education",
    "status": "active",
    "created_at": "2026-12-17T14:00:00Z"
  }
}
```

#### Add an item

`POST /api/donations/create-wishlist-item/`

Use the previous response's `wishlist.id` in the `wishlist` field. The beneficiary ID identifies a person and cannot substitute for the list ID.

```json
{
  "wishlist": 42,
  "name": "School backpack",
  "reason": "Carry books and notebooks to school.",
  "amazon_link": "https://example.com/products/backpack",
  "estimated_value": "39.90"
}
```

The name is limited to 150 characters. Provide a nonblank reason, an HTTP or HTTPS product URL of up to 500 characters and a positive estimate from `0.01` to `99999999.99` with up to two decimal places. The URL field keeps its original name and accepts other stores.

**201 Created**

```json
{
  "message": "Wishlist item created successfully.",
  "item": {
    "id": 81,
    "wishlist": 42,
    "name": "School backpack",
    "reason": "Carry books and notebooks to school.",
    "amazon_link": "https://example.com/products/backpack",
    "picture": null,
    "estimated_value": "39.90",
    "status": "available",
    "created_at": "2026-12-17T14:01:00Z"
  }
}
```

#### Read and edit items

For the sample above, `GET /api/donations/wishlists/42/` returns the wishlist directly, with a nested public `beneficiary` object and an `items` array. Each nested item includes its own `id`. Use `GET /api/donations/wishlist-items/?wishlist=42` for the flat item array with the parent ID on each item.

Use the item's ID for updates and deletion. For example, send this body to `PATCH /api/donations/wishlist-items/81/`.

```json
{"estimated_value": "34.50"}
```

PATCH preserves omitted fields. PUT requires `name`, `reason`, `amazon_link` and `estimated_value`. Both return the updated item directly. Omit `wishlist` and `status` on edits. The API prevents moving items and changing donation state through this endpoint. A successful DELETE has an empty response body.

#### Optional product picture

For uploads, switch to `multipart/form-data` and attach a file under `picture`. Use JPEG, PNG or WebP up to 5 MiB and 16 megapixels. When sending a browser `FormData` object, let the browser supply the multipart boundary. For JSON requests, omit `picture`. To replace just a photo, PATCH with only the file.

The backend normalizes uploads to JPEG with a maximum side of 1,600 pixels. The local configuration uses `MEDIA_ROOT = BASE_DIR / "media"` and `MEDIA_URL = "/media/"`. With `DEBUG=True` Django serves product images under `/media/wishlist_items/`. Anyone with a direct image URL can retrieve it, even if the list later becomes inactive. Only use public product photos. Configure separate media serving before deployment. Keep `backend/media/` out of Git.

| Status | What to check |
| --- | --- |
| 400 | Invalid fields, category, URL, price, image or attempted reassignment |
| 401 | Missing or invalid access token on a protected request |
| 403 | Donor, pending or rejected beneficiary, or an attempt to change someone else's visible list |
| 404 | The requested list or item is missing or outside the visible catalog |
| 409 | The list is inactive or completed, or the item is unavailable or has donation history, including a cancelled donation |

### Donations and delivery

Use an access token on every request in this section. In Swagger UI, open **Donations**. The API records donations and tracking information supplied by the participants. The donor buys and ships the item outside ForGood. There is no payment processing or live carrier connection.

| Method | Path | Who can use it | Success |
| --- | --- | --- | --- |
| POST | `/api/donations/create-donation/` | Donor | 201 |
| PUT | `/api/donations/update-tracking/` | Donor who reserved the item | 200 |
| GET | `/api/donations/donations/` | Signed-in account, own donations only | 200 |
| GET | `/api/donations/donations/{donation_id}/` | Either participant | 200 |
| PATCH | `/api/donations/donations/{donation_id}/confirm-receipt/` | Beneficiary who owns the wishlist | 200 |
| GET | `/api/donations/donations/{donation_id}/receipt-picture/` | Either participant, if a photo exists | 200 |

The repeated `donations/donations/` path preserves the existing client URLs. The collection returns an array, newest first. The detail endpoint returns one object. Only participants can see tracking information and receipt photos.

#### Reserve an item as a donor

Select an `available` item from an active wishlist belonging to an approved beneficiary with an active account. Send the **item ID** returned by the catalog, for example `81`. The API obtains the donor from the JWT and copies the estimate at reservation time. The client cannot override the donor, amount or initial status.

`POST /api/donations/create-donation/`

```json
{"wishlist_item": 81}
```

The server locks the item and creates the donation in one PostgreSQL transaction. On **201**, read `donation.id` from the response. In the abbreviated response below, `81` identifies the item and `26` identifies the donation.

```json
{
  "message": "Donation created successfully.",
  "donation": {
    "id": 26,
    "wishlist_item": 81,
    "status": "pending",
    "donation_value": "39.90"
  }
}
```

Use `26` for tracking and receipt confirmation. A second reservation for the same item returns **409**. Refresh the catalog if another donor reserved it first.

#### Record purchase, shipping or cancellation

`PUT /api/donations/update-tracking/` accepts the donation ID and one or more changes. These are successive examples for an optional purchase update and a shipment.

```json
{"donation_id": 26, "status": "purchased"}
```

```json
{
  "donation_id": 26,
  "status": "shipped",
  "tracking_number": "DEMO-1001",
  "tracking_status": "In transit"
}
```

A donor can move from `pending` straight to `shipped`. Shipping requires a tracking number in the request or already saved on the donation. The two tracking strings accept up to 100 characters each. For later updates, send the donation ID with just `tracking_status` or a corrected number. Render the canonical `status` for workflow decisions. The free-text tracking description is informational.

| Action | Donation status | Item status |
| --- | --- | --- |
| Reserve | `pending` | `reserved` |
| Report purchase | `purchased` | `donated` |
| Report shipment | `shipped` | `donated` |
| Cancel before shipment | `cancelled` | `available` |
| Confirm actual receipt | `delivered` | `delivered` |

To cancel a pending or purchased donation, send `{"donation_id": 26, "status": "cancelled"}` instead of the shipment update. The cancelled record remains in the participant list. Another donor can reserve the item again on an eligible list. Existing donation history still prevents the owner from editing or deleting that item. Shipped donations cannot be cancelled through this API.

#### Confirm receipt as the beneficiary

Use the beneficiary's token. Find the donation through `GET /api/donations/donations/` and confirm only after receiving the item.

`PATCH /api/donations/donations/26/confirm-receipt/`

```json
{"thank_you_comment": "Thank you for the backpack!"}
```

The note is optional and accepts up to 1,000 characters. Send `{}` for confirmation alone. For a photo, use `multipart/form-data` with `received_picture` and an optional `thank_you_comment`. Upload JPEG, PNG or WebP up to 5 MiB and 16 megapixels. Avoid addresses, shipping labels and personal documents.

For direct handoffs, the beneficiary can confirm a pending or purchased donation without tracking. A successful confirmation records `delivered_at`, updates the item, recalculates both profiles' counts and values from delivered donations and completes the wishlist when all its items are delivered. Cancelled and delivered donations are final. Use these API operations for state changes so the related records stay consistent.

**Frontend integration** — Creation and tracking return `message` and `donation`. Receipt confirmation returns `detail` and `donation` with a nested `wishlist_item` object. The other endpoints use the numeric item ID. Use the returned `received_picture` URL with the JWT authorization header to fetch the image as a blob. Keep `media/received_items/` private in deployment. The local server exposes only product images as static media.

| Status | Meaning |
| --- | --- |
| 400 | Missing tracking number for shipment, invalid input or donor attempting to set `delivered` |
| 401 | Missing, invalid or expired access token |
| 403 | Wrong role for the requested operation |
| 404 | Missing item, missing photo, unknown donation or donation outside the account |
| 409 | Item already reserved, incompatible state change or repeated confirmation |

### Comments and thank-you notes

Use the access token of either participant. All paths in the next two tables start with `/api/donations/`. Use the donation ID returned by `create-donation/`, the numeric comment ID from `comment.id` and the beneficiary profile ID from `beneficiary.id`. These IDs identify different records.

| Method | Relative path | Purpose | Success |
| --- | --- | --- | --- |
| POST | `create-comment/` | Send a private message as a participant | 201 |
| GET | `comments/?donation=26` | Read a conversation, oldest first | 200 |
| GET | `comments/{id}/` | Read one comment | 200 |
| PATCH | `comments/{id}/` | Edit the text of your own ordinary comment | 200 |
| DELETE | `comments/{id}/` | Delete your own ordinary comment | 204 |
| PATCH | `donations/{donation_id}/thank-you/` | Add or revise a beneficiary's thank-you | 200 |

#### Exchange messages

`POST /api/donations/create-comment/`

```json
{
  "donation": 26,
  "comment_type": "donor_comment",
  "text": "The backpack is on its way."
}
```

The response contains `message` and `comment`. Only the assigned donor can use `donor_comment`. The beneficiary can reply using `beneficiary_comment`. The JWT supplies the author. Text must contain 1 to 1,000 characters after trimming. To edit, send only the new text to `PATCH /api/donations/comments/{id}/`.

```json
{"text": "The package shipped today."}
```

Omitting the `donation` filter lists comments across your own donations. An unrelated account sees an empty array for that conversation. A direct request for an unrelated record returns **404**. The other participant can read the comment, but trying to edit or delete it returns **403**.

#### Save a thank-you

`PATCH /api/donations/donations/26/thank-you/`

```json
{"thank_you_comment": "Thank you! The backpack fits all my books."}
```

Only the beneficiary can use this operation. It creates or updates the same note before or after delivery without changing shipment status, confirmation time, totals or ranking. A note submitted while confirming receipt updates that same record. To replace the private photo, send the text and `received_picture` as multipart form data under the same upload limits as confirmation. Omitting the file preserves the current photo.

The response contains `detail` and `donation`. Legacy clients may create the first thank-you through `create-comment/` with `comment_type` set to `thank_you`. A second creation or an attempt to edit or remove a thank-you through the ordinary comment endpoints returns **409**. Use the dedicated PATCH route to revise it.

### Histories and ranking

| Method | Relative path | Access | Response |
| --- | --- | --- | --- |
| GET | `donation-history/` | Donor JWT | Own donations, newest first, with item details and comments |
| GET | `receiving-history/` | Beneficiary JWT | `summary` and `donations` for the signed-in beneficiary |
| GET | `beneficiaries/{beneficiary_id}/history/` | Public | Approved beneficiary's visible lists and delivered items |
| GET | `ranking/` | Public | Ordered list of participating donors |

#### Private history

Both histories include cancelled and ongoing donations. Each record includes the nested item, participant IDs, tracking fields and private conversation. Use the JWT alone. Older clients can pass their own `donor_id` or `beneficiary_id` on the corresponding route. A different profile ID returns **403**.

For example, three donations with one confirmed delivery worth 39.90, one open reservation and one cancellation produce this receiving summary.

```json
{
  "total_donations": 3,
  "delivered_donations": 1,
  "in_progress_donations": 1,
  "cancelled_donations": 1,
  "total_received_value": "39.90"
}
```

Only confirmed deliveries contribute to `total_received_value`. Counts under `in_progress_donations` cover pending, purchased and shipped donations.

#### Public beneficiary history

Open `GET /api/donations/beneficiaries/7/history/` with the actual beneficiary profile ID. The response includes `beneficiary`, `impact`, `active_wishlists`, `completed_wishlists` and `previous_donations`. The last array contains only confirmed deliveries for visible lists. Public impact totals use those same records. Inactive lists are omitted. Unapproved or inactive accounts return **404**.

Public pages can include names, public biographies, product details, estimates and delivered values. They exclude contact fields, identity documents, tracking data, private photos, messages and thank-you notes. A donor who hides public donation activity appears as `Anonymous donor` on the beneficiary page.

#### Donor ranking

The ranking is calculated on each request from non-cancelled donations. Each qualifying donation earns **10 points** plus **25 extra points** when delivered. One pending and one delivered donation earn 45 points. Ties are ordered by delivered count, then total qualifying count, then donor profile ID. The API uses the computed score even if the stored profile score is stale.

- `participate_ranking=false` removes the donor from the ranking. Inactive accounts and donors with no qualifying donations are also excluded.
- `show_donations_publicly=false` keeps an eligible donor's position, counts and points while hiding their name, profile ID, photo and total value in the ranking.
- `total_value` in the ranking includes all qualifying donations. The received value in the beneficiary summary counts only delivered donations.

For local demonstrations, adjust both flags under [Django Admin → Donors](http://127.0.0.1:8000/admin/accounts/donor/). The ranking preference and public identity preference operate independently.

## Data model

Django Admin supports search, filters and record management across the seven project models. The diagram shows database relationships. A wishlist item can have multiple donation records in its history.

```mermaid
erDiagram
    User ||--o| Donor : "has"
    User ||--o| Beneficiary : "has"
    Beneficiary ||--o{ Wishlist : "owns"
    Wishlist ||--o{ WishlistItem : "contains"
    WishlistItem ||--o{ Donation : "receives"
    Donor ||--o{ Donation : "makes"
    Donation ||--o{ Comment : "has"
    User ||--o{ Comment : "writes"
```

| Model | Stored information |
| --- | --- |
| `User` | Email login, account role, contact information and email verification flag |
| `Donor` | Profile, privacy preferences, donation totals and impact score |
| `Beneficiary` | Profile, driver’s license, approval status and received totals |
| `Wishlist` | Category, description and status (`active`, `completed`, `inactive`) |
| `WishlistItem` | Product URL, picture, estimated value and status (`available`, `reserved`, `donated`, `delivered`) |
| `Donation` | Donor, item, value, tracking details, receipt image and status (`pending`, `purchased`, `shipped`, `delivered`, `cancelled`) |
| `Comment` | Author, donation, text and type (`donor_comment`, `beneficiary_comment`, `thank_you`) |

## Manual verification

1. Register a donor and a beneficiary using different email addresses. Expect **201** for each.
2. Try registering a beneficiary with the donor's email. Expect **400** and an `email` error. With a fresh address, omit `driver_license` to check the required field.
3. Open Django Admin and verify that each user has the correct linked profile. Confirm the beneficiary is pending.
4. Log in with each account and compare `role`, `donor_id` and `beneficiary_id`. Try an incorrect password and expect **400**.
5. Refresh a valid token pair. Sending the access token in the `refresh` field should return **401**.
6. Request a verification code for the beneficiary. In console mode, copy the digits from the Django terminal. Submit them once, then repeat the same request to confirm a 400 response.
7. Open **Profile** in Swagger UI. Before authorizing, call GET and expect **401**. Authorize with the beneficiary's access token, call GET again and check that `is_verified` is true. Confirm that the beneficiary approval status in Django Admin is unchanged.
8. Update only the phone number with PUT. Repeat GET and confirm that the phone changed and the address stayed the same.
9. Submit an empty object and expect **400**. Send a different account's `user_id` with an edit and expect **403**. Check both accounts with their own access tokens to confirm that the rejected request changed neither profile.
10. Try to create a wishlist with a pending beneficiary and expect **403**. Approve the fictional beneficiary in Django Admin. Create a list and save its returned ID.
11. Add an item using that list ID. Read the list and confirm the item appears. PATCH the price using the item ID. Read it again to confirm the update.
12. Try editing an item using a donor token or another beneficiary's token. Expect **403** on a visible list. Restore the owner's token and DELETE a disposable item. Expect **204** and then **404** on the removed item.
13. As the donor, reserve an available item. Save the donation ID. Repeat the reservation and expect **409**. Verify that the catalog item is reserved.
14. Try shipping without a tracking number and expect **400**. Submit a valid shipment. As the beneficiary, check the tracking number and confirm receipt once. A repeat confirmation should return **409**.
15. Confirm that both participants see the delivered donation. Check the profile totals and verify that a list with outstanding items remains active.
16. On a separate item, cancel a pending reservation. Confirm the item is available again and the cancelled donation cannot be confirmed.
17. Post a donor comment. Sign in as the recipient and reply. Check that the recipient cannot edit the donor's comment and that an unrelated account cannot read the conversation.
18. Revise a thank-you twice. Verify that the same note ID remains and the donation status is unchanged. Check both participant histories.
19. Open a public beneficiary page without a token and verify that it contains no private messages or tracking fields. Compare the donor ranking with both privacy flags in Django Admin.

To validate the OpenAPI schema and optionally export a copy for frontend development, run these commands from `backend/` with the virtual environment active.

```bash
python manage.py spectacular --validate --fail-on-warn
python manage.py spectacular --validate --file ../forgood-openapi.yaml
```

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Django reports a missing environment variable | Confirm that `backend/.env` has the required entries and both keys are filled in. |
| No verification email arrives | Check the delivery mode, Django terminal and cooldown. Confirm that the account is active and unverified. For SMTP, check credentials and the sender address. |
| PostgreSQL refuses the connection | Check the server, host, port, database name and role. Use `python manage.py dbshell` followed by `\conninfo` to inspect a working connection. |
| A database table is missing | Check `python manage.py showmigrations` and run `python manage.py migrate` against the intended local database. |
| A history request returns 403 | Verify the role with GET /api/accounts/me/ and remove any profile ID query parameter. |
| A public profile returns 404 | Use the beneficiary profile ID and check approval and account activity. |
| A donor is absent from the ranking | Check participation, account activity and the existence of a non-cancelled donation. |
| A donation detail returns 404 | Use the donation ID and either participant's access token. Check the repeated donations path. |
| A receipt photo returns 401 | Fetch the private URL with the access token. A direct image tag cannot add the bearer header. |
| A wishlist write returns 403 | Confirm the signed-in role, profile approval and list ownership. Switch tokens in Swagger after changing accounts. |
| A product photo does not load locally | Check the media settings, local DEBUG flag, file location and returned URL. |
| A profile request returns 401 | In Swagger, use **Authorize** with the raw access token. Renew an expired token, log out of the Swagger authorization dialog and authorize again. |
| Swagger returns 404 | Check the trailing slash and local `DEBUG` setting. The documentation routes are development-only. |
| The browser displays 405 on a registration URL | The address bar sends GET. Submit POST through Swagger UI. |
| The browser blocks a frontend request | Check the exact Vite origin, including its port, and the `/api/` prefix. |

Keep local secrets, real credentials, JWTs, personal data, database dumps, uploaded media, virtual environments, `node_modules/` and build output out of Git. Commit the migrations, dependency files and sanitized environment template so another developer can reproduce the environment.