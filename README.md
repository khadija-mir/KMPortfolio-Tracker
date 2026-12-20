# KMPortfolio-Tracker
 
KMPortfolio-Tracker is a portfolio tracker that lets users manage cash, portfolios, assets, and trades. It tracks holdings, average cost, realized gains, and unrealized gains. For Assignment 3, I expanded the application into a Flask web service with a JSON API. The application retrieves live asset prices from Alpha Vantage. 
 
## Setup and Running the App
 
### 1. Clone the repository
 
Open PowerShell and run:
 
```powershell
git clone https://github.com/khadija-mir/KMPortfolio-Tracker.git
cd KMPortfolio-Tracker
```
 
### 2. Set up the MySQL database
 
Install and start MySQL Community Server 9.7.
 
Open MySQL Workbench or the MySQL command line and create the database and user:
 
```sql
CREATE DATABASE portfolio_tracker;
 
CREATE USER 'tracker'@'localhost' IDENTIFIED BY 'your-password-here';
 
GRANT ALL PRIVILEGES ON portfolio_tracker.* TO 'tracker'@'localhost';
 
FLUSH PRIVILEGES;
```
 
You can replace `your-password-here` with a password of your choice.
 
### 3. Configure the environment variables
 
Copy the example environment file:
 
```powershell
Copy-Item .env.example .env
```
 
Open `.env` and update the values to match your MySQL setup. Make sure the password matches the one you used when creating the MySQL user.
 
The application uses these environment variables:
 
