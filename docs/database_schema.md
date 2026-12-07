# Database Schema Documentation

Both SQLite databases use Python's built-in `sqlite3` module with:
- Context-managed connections (`commit()` on success, `rollback()` on `sqlite3.Error`, `close()` in `finally`).
- `PRAGMA foreign_keys = ON;` enabled on every connection.
- Parameterized SQL statements (`?` placeholders) for all inserts.

---

## 1. `books` Table (Problem 1 — `database/books.db`)

### Schema Definition

```sql
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    publication_year INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_books_unique_identity
ON books (LOWER(TRIM(title)), LOWER(TRIM(author)), COALESCE(publication_year, -1));
```

### Column Reference

| Column | Type | Constraints | Description |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate primary key. |
| `title` | `TEXT` | `NOT NULL` | Book title extracted from Open Library `title`. |
| `author` | `TEXT` | `NOT NULL` | Author name(s), or `"Unknown Author"` when absent. |
| `publication_year` | `INTEGER` | Nullable | First publish year (`1000–2100`), or `NULL` if unavailable. |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | UTC insertion timestamp. |

### Duplicate Handling Strategy

Because SQLite treats `NULL` values as distinct in standard `UNIQUE(title, author, publication_year)` constraints, a functional unique index is defined over `(LOWER(TRIM(title)), LOWER(TRIM(author)), COALESCE(publication_year, -1))`. Inserts use:

```sql
INSERT OR IGNORE INTO books (title, author, publication_year)
VALUES (?, ?, ?);
```

`cursor.rowcount == 1` indicates a newly inserted row, while `cursor.rowcount == 0` indicates a duplicate that was safely skipped.

### Retrieval Query

```sql
SELECT id, title, author, publication_year, created_at
FROM books
ORDER BY id ASC;
```

---

## 2. `users` Table (Problem 3 — `database/users.db`)

### Schema Definition

```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Column Reference

| Column | Type | Constraints | Description |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate primary key. |
| `name` | `TEXT` | `NOT NULL` | Normalized user display name. |
| `email` | `TEXT` | `NOT NULL UNIQUE` | Lowercased, trimmed email address. |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | UTC insertion timestamp. |

### Insert & Duplicate Handling

Emails are normalized to lowercase before insertion. Each valid row is inserted inside a transaction:

```sql
INSERT INTO users (name, email)
VALUES (?, ?);
```

If `sqlite3.IntegrityError` is raised due to the `UNIQUE` constraint on `email`, the transaction rolls back cleanly, the row is counted under `Duplicate Rows`, and it is recorded in `data/rejected_rows.csv` with status `DUPLICATE`.

### Retrieval Query

```sql
SELECT id, name, email, created_at
FROM users
ORDER BY id ASC;
```
