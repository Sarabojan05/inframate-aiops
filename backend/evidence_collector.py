from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEMO_LOG_DIR = BASE_DIR / "demo-logs"

DEFAULT_THRESHOLD_MB = 50


def collect_disk_evidence(threshold_mb=DEFAULT_THRESHOLD_MB):

    DEMO_LOG_DIR.mkdir(parents=True, exist_ok=True)

    total_size = 0
    files = []

    for file_path in DEMO_LOG_DIR.rglob("*"):

        if not file_path.is_file():
            continue

        if file_path.name == ".gitkeep":
            continue

        try:
            size = file_path.stat().st_size
            total_size += size

            files.append({
                "filename": str(
                    file_path.relative_to(DEMO_LOG_DIR)
                ),
                "size_mb": round(
                    size / (1024 * 1024), 3
                ),
            })

        except OSError:
            continue

    total_size_mb = round(
        total_size / (1024 * 1024), 3
    )

    largest_files = sorted(
        files,
        key=lambda item: item["size_mb"],
        reverse=True,
    )[:5]

    return {
        "folder": str(DEMO_LOG_DIR),
        "total_size_mb": total_size_mb,
        "threshold_mb": threshold_mb,
        "file_count": len(files),
        "threshold_exceeded": total_size > threshold_mb * 1024 * 1024,
        "largest_files": largest_files,
        "evidence_status": "collected",
    }
