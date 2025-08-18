from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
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

        # Store UTC timestamp as ISO string
        utc_timestamp = datetime.now(timezone.utc).isoformat()
        db_quota = ChallengeQuota(
            user_id=user_id,
            quota_remaining=10,
            last_reset_date=utc_timestamp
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


def save_quota_reset_time(db: Session, user_id: str, reset_time: str):
    '''Save quota reset time for a user

    Args:
        db: Database session
        user_id: User identifier
        reset_time: ISO format timestamp string (timezone-aware)
                   Example: "2024-01-15T10:30:00.000Z" or "2024-01-15T10:30:00+00:00"
    '''
    try:
        print(f"Saving reset time for user: {user_id}")

        # Get or create quota record
        quota = get_useage_quota(db, user_id)
        if not quota:
            quota = create_useage_quota(db, user_id)

        # Update the reset time
        quota.quota_reset_time = reset_time
        db.commit()
        db.refresh(quota)

        print(f"Successfully saved reset time: {reset_time}")
        return quota

    except Exception as e:
        print(f"Error in save_quota_reset_time: {str(e)}")
        db.rollback()
        raise


def get_quota_reset_time(db: Session, user_id: str):
    '''Get quota reset time for a user'''
    try:
        quota = get_useage_quota(db, user_id)
        if not quota:
            return None

        return quota.quota_reset_time

    except Exception as e:
        print(f"Error in get_quota_reset_time: {str(e)}")
        return None


def reset_quota_if_needed(db: Session, quota: ChallengeQuota):
    now = datetime.now(timezone.utc)

    # Parse stored timestamp back to datetime
    try:
        # Handle both string and datetime formats for backward compatibility
        if isinstance(quota.last_reset_date, str):
            last_reset = datetime.fromisoformat(quota.last_reset_date)
        else:
            last_reset = quota.last_reset_date

        # If naive, assume it's UTC
        if last_reset.tzinfo is None:
            last_reset = last_reset.replace(tzinfo=timezone.utc)

        if (now - last_reset) > timedelta(hours=24):
            quota.quota_remaining = 10
            quota.last_reset_date = now.isoformat()  # Store as ISO string
            db.commit()
            db.refresh(quota)

    except (ValueError, TypeError) as e:
        print(f"Error parsing last_reset_date: {e}")
        # If parsing fails, reset the date
        quota.last_reset_date = now.isoformat()
        db.commit()
        db.refresh(quota)

    return quota
