from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.skill_extractor import SkillExtractor
from app.ml.text_cleaner import clean_text
from app.models.job import Job
from app.models.profile import Profile
from app.models.preference import Preference


class MatchingService:
    def __init__(self):
        self.skill_extractor = SkillExtractor()

    def score(
        self,
        resume_text: str,
        profile: Profile | None,
        preference: Preference | None,
        job: Job,
    ) -> tuple[float, dict]:
        candidate_text = clean_text(
            " ".join(filter(None, [
                resume_text,
                profile.headline if profile else None,
                profile.summary if profile else None,
            ]))
        )
        job_text = clean_text(f"{job.title} {job.description}")
        similarity = 0.0
        if candidate_text and job_text:
            matrix = TfidfVectorizer(stop_words="english").fit_transform(
                [candidate_text, job_text]
            )
            similarity = float(cosine_similarity(matrix[0], matrix[1])[0][0])

        candidate_skills = set(self.skill_extractor.extract(candidate_text))
        if preference:
            candidate_skills.update(
                skill.strip().casefold()
                for skill in preference.skills
                if skill.strip()
            )
        job_skills = set(self.skill_extractor.extract(job_text))
        matched_skills = sorted(candidate_skills & job_skills)
        missing_skills = sorted(job_skills - candidate_skills)

        skill_ratio = (
            len(matched_skills) / len(job_skills)
            if job_skills
            else 1.0
        )
        preference_bonus = 0.0
        if preference:
            if preference.remote_only and job.location and "remote" in job.location.lower():
                preference_bonus += 10.0
            if preference.desired_roles:
                if any(role.lower() in job.title.lower() for role in preference.desired_roles):
                    preference_bonus += 10.0
            if preference.locations and job.location:
                if any(location.lower() in job.location.lower() for location in preference.locations):
                    preference_bonus += 5.0

        score = round(
            min(
                100.0,
                45.0 * skill_ratio
                + 35.0 * similarity
                + preference_bonus
                + 10.0,
            ),
            2,
        )
        explanation = {
            "model": "tfidf_cosine_with_skill_overlap",
            "skill_match_ratio": round(skill_ratio, 4),
            "text_similarity": round(similarity, 4),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "preference_bonus": preference_bonus,
        }
        return score, explanation

    def generate_for_user(
        self,
        db,
        user_id: int,
        resume_text: str,
        limit: int = 50,
    ) -> list:
        from sqlalchemy import select
        from app.models.job import Job
        from app.models.profile import Profile
        from app.models.preference import Preference
        from app.repositories.match_repository import MatchRepository

        profile = db.execute(
            select(Profile).where(Profile.user_id == user_id)
        ).scalar_one_or_none()
        preference = db.execute(
            select(Preference).where(Preference.user_id == user_id)
        ).scalar_one_or_none()
        jobs = db.execute(
            select(Job).order_by(Job.posted_at.desc().nullslast(), Job.id.desc())
            .limit(limit)
        ).scalars().all()
        match_repository = MatchRepository(db)
        results = []
        for job in jobs:
            score, explanation = self.score(
                resume_text,
                profile,
                preference,
                job,
            )
            results.append(
                match_repository.upsert(
                    user_id,
                    job.id,
                    score,
                    explanation,
                )
            )
        return results