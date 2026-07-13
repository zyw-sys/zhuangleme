from __future__ import annotations

from database import SessionLocal, Software


PRESET_SOFTWARE = [
    {
        "name": "MySQL",
        "slug": "mysql",
        "display_name": "MySQL",
        "category": "database",
        "source_type": "other",
        "source_id": "mysql",
        "official_url": "https://dev.mysql.com/downloads/mysql/",
        "is_official_download": False,
        "description": "开源关系型数据库",
    },
    {
        "name": "Node.js",
        "slug": "nodejs",
        "display_name": "Node.js",
        "category": "runtime",
        "source_type": "github",
        "source_id": "nodejs/node",
        "official_url": "https://nodejs.org/",
        "is_official_download": False,
        "description": "JavaScript 运行时",
    },
    {
        "name": "Python",
        "slug": "python",
        "display_name": "Python",
        "category": "runtime",
        "source_type": "github",
        "source_id": "python/cpython",
        "official_url": "https://www.python.org/downloads/",
        "is_official_download": False,
        "description": "Python 解释器",
    },
    {
        "name": "Java",
        "slug": "java-jdk",
        "display_name": "Java (JDK)",
        "category": "runtime",
        "source_type": "other",
        "source_id": "openjdk",
        "official_url": "https://adoptium.net/",
        "is_official_download": False,
        "description": "Java 开发工具包",
    },
    {
        "name": "Git",
        "slug": "git",
        "display_name": "Git",
        "category": "tool",
        "source_type": "github",
        "source_id": "git/git",
        "official_url": "https://git-scm.com/downloads",
        "is_official_download": False,
        "description": "版本控制",
    },
    {
        "name": "Maven",
        "slug": "maven",
        "display_name": "Maven",
        "category": "tool",
        "source_type": "maven",
        "source_id": "org.apache.maven:apache-maven",
        "official_url": "https://maven.apache.org/download.cgi",
        "is_official_download": False,
        "description": "Java 构建工具",
    },
    {
        "name": "Redis",
        "slug": "redis",
        "display_name": "Redis",
        "category": "database",
        "source_type": "github",
        "source_id": "redis/redis",
        "official_url": "https://redis.io/download/",
        "is_official_download": False,
        "description": "内存数据库",
    },
    {
        "name": "Docker",
        "slug": "docker",
        "display_name": "Docker",
        "category": "tool",
        "source_type": "other",
        "source_id": "docker",
        "official_url": "https://docs.docker.com/get-docker/",
        "is_official_download": False,
        "description": "容器引擎",
    },
    {
        "name": "Go",
        "slug": "go",
        "display_name": "Go",
        "category": "runtime",
        "source_type": "github",
        "source_id": "golang/go",
        "official_url": "https://go.dev/dl/",
        "is_official_download": False,
        "description": "Go 语言工具链",
    },
    {
        "name": "Rust",
        "slug": "rust",
        "display_name": "Rust",
        "category": "runtime",
        "source_type": "github",
        "source_id": "rust-lang/rust",
        "official_url": "https://www.rust-lang.org/tools/install",
        "is_official_download": False,
        "description": "Rust 工具链",
    },
    {
        "name": "VS Code",
        "slug": "vscode",
        "display_name": "VS Code",
        "category": "editor",
        "source_type": "official",
        "source_id": "microsoft/vscode",
        "official_url": "https://code.visualstudio.com/Download",
        "is_official_download": True,
        "description": "代码编辑器",
    },
    {
        "name": "IntelliJ IDEA",
        "slug": "idea",
        "display_name": "IntelliJ IDEA",
        "category": "editor",
        "source_type": "official",
        "source_id": "idea",
        "official_url": "https://www.jetbrains.com/idea/download/",
        "is_official_download": True,
        "description": "Java IDE",
    },
]


def seed_preset_software() -> int:
    db = SessionLocal()
    created = 0
    try:
        for item in PRESET_SOFTWARE:
            exists = db.query(Software).filter(Software.slug == item["slug"]).first()
            if exists:
                continue
            db.add(Software(**item, is_preset=True))
            created += 1
        db.commit()
    finally:
        db.close()
    return created
