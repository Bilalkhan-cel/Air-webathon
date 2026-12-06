"""DB-backed fixed-window rate limiter (works on serverless, where memory isn't shared)."""
from datetime import timedelta

from .extensions import db
from .models import RateEvent, utcnow


def limited(bucket, max_events, window_seconds):
    """Record one event in `bucket`; return True if the limit is now exceeded."""
    now = utcnow()
    since = now - timedelta(seconds=window_seconds)
    RateEvent.query.filter(RateEvent.bucket == bucket, RateEvent.ts < since).delete()
    count = RateEvent.query.filter(RateEvent.bucket == bucket, RateEvent.ts >= since).count()
    if count >= max_events:
        db.session.commit()
        return True
    db.session.add(RateEvent(bucket=bucket[:80], ts=now))
    db.session.commit()
    return False
