"""Student test score processing, statistics, and CLI entry point for Problem 2."""

from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from common.config import get_shared_config, resolve_project_path
from common.exceptions import AssignmentError, ValidationError
from common.logger import setup_logger
from problem_2_visualization.api_client import (
    DEFAULT_ALLOWED_STUDENT_HOSTS,
    fetch_student_scores_from_api,
    load_student_scores_from_file,
)
from problem_2_visualization.visualization import generate_student_score_chart

logger = setup_logger(__name__)

MIN_SCORE = 0.0
MAX_SCORE = 100.0


@dataclass(frozen=True)
class ScoreStatistics:
    """Aggregated statistics for validated student test scores."""

    total_raw_records: int
    valid_student_count: int
    rejected_record_count: int
    overall_average: float
    highest_score: float
    lowest_score: float
    subject_averages: dict[str, float]


def _parse_valid_score(raw_score: Any) -> float | None:
    """Validate that a score is numeric, finite, and within [0, 100]."""
    if raw_score is None or isinstance(raw_score, bool):
        return None
    try:
        score = float(raw_score)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(score) or score < MIN_SCORE or score > MAX_SCORE:
        return None
    return score


def process_student_scores(raw_records: list[dict[str, Any]]) -> tuple[pd.DataFrame, ScoreStatistics]:
    """Validate raw student records, build a clean DataFrame, and compute statistics."""
    if not raw_records:
        raise ValidationError("Student dataset is empty; no records to process.")

    valid_rows: list[dict[str, Any]] = []
    rejected_count = 0

    for idx, record in enumerate(raw_records):
        student_id = str(record.get("student_id", "")).strip() if record.get("student_id") is not None else ""
        student_name = str(record.get("student_name", "")).strip() if record.get("student_name") is not None else ""
        raw_subject = record.get("subject")
        subject = str(raw_subject).strip() if isinstance(raw_subject, str) and raw_subject.strip() else "General"
        score = _parse_valid_score(record.get("score"))

        if not student_id or not student_name or score is None:
            rejected_count += 1
            logger.warning(
                "Rejected student record at index %d (id=%r, name=%r, score=%r).",
                idx,
                record.get("student_id"),
                record.get("student_name"),
                record.get("score"),
            )
            continue

        valid_rows.append(
            {
                "student_id": student_id,
                "student_name": student_name,
                "subject": subject,
                "score": score,
            }
        )

    if not valid_rows:
        raise ValidationError("No valid student score records remain after validation.")

    df = pd.DataFrame(valid_rows)
    df["score"] = df["score"].astype(float)

    overall_avg = float(df["score"].mean())
    highest = float(df["score"].max())
    lowest = float(df["score"].min())
    subject_series = df.groupby("subject", sort=True)["score"].mean()
    subject_averages = {str(subj): round(float(val), 2) for subj, val in subject_series.items()}

    stats = ScoreStatistics(
        total_raw_records=len(raw_records),
        valid_student_count=int(df["student_id"].nunique()),
        rejected_record_count=rejected_count,
        overall_average=round(overall_avg, 2),
        highest_score=round(highest, 2),
        lowest_score=round(lowest, 2),
        subject_averages=subject_averages,
    )
    return df, stats


def run_pipeline(
    api_url: str | None = None,
    fallback_path: Path | None = None,
    chart_path: Path | None = None,
) -> int:
    """Execute the Problem 2 pipeline end-to-end."""
    logger.info("Starting Problem 2: Student Score Processing and Visualization")
    shared_cfg = get_shared_config()

    resolved_url = (api_url if api_url is not None else os.getenv("STUDENT_SCORES_API_URL", "")).strip()
    resolved_fallback = fallback_path or resolve_project_path(
        os.getenv("STUDENT_SCORES_FALLBACK_PATH", "data/sample_students.json")
    )
    resolved_chart = chart_path or resolve_project_path(
        os.getenv("STUDENT_CHART_PATH", "charts/student_scores.png")
    )

    extra_hosts_raw = os.getenv("ALLOWED_STUDENT_API_HOSTS", "")
    extra_hosts = tuple(h.strip().lower() for h in extra_hosts_raw.split(",") if h.strip())
    allowed_hosts = DEFAULT_ALLOWED_STUDENT_HOSTS + extra_hosts

    if resolved_url:
        source_label = resolved_url
        raw_records = fetch_student_scores_from_api(
            api_url=resolved_url,
            connect_timeout=shared_cfg.connect_timeout,
            read_timeout=shared_cfg.read_timeout,
            allowed_hosts=allowed_hosts,
        )
    else:
        source_label = f"Local JSON fixture ({resolved_fallback})"
        logger.info("STUDENT_SCORES_API_URL is not configured; using local fixture %s", resolved_fallback)
        raw_records = load_student_scores_from_file(resolved_fallback)

    df, stats = process_student_scores(raw_records)
    subject_series = df.groupby("subject", sort=True)["score"].mean()
    saved_chart = generate_student_score_chart(
        df=df,
        overall_average=stats.overall_average,
        output_path=resolved_chart,
        subject_averages=subject_series,
    )

    print("\n" + "=" * 72)
    print("PROBLEM 2: STUDENT TEST SCORES -> STATISTICS & CHART")
    print("=" * 72)
    print(f"Data Source           : {source_label}")
    print(f"Raw Records Received  : {stats.total_raw_records}")
    print(f"Valid Students        : {stats.valid_student_count}")
    print(f"Rejected Records      : {stats.rejected_record_count}")
    print(f"Overall Average Score : {stats.overall_average:.2f}")
    print(f"Highest Score         : {stats.highest_score:.2f}")
    print(f"Lowest Score          : {stats.lowest_score:.2f}")
    print("Subject Averages      :")
    for subject, avg in stats.subject_averages.items():
        print(f"  - {subject:<22}: {avg:.2f}")
    print(f"Chart Saved To        : {saved_chart}")
    print("=" * 72 + "\n")
    return 0


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Process student test scores and generate a bar chart.")
    parser.add_argument("--api-url", type=str, default=None, help="Trusted API URL returning student score JSON.")
    parser.add_argument("--input-file", type=str, default=None, help="Path to local JSON fixture when API URL is unset.")
    parser.add_argument("--chart-path", type=str, default=None, help="Output path for the generated PNG bar chart.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for Problem 2."""
    args = _build_arg_parser().parse_args(argv)
    try:
        fallback = resolve_project_path(args.input_file) if args.input_file else None
        chart = resolve_project_path(args.chart_path) if args.chart_path else None
        return run_pipeline(api_url=args.api_url, fallback_path=fallback, chart_path=chart)
    except AssignmentError as exc:
        logger.error("Problem 2 failed: %s", exc)
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.critical("Unexpected error in Problem 2: %s", exc, exc_info=True)
        print(f"[CRITICAL] Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
