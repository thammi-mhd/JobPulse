from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.company_monitor import CompanyMonitor
from app.models.job_source import JobSource
from app.models.preference import Preference
from app.models.profile import Profile


class ProfileRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_profile(self, user_id: int) -> Profile | None:
        return self.db.execute(
            select(Profile).where(Profile.user_id == user_id)
        ).scalar_one_or_none()

    def upsert_profile(self, user_id: int, data: dict) -> Profile:
        profile = self.get_profile(user_id)
        if profile is None:
            profile = Profile(user_id=user_id)
            self.db.add(profile)
        for key, value in data.items():
            setattr(profile, key, value)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def get_preferences(self, user_id: int) -> Preference | None:
        return self.db.execute(
            select(Preference).where(Preference.user_id == user_id)
        ).scalar_one_or_none()

    def upsert_preferences(
        self,
        user_id: int,
        data: dict,
        company_monitors: list[dict] | None = None,
    ) -> Preference:
        try:
            preference = self.get_preferences(user_id)
            if preference is None:
                preference = Preference(user_id=user_id)
                self.db.add(preference)
            for key, value in data.items():
                setattr(preference, key, value)

            if company_monitors is not None:
                preference.onboarding_completed = True
                existing_monitors = self.db.execute(
                    select(CompanyMonitor).where(CompanyMonitor.user_id == user_id)
                ).scalars().all()
                for monitor in existing_monitors:
                    monitor.is_active = False

                for selection in company_monitors:
                    if not selection["is_active"]:
                        continue
                    company_name = selection["company_name"].strip()
                    company = self.db.execute(
                        select(Company)
                        .where(func.lower(Company.name) == company_name.casefold())
                        .order_by(Company.id)
                        .limit(1)
                    ).scalar_one_or_none()
                    website = selection.get("company_website")
                    if company is None:
                        company = Company(
                            name=company_name,
                            website=str(website) if website else None,
                        )
                        self.db.add(company)
                        self.db.flush()
                    elif company.website is None and website:
                        company.website = str(website)

                    monitor = self.db.execute(
                        select(CompanyMonitor).where(
                            CompanyMonitor.user_id == user_id,
                            CompanyMonitor.company_id == company.id,
                        )
                    ).scalar_one_or_none()
                    if monitor is None:
                        monitor = CompanyMonitor(
                            user_id=user_id,
                            company_id=company.id,
                        )
                        self.db.add(monitor)
                    else:
                        monitor.is_active = True

            self.db.commit()
            self.db.refresh(preference)
            return preference
        except Exception:
            self.db.rollback()
            raise

    def get_company_monitors(
        self,
        user_id: int,
    ) -> list[tuple[CompanyMonitor, Company, bool]]:
        has_active_source = exists(
            select(JobSource.id).where(
                JobSource.company_id == CompanyMonitor.company_id,
                JobSource.is_active.is_(True),
            )
        )
        rows = self.db.execute(
            select(CompanyMonitor, Company, has_active_source)
            .join(Company, Company.id == CompanyMonitor.company_id)
            .where(CompanyMonitor.user_id == user_id)
            .order_by(Company.name)
        ).all()
        return [
            (monitor, company, bool(monitorable))
            for monitor, company, monitorable in rows
        ]
