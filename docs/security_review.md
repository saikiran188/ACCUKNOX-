# Security Assessment Report

**Project**: AccuKnox Python Data Engineering Assignment  
**Assessment Scope**: Static code review and architecture/control evaluation across `common/`, `problem_1_api_sqlite/`, `problem_2_visualization/`, `problem_3_csv_database/`, `requirements.txt`, and `data/`.  
**Note**: Passing unit tests (`python -m pytest`) verifies functional and negative-case behavior under controlled conditions; it does **not** by itself certify production security readiness.

---

## Executive Summary

The codebase implements foundational defensive controls—parameterized SQLite queries, explicit HTTP timeouts, URL host allowlisting, disabled HTTP redirects, CSV formula-injection neutralization, and structured error handling. However, several **medium- and low-severity gaps** remain around response-size limits, DNS-rebinding/private-IP checks, PII in logs/storage at rest, unpinned transitive dependencies, and CLI path confinement.

---

## Evaluation by Security Domain

| # | Domain | Current Posture | Key Gap / Residual Risk |
| --- | --- | --- | --- |
| 1 | External API Trust Boundaries | Host allowlist + `allow_redirects=False` | No response byte-size cap (DoS); no resolved-IP check against private/link-local ranges |
| 2 | Input Validation | Type, range (`0–100`), regex, and header checks | CLI paths not confined to workspace; ASCII-only name regex |
| 3 | SQL Injection Prevention | Parameterized `?` queries throughout | No SQLi vectors found in current queries |
| 4 | Sensitive Information Exposure | `sanitize_url_for_log()`, `.gitignore` exclusions | Exception strings can echo query params; PII (emails) stored unencrypted & logged on duplicates |
| 5 | Error Handling & Logging | Typed `AssignmentError` hierarchy, rotating logs | Unhandled `stderr` error message exposes raw exception string; default file permissions on logs/DBs |
| 6 | Dependency Security | Minimal dependency set in `requirements.txt` | Ranges (`>=,<`) instead of hash-pinned lockfile; no automated CVE scan (`pip-audit`) in CI |
| 7 | Unsafe URL Handling | HTTPS enforced remotely; no embedded credentials | `allow_local_http=True` permits `http://localhost` / `127.0.0.1` in Problem 2 |
| 8 | Data Integrity | Transactions, `UNIQUE` constraints, `rejected_rows.csv` | Per-row commits in Problem 3 trade batch atomicity for row-level isolation |

---

## Detailed Findings & Remediation

### [MEDIUM-01] Unbounded HTTP Response Size (Denial of Service)
- **Location**: `problem_1_api_sqlite/books_api.py` (`fetch_books_from_api`), `problem_2_visualization/api_client.py` (`fetch_student_scores_from_api`)
- **Impact**: `requests.get(..., timeout=...)` buffers the entire response body in memory before calling `response.json()`. A compromised or misbehaving upstream endpoint returning a multi-gigabyte payload can exhaust process memory.
- **Remediation**: Stream responses (`stream=True`), check `Content-Length` if present, and enforce a maximum byte cap (e.g., 5 MB) while reading chunks before JSON parsing.

### [MEDIUM-02] No Resolved-IP Validation Against Private/Metadata Ranges (DNS Rebinding / SSRF)
- **Location**: `common/config.py` (`validate_trusted_url`), `problem_2_visualization/student_scores.py` (`ALLOWED_STUDENT_API_HOSTS`)
- **Impact**: `validate_trusted_url()` validates the URL hostname string against an allowlist, and `ALLOWED_STUDENT_API_HOSTS` can be extended via environment variables. It does not resolve the hostname to verify that the destination IP is not a cloud metadata endpoint (`169.254.169.254`) or internal RFC1918 address.
- **Remediation**: For non-local production deployments, resolve the target hostname via `socket.getaddrinfo()`, reject private/loopback/link-local/reserved IPs (`ipaddress.ip_address(...).is_private` / `is_link_local`), and disable `allow_local_http`.

### [MEDIUM-03] Unpinned Transitive Dependencies & Missing Vulnerability Scanning
- **Location**: `requirements.txt`
- **Impact**: Version ranges (`requests>=2.31.0,<3.0.0`, `pandas>=2.1.0,<3.0.0`, `matplotlib>=3.8.0,<4.0.0`, etc.) allow unreviewed minor/patch updates to transitive packages (`urllib3`, `pillow`, `certifi`, `numpy`) across environments.
- **Remediation**: Generate a hash-pinned lockfile (e.g., `pip-compile --generate-hashes`) for reproducible builds and run `pip-audit` in CI before deployment.

### [LOW-01] PII Exposure in Logs and Unencrypted Local Storage
- **Location**: `problem_3_csv_database/csv_import.py`, `problem_3_csv_database/database.py`, `common/logger.py`
- **Impact**: Duplicate-email warnings log the raw email address to `logs/app.log`, and `requests.RequestException` messages in Problem 1/2 can include full request URLs with query strings. Additionally, `database/users.db` and `data/rejected_rows.csv` store names and emails in plaintext on disk.
- **Remediation**: Mask or hash email addresses before logging (e.g., `r***@example.com`), avoid logging raw `requests` exception URLs with query parameters, and apply OS-level file permissions (`0600`) or SQLite encryption (SQLCipher) if deployed with real user PII.

### [LOW-02] Unconfined CLI File Paths
- **Location**: `common/config.py` (`resolve_project_path`), CLI `--db-path`, `--csv-path`, `--chart-path`, `--rejected-path`
- **Impact**: `resolve_project_path()` accepts arbitrary absolute paths or `..` segments. While appropriate for an operator-run local CLI, exposing these functions behind a web or automation wrapper without base-directory confinement would permit arbitrary file read/write.
- **Remediation**: If wrapped by an API or multi-user runner, enforce `resolved.is_relative_to(allowed_base_dir)` before opening files.

### [LOW-03] ASCII-Only Name Validation in Problem 3
- **Location**: `problem_3_csv_database/validators.py` (`NAME_REGEX`)
- **Impact**: `^[A-Za-z][A-Za-z .'-]{1,119}$` rejects valid international/Unicode names (e.g., accented characters), sending legitimate users to `rejected_rows.csv`.
- **Remediation**: Replace with Unicode-aware letter validation (or `unicodedata.category` checks) while continuing to block control characters, angle brackets, and leading CSV formula characters.

### [INFO-01] SQLite Concurrency & Batch Atomicity Trade-off
- **Location**: `problem_3_csv_database/database.py` (`insert_user`), `problem_1_api_sqlite/database.py`
- **Impact**: Problem 3 commits each valid row independently so invalid rows do not roll back valid ones. A mid-import process crash will leave a partial import committed.
- **Remediation**: Documented as an intentional design trade-off; for all-or-nothing batch semantics, wrap the import in a single connection using `SAVEPOINT` per row.

---

## Conclusion

The project is well-structured for a technical assignment and avoids common pitfalls such as SQL string concatenation, missing HTTP timeouts, silent CSV row drops, and CSV formula injection. Before any multi-user or production deployment, address **MEDIUM-01** (response size cap), **MEDIUM-02** (resolved-IP SSRF checks), **MEDIUM-03** (pinned lockfile + `pip-audit`), and **LOW-01** (PII masking in logs).
