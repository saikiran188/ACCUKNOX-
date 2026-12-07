"""Unit tests for Problem 2: Student test score processing and chart generation."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from common.exceptions import APIClientError, ConfigurationError, ValidationError
from problem_2_visualization.api_client import fetch_student_scores_from_api
from problem_2_visualization.student_scores import process_student_scores
from problem_2_visualization.visualization import generate_student_score_chart


def test_valid_student_scores_and_average_calculation() -> None:
    raw_records = [
        {"student_id": "S1", "student_name": "Alice", "subject": "Math", "score": 80},
        {"student_id": "S2", "student_name": "Bob", "subject": "Math", "score": 90},
        {"student_id": "S3", "student_name": "Charlie", "subject": "Security", "score": 70},
    ]

    df, stats = process_student_scores(raw_records)

    assert len(df) == 3
    assert stats.total_raw_records == 3
    assert stats.valid_student_count == 3
    assert stats.rejected_record_count == 0
    assert stats.overall_average == 80.0
    assert stats.highest_score == 90.0
    assert stats.lowest_score == 70.0
    assert stats.subject_averages == {"Math": 85.0, "Security": 70.0}


def test_invalid_score_handling() -> None:
    raw_records = [
        {"student_id": "S1", "student_name": "Alice", "subject": "Math", "score": 85},
        {"student_id": "S2", "student_name": "Bob", "subject": "Math", "score": 105},
        {"student_id": "S3", "student_name": "Charlie", "subject": "Math", "score": -5},
        {"student_id": "S4", "student_name": "Diana", "subject": "Math", "score": "abc"},
        {"student_id": "S5", "student_name": "Evan", "subject": "Math", "score": True},
        {"student_id": "", "student_name": "NoID", "subject": "Math", "score": 75},
    ]

    df, stats = process_student_scores(raw_records)

    assert len(df) == 1
    assert stats.valid_student_count == 1
    assert stats.rejected_record_count == 5
    assert stats.overall_average == 85.0


def test_empty_dataset_raises_validation_error() -> None:
    with pytest.raises(ValidationError, match="empty"):
        process_student_scores([])


def test_all_invalid_records_raises_validation_error() -> None:
    with pytest.raises(ValidationError, match="No valid student score records"):
        process_student_scores([{"student_id": "S1", "student_name": "Bad", "score": 999}])


def test_chart_generation_creates_png(tmp_path: Path) -> None:
    raw_records = [
        {"student_id": "S1", "student_name": "Alice", "subject": "AI Security", "score": 88},
        {"student_id": "S2", "student_name": "Bob", "subject": "Python", "score": 92},
        {"student_id": "S3", "student_name": "Charlie", "subject": "AI Security", "score": 76},
    ]
    df, stats = process_student_scores(raw_records)
    subject_series = df.groupby("subject", sort=True)["score"].mean()
    chart_file = tmp_path / "student_scores.png"

    saved_path = generate_student_score_chart(
        df=df,
        overall_average=stats.overall_average,
        output_path=chart_file,
        subject_averages=subject_series,
    )

    assert saved_path.exists()
    assert saved_path.stat().st_size > 1000


def test_fetch_student_scores_from_api_mocked() -> None:
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "students": [{"student_id": "S1", "student_name": "Alice", "subject": "Math", "score": 95}]
    }

    with patch("problem_2_visualization.api_client.requests.get", return_value=mock_response):
        records = fetch_student_scores_from_api("https://raw.githubusercontent.com/org/repo/main/scores.json")

    assert len(records) == 1
    assert records[0]["student_name"] == "Alice"


def test_fetch_student_scores_api_failure_and_untrusted_host() -> None:
    with pytest.raises(ConfigurationError, match="Untrusted API host"):
        fetch_student_scores_from_api("https://untrusted.example.com/scores.json")

    with patch(
        "problem_2_visualization.api_client.requests.get",
        side_effect=requests.ConnectionError("Connection refused"),
    ):
        with pytest.raises(APIClientError, match="failed"):
            fetch_student_scores_from_api("http://localhost:8000/scores.json")
