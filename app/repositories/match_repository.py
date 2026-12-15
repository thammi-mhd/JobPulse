from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.match import Match


class MatchRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert(self, user_id: int, job_id: int, score: float, explanation: dict) -> Match:
        match = self.db.execute(
            select(Match).where(
                Match.user_id == user_id,
                Match.job_id == job_id,
            )
        ).scalar_one_or_none()
        if match is None:
            match = Match(
                user_id=user_id,
                job_id=job_id,
                score=score,
                explanation=explanation,
            )
            self.db.add(match)
        else:
            match.score = score
            match.explanation = explanation
        self.db.commit()
        self.db.refresh(match)
        return match

    def list_for_user(self, user_id: int, limit: int, offset: int) -> tuple[list[Match], int]:
        statement = select(Match).where(Match.user_id == user_id)
        total = len(self.db.execute(statement).scalars().all())
        matches = self.db.execute(
            statement.order_by(Match.score.desc(), Match.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).scalars().all()
        return list(matches), total