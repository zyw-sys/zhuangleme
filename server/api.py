from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Header, Query
from sqlalchemy.orm import Session

from database import (
    Feedback,
    InstallPlan,
    SelectionStat,
    Software,
    SoftwareVersion,
    get_db,
)
from schemas import (
    FeedbackCreate,
    FeedbackOut,
    GeneratePlanRequest,
    HealthOut,
    ParseRequest,
    ParseResponse,
    PlanOut,
    PlanUpdate,
    SoftwareOut,
    StatOut,
    VersionOut,
)
from services import ai as ai_service
from services.versions import resolve_versions
from config import get_settings

router = APIRouter(prefix="/api")


def detect_default_platform() -> str:
    import platform as pf

    s = pf.system().lower()
    if s == "windows":
        return "windows"
    if s == "darwin":
        return "macos"
    return "linux"


def slugify(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "software"


def get_or_create_software(db: Session, parsed: dict) -> Software:
    name = parsed["name"]
    slug = slugify(parsed.get("display_name") or name)
    sw = db.query(Software).filter(Software.name.ilike(name)).first()
    if sw:
        return sw
    sw = db.query(Software).filter(Software.slug == slug).first()
    if sw:
        return sw
    sw = Software(
        name=name,
        slug=slug,
        display_name=parsed.get("display_name") or name,
        category=parsed.get("category") or "tool",
        source_type=parsed.get("source_type") or "other",
        source_id=parsed.get("source_id") or "",
        official_url=parsed.get("official_url") or "",
        is_official_download=bool(parsed.get("is_official_download")),
        description="",
        is_preset=False,
    )
    db.add(sw)
    db.commit()
    db.refresh(sw)
    return sw


def cache_versions(db: Session, software: Software, versions: list[str], platform: str, source: str):
    for i, ver in enumerate(versions):
        exists = (
            db.query(SoftwareVersion)
            .filter(
                SoftwareVersion.software_id == software.id,
                SoftwareVersion.version == ver,
                SoftwareVersion.platform.in_([platform, "all"]),
            )
            .first()
        )
        if exists:
            continue
        db.add(
            SoftwareVersion(
                software_id=software.id,
                version=ver,
                platform=platform,
                is_stable=True,
                is_latest=(i == 0),
                source=source,
            )
        )
    db.commit()


def bump_selection(db: Session, software_name: str, version: str, platform: str):
    stat = (
        db.query(SelectionStat)
        .filter(
            SelectionStat.software_name == software_name,
            SelectionStat.version == version,
            SelectionStat.platform == platform,
        )
        .first()
    )
    if not stat:
        stat = SelectionStat(software_name=software_name, version=version, platform=platform, count=0)
        db.add(stat)
    stat.count += 1
    stat.updated_at = datetime.utcnow()
    db.commit()


def plan_to_out(plan: InstallPlan, software: Software) -> PlanOut:
    return PlanOut(
        id=plan.id,
        software_id=plan.software_id,
        software_name=software.name,
        display_name=software.display_name,
        version=plan.version,
        platform=plan.platform,
        markdown=plan.markdown,
        script_type=plan.script_type,
        script_content=plan.script_content or "",
        official_link=plan.official_link or "",
        valid_count=plan.valid_count,
        invalid_count=plan.invalid_count,
        select_count=plan.select_count,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


@router.get("/health", response_model=HealthOut)
def health():
    s = get_settings()
    return HealthOut(status="ok", ai_configured=bool(s.ai_api_key))


@router.get("/software", response_model=list[SoftwareOut])
def list_software(preset_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(Software)
    if preset_only:
        q = q.filter(Software.is_preset.is_(True))
    return q.order_by(Software.is_preset.desc(), Software.select_count.desc()).all()


@router.get("/software/{software_id}/versions", response_model=list[VersionOut])
async def get_versions(
    software_id: int,
    platform: str = Query("windows"),
    db: Session = Depends(get_db),
):
    software = db.query(Software).filter(Software.id == software_id).first()
    if not software:
        raise HTTPException(404, "软件不存在")

    cached_rows = (
        db.query(SoftwareVersion)
        .filter(
            SoftwareVersion.software_id == software.id,
            SoftwareVersion.platform.in_([platform, "all"]),
        )
        .order_by(SoftwareVersion.is_latest.desc(), SoftwareVersion.id.desc())
        .all()
    )
    cached = [r.version for r in cached_rows]

    versions, source = await resolve_versions(
        source_type=software.source_type,
        source_id=software.source_id,
        name=software.name,
        platform=platform,
        cached=cached or None,
    )
    if not cached and versions:
        cache_versions(db, software, versions, platform, source)

    return [
        VersionOut(version=v, platform=platform, is_stable=True, is_latest=(i == 0), source=source)
        for i, v in enumerate(versions)
    ]


@router.post("/parse", response_model=ParseResponse)
async def parse_query(body: ParseRequest, db: Session = Depends(get_db)):
    platform = detect_default_platform()
    query = body.query.strip()

    # 先尝试本地预置/已有匹配，减少 AI 调用
    local = (
        db.query(Software)
        .filter(
            (Software.name.ilike(f"%{query}%"))
            | (Software.display_name.ilike(f"%{query}%"))
            | (Software.slug.ilike(f"%{slugify(query)}%"))
        )
        .first()
    )

    # 常见中文口语匹配
    aliases = {
        "mysql": "MySQL",
        "node": "Node.js",
        "nodejs": "Node.js",
        "python": "Python",
        "java": "Java",
        "jdk": "Java",
        "git": "Git",
        "maven": "Maven",
        "redis": "Redis",
        "docker": "Docker",
        "golang": "Go",
        "go": "Go",
        "rust": "Rust",
        "vscode": "VS Code",
        "vs code": "VS Code",
        "idea": "IntelliJ IDEA",
    }
    if not local:
        qlow = query.lower()
        for k, v in aliases.items():
            if k in qlow:
                local = db.query(Software).filter(Software.name == v).first()
                break

    if local:
        software = local
        detected = software.name
    else:
        try:
            parsed = await ai_service.parse_software_query(query)
        except ai_service.AIError as e:
            raise HTTPException(502, str(e))
        software = get_or_create_software(db, parsed)
        detected = parsed["name"]

    software.select_count += 1
    db.commit()
    db.refresh(software)

    cached_rows = (
        db.query(SoftwareVersion)
        .filter(
            SoftwareVersion.software_id == software.id,
            SoftwareVersion.platform.in_([platform, "all"]),
        )
        .all()
    )
    cached = [r.version for r in cached_rows]
    versions, source = await resolve_versions(
        source_type=software.source_type,
        source_id=software.source_id,
        name=software.name,
        platform=platform,
        cached=cached or None,
    )
    if not cached and versions and versions != ["latest"]:
        cache_versions(db, software, versions, platform, source)

    version_outs = [
        VersionOut(version=v, platform=platform, is_stable=True, is_latest=(i == 0), source=source)
        for i, v in enumerate(versions)
    ]
    return ParseResponse(
        software=SoftwareOut.model_validate(software),
        detected_name=detected,
        versions=version_outs,
        default_version=version_outs[0].version if version_outs else None,
        default_platform=platform,
        message=f"识别到「{software.display_name}」，今天你装了吗？",
    )


@router.post("/plans/generate", response_model=PlanOut)
async def generate_plan(body: GeneratePlanRequest, db: Session = Depends(get_db)):
    software = db.query(Software).filter(Software.id == body.software_id).first()
    if not software:
        raise HTTPException(404, "软件不存在")

    platform = body.platform.lower()
    if platform not in ("windows", "macos", "linux"):
        raise HTTPException(400, "platform 必须是 windows/macos/linux")

    existing = (
        db.query(InstallPlan)
        .filter(
            InstallPlan.software_id == software.id,
            InstallPlan.version == body.version,
            InstallPlan.platform == platform,
        )
        .first()
    )
    if existing and not body.force:
        existing.select_count += 1
        bump_selection(db, software.name, body.version, platform)
        db.commit()
        db.refresh(existing)
        return plan_to_out(existing, software)

    from services.templates import build_template_plan

    markdown = ""
    try:
        markdown = await ai_service.generate_install_plan(
            display_name=software.display_name,
            name=software.name,
            version=body.version,
            platform=platform,
            is_official_download=software.is_official_download,
            official_url=software.official_url or "",
        )
    except ai_service.AIError:
        markdown = build_template_plan(
            display_name=software.display_name,
            name=software.name,
            version=body.version,
            platform=platform,
            is_official_download=software.is_official_download,
            official_url=software.official_url or "",
        )

    script_type, script_content, official_link = ai_service.extract_script_from_markdown(markdown, platform)
    if software.is_official_download and software.official_url:
        script_type = "link"
        official_link = software.official_url
        if software.official_url not in markdown:
            markdown = f"{markdown}\n\n**官方下载：** {software.official_url}\n"

    if existing and body.force:
        existing.markdown = markdown
        existing.script_type = script_type
        existing.script_content = script_content
        existing.official_link = official_link or existing.official_link
        existing.select_count += 1
        existing.updated_at = datetime.utcnow()
        plan = existing
    else:
        plan = InstallPlan(
            software_id=software.id,
            version=body.version,
            platform=platform,
            markdown=markdown,
            script_type=script_type,
            script_content=script_content,
            official_link=official_link,
            select_count=1,
        )
        db.add(plan)

    bump_selection(db, software.name, body.version, platform)
    db.commit()
    db.refresh(plan)
    return plan_to_out(plan, software)


@router.get("/plans", response_model=list[PlanOut])
def list_plans(db: Session = Depends(get_db)):
    plans = db.query(InstallPlan).order_by(InstallPlan.updated_at.desc()).all()
    out = []
    for p in plans:
        sw = db.query(Software).filter(Software.id == p.software_id).first()
        if sw:
            out.append(plan_to_out(p, sw))
    return out


@router.get("/plans/{plan_id}", response_model=PlanOut)
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.query(InstallPlan).filter(InstallPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(404, "方案不存在")
    sw = db.query(Software).filter(Software.id == plan.software_id).first()
    return plan_to_out(plan, sw)


@router.post("/plans/{plan_id}/feedback", response_model=FeedbackOut)
def submit_feedback(plan_id: int, body: FeedbackCreate, db: Session = Depends(get_db)):
    plan = db.query(InstallPlan).filter(InstallPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(404, "方案不存在")
    if body.rating not in ("valid", "invalid"):
        raise HTTPException(400, "rating 必须是 valid 或 invalid")

    fb = Feedback(
        plan_id=plan.id,
        rating=body.rating,
        comment=body.comment or "",
        platform=body.platform or plan.platform,
    )
    if body.rating == "valid":
        plan.valid_count += 1
    else:
        plan.invalid_count += 1
    db.add(fb)
    db.commit()
    db.refresh(fb)
    sw = db.query(Software).filter(Software.id == plan.software_id).first()
    return FeedbackOut(
        id=fb.id,
        plan_id=fb.plan_id,
        rating=fb.rating,
        comment=fb.comment,
        platform=fb.platform,
        handled=fb.handled,
        created_at=fb.created_at,
        software_name=sw.name if sw else "",
        version=plan.version,
        plan_platform=plan.platform,
    )


def require_admin(authorization: Optional[str] = Header(None)):
    settings = get_settings()
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "未登录")
    token = authorization[7:]
    if token != settings.admin_password:
        raise HTTPException(401, "密码错误")
    return True


@router.post("/admin/login")
def admin_login(body: dict):
    password = (body or {}).get("password", "")
    settings = get_settings()
    if password != settings.admin_password:
        raise HTTPException(401, "密码错误，今天你…装不了后台")
    return {"token": settings.admin_password, "message": "欢迎回来，管理员！今天你装了吗？"}


@router.put("/admin/plans/{plan_id}", response_model=PlanOut)
def admin_update_plan(
    plan_id: int,
    body: PlanUpdate,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    plan = db.query(InstallPlan).filter(InstallPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(404, "方案不存在")
    plan.markdown = body.markdown
    if body.script_content is not None:
        plan.script_content = body.script_content
    if body.official_link is not None:
        plan.official_link = body.official_link
    if body.script_type is not None:
        plan.script_type = body.script_type
    # re-extract script if only markdown updated
    if body.script_content is None:
        st, sc, link = ai_service.extract_script_from_markdown(body.markdown, plan.platform)
        plan.script_type = body.script_type or st
        plan.script_content = sc
        if link:
            plan.official_link = link
    plan.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(plan)
    sw = db.query(Software).filter(Software.id == plan.software_id).first()
    return plan_to_out(plan, sw)


@router.delete("/admin/plans/{plan_id}")
def admin_delete_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    plan = db.query(InstallPlan).filter(InstallPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(404, "方案不存在")
    db.delete(plan)
    db.commit()
    return {"ok": True}


@router.post("/admin/plans/{plan_id}/regenerate", response_model=PlanOut)
async def admin_regenerate_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    plan = db.query(InstallPlan).filter(InstallPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(404, "方案不存在")
    sw = db.query(Software).filter(Software.id == plan.software_id).first()
    from services.templates import build_template_plan

    try:
        markdown = await ai_service.generate_install_plan(
            display_name=sw.display_name,
            name=sw.name,
            version=plan.version,
            platform=plan.platform,
            is_official_download=sw.is_official_download,
            official_url=sw.official_url or "",
        )
    except ai_service.AIError:
        markdown = build_template_plan(
            display_name=sw.display_name,
            name=sw.name,
            version=plan.version,
            platform=plan.platform,
            is_official_download=sw.is_official_download,
            official_url=sw.official_url or "",
        )
    st, sc, link = ai_service.extract_script_from_markdown(markdown, plan.platform)
    plan.markdown = markdown
    plan.script_type = st
    plan.script_content = sc
    if link:
        plan.official_link = link
    plan.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(plan)
    return plan_to_out(plan, sw)


@router.get("/admin/feedbacks", response_model=list[FeedbackOut])
def admin_list_feedbacks(db: Session = Depends(get_db), _: bool = Depends(require_admin)):
    rows = db.query(Feedback).order_by(Feedback.created_at.desc()).all()
    out = []
    for fb in rows:
        plan = db.query(InstallPlan).filter(InstallPlan.id == fb.plan_id).first()
        sw = db.query(Software).filter(Software.id == plan.software_id).first() if plan else None
        out.append(
            FeedbackOut(
                id=fb.id,
                plan_id=fb.plan_id,
                rating=fb.rating,
                comment=fb.comment,
                platform=fb.platform,
                handled=fb.handled,
                created_at=fb.created_at,
                software_name=sw.name if sw else "",
                version=plan.version if plan else "",
                plan_platform=plan.platform if plan else "",
            )
        )
    return out


@router.patch("/admin/feedbacks/{feedback_id}/handled")
def admin_handle_feedback(
    feedback_id: int,
    db: Session = Depends(get_db),
    _: bool = Depends(require_admin),
):
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(404, "反馈不存在")
    fb.handled = True
    db.commit()
    return {"ok": True}


@router.get("/admin/stats", response_model=list[StatOut])
def admin_stats(db: Session = Depends(get_db), _: bool = Depends(require_admin)):
    rows = db.query(SelectionStat).order_by(SelectionStat.count.desc()).all()
    return [StatOut(software_name=r.software_name, version=r.version, platform=r.platform, count=r.count) for r in rows]
