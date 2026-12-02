"""House style for charts so every story looks alike."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HIGHLIGHT = "#d1495b"
ACCENT = "#00798c"
MUTED = "#b8b8b8"


def apply() -> None:
    plt.rcParams.update(
        {
            "figure.figsize": (9, 5.5),
            "figure.dpi": 110,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlesize": 14,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.grid": True,
            "grid.alpha": 0.3,
            "font.size": 10,
        }
    )


def save(fig, path: Path, source: str) -> Path:
    """Add a source line at the bottom and write the chart as PNG."""
    fig.text(0.01, 0.01, f"Source: {source}", fontsize=8, color="#666666", ha="left")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
