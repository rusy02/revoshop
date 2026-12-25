# RevoShop: PostgreSQL Database and Flask REST API

**RevoShop** is a fictional online store that sells digital backend development modules (FastAPI, PostgreSQL, Docker, CI/CD, RAG with pgvector, AI agents with MCP, and more). This repository is the complete backend: the PostgreSQL schema, SQLAlchemy models, database migrations, a REST API with validation and business rules, automated tests, and a load test.

> Built across the **Backend Development** module:
>
> - **Checkpoint 1**: PostgreSQL database design, seed data, and SQL queries.
> - **Checkpoint 2**: Flask application, SQLAlchemy models, Flask-Migrate migrations, user routes.
> - **Checkpoint 3**: the complete REST API, `pytest` test suite, Locust load test, and configuration through `.env`.

## Table of Contents

- [Overview](#overview)
- [Features Implemented](#features-implemented)
- [Technologies Used](#technologies-used)
- [Project Structure](#project-structure)
- [Database Design](#database-design)
- [How to Run the Project Locally](#how-to-run-the-project-locally)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Business Rules](#business-rules)
- [Testing](#testing)
- [Load Testing](#load-testing)
- [Database Migrations](#database-migrations)
- [Screenshots](#screenshots)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)

## Overview

RevoShop lets customers register, log in, browse a catalogue of learning modules grouped in categories, and place orders. An order can contain several products, and a product can be part of many orders (a many-to-many relationship stored in the `order_items` table). The API returns JSON for every success and every error, with appropriate HTTP status codes.

## Features Implemented

- **Full CRUD** for products, categories, and orders (plus register, retrieve, and login for users).
- **Many-to-many relationship** between orders and products through the `order_items` association table (`db.Table()`), including the price at purchase time.
- **Data validation** on every write endpoint: types, ranges, lengths, unknown fields, and a consistent error format.
- **Error handling with `try/except`**: database errors are rolled back and turned into clean JSON responses. Unknown URLs and wrong methods also return JSON.
- **Deletion guards**: a product cannot be deleted while it is in active orders (or has order history), and a category cannot be deleted while it still has products.
- **Order rules**: totals are calculated on the server, price changes never alter past orders, and status changes follow a fixed flow (`pending` → `paid` → `refunded`, or `pending` → `cancelled`).
- **Secure accounts**: passwords are stored as salted hashes, responses never contain a hash, and users cannot choose their own role.
- **Configuration in `.env`** (database URL, secret key, debug mode) loaded with `python-dotenv` and `os.getenv()`, with a safe `.env.example` template.
- **Automated tests** with `pytest` on a separate test database (158 tests, happy paths and error cases for every endpoint).
- **Load test** with Locust: a sequential shopper journey that ramps from 50 to 200 users.
- **Database migrations** with Flask-Migrate, including a migration that adds the `role` column without touching existing rows.

## Technologies Used

| Tool                                | Purpose                                                     |
| ----------------------------------- | ----------------------------------------------------------- |
| Python 3 and Flask                  | Web framework (developed and tested with Python 3.15)       |
| Flask-SQLAlchemy and SQLAlchemy 2.1 | ORM and database access                                     |
| Flask-Migrate (Alembic)             | Database migrations                                         |
| PostgreSQL 16                       | Relational database                                         |
| pgAdmin 4 and psql                  | Creating the database, inspecting data, running SQL scripts |
| psycopg 3 (`psycopg[binary]`)       | PostgreSQL driver                                           |
| python-dotenv                       | Reads configuration from a local `.env` file                |
| pytest                              | Automated tests                                             |
| Locust                              | Load testing                                                |
| Postman                             | Manual API testing                                          |
| Git and GitHub                      | Version control                                             |

## Project Structure

```
revoshop/
├── app.py                     # Flask app, SQLAlchemy (db), Flask-Migrate, Blueprint registration
├── config.py                  # Configuration read from the environment (.env)
├── models/                    # SQLAlchemy models, one file per table (with to_dict())
│   ├── user.py
│   ├── category.py
│   ├── product.py
│   ├── order.py
│   └── order_item.py          # order_items association table (db.Table)
├── routes/                    # Flask Blueprints
│   ├── product_routes.py
│   ├── category_routes.py
│   ├── order_routes.py
│   ├── user_routes.py
│   ├── auth_routes.py
│   ├── health_routes.py
│   └── error_handlers.py      # JSON errors for every failure
├── utils/                     # validators, response helpers, serializers
├── tests/                     # pytest suite (conftest.py + one file per module)
├── migrations/                # Flask-Migrate history (3 revisions)
├── sql/                       # schema.sql, seed.sql, queries.sql (Checkpoint 1)
├── scripts/                   # seed_many_to_many.py (demo order with several products)
├── locustfile.py              # load test
├── docs/                      # ERD, screenshots, Locust report
├── .env.example               # template for your local .env
├── requirements.txt           # application and test dependencies
├── requirements-loadtest.txt  # Locust (installed in its own environment)
└── README.md
```

## Database Design

![Entity relationship diagram](docs/images/checkpoint-3/18-erd-checkpoint-3.png)

```
categories 1 ──< N products
users      1 ──< N orders
orders     1 ──< N order_items >── N 1 products
```

| Table         | Purpose                                                                                          |
| ------------- | ------------------------------------------------------------------------------------------------ |
| `users`       | Customer accounts (`username`, unique `email`, `password_hash`, `role`)                          |
| `categories`  | Product categories (unique name)                                                                 |
| `products`    | Modules sold in the store, linked to a category (`price_idr`, `difficulty_level`, unique `sku`)  |
| `orders`      | Orders placed by users (`order_number`, `order_status`, `payment_method`, `total_amount_idr`)    |
| `order_items` | Association table between orders and products (`quantity` and `unit_price_idr` at purchase time) |

Key design decisions:

- Money uses `NUMERIC` (no rounding errors) and time uses `TIMESTAMPTZ`.
- `CHECK` constraints reject invalid data at the database level (negative prices, unknown statuses). Foreign keys and indexes mirror the relationships.
- `order_items.unit_price_idr` keeps the price at purchase time, so a later price change never rewrites an old order.
- In the database the primary key columns are named `<entity>_id` (for example `users.user_id`). In the Python models the attribute is called `id` and is mapped to that column. Foreign key attributes keep their column names (for example `order.user_id`).

The complete definitions are in [`sql/schema.sql`](sql/schema.sql) and the [`models/`](models) folder. Earlier checkpoint evidence is in [`docs/images/checkpoint-1`](docs/images/checkpoint-1) and [`docs/images/checkpoint-2`](docs/images/checkpoint-2).

## How to Run the Project Locally

The commands use macOS or Linux syntax.

> **Important: setup order.** The migration history starts with an **empty baseline**, because the Checkpoint 1 tables and data come from SQL scripts. On a new machine, run `sql/schema.sql` and `sql/seed.sql` **first** (Step 3), and only then `flask db upgrade` (Step 6). Running `flask db upgrade` on an empty database fails at the `username` migration with `relation "users" does not exist`.

### Step 1: Install the prerequisites

PostgreSQL 16, pgAdmin 4, Git, and Python 3.

### Step 2: Create the database

In pgAdmin: right-click **Databases → Create → Database...**, type `revoshop_db`, and click **Save**. Or from the terminal:

```bash
psql -h localhost -U postgres -c "CREATE DATABASE revoshop_db;"
```

### Step 3: Clone the repository and load the schema and sample data

```bash
git clone https://github.com/rusy02/revoshop.git
cd revoshop

psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 --single-transaction -f sql/seed.sql
```

### Step 4: Create the virtual environment and install the requirements

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 5: Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in your values (see [Configuration](#configuration)). The `.env` file is ignored by Git, so your password is never committed.

### Step 6: Apply the migrations

```bash
flask db upgrade
```

Expected output: three `Running upgrade` lines (baseline, add username column, add role column).

### Step 7: Run the API

```bash
flask run
```

Open `http://127.0.0.1:5000/health/db`. Expected response: `{"status":"ok","database":"connected"}`. Start the app with `flask run` (not `python app.py`).

### Resetting the database

`schema.sql` drops and recreates the tables, and `seed.sql` is written for the Checkpoint 1 schema, so always run them **before** `flask db upgrade`:

```bash
psql -h localhost -U postgres -d revoshop_db -c "DROP TABLE IF EXISTS alembic_version;"
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 --single-transaction -f sql/seed.sql
flask db upgrade
```

## Configuration

All settings come from environment variables, loaded from `.env` by `python-dotenv` in [`config.py`](config.py).

| Variable       | Description                                                                                                           |
| -------------- | --------------------------------------------------------------------------------------------------------------------- |
| `DATABASE_URL` | `postgresql+psycopg://user:password@host:port/dbname`. URL-encode special characters in the password                  |
| `SECRET_KEY`   | Secret used to sign sessions and tokens. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"` |
| `FLASK_DEBUG`  | `1` for development, `0` otherwise                                                                                    |

The sample data users cannot log in (their password hashes are placeholders). Register a user with `POST /users` and log in with that one.

## API Reference

The server runs on `http://127.0.0.1:5000`. Every response is JSON. Errors use `{"error": "..."}`, and validation errors use `{"error": "Validation failed", "errors": {"field": "message"}}`.

### Users and authentication

| Method | Path          | Description                                       | Success | Errors        |
| ------ | ------------- | ------------------------------------------------- | ------- | ------------- |
| POST   | `/users`      | Register a user (`/register` is kept as an alias) | 201     | 400, 409      |
| GET    | `/users/<id>` | Get a user                                        | 200     | 404           |
| POST   | `/auth/login` | Log in with `email` or `username` and `password`  | 200     | 400, 401, 403 |

### Products

| Method | Path             | Description                             | Success | Errors        |
| ------ | ---------------- | --------------------------------------- | ------- | ------------- |
| GET    | `/products`      | List all products                       | 200     |               |
| GET    | `/products/<id>` | Get a product                           | 200     | 404           |
| POST   | `/products`      | Create a product                        | 201     | 400, 409      |
| PUT    | `/products/<id>` | Update a product (any subset of fields) | 200     | 400, 404, 409 |
| DELETE | `/products/<id>` | Delete a product                        | 200     | 404, 409      |

### Categories

| Method | Path               | Description                               | Success | Errors        |
| ------ | ------------------ | ----------------------------------------- | ------- | ------------- |
| GET    | `/categories`      | List all categories                       | 200     |               |
| GET    | `/categories/<id>` | Get a category together with its products | 200     | 404           |
| POST   | `/categories`      | Create a category                         | 201     | 400, 409      |
| PUT    | `/categories/<id>` | Update a category                         | 200     | 400, 404, 409 |
| DELETE | `/categories/<id>` | Delete a category                         | 200     | 404, 409      |

### Orders

| Method | Path                   | Description                                     | Success | Errors        |
| ------ | ---------------------- | ----------------------------------------------- | ------- | ------------- |
| POST   | `/orders`              | Place an order for the user in the body         | 201     | 400           |
| GET    | `/orders?user_id=<id>` | List the orders of one user, newest first       | 200     | 400, 404      |
| GET    | `/orders/<id>`         | Get an order with its items and product details | 200     | 404           |
| PUT    | `/orders/<id>`         | Update `order_status` and/or `payment_method`   | 200     | 400, 404, 409 |
| DELETE | `/orders/<id>`         | Delete an order and its items                   | 200     | 404           |

The brief does not require token authentication, so the client sends `user_id` in the request body (`POST /orders`) or the query string (`GET /orders`).

### Examples

Create a product:

```bash
curl -X POST http://127.0.0.1:5000/products \
  -H "Content-Type: application/json" \
  -d '{"category_id": 3, "product_name": "Building REST APIs with Flask and PostgreSQL", "sku": "API-DEV-003", "difficulty_level": "intermediate", "estimated_duration_hours": 14, "price_idr": 329000}'
```

Place an order (the total is calculated by the server):

```bash
curl -X POST http://127.0.0.1:5000/orders \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "payment_method": "qris", "items": [{"product_id": 1, "quantity": 1}, {"product_id": 3, "quantity": 2}]}'
```

## Business Rules

| Rule                  | Behavior                                                                                                                                                                                                        |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Delete a product      | `409` while the product is in a `pending` or `paid` order. A product with only `cancelled` or `refunded` orders is also kept, so purchase history is never lost (set `is_active` to `false` with `PUT` instead) |
| Delete a category     | `409` while the category still has products                                                                                                                                                                     |
| Order total           | Calculated on the server from current prices. The price at purchase time is stored per item                                                                                                                     |
| Order items           | The same product listed twice is merged into one item. Quantity is 1 to 100, and an order has at most 50 items                                                                                                  |
| Order status flow     | `pending` → `paid` or `cancelled`; `paid` → `refunded`; `cancelled` and `refunded` are final (`409` otherwise). `paid_at` is set when an order becomes paid                                                     |
| Payment method        | Can only be changed while the order is `pending`                                                                                                                                                                |
| Products not for sale | A product with `is_active = false` cannot be ordered                                                                                                                                                            |
| Registration          | Unknown fields are rejected, so nobody can choose their own `role`. The default role is `customer`                                                                                                              |
| Login                 | The same `401` message for an unknown user and a wrong password. Inactive accounts get `403`                                                                                                                    |
| Delete an order       | Its items are removed with it                                                                                                                                                                                   |

## Testing

The tests run on a **separate database** (`revoshop_test`), so they never touch your development data. The test setup refuses to run on any database whose name does not end with `_test`.

```bash
psql -h localhost -U postgres -c "CREATE DATABASE revoshop_test;"   # once
pytest
```

Expected output: `158 passed`. The tables are created from the models at the start of the run and emptied after every test.

| File                       | Tests | Covers                                                   |
| -------------------------- | ----- | -------------------------------------------------------- |
| `tests/test_categories.py` | 31    | All five category endpoints: happy paths and error cases |
| `tests/test_products.py`   | 37    | Product CRUD, validation, and the deletion guard         |
| `tests/test_orders.py`     | 51    | Order CRUD, totals, status rules, price snapshot         |
| `tests/test_users.py`      | 21    | Registration, validation, duplicates, retrieval          |
| `tests/test_auth.py`       | 15    | Login success and failure cases                          |
| `tests/test_health.py`     | 3     | Home route, database check, JSON 404                     |

## Load Testing

[`locustfile.py`](locustfile.py) simulates a shopper who lists the products, opens one, orders it, and views the order. The number of users starts at 50 and grows by 50 every 30 seconds up to 200, is held for a minute, and then the test stops.

Locust runs in its own virtual environment, because it only needs to send HTTP requests to a running API.

```bash
# Terminal 1: the API (without debug mode)
flask run --no-debug

# Terminal 2: Locust
python3 -m venv .venv-loadtest
source .venv-loadtest/bin/activate
pip install -r requirements-loadtest.txt
LOADTEST_USER_ID=<id of a dedicated user> locust -f locustfile.py
```

Open `http://localhost:8089` and click **Start**. Create a dedicated user first (`POST /users`) and pass its id in `LOADTEST_USER_ID`. The test creates many orders for that user, which can be removed afterwards with `DELETE FROM orders WHERE user_id = <id>;`. The report of my run is in [`docs/locust/report.html`](docs/locust/report.html).

## Database Migrations

The database already existed from Checkpoint 1, so the history starts with an empty baseline.

| #   | Revision                       | What it does                                                                                                     |
| --- | ------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| 1   | `baseline checkpoint 1 schema` | Empty on purpose: tables and data come from `sql/schema.sql` and `sql/seed.sql`                                  |
| 2   | `add username column to users` | Adds the column as nullable, fills existing users from `full_name`, then sets `NOT NULL` and a unique constraint |
| 3   | `add role column to users`     | Adds `role` (default `customer`) with a check constraint. Existing rows keep their data                          |

```bash
flask db migrate -m "describe the change"   # generate a migration from model changes
flask db upgrade                            # apply migrations
flask db downgrade                          # undo the last migration
flask db current                            # show the applied revision
```

## Screenshots

### Postman: products (create, get, update, delete)

![Create a product](docs/images/checkpoint-3/01-postman-create-product.png)

![Get a product](docs/images/checkpoint-3/02-postman-get-product.png)

![Update a product](docs/images/checkpoint-3/03-postman-update-product.png)

![Delete a product](docs/images/checkpoint-3/04-postman-delete-product.png)

Deleting a product that is in active orders is blocked:

![Delete blocked](docs/images/checkpoint-3/05-postman-delete-product-blocked.png)

### Postman: users and login

![Register a user](docs/images/checkpoint-3/06-postman-register-user.png)

![Login success](docs/images/checkpoint-3/07-postman-login-success.png)

![Login failed](docs/images/checkpoint-3/08-postman-login-failed.png)

### Postman: orders

![Create an order](docs/images/checkpoint-3/09-postman-create-order.png)

![List orders](docs/images/checkpoint-3/10-postman-list-orders.png)

![Order detail with items](docs/images/checkpoint-3/11-postman-get-order-detail.png)

![Update an order](docs/images/checkpoint-3/12-postman-update-order.png)

![Delete an order](docs/images/checkpoint-3/13-postman-delete-order.png)

### pgAdmin: local tables

![Tables](docs/images/checkpoint-3/16-pgadmin-tables.png)

![Products table structure](docs/images/checkpoint-3/17-pgadmin-products-structure.png)

### Locust: 50 to 200 users

![Locust statistics](docs/images/checkpoint-3/14-locust-statistics.png)

![Locust charts](docs/images/checkpoint-3/15-locust-charts.png)

## Troubleshooting

| Problem                                                     | Solution                                                                                              |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `psql: command not found`                                   | Add the PostgreSQL `bin` folder to your `PATH`, then reopen the terminal                              |
| `password authentication failed`                            | The password in `.env` is wrong or needs URL-encoding                                                 |
| `role "postgres" does not exist`                            | Some installs use your OS username as superuser. Use it in `-U` and in `DATABASE_URL`                 |
| `relation "users" does not exist` during `flask db upgrade` | Run `sql/schema.sql` and `sql/seed.sql` first (Step 3)                                                |
| `null value in column "username"` when running `seed.sql`   | `seed.sql` is for the Checkpoint 1 schema. Use "Resetting the database"                               |
| `pytest: command not found`                                 | Activate the virtual environment, or run `python -m pytest`                                           |
| `database "revoshop_test" does not exist`                   | Create it once with `CREATE DATABASE revoshop_test;`                                                  |
| `/health/db` returns an error                               | Check `.env` (password, database name, `postgresql+psycopg://` prefix) and that PostgreSQL is running |
| `Address already in use` on port 5000                       | Run `flask run --port 5001`                                                                           |

## Roadmap

- Deploy the API online.
- Token-based authentication (short-lived access tokens with refresh tokens) and role-protected write endpoints.
- Replace the empty baseline migration with one that creates all tables, so `flask db upgrade` alone can build the database from scratch.

## Author

Built by **Rusy** as part of the Backend Development module. GitHub: [rusy02](https://github.com/rusy02)
