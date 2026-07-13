from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from config import get_settings

settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Software(Base):
    __tablename__ = "software"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    display_name = Column(String(120), nullable=False)
    category = Column(String(60), default="tool")  # npm/pypi/github/maven/official/other
    source_type = Column(String(40), default="other")
    source_id = Column(String(200), default="")  # e.g. package name / repo
    official_url = Column(String(500), default="")
    is_official_download = Column(Boolean, default=False)
    description = Column(String(300), default="")
    is_preset = Column(Boolean, default=False)
    select_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    versions = relationship("SoftwareVersion", back_populates="software", cascade="all, delete-orphan")
    plans = relationship("InstallPlan", back_populates="software", cascade="all, delete-orphan")


class SoftwareVersion(Base):
    __tablename__ = "software_versions"
    __table_args__ = (UniqueConstraint("software_id", "version", "platform", name="uq_ver_plat"),)

    id = Column(Integer, primary_key=True, index=True)
    software_id = Column(Integer, ForeignKey("software.id"), nullable=False)
    version = Column(String(80), nullable=False)
    platform = Column(String(20), nullable=False)  # windows/macos/linux/all
    is_stable = Column(Boolean, default=True)
    is_latest = Column(Boolean, default=False)
    source = Column(String(40), default="cache")  # cache/npm/pypi/github/maven/ai
    select_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    software = relationship("Software", back_populates="versions")


class InstallPlan(Base):
    __tablename__ = "install_plans"
    __table_args__ = (
        UniqueConstraint("software_id", "version", "platform", name="uq_plan"),
    )

    id = Column(Integer, primary_key=True, index=True)
    software_id = Column(Integer, ForeignKey("software.id"), nullable=False)
    version = Column(String(80), nullable=False)
    platform = Column(String(20), nullable=False)
    markdown = Column(Text, nullable=False)
    script_type = Column(String(20), default="powershell")  # powershell/bash/link
    script_content = Column(Text, default="")
    official_link = Column(String(500), default="")
    valid_count = Column(Integer, default=0)
    invalid_count = Column(Integer, default=0)
    select_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    software = relationship("Software", back_populates="plans")
    feedbacks = relationship("Feedback", back_populates="plan", cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("install_plans.id"), nullable=False)
    rating = Column(String(20), nullable=False)  # valid / invalid
    comment = Column(Text, default="")
    platform = Column(String(20), default="")
    handled = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    plan = relationship("InstallPlan", back_populates="feedbacks")


class SelectionStat(Base):
    __tablename__ = "selection_stats"
    __table_args__ = (
        UniqueConstraint("software_name", "version", "platform", name="uq_stat"),
    )

    id = Column(Integer, primary_key=True, index=True)
    software_name = Column(String(120), nullable=False)
    version = Column(String(80), nullable=False)
    platform = Column(String(20), nullable=False)
    count = Column(Integer, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
