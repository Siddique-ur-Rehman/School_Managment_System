"""The only place that knows where school data lives."""
import os
import sys
from dataclasses import dataclass
from pathlib import Path


def data_root() -> Path:
    override = os.environ.get("SCHOOL_DATA_DIR")
    if override:
        return Path(override)
    base = Path(os.environ.get("PROGRAMDATA", Path.home()))
    # The packaged .exe uses real data; running from source uses a separate Dev folder.
    name = "School_Management_System" if getattr(sys, "frozen", False) else "SchoolManagement-Dev"
    return base / name


@dataclass(frozen=True)
class AppPaths:
    root: Path

    @property
    def database_file(self) -> Path:
        return self.root / "database" / "school.db"

    @property
    def log_file(self) -> Path:
        return self.root / "logs" / "application.log"

    def ensure(self) -> None:
        """Create missing folders. Never deletes or overwrites anything."""
        for folder in (
            "database", "uploads/students", "uploads/school",
            "documents/admission_forms", "documents/receipts",
            "documents/reports", "backups", "logs",
        ):
            (self.root / folder).mkdir(parents=True, exist_ok=True)


def get_paths() -> AppPaths:
    return AppPaths(data_root())