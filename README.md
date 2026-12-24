# RevoShop: PostgreSQL Database and Flask API

Backend foundation for **RevoShop**, a fictional online store that sells digital backend development modules (FastAPI, PostgreSQL, Docker, CI/CD, RAG with pgvector, AI agents with MCP, and more).

> Built across the **Backend Development** module:
>
> - **Checkpoint 1** (Weeks 1-2): PostgreSQL database design, seed data, and SQL queries.
> - **Checkpoint 2** (Weeks 3-4): Flask application, SQLAlchemy models, Flask-Migrate migrations, and user routes.

## Table of Contents

- [About the Project](#about-the-project)
- [What This Project Demonstrates](#what-this-project-demonstrates)
- [Tech Stack](#tech-stack)
- [Repository Structure](#repository-structure)
- [Database Design](#database-design)
- [Local Setup Guide](#local-setup-guide)
- [API Endpoints](#api-endpoints)
- [Models and Relationships](#models-and-relationships)
- [Database Migrations](#database-migrations)
- [Checkpoint 2 Demo Evidence](#checkpoint-2-demo-evidence)
- [Sample Queries](#sample-queries)
- [Seed Data Overview](#seed-data-overview)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)

## About the Project

RevoShop sells downloadable backend engineering modules. This repository contains the PostgreSQL database that powers the store (user accounts, product categories, products, customer orders, and the order line items that connect orders to products) and the Flask application layer on top of it: SQLAlchemy models, database migrations, and the first API routes.

## What This Project Demonstrates

- Designing a normalized relational schema (5 tables) with primary keys, foreign keys, and a many-to-many junction table.
- Choosing correct data types (`NUMERIC` for money, `TIMESTAMPTZ` for time) and enforcing data quality with `CHECK`, `UNIQUE`, and `NOT NULL` constraints.
- Writing re-runnable SQL scripts for schema creation and seed data, and querying with `WHERE`, `ORDER BY`, and `LIMIT`.
- Building a Flask application with a clean structure that separates configuration, models, and routes (Blueprints).
- Connecting Flask to PostgreSQL with Flask-SQLAlchemy, keeping credentials out of Git with a `.env` file.
- Mapping an existing database to SQLAlchemy models, including a many-to-many association table built with `db.Table()`.
- Evolving a live database with Flask-Migrate (baseline, adding a column with a data backfill, adding a column with a default).
- Writing JSON API routes with validation, password hashing, and proper status codes (201, 400, 404, 409).
- Working with Git using small, incremental, conventional commits.

## Tech Stack

| Tool                                | Purpose                                                                         |
| ----------------------------------- | ------------------------------------------------------------------------------- |
| PostgreSQL 16                       | Relational database                                                             |
| psql and pgAdmin 4                  | Running SQL scripts, creating the database, inspecting data, generating the ERD |
| Python 3 and Flask                  | Web framework (developed and tested with Python 3.15)                           |
| Flask-SQLAlchemy and SQLAlchemy 2.1 | ORM and database connection                                                     |
| psycopg 3 (`psycopg[binary]`)       | PostgreSQL driver                                                               |
| Flask-Migrate (Alembic)             | Database migrations                                                             |
| python-dotenv                       | Reads the database URL from a local `.env` file                                 |
| Postman                             | Manual API testing and demo screenshots                                         |
| Git and GitHub                      | Version control                                                                 |

## Repository Structure

```
revoshop-postgresql-database/
├── app.py                     # Flask app, SQLAlchemy (db) and Flask-Migrate setup
├── config.py                  # Configuration (reads DATABASE_URL from .env)
├── models/                    # SQLAlchemy models, one file per table
│   ├── __init__.py
│   ├── user.py
│   ├── category.py
│   ├── product.py
│   ├── order.py
│   └── order_item.py          # order_items association table (db.Table)
├── routes/                    # Flask Blueprints
│   ├── __init__.py
│   ├── product_routes.py      # hardcoded product routes (warm-up)
│   ├── user_routes.py         # register and retrieve a user
│   └── health_routes.py       # database connection check
├── migrations/                # Flask-Migrate (Alembic) history
│   └── versions/
├── scripts/
│   └── seed_many_to_many.py   # demo order linked to several products
├── sql/
│   ├── schema.sql             # Checkpoint 1: creates the 5 tables
│   ├── seed.sql               # Checkpoint 1: sample data
│   └── queries.sql            # Checkpoint 1: example queries
├── docs/images/               # ERD and screenshots used in this README
├── .env.example               # template for your local .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Database Design

### Entity Relationship Diagram

![RevoShop ERD](docs/images/checkpoint-1/03-erd-diagram.png)

The diagram shows the Checkpoint 1 schema. Checkpoint 2 adds `users.username` and `users.role` through migrations (see [Database Migrations](#database-migrations)).

### Relationships

```
categories 1 ──< N products
users      1 ──< N orders
orders     1 ──< N order_items >── N 1 products
```

- A category has many products, and each product belongs to exactly one category.
- A user places many orders, and each order belongs to exactly one user.
- `order_items` is the **junction (association) table** between `orders` and `products` (many-to-many): one order can contain many products, and one product can appear in many orders.

### Design Decisions

| Decision                                           | Reason                                                                                     |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `SERIAL` primary keys named `<entity>_id`          | Consistent and easy to map to ORM models                                                   |
| `snake_case` names and plural table names          | Readable and consistent across the schema                                                  |
| `NUMERIC(12,2)` for prices in IDR                  | Exact decimal values, no floating-point rounding errors                                    |
| `TIMESTAMPTZ` for timestamps                       | Stores time zone information                                                               |
| `CHECK` constraints                                | The database rejects invalid data (negative prices, unknown statuses)                      |
| Named constraints (`fk_`, `chk_`, `uq_`)           | Clear error messages and easier migrations                                                 |
| Indexes on foreign key columns                     | PostgreSQL does not create them automatically, and JOINs use them                          |
| `password_hash` instead of a password              | Passwords are never stored as plain text                                                   |
| `unit_price_idr` stored in `order_items`           | Keeps the price at purchase time, so old orders do not change when product prices change   |
| `ON DELETE CASCADE` on `order_items.order_id` only | Deleting an order removes its items, but a purchased product cannot be deleted by accident |

### Data Dictionary

#### `users`: customer accounts

| Column          | Type         | Notes                                                      |
| --------------- | ------------ | ---------------------------------------------------------- |
| `user_id`       | SERIAL       | Primary key (Python attribute `id`)                        |
| `username`      | VARCHAR(50)  | Required, unique. **Added in Checkpoint 2**                |
| `full_name`     | VARCHAR(100) | Required                                                   |
| `email`         | VARCHAR(255) | Required, unique                                           |
| `password_hash` | VARCHAR(255) | Required, hashed password                                  |
| `phone_number`  | VARCHAR(20)  | Optional                                                   |
| `is_active`     | BOOLEAN      | Default `TRUE`                                             |
| `role`          | VARCHAR(20)  | `customer` (default) or `admin`. **Added in Checkpoint 2** |
| `created_at`    | TIMESTAMPTZ  | Default `NOW()`                                            |
| `updated_at`    | TIMESTAMPTZ  | Default `NOW()`                                            |

#### `categories`: product categories

| Column          | Type         | Notes            |
| --------------- | ------------ | ---------------- |
| `category_id`   | SERIAL       | Primary key      |
| `category_name` | VARCHAR(100) | Required, unique |
| `description`   | TEXT         | Optional         |
| `created_at`    | TIMESTAMPTZ  | Default `NOW()`  |

#### `products`: modules sold in the store

| Column                     | Type          | Notes                                     |
| -------------------------- | ------------- | ----------------------------------------- |
| `product_id`               | SERIAL        | Primary key                               |
| `category_id`              | INTEGER       | Foreign key to `categories`               |
| `product_name`             | VARCHAR(150)  | Required                                  |
| `sku`                      | VARCHAR(50)   | Required, unique                          |
| `description`              | TEXT          | Optional                                  |
| `difficulty_level`         | VARCHAR(20)   | `beginner`, `intermediate`, or `advanced` |
| `estimated_duration_hours` | SMALLINT      | Must be greater than 0                    |
| `price_idr`                | NUMERIC(12,2) | Must be 0 or more                         |
| `is_active`                | BOOLEAN       | Default `TRUE`                            |
| `created_at`               | TIMESTAMPTZ   | Default `NOW()`                           |
| `updated_at`               | TIMESTAMPTZ   | Default `NOW()`                           |

#### `orders`: orders placed by users

| Column             | Type          | Notes                                                   |
| ------------------ | ------------- | ------------------------------------------------------- |
| `order_id`         | SERIAL        | Primary key                                             |
| `user_id`          | INTEGER       | Foreign key to `users`                                  |
| `order_number`     | VARCHAR(30)   | Required, unique, e.g. `RVS-20261005-0001`              |
| `order_status`     | VARCHAR(20)   | `pending` (default), `paid`, `cancelled`, or `refunded` |
| `payment_method`   | VARCHAR(30)   | `bank_transfer`, `qris`, `e_wallet`, or `credit_card`   |
| `total_amount_idr` | NUMERIC(14,2) | Must be 0 or more                                       |
| `ordered_at`       | TIMESTAMPTZ   | Default `NOW()`                                         |
| `paid_at`          | TIMESTAMPTZ   | `NULL` until the order is paid                          |

#### `order_items`: junction table between orders and products

| Column           | Type          | Notes                                         |
| ---------------- | ------------- | --------------------------------------------- |
| `order_item_id`  | SERIAL        | Primary key                                   |
| `order_id`       | INTEGER       | Foreign key to `orders` (`ON DELETE CASCADE`) |
| `product_id`     | INTEGER       | Foreign key to `products`                     |
| `quantity`       | INTEGER       | Default 1, must be greater than 0             |
| `unit_price_idr` | NUMERIC(12,2) | Price at purchase time, must be 0 or more     |

A product can appear only once per order (`UNIQUE (order_id, product_id)`). Use `quantity` for multiple licenses.

## Local Setup Guide

> **Important: setup order.** The migration history starts with an **empty baseline**, because the Checkpoint 1 tables and data come from SQL scripts. On a new machine, run `sql/schema.sql` and `sql/seed.sql` **first** (Step 5), and only then `flask db upgrade` (Step 8). Running `flask db upgrade` on an empty database fails at the `username` migration with `relation "users" does not exist`.

The commands use macOS or Linux syntax.

### Prerequisites

PostgreSQL 16, pgAdmin 4, Git, and Python 3.

### Step 1: Verify PostgreSQL

```bash
psql --version
```

Expected output: `psql (PostgreSQL) 16.x`

![psql version](docs/images/checkpoint-1/01-psql-version.png)

### Step 2: Verify the `postgres` superuser password

```bash
psql -h localhost -U postgres -d postgres -c "SELECT current_user, version();"
```

Enter the password of the `postgres` superuser when asked (typing is invisible). If you have not set one, set it during installation or run `ALTER USER postgres WITH PASSWORD 'your_password_here';`. Never commit your password to the repository.

### Step 3: Create the `revoshop_db` database with pgAdmin

1. Open **pgAdmin 4** and connect to your local server.
2. Right-click **Databases**, then choose **Create → Database...**
3. Type `revoshop_db`, keep the owner as `postgres`, and click **Save**.
4. Expand **Databases** and confirm that `revoshop_db` appears in the server tree.

![pgAdmin server tree](docs/images/checkpoint-1/02-pgadmin-server-tree.png)

Command-line alternative: `psql -h localhost -U postgres -c "CREATE DATABASE revoshop_db;"`

### Step 4: Clone this repository

```bash
git clone https://github.com/rusy02/revoshop-postgresql-database.git
cd revoshop-postgresql-database
```

### Step 5: Create the tables and load the sample data (Checkpoint 1)

```bash
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 --single-transaction -f sql/seed.sql
```

The first run prints five `NOTICE: table ... does not exist, skipping` lines (normal). The seed prints `TRUNCATE TABLE` and then `INSERT 0 5`, `INSERT 0 5`, `INSERT 0 10`, `INSERT 0 8`, `INSERT 0 13`.

Verify the data:

```bash
psql -h localhost -U postgres -d revoshop_db -c "SELECT 'users' AS table_name, COUNT(*) AS total_rows FROM users UNION ALL SELECT 'categories', COUNT(*) FROM categories UNION ALL SELECT 'products', COUNT(*) FROM products UNION ALL SELECT 'orders', COUNT(*) FROM orders UNION ALL SELECT 'order_items', COUNT(*) FROM order_items;"
```

Expected: users 5, categories 5, products 10, orders 8, order_items 13.

### Step 6: Create the Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 7: Configure the database connection

```bash
cp .env.example .env
```

Open `.env` and replace `your_password` with the password of your `postgres` user:

```
DATABASE_URL=postgresql+psycopg://postgres:your_password@localhost:5432/revoshop_db
```

The format is `postgresql+psycopg://user:password@host:port/dbname` (the `+psycopg` part selects the psycopg 3 driver). If your password contains special characters such as `@`, `:`, `/`, or `#`, URL-encode them. The `.env` file is ignored by Git, so your password is never committed.

### Step 8: Apply the migrations

```bash
flask db upgrade
```

Expected output: three `Running upgrade` lines (baseline, add username column, add role column). Check the result:

```bash
flask db current
```

### Step 9: Run the application

```bash
flask run --debug
```

Open `http://127.0.0.1:5000/health/db`. Expected response: `{"status":"ok","database":"connected"}`. Run the app with `flask run` (not `python app.py`).

### Step 10 (optional): Create the demo many-to-many order

```bash
python -m scripts.seed_many_to_many
```

This creates one order that contains three products. Running it twice is safe.

### Reset the database

`schema.sql` drops and recreates the tables, and `seed.sql` is written for the Checkpoint 1 schema, so always run them **before** `flask db upgrade`. To start again from a clean state:

```bash
psql -h localhost -U postgres -d revoshop_db -c "DROP TABLE IF EXISTS alembic_version;"
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 --single-transaction -f sql/seed.sql
flask db upgrade
```

## API Endpoints

The server runs on `http://127.0.0.1:5000`.

| Method | Path             | Description                                              | Success | Errors   |
| ------ | ---------------- | -------------------------------------------------------- | ------- | -------- |
| GET    | `/`              | Service status message                                   | 200     |          |
| GET    | `/health/db`     | Runs `SELECT 1` to prove the database connection is live | 200     | 500      |
| GET    | `/products`      | Hardcoded warm-up product list                           | 200     |          |
| GET    | `/products/<id>` | One hardcoded product by id                              | 200     | 404      |
| POST   | `/register`      | Creates a user (password is hashed)                      | 201     | 400, 409 |
| GET    | `/users/<id>`    | Returns a user by id                                     | 200     | 404      |

The product routes use hardcoded data on purpose (warm-up). They are replaced by database queries in the next checkpoint.

Register a user (`username`, `email`, and `password` are required; `full_name` is optional; the password needs at least 8 characters):

```bash
curl -X POST http://127.0.0.1:5000/register \
  -H "Content-Type: application/json" \
  -d '{"username": "nadia_putri", "email": "nadia@example.com", "password": "Str0ngPass!2026", "full_name": "Nadia Putri"}'
```

Example response (`201 Created`). The password hash is never returned:

```json
{
  "id": 6,
  "username": "nadia_putri",
  "full_name": "Nadia Putri",
  "email": "nadia@example.com",
  "role": "customer",
  "is_active": true,
  "created_at": "2026-12-12T10:00:00+07:00"
}
```

Retrieve a user: `curl http://127.0.0.1:5000/users/6` returns the same object. An unknown id returns `404` with `{"error": "User not found"}`.

## Models and Relationships

| Model         | Table         | Relationships                                                                           |
| ------------- | ------------- | --------------------------------------------------------------------------------------- |
| `User`        | `users`       | `orders` (one-to-many)                                                                  |
| `Category`    | `categories`  | `products` (one-to-many)                                                                |
| `Product`     | `products`    | `category` (many-to-one), `orders` (many-to-many)                                       |
| `Order`       | `orders`      | `user` (many-to-one), `products` (many-to-many)                                         |
| `order_items` | `order_items` | Association table built with `db.Table()`, with foreign keys to `orders` and `products` |

**Naming note:** the primary key column is `<entity>_id` in the database (for example `users.user_id`), as designed in Checkpoint 1. In the Python models the primary key attribute is called `id` and is mapped to that column (`id = db.Column("user_id", ...)`). Foreign key attributes keep their column names (for example `order.user_id`).

`order_items` carries extra data (`quantity` and the price at purchase time), so rows are added with `insert(order_items)` instead of appending to `order.products`. Reading works in both directions through the relationships (`order.products` and `product.orders`).

## Database Migrations

The database already existed from Checkpoint 1, so the migration history starts with an **empty baseline** and evolves the schema from there. This means a new database must be prepared with the SQL scripts first:

```bash
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -h localhost -U postgres -d revoshop_db -v ON_ERROR_STOP=1 --single-transaction -f sql/seed.sql
flask db upgrade
```

An alternative design would be a baseline that creates all the tables itself, so `flask db upgrade` could build a database from scratch. That is listed in the Roadmap.

| #   | Revision                       | What it does                                                                                                                                            |
| --- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | `baseline checkpoint 1 schema` | Empty on purpose: the tables and data already exist from `sql/schema.sql` and `sql/seed.sql`                                                            |
| 2   | `add username column to users` | Adds the column as nullable, backfills existing users from `full_name` (lowercase, spaces to underscores), then sets `NOT NULL` and a unique constraint |
| 3   | `add role column to users`     | Adds `role` (`NOT NULL`, default `customer`) with a check constraint. Existing rows keep their data and receive `customer`                              |

Common commands:

```bash
flask db migrate -m "describe the change"   # generate a migration from model changes
flask db upgrade                            # apply migrations
flask db downgrade                          # undo the last migration
flask db current                            # show the applied revision
flask db history                            # show the migration chain
```

Always review the generated file in `migrations/versions/` before running `flask db upgrade`.

## Checkpoint 2 Demo Evidence

### Postman: product routes (hardcoded data with `jsonify()`)

![GET /products](docs/images/checkpoint-2/01-postman-get-products.png)

![GET /products/3](docs/images/checkpoint-2/02-postman-get-product-by-id.png)

### Postman: register and retrieve a user

![POST /register](docs/images/checkpoint-2/09-postman-register-user.png)

![GET /users/6](docs/images/checkpoint-2/10-postman-get-user-found.png)

![GET /users/9999 (not found)](docs/images/checkpoint-2/11-postman-get-user-not-found.png)

### pgAdmin: the `role` column was added without affecting existing rows

Before the migration (5 users, no `role` column):

![Users before role](docs/images/checkpoint-2/04-pgadmin-users-before-role.png)

After the migration (same 5 users, `role` = `customer`):

![Users columns with role](docs/images/checkpoint-2/05-pgadmin-users-columns-with-role.png)

![Users rows after role](docs/images/checkpoint-2/06-pgadmin-users-rows-after-role.png)

### pgAdmin: the `order_items` association table

![Tables tree](docs/images/checkpoint-2/07-pgadmin-tables-tree.png)

![order_items foreign keys](docs/images/checkpoint-2/08-pgadmin-order-items-foreign-keys.png)

One order linked to multiple products (many-to-many):

![Order with multiple products](docs/images/checkpoint-2/12-pgadmin-order-with-multiple-products.png)

Products that appear in more than one order:

![Products in multiple orders](docs/images/checkpoint-2/13-pgadmin-products-in-multiple-orders.png)

## Sample Queries

Both queries in [`sql/queries.sql`](sql/queries.sql) combine `WHERE`, `ORDER BY`, and `LIMIT`. The clauses must be written in this order: `SELECT → FROM → WHERE → ORDER BY → LIMIT`.

**Query 1: Top 2 most expensive active intermediate modules**

```sql
SELECT product_id, product_name, difficulty_level, price_idr
FROM products
WHERE difficulty_level = 'intermediate'
  AND is_active = TRUE
ORDER BY price_idr DESC
LIMIT 2;
```

**Query 2: 3 most recent paid orders**

```sql
SELECT order_number, user_id, payment_method, total_amount_idr, ordered_at
FROM orders
WHERE order_status = 'paid'
ORDER BY ordered_at DESC
LIMIT 3;
```

## Seed Data Overview

| Table         | Rows from `seed.sql` | Details                                                                                            |
| ------------- | -------------------- | -------------------------------------------------------------------------------------------------- |
| `users`       | 5                    | Rusy, Alvian, Dzaky, Amanda, Sam (dummy bcrypt-style hashes, no real passwords)                    |
| `categories`  | 5                    | Backend Fundamentals, Databases and SQL, API Development, DevOps and Cloud, AI and LLM Engineering |
| `products`    | 10                   | Backend modules priced in Indonesian Rupiah by difficulty                                          |
| `orders`      | 8                    | Statuses: `paid`, `pending`, `cancelled`, `refunded`, with different payment methods               |
| `order_items` | 13                   | Includes an order with `quantity = 2`                                                              |

Checkpoint 2 adds one user (registered through `POST /register`) and one demo order with three products (`python -m scripts.seed_many_to_many`), so a fully demoed database has 6 users, 9 orders, and 16 order items.

| SKU         | Module                                               | Level        | Price (IDR) |
| ----------- | ---------------------------------------------------- | ------------ | ----------- |
| BE-FND-001  | Git and GitHub Essentials for Backend Developers     | beginner     | 149,000     |
| BE-FND-002  | REST API Design Fundamentals                         | beginner     | 199,000     |
| DB-SQL-001  | PostgreSQL for Beginners                             | beginner     | 249,000     |
| DB-SQL-002  | Advanced PostgreSQL: Indexing and Query Optimization | advanced     | 449,000     |
| API-DEV-001 | FastAPI: Building Production-Ready REST APIs         | intermediate | 349,000     |
| API-DEV-002 | API Authentication with JWT and OAuth 2.0            | intermediate | 299,000     |
| DVO-CLD-001 | Docker for Backend Developers                        | intermediate | 279,000     |
| DVO-CLD-002 | CI/CD with GitHub Actions                            | intermediate | 249,000     |
| AI-LLM-001  | Building LLM Backends with RAG and pgvector          | advanced     | 599,000     |
| AI-LLM-002  | AI Agents and Tool Calling with MCP                  | advanced     | 549,000     |

Each order's `total_amount_idr` equals the sum of `quantity x unit_price_idr` of its items.

## Troubleshooting

| Problem                                                     | Solution                                                                                                  |
| ----------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `psql: command not found`                                   | Add the PostgreSQL `bin` folder to your `PATH`, then reopen the terminal                                  |
| `password authentication failed`                            | The `postgres` password is wrong, or it needs URL-encoding inside `DATABASE_URL`                          |
| `role "postgres" does not exist`                            | Some installs use your OS username as superuser. Use it in `-U` and in `DATABASE_URL`, or create the role |
| `database "revoshop_db" does not exist`                     | Create the database first (Step 3)                                                                        |
| `relation "users" does not exist` during `flask db upgrade` | Run `sql/schema.sql` and `sql/seed.sql` first (Step 5)                                                    |
| `null value in column "username"` when running `seed.sql`   | `seed.sql` is for the Checkpoint 1 schema. Use the "Reset the database" steps                             |
| `Target database is not up to date`                         | Run `flask db upgrade`, then try again                                                                    |
| `No module named 'psycopg'` or `'flask'`                    | Activate the virtual environment and run `pip install -r requirements.txt`                                |
| `/health/db` returns an error                               | Check `.env` (password, database name, `postgresql+psycopg://` prefix) and that PostgreSQL is running     |
| `Address already in use` on port 5000                       | Run `flask run --debug --port 5001`                                                                       |
| Tables are empty after re-running the schema                | Expected. Run the seed again (see "Reset the database")                                                   |

## Roadmap

- Replace the empty baseline with a migration that creates all tables, so `flask db upgrade` alone can build the database from scratch (the seed data would then need a `username` column).

- Checkpoint 3: full CRUD for products, categories, orders, and authentication, then deployment.

## Author

Built by **Rusy** as part of the Backend Development module. GitHub: [rusy02](https://github.com/rusy02)
