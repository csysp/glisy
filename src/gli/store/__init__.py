"""Append-only SQLite vintage store (brief phase 3; D-06, D-08, D-29).

``db`` opens the store and guards it, ``writer`` holds every write path, ``snapshot`` rebuilds the
exact input set behind any print. ``schema.sql`` is the system of record layout.
"""
