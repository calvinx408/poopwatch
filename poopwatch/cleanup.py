"""Delete old walk-by events so the evidence folder doesn't fill up.

A walk-by is a dog the gate saw without a squat (the "Walk-bys" filter). Those
events are kept for a while so you can review them, then removed along with
their clip, frames, and thumbnail. Other events are never touched here.

The retention period is the "Delete walk-bys after" setting (default 21 days).
The dashboard has a button for this. From the command line:
    python -m poopwatch cleanup            delete walk-bys past the retention period
    python -m poopwatch cleanup --dry-run  only count them
"""
from __future__ import annotations

import logging
import time

from .config import config

log = logging.getLogger(__name__)


def run_once(store, days: int | None = None, dry_run: bool = False) -> int:
    """Delete (or count, with dry_run) walk-bys older than `days`.

    Uses the configured retention period when `days` is not given. Returns the count.
    """
    days = config.walkby_retention_days if days is None else days
    cutoff = time.time() - days * 86400
    ids = store.walkby_ids_before(cutoff)
    if dry_run:
        return len(ids)
    deleted = 0
    for event_id in ids:
        if store.delete_event(event_id):
            deleted += 1
    log.info("cleanup: deleted %d walk-by event(s) older than %d days", deleted, days)
    return deleted
