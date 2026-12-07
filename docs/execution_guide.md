# Execution Guide

## 1. Environment Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Optionally copy `.env.example` to `.env` to customize settings:

```powershell
Copy-Item .env.example .env
```

---

## 2. Running Each Problem Independently

### Problem 1: Open Library API → SQLite

```powershell
python -m problem_1_api_sqlite.books_api
```

Optional CLI flags:

```powershell
python -m problem_1_api_sqlite.books_api --query "network security" --limit 15 --db-path database/books.db
```

### Problem 2: Student Scores → Statistics & Bar Chart

Using the deterministic local JSON fixture (`data/sample_students.json`) when `STUDENT_SCORES_API_URL` is unset:

```powershell
python -m problem_2_visualization.student_scores
```

Using a configured external or local JSON API endpoint:

```powershell
python -m problem_2_visualization.student_scores --api-url "https://raw.githubusercontent.com/<org>/<repo>/main/scores.json" --chart-path charts/student_scores.png
```

### Problem 3: CSV Validation → SQLite Import

```powershell
python -m problem_3_csv_database.csv_import
```

Optional CLI flags:

```powershell
python -m problem_3_csv_database.csv_import --csv-path data/users.csv --db-path database/users.db --rejected-path data/rejected_rows.csv
```

---

## 3. Running Unit Tests

```powershell
python -m pytest
```

All tests use temporary SQLite databases (`tmp_path`) and mocked HTTP responses (`unittest.mock.patch`), so they never modify production databases or depend on live network availability.
