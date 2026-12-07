# AccuKnox Python Data Engineering Assignment

A modular, tested, and security-conscious Python 3.11+ project implementing the three technical problems for the **AccuKnox – AI Security Engineer Trainee** assignment.

---

## Project Overview

1. **Problem 1 (`problem_1_api_sqlite`)**: Fetches book metadata from the Open Library REST API, normalizes missing fields without inventing data, persists records in SQLite with duplicate prevention, and displays stored records in a formatted table.
2. **Problem 2 (`problem_2_visualization`)**: Ingests student test scores from a configurable JSON API (or deterministic local JSON fixture when unset), validates scores (`0–100`) using Pandas, computes overall and subject-wise statistics, and generates a Matplotlib bar chart (`charts/student_scores.png`) with an average reference line.
3. **Problem 3 (`problem_3_csv_database`)**: Reads user records from CSV using Python's `csv` module, validates required columns, names, and emails, imports valid records into SQLite with parameterized SQL, prevents duplicate emails, and writes rejected rows with reasons to `data/rejected_rows.csv`.

---

## Technology Stack

- **Language**: Python 3.11+ (verified on Python 3.13.0)
- **Database**: `sqlite3` (standard library)
- **HTTP Client**: `requests`
- **Data Processing & Visualization**: `pandas`, `matplotlib`
- **Configuration & Testing**: `python-dotenv`, `pytest`
- **Logging**: Python `logging` (`StreamHandler` + `RotatingFileHandler`)

---

## Project Architecture

```mermaid
flowchart LR
    API1["Open Library API\n(HTTPS GET)"] --> P1["Problem 1\nbooks_api.py"] --> DB1[("SQLite\ndatabase/books.db")]
    API2["Student Scores API\nor sample_students.json"] --> P2["Problem 2\nstudent_scores.py"] --> CHART["Matplotlib PNG\ncharts/student_scores.png"]
    CSV3["CSV Input\ndata/users.csv"] --> P3["Problem 3\ncsv_import.py"] --> DB3[("SQLite\ndatabase/users.db")]
    P3 --> REJ["Rejected Report\ndata/rejected_rows.csv"]
```

For full architectural details, see [docs/architecture.md](docs/architecture.md).

---

## Directory Structure

```text
accuknox-python-assignment/
├── problem_1_api_sqlite/
│   ├── __init__.py
│   ├── books_api.py
│   ├── config.py
│   └── database.py
├── problem_2_visualization/
│   ├── __init__.py
│   ├── api_client.py
│   ├── student_scores.py
│   └── visualization.py
├── problem_3_csv_database/
│   ├── __init__.py
│   ├── csv_import.py
│   ├── database.py
│   └── validators.py
├── common/
│   ├── __init__.py
│   ├── config.py
│   ├── exceptions.py
│   └── logger.py
├── data/
│   ├── sample_students.json
│   └── users.csv
├── database/
│   └── .gitkeep
├── charts/
│   └── .gitkeep
├── logs/
│   └── .gitkeep
├── tests/
│   ├── test_books.py
│   ├── test_csv_import.py
│   ├── test_students.py
│   └── test_validators.py
├── docs/
│   ├── architecture.md
│   ├── database_schema.md
│   └── execution_guide.md
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## Installation & Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

See [docs/execution_guide.md](docs/execution_guide.md) for all CLI options and environment variables.

---

## Execution Commands

```powershell
# Problem 1: Open Library API -> SQLite
python -m problem_1_api_sqlite.books_api

# Problem 2: Student Scores -> Statistics & Bar Chart
python -m problem_2_visualization.student_scores

# Problem 3: CSV Validation -> SQLite
python -m problem_3_csv_database.csv_import
```

---

## SQLite Schema Summary

- **`books`** (`database/books.db`): `id`, `title`, `author`, `publication_year`, `created_at` with functional unique index on `(LOWER(TRIM(title)), LOWER(TRIM(author)), COALESCE(publication_year, -1))`.
- **`users`** (`database/users.db`): `id`, `name`, `email` (`UNIQUE`), `created_at`.

Full SQL definitions and transaction handling details are documented in [docs/database_schema.md](docs/database_schema.md).

---

## CSV Validation Rules (Problem 3)

- File must exist and contain `name` and `email` header columns (case-insensitive).
- Leading/trailing whitespace is trimmed; internal whitespace in `name` is collapsed.
- `name` must be 2–120 characters containing only letters, spaces, `.`, `-`, or `'`.
- `email` is lowercased, capped at 254 characters, and validated against a strict email pattern (rejecting `..` and missing domain/TLD).
- Duplicate emails (in-batch or already in SQLite) and invalid rows are never silently discarded; they are written to `data/rejected_rows.csv`.

---

## Testing

```powershell
python -m pytest
```

The test suite covers 38 unit tests across all three problems and shared validators using `tmp_path` SQLite databases and mocked HTTP requests.

---

## Observed Sample Outputs

### Problem 1 (Live Open Library API)

```text
========================================================================
PROBLEM 1: OPEN LIBRARY API -> SQLITE SUMMARY
========================================================================
Search Query         : python programming
Database Path        : ...\database\books.db
API Records Fetched  : 10
New Records Inserted : 10
Duplicates Skipped   : 0
Total Stored Records : 10
```

### Problem 2 (Student Scores & Chart)

```text
========================================================================
PROBLEM 2: STUDENT TEST SCORES -> STATISTICS & CHART
========================================================================
Data Source           : Local JSON fixture (...\data\sample_students.json)
Raw Records Received  : 8
Valid Students        : 8
Rejected Records      : 0
Overall Average Score : 84.69
Highest Score         : 96.00
Lowest Score          : 68.00
Subject Averages      :
  - AI Security           : 81.33
  - Database Systems      : 87.75
  - Python Engineering    : 86.00
Chart Saved To        : ...\charts\student_scores.png
========================================================================
```

### Problem 3 (CSV Import)

```text
========================================================================
PROBLEM 3: CSV IMPORT -> SQLITE SUMMARY
========================================================================
CSV Input File       : ...\data\users.csv
Database Path        : ...\database\users.db
Total CSV Rows       : 8
Inserted Rows        : 5
Duplicate Rows       : 1
Invalid Rows         : 2
Failed Rows          : 0
Rejected Rows Report : ...\data\rejected_rows.csv
```

---

## Security Considerations & Limitations

- **Parameterized SQL**: Every `sqlite3` query uses `?` placeholders to prevent SQL injection.
- **SSRF / URL Allowlisting**: External URLs are validated by `validate_trusted_url()` (HTTPS required for remote hosts, no embedded credentials, host allowlist enforced).
- **HTTP Timeouts & Safe JSON**: All `requests.get()` calls enforce `(connect_timeout, read_timeout)` and validate JSON structure before processing.
- **Log Hygiene**: URLs are sanitized before logging so query strings and credentials are not exposed.
- **Limitations**: Problem 2 uses `data/sample_students.json` by default unless `STUDENT_SCORES_API_URL` (or `--api-url`) is configured to point to a trusted JSON endpoint.
