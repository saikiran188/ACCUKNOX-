"""Matplotlib bar chart generation for Problem 2 (student test scores)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from common.exceptions import VisualizationError
from common.logger import setup_logger

logger = setup_logger(__name__)


def generate_student_score_chart(
    df: pd.DataFrame,
    overall_average: float,
    output_path: Path,
    subject_averages: pd.Series | None = None,
) -> Path:
    """Generate and save a bar chart of individual student scores with an average line.

    If multiple subjects are present in ``subject_averages``, a second subplot
    displaying subject-wise average scores is included below the main chart.
    """
    if df.empty:
        raise VisualizationError("Cannot generate chart for an empty student dataset.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    has_multiple_subjects = subject_averages is not None and len(subject_averages) > 1

    fig = None
    try:
        if has_multiple_subjects:
            fig, (ax_students, ax_subjects) = plt.subplots(
                2,
                1,
                figsize=(11, 9),
                gridspec_kw={"height_ratios": [1.3, 1.0]},
            )
        else:
            fig, ax_students = plt.subplots(figsize=(10, 6))
            ax_subjects = None

        labels = [
            f"{row.student_name}\n({row.student_id})"
            for row in df.itertuples(index=False)
        ]
        x_positions = list(range(len(labels)))
        scores = df["score"].tolist()

        bars = ax_students.bar(
            x_positions,
            scores,
            color="#2563EB",
            edgecolor="#1E3A8A",
            linewidth=0.8,
            zorder=3,
        )
        ax_students.set_xticks(x_positions)
        ax_students.set_xticklabels(labels)
        ax_students.axhline(
            y=overall_average,
            color="#DC2626",
            linestyle="--",
            linewidth=1.8,
            label=f"Overall Average ({overall_average:.2f})",
            zorder=4,
        )

        for bar, score in zip(bars, scores):
            ax_students.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1.2,
                f"{score:.1f}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
                color="#111827",
            )

        ax_students.set_title("Student Test Scores vs. Overall Average", fontsize=13, fontweight="bold", pad=12)
        ax_students.set_xlabel("Student (ID)", fontsize=10)
        ax_students.set_ylabel("Score (0 - 100)", fontsize=10)
        ax_students.set_ylim(0, 110)
        ax_students.grid(axis="y", linestyle=":", alpha=0.7, zorder=0)
        ax_students.tick_params(axis="x", rotation=20, labelsize=9)
        ax_students.legend(loc="upper right")

        if ax_subjects is not None and subject_averages is not None:
            subj_names = list(subject_averages.index)
            subj_vals = list(subject_averages.values)
            subj_bars = ax_subjects.bar(
                subj_names,
                subj_vals,
                color="#059669",
                edgecolor="#065F46",
                linewidth=0.8,
                zorder=3,
            )
            ax_subjects.axhline(
                y=overall_average,
                color="#DC2626",
                linestyle="--",
                linewidth=1.5,
                label=f"Overall Average ({overall_average:.2f})",
                zorder=4,
            )
            for bar, val in zip(subj_bars, subj_vals):
                ax_subjects.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 1.2,
                    f"{val:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                    fontweight="bold",
                    color="#111827",
                )
            ax_subjects.set_title("Average Score by Subject", fontsize=12, fontweight="bold", pad=10)
            ax_subjects.set_xlabel("Subject", fontsize=10)
            ax_subjects.set_ylabel("Average Score", fontsize=10)
            ax_subjects.set_ylim(0, 110)
            ax_subjects.grid(axis="y", linestyle=":", alpha=0.7, zorder=0)
            ax_subjects.legend(loc="upper right")

        fig.tight_layout(pad=2.0)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
    except Exception as exc:
        logger.error("Failed to generate student scores chart: %s", exc)
        raise VisualizationError(f"Chart generation failed: {exc}") from exc
    finally:
        if fig is not None:
            plt.close(fig)

    logger.info("Saved student scores bar chart to %s", output_path)
    return output_path