```text
DB_HOST=localhost
DB_PORT=3306
DB_NAME=portfolio_tracker
DB_USER=tracker
DB_PASSWORD=your-password-here
ALPHAVANTAGE_API_KEY=your-key-here
```
A free Alpha Vantage API key can be obtained from [alphavantage.co](https://www.alphavantage.co/support/#api-key). 
 
The `.env` file contains local database credentials and API keys that should not be committed to Git. The `.env.example` file is included so that someone setting up the project knows which variables are needed.
 
### 4. Create a virtual environment and install dependencies
 
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
 
### 5. Run the application

Start the Flask web server with:

```powershell
python -m kmportfolio_tracker.server
```

The application runs at `http://127.0.0.1:8000`. Debug mode is off. Press `Ctrl+C` in the terminal to stop the server. 

The application creates the database tables automatically when it starts. Application logs are saved in `app.log`, including refused requests (method, path, and status) and complete tracebacks for unexpected errors. Each request also prints a line in the terminal while the server is running. 

## Using the API

The application provides a JSON API for managing accounts, assets, portfolios, and transactions. The following table lists the available endpoints. 

| Method | Endpoint | Request body | Success |
|---|---|---|---|
| GET | `/account` | none | 200, `{"cash_balance": "1000.00"}` |
| POST | `/account/deposits` | `{"amount": "1000.00"}` | 200, the new balance |
| POST | `/assets` | `{"ticker": "IBM", "name": "IBM"}` | 201, the new asset |
| GET | `/assets` | none | 200, `{"assets": [...]}` sorted by ticker |
| POST | `/portfolios` | `{"name": "Growth", "strategy": "Long-term growth"}` | 201, the new portfolio |
| GET | `/portfolios` | none | 200, `{"portfolios": [...]}` sorted by name |
| DELETE | `/portfolios/<name>` | none | 204, empty body |
| GET | `/portfolios/<name>/summary` | none | 200, holdings, totals, realized gain, missing prices |
| POST | `/portfolios/<name>/buys` | `{"ticker": "IBM", "quantity": "1"}` | 201, the recorded trade |
| POST | `/portfolios/<name>/sells` | `{"ticker": "IBM", "quantity": "1"}` | 201, the recorded trade |

### Example: Buying Shares
A successful buy request can be sent to:

`POST /portfolios/Test/buys`

**Request Body**

```json
{
  "ticker": "IBM",
  "quantity": "1"
}
```

**Response (201 Created)**


```json
{
  "portfolio": "Test",
  "ticker": "IBM",
  "side": "buy",
  "quantity": "1.0000",
  "price_per_share": "270.8200",
  "trade_date": "2026-12-18"
}
```

### Data Formatting

Money values and quantities are sent and returned as text in JSON rather than as numeric values. For example, an amount should be sent as `"10.50"` instead of `10.50`. Quantities follow the same rule. This helps preserve decimal precision when handling financial calculations.

### Error Responses

Errors are returned as JSON rather than being displayed through a command-line interface. Every error response contains an `error` field:

```json
{
  "error": "Asset 'IBM' already exists."
}
```

Invalid request bodies can also include a `problems` list with details about the validation issues.

### HTTP Status Codes

| Status Code | Meaning |
|:------------|:--------|
| 200 | Request completed successfully. |
| 201 | Resource created successfully. |
| 204 | Request completed successfully with no response body. |
| 400 | Invalid request or business rule violation. |
| 404 | Requested resource was not found. |
| 409 | Conflict, such as attempting to create a duplicate resource. |
| 503 | External price service is unavailable. |
| 500 | Unexpected server error. |

## Running the Tests
 
The tests use pytest and an in-memory SQLite database instead of the actual MySQL database. They do not require a MySQL connection or an Alpha Vantage API key. External prices are replaced with a known stand-in so that the expected market values and gains are predictable.
 
Run the test suite with:
 
```powershell
python -m pytest
```
 
The tests create a fresh database for each test, so they do not use or modify my actual MySQL data.
 
To check code quality and formatting with Ruff, run:
 
```powershell
ruff check
ruff format
```
 
## Package Layout
 
The project is organized into separate packages so that each part of the application has its own responsibility.

- `api/` – Contains the Flask application factory, error handlers in `errors.py`, request validation schemas in `schemas.py`, and API routes organized into separate blueprints.
- `market_data/` – Contains the Alpha Vantage client used to retrieve live asset prices. This provides one entry point for external market data.
- `models/` – Defines the database tables and the Position class, which is calculated from transaction data rather than stored as a separate database table.
- `storage/` – Handles database operations, such as adding, retrieving, updating, and deleting records.
- `services/` – Contains the application's business logic and validation.
- `errors/` – Contains custom exceptions used by the application.
- `tests/` – Contains automated tests for the business rules, calculations, API endpoints, and external price handling. 
- `server.py` – Starts the Flask web server.
- `database.py` – Sets up the database engine, sessions, and transactions.

## Design Decisions For Assignment 3 (updated from Assignment 2)
 
### 1. Where do current prices come from and why?
 
Current asset prices are retrieved live from Alpha Vantage when the application needs them for portfolio summaries, purchases, and sales. I use `pricing_service` and `alpha_vantage` as the single entry point for price requests, so the rest of the application does not need to know where the prices come from.

Prices are cached in memory for five minutes to reduce repeated API requests while still allowing prices to refresh regularly. They are not stored in the database. I removed the original `prices` table because a stored price could become outdated.

If a price cannot be retrieved from Alpha Vantage because of a timeout, request limit, unknown ticker, or missing price in the response, the application raises a business error. Purchases and sales are rejected with a `503` response, and no transaction or account changes are made. Portfolio summaries can still be retrieved, but the affected holding's price and value are shown as `null`. Totals that depend on the missing price are also shown as `null`.
 
### 2. How many decimal places do you use for cash, quantities, and prices? Where do you round, and why?
 
I use two decimal places for cash balances and four decimal places for quantities and prices.
 
I chose four decimal places for quantities and prices because the application supports fractional shares. Cash is stored to two decimal places because it represents money.
 
Purchase costs and sale proceeds are rounded to the nearest cent using `ROUND_HALF_UP` before checking available funds or updating the cash balance. I perform this rounding in Python rather than relying on the database so that the calculations behave consistently when using MySQL and SQLite.
 
For example, buying 3 shares at $33.3333 results in a total cost of $99.9999, which is rounded to $100.00 before the cash balance is checked and updated. Average cost is calculated from exact trade prices and not rounded.

Amounts and quantities of 1,000,000,000 or more are rejected because they exceed the capacity of the database's `Numeric(14, 2)` and `Numeric(14, 4)` columns.
 
### 3. Which of your business rules does the database itself enforce, in addition to the checks in your Python code, and why those?
 
I used database constraints as another layer of protection in case a bug skips a check in the Python code.
 
- **Primary keys:** Give each record a unique identifier.
- **UNIQUE:** Prevents duplicate asset tickers and portfolio names.
- **NOT NULL:** Prevents required fields from being left empty.
- **Foreign keys:** Maintain relationships between portfolios, assets, and transactions.
- **ENUM:** Restricts transaction sides to `buy` or `sell` in MySQL.

I chose these because they represent basic facts about the data that should always be true. Other rules, such as preventing negative cash balances or selling more shares than owned, depend on calculations across records, so those checks stay in the services.
 
One difference I had to account for in testing is that SQLite does not enforce the `ENUM` constraint the same way MySQL does. SQLAlchemy's default SQLite handling does not create a CHECK constraint for this ENUM unless it is specifically enabled.
 
### Other Design Choices
 
I also made a few decisions about how the application handles portfolios and transactions:
 
- A portfolio can only be deleted if it has no shares remaining. When a portfolio is deleted, its transactions are deleted first as part of the same database transaction. The cash balance stays the same because proceeds from previous sales have already been added to the account.
- Portfolio names are looked up without considering capitalization, so looking up a portfolio using `growth` or `GROWTH` finds the same portfolio.

## Design Decisions Carried Over from Assignment 1
 
I kept several of the original Assignment 1 business rules when updating the application.
 
1. **Fractional shares:** Users can buy and sell fractional shares, such as 0.5 shares.
2. **Ticker and portfolio name formatting:** Asset tickers are stored in uppercase. Portfolio names are looked up without considering capitalization, but their original capitalization is preserved.
3. **Fully sold positions:** Positions with zero shares are not shown in the current holdings, but their realized gains are still included in the portfolio's realized gain total.
4. **Missing prices:** If an asset's current price cannot be retrieved, its `current_price`, `market_value`, and `unrealized_gain` are shown as `null` in the JSON summary. The overall market value and unrealized gain totals are also `null`, and the missing ticker is listed in `missing_prices`. Realized gains are still calculated and included in the summary.
5. **Error handling:** Business errors are returned as JSON in the format `{"error": "..."}` with the appropriate HTTP status code: `400`, `404`, `409`, or `503`. Invalid request bodies return a `400` response with a `problems` list describing the validation issues. Unexpected errors return a general `500` error message, while the details are saved in `app.log`. Successful operations are logged as informational messages.

## How the Tests Work
 
I used pytest to test the application's business rules and API behavior. There are two kinds of tests:

- **Service tests:** These test the business rules directly, building on the Assignment 2 tests and updating them for live prices.
- **API tests:** These send requests through Flask's test client without starting a server. They check both the HTTP status code and JSON response body. For operations that should be refused, they also make a second request to confirm that nothing changed.

The `empty_db` fixture in `conftest.py` creates a fresh in-memory SQLite database for each test. It temporarily replaces the application's `get_engine()` function so that the services use the test database instead of MySQL. I also enabled SQLite foreign key enforcement so that foreign key relationships are checked during testing.

The `client` and `funded_client` fixtures build on `empty_db`, so every API test also starts with a fresh database.

Every test starts with no market price available because of an autouse fixture. When a test needs a price, it sets one explicitly using `set_market_price("100")`. This keeps the expected market values and gains predictable. No test calls Alpha Vantage or requires an API key, and none of the tests connect to MySQL.

I also test the Alpha Vantage module separately using a fake response instead of making real API requests. These tests cover failures such as timeouts, HTTP errors, responses that are not valid JSON, empty quotes, and invalid prices. Before each price cache test, the cache is cleared so that a price from another test cannot affect the result.


### Bugs I Introduced on Purpose

#### Assignment 3

For Assignment 3, I deliberately introduced four bugs to see whether my API tests would catch incorrect behavior:

1. **Duplicates returned `400` instead of `409`:** I changed the status mapping for `DuplicateError` in `api/errors.py` to return `400` instead of `409`. Four tests failed: both duplicate-asset tests and both duplicate-portfolio tests, because they check for the exact status code.

2. **Money accepted as a JSON number:** I changed the request validation to accept a numeric JSON value, such as `100.00`, instead of requiring a string, such as `"100.00"`. The deposit test for a number sent as a JSON number caught this because monetary amounts must be sent as strings to preserve decimal precision.

3. **Responses without fixed decimal places:** I changed `as_text` to return the raw number instead of formatting it. Flask still sent the values as text, but without fixed decimal places, such as `"130"` instead of `"130.0000"` and `"0"` instead of `"0.00"`. The three summary tests caught this because they compare the entire JSON response, not just whether each value is text.

4. **Portfolio deletion returned `200` instead of `204`:** I changed the successful delete response to return `200 OK` instead of `204 No Content`. The API test caught this because it checks for both the exact status code and an empty response body.

Each of these changes caused at least one test to fail. This showed that the API tests checked more than whether an endpoint worked: they also verified the expected status codes, input formats, and response behavior.

#### Assignment 2

For Assignment 2, I deliberately removed the rounding step from the purchase calculation in `trading_service.py` to see whether my tests would catch it.

The test, `test_buy_is_allowed_when_rounded_cost_equals_cash`, checks a boundary case where the unrounded purchase cost is slightly higher than the available cash, but the rounded cost is exactly equal to it. For example, buying 3 shares at $33.3334 costs $100.0002 before rounding, but only $100.00 after rounding.

Without the rounding step, the application incorrectly raised an `InsufficientFundsError` instead of allowing the purchase. This test failed while the other 47 tests passed. After restoring the rounding step, all 48 tests passed.

This showed me why boundary cases matter. My original rounding test did not catch this issue, so I added a test specifically for a situation where rounding changes whether a purchase should be allowed.

## Price Cache (Bonus)

I added an in-memory price cache to reduce repeated requests to Alpha Vantage. The cache duration is controlled by `CACHE_SECONDS = 300`, which means a price can be reused for five minutes before another request is needed.

This helps reduce API usage while still allowing prices to refresh regularly. The free Alpha Vantage plan has a limited number of requests per day, so caching helps the application stay within that limit.

Failed price requests are never cached. This means a timeout or other failed request will not prevent the application from trying again later.