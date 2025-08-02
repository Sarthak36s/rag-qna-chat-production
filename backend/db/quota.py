from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from db.quotaModel import ChallengeQuota


def get_useage_quota(db: Session, user_id: str):
    return (db.query(ChallengeQuota)
            .filter(ChallengeQuota.user_id == user_id)
            .first())


def create_useage_quota(db: Session, user_id: str):
    db_quota = ChallengeQuota(user_id=user_id)
    db.add(db_quota)
    db.commit()
    db.refresh(db_quota)
    return db_quota


def reset_quota_if_needed(db: Session, quota: ChallengeQuota):
    now = datetime.now()
    if now - quota.last_reset_date > timedelta(hours=24):
        quota.quota_remaining = 10
        quota.last_reset_date = now
        db.commit()
        db.refresh(quota)
    return quota



