"""
Database initialization and session management
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from config.settings import settings
from backend.models import Base


# Create database engine
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.APP_DEBUG
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully")


def get_db_session() -> Session:
    """Get a database session"""
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        db.close()
        raise e


@contextmanager
def get_db():
    """Context manager for database sessions"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_initial_data(db: Session):
    """Seed initial data into the database"""
    from backend.models import Category, User, SystemSetting, CrawlSource
    from passlib.hash import bcrypt
    import json
    
    # Check if categories already exist
    if db.query(Category).count() == 0:
        categories = [
            Category(name="News", slug="news", description="Latest technology news", icon="fa-newspaper", color="#00E5FF"),
            Category(name="Cybersecurity", slug="cybersecurity", description="Cybersecurity intelligence and analysis", icon="fa-shield-halved", color="#7A5FFF"),
            Category(name="Threat Intelligence", slug="threat-intelligence", description="Threat analysis and malware research", icon="fa-bug", color="#FF4444"),
            Category(name="Technology", slug="technology", description="Technology insights and innovations", icon="fa-microchip", color="#00E5FF"),
            Category(name="Science", slug="science", description="Scientific research and discoveries", icon="fa-flask", color="#FFD700"),
            Category(name="Electronics", slug="electronics", description="Electronics projects and reviews", icon="fa-plug", color="#00FF88"),
            Category(name="Tutorials", slug="tutorials", description="Technical tutorials and guides", icon="fa-book", color="#FF6B6B"),
            Category(name="Research", slug="research", description="Research papers and analysis", icon="fa-search", color="#9D4EDD"),
        ]
        db.add_all(categories)
        db.commit()
        print("Initial categories seeded")
    
    # Check if admin user exists
    if db.query(User).filter_by(email=settings.ADMIN_EMAIL).count() == 0:
        admin_user = User(
            email=settings.ADMIN_EMAIL,
            username="admin",
            password_hash=bcrypt.hash("ChangeMe123!"),  # Change on first login
            role="admin",
            is_active=True
        )
        db.add(admin_user)
        db.commit()
        print("Admin user created (default password: ChangeMe123!)")
    
    # Check if system settings exist
    if db.query(SystemSetting).count() == 0:
        system_settings = [
            SystemSetting(key="site_title", value="SentinelReign", value_type="string", description="Site title", is_public=True),
            SystemSetting(key="site_description", value="AI-driven technology intelligence platform", value_type="string", description="Site description", is_public=True),
            SystemSetting(key="site_keywords", value="cybersecurity, technology, AI, research, tutorials", value_type="string", description="Site keywords", is_public=True),
            SystemSetting(key="crawler_enabled", value="true", value_type="bool", description="Enable web crawler"),
            SystemSetting(key="ai_generation_enabled", value="true", value_type="bool", description="Enable AI content generation"),
            SystemSetting(key="auto_publish", value="false", value_type="bool", description="Auto-publish AI generated content"),
            SystemSetting(key="content_verification_required", value="true", value_type="bool", description="Require verification before publishing"),
        ]
        db.add_all(system_settings)
        db.commit()
        print("System settings seeded")
    
    # Check if crawl sources exist
    if db.query(CrawlSource).count() == 0:
        crawl_sources = [
            CrawlSource(name="Krebs on Security", url="https://krebsonsecurity.com/feed/", source_type="rss", category_id=2, priority=10),
            CrawlSource(name="Bleeping Computer", url="https://www.bleepingcomputer.com/feed/", source_type="rss", category_id=2, priority=9),
            CrawlSource(name="Threatpost", url="https://threatpost.com/feed/", source_type="rss", category_id=2, priority=8),
            CrawlSource(name="The Hacker News", url="https://feeds.feedburner.com/TheHackersNews", source_type="rss", category_id=2, priority=9),
            CrawlSource(name="Ars Technica", url="https://feeds.arstechnica.com/arstechnica/index", source_type="rss", category_id=4, priority=7),
            CrawlSource(name="Wired", url="https://www.wired.com/feed/rss", source_type="rss", category_id=4, priority=7),
        ]
        db.add_all(crawl_sources)
        db.commit()
        print("Crawl sources seeded")


if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    
    print("Seeding initial data...")
    with get_db() as db:
        seed_initial_data(db)
    
    print("Database initialization complete!")
