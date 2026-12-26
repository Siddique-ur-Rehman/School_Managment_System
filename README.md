# School Management System

Offline Windows desktop app. Design: [docs/DESIGN.md](docs/DESIGN.md)

## Setup (uv)

    uv venv --python 3.12
    uv pip install -r requirements.txt
    uv run python -m pytest
    uv run python main.py

Running from source uses `C:\ProgramData\SchoolManagement-Dev`, so test data never
mixes with real school data. No backups exist yet: do not enter real records.

## Progress
- [x] Day 1: folders, logging, SQLite connection, tests