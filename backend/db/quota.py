from sqlalchemy.orm import Session
from datetime import datetime, timedelta,timezone
from db.quotaModel import ChallengeQuota

def get_useage_quota(db: Session, user_id: str):
    '''Get usage quota for a user'''
    try:
        result = (db.query(ChallengeQuota)
                  .filter(ChallengeQuota.user_id == user_id)
                  .first())
        print(f"Database query result for user {user_id}: {result}")
        return result
    except Exception as e:
        print(f"Error in get_useage_quota: {str(e)}")
        raise

def create_useage_quota(db: Session, user_id: str):
    '''Create new usage quota for a user'''
    try:
        print(f"Creating quota for user: {user_id}")

        # Check if quota already exists
        existing_quota = get_useage_quota(db, user_id)
        if existing_quota:
            print(f"Quota already exists for user {user_id}")
            return existing_quota

        db_quota = ChallengeQuota(
            user_id=user_id,
            quota_remaining=10,
            last_reset_date = datetime.now(timezone.utc)
        )

        db.add(db_quota)
        db.commit()
        db.refresh(db_quota)

        print(f"Successfully created quota: {db_quota}")
        return db_quota

    except Exception as e:
        print(f"Error in create_useage_quota: {str(e)}")
        db.rollback()  # Rollback on error
        raise

def reset_quota_if_needed(db: Session, quota: ChallengeQuota):
    now = datetime.now(timezone.utc)  # FIX: Use UTC-aware timestamp
    if now - quota.last_reset_date > timedelta(hours=24):
        quota.quota_remaining = 10
        quota.last_reset_date = now  # Consistent UTC
        db.commit()
        db.refresh(quota)
    return quota
