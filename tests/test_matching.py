from app.ml.skill_extractor import SkillExtractor
from app.services.matching_service import MatchingService
from app.models.job import Job


def test_skill_extraction():
    skills = SkillExtractor().extract(
        "Experienced Python and PostgreSQL developer using Docker."
    )
    assert "python" in skills
    assert "postgresql" in skills
    assert "docker" in skills


def test_match_score_is_explainable():
    job = Job(
        source_id=1,
        company_id=1,
        external_id="job-1",
        title="Python Developer",
        location="Remote",
        employment_type="Full-time",
        description="Build Python APIs using PostgreSQL and Docker.",
        url="https://example.com/job",
    )
    score, explanation = MatchingService().score(
        "Python developer with PostgreSQL and Docker experience",
        None,
        None,
        job,
    )
    assert 0 <= score <= 100
    assert "matched_skills" in explanation
    assert "missing_skills" in explanation