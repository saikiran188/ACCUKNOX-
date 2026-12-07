# System Architecture

## Overview

The **AccuKnox Python Data Engineering Assignment** is organized as three independent, modular Python packages backed by a shared engineering layer (`common/`). Each problem encapsulates its own configuration, data-ingestion client, validation, persistence or visualization, and CLI entry point.

```mermaid
flowchart TD
    subgraph Shared["Shared Engineering Layer (common/)"]
        CFG["config.py\nEnv loading, path & URL allowlist validation"]
        LOG["logger.py\nConsole + RotatingFileHandler, URL sanitization"]
        EXC["exceptions.py\nTyped AssignmentError hierarchy"]
    end

    subgraph P1["Problem 1: problem_1_api_sqlite"]
        P1_API["books_api.py\nOpen Library REST client + CLI"]
        P1_DB["database.py\nSQLite BooksDatabase"]
        P1_CFG["config.py\nBooksConfig"]
        P1_API --> P1_DB
        P1_API --> P1_CFG
    end

    subgraph P2["Problem 2: problem_2_visualization"]
        P2_CLI["student_scores.py\nPandas processing & stats + CLI"]
        P2_API["api_client.py\nHTTP client & JSON fixture loader"]
        P2_VIZ["visualization.py\nMatplotlib bar chart generator"]
        P2_CLI --> P2_API
        P2_CLI --> P2_VIZ
    end

    subgraph P3["Problem 3: problem_3_csv_database"]
        P3_CLI["csv_import.py\nCSV reader & import summary + CLI"]
        P3_VAL["validators.py\nName, email & whitespace rules"]
        P3_DB["database.py\nSQLite UsersDatabase"]
        P3_CLI --> P3_VAL
        P3_CLI --> P3_DB
    end

    P1 --> Shared
    P2 --> Shared
    P3 --> Shared
```

## Key Design Decisions

1. **Separation of Concerns**:
   - External I/O (REST API calls, CSV file reading) is isolated from SQLite persistence and Matplotlib rendering.
   - Database classes (`BooksDatabase`, `UsersDatabase`) manage connections, `PRAGMA foreign_keys = ON`, and transaction commit/rollback via context managers.
2. **Fail-Safe Data Pipelines**:
   - Problem 1 skips malformed book entries while preserving valid ones and uses `INSERT OR IGNORE` with a normalized unique index so re-runs are idempotent.
   - Problem 2 rejects non-numeric, boolean, NaN, or out-of-range (`< 0` or `> 100`) scores and raises `ValidationError` if no valid records remain.
   - Problem 3 isolates invalid/duplicate CSV rows into `data/rejected_rows.csv` with explicit reasons so valid rows are never lost.
3. **Security Controls**:
   - **Parameterized SQL**: All SQLite queries use `?` placeholders; no string interpolation of user or API data.
   - **URL Allowlist Validation**: `validate_trusted_url()` enforces `https://` (or `http://` only for `localhost`/`127.0.0.1` in Problem 2), rejects embedded credentials, and restricts hosts to configured allowlists.
   - **Sanitized Logging**: `sanitize_url_for_log()` strips query strings and credentials before logging URLs.
   - **Timeouts**: All `requests.get()` calls pass explicit `(connect_timeout, read_timeout)` tuples.
