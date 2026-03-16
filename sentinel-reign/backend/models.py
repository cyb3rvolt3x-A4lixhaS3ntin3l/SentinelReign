"""
Database Models for SentinelReign
Defines all database tables and relationships
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, Table, Index
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


# Association table for many-to-many relationships
article_tags = Table(
    'article_tags',
    Base.metadata,
    Column('article_id', Integer, ForeignKey('articles.id'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id'), primary_key=True)
)

tutorial_cluster_articles = Table(
    'tutorial_cluster_articles',
    Base.metadata,
    Column('cluster_id', Integer, ForeignKey('tutorial_clusters.id'), primary_key=True),
    Column('article_id', Integer, ForeignKey('articles.id'), primary_key=True)
)

knowledge_graph_edges = Table(
    'knowledge_graph_edges',
    Base.metadata,
    Column('source_topic_id', Integer, ForeignKey('knowledge_topics.id'), primary_key=True),
    Column('target_topic_id', Integer, ForeignKey('knowledge_topics.id'), primary_key=True),
    Column('relationship_type', String(50))
)


class User(Base):
    """User accounts for admin panel"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default='admin')  # admin, editor, viewer
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime)
    login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relationships
    articles = relationship("Article", back_populates="author")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"


class Category(Base):
    """Content categories"""
    __tablename__ = 'categories'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text)
    parent_id = Column(Integer, ForeignKey('categories.id'), nullable=True)
    icon = Column(String(50))  # FontAwesome icon class
    color = Column(String(7))  # Hex color
    display_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationships
    parent = relationship("Category", remote_side=[id], backref="children")
    articles = relationship("Article", back_populates="category")
    
    def __repr__(self):
        return f"<Category(id={self.id}, name={self.name})>"


class Tag(Base):
    """Tags for articles"""
    __tablename__ = 'tags'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)
    slug = Column(String(50), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationships
    articles = relationship("Article", secondary=article_tags, back_populates="tags")
    
    def __repr__(self):
        return f"<Tag(id={self.id}, name={self.name})>"


class Article(Base):
    """Main content articles"""
    __tablename__ = 'articles'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    slug = Column(String(500), unique=True, nullable=False, index=True)
    summary = Column(Text)
    content = Column(Text, nullable=False)
    excerpt = Column(Text)
    
    # SEO fields
    meta_title = Column(String(200))
    meta_description = Column(String(500))
    meta_keywords = Column(String(500))
    canonical_url = Column(String(500))
    
    # Content metadata
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey('users.id'))
    featured_image = Column(String(500))
    word_count = Column(Integer, default=0)
    reading_time_minutes = Column(Integer, default=5)
    
    # AI generation metadata
    is_ai_generated = Column(Boolean, default=True)
    ai_model_used = Column(String(100))
    generation_confidence = Column(Float)
    verification_status = Column(String(50), default='pending')  # pending, verified, flagged
    verification_score = Column(Float)
    sources = Column(Text)  # JSON array of source URLs
    
    # Publication status
    status = Column(String(50), default='draft')  # draft, published, archived
    is_featured = Column(Boolean, default=False)
    is_breaking = Column(Boolean, default=False)
    published_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Engagement metrics
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    
    # Threat intelligence specific fields
    threat_level = Column(String(20))  # low, medium, high, critical
    threat_type = Column(String(100))  # malware, ransomware, phishing, etc.
    iocs = Column(Text)  # Indicators of Compromise (JSON)
    affected_systems = Column(Text)
    mitigation_steps = Column(Text)
    
    # Relationships
    category = relationship("Category", back_populates="articles")
    author = relationship("User", back_populates="articles")
    tags = relationship("Tag", secondary=article_tags, back_populates="articles")
    tutorial_clusters = relationship("TutorialCluster", secondary=tutorial_cluster_articles, back_populates="articles")
    related_topics = relationship("KnowledgeTopic", secondary="knowledge_graph_edges", 
                                  primaryjoin="Article.category_id==Category.id",
                                  secondaryjoin="KnowledgeTopic.id==KnowledgeGraphEdge.target_topic_id")
    
    # Indexes
    __table_args__ = (
        Index('idx_status_published', 'status', 'published_at'),
        Index('idx_category_status', 'category_id', 'status'),
    )
    
    def __repr__(self):
        return f"<Article(id={self.id}, title='{self.title[:50]}...')>"


class TutorialCluster(Base):
    """Tutorial clusters for grouping related tutorials"""
    __tablename__ = 'tutorial_clusters'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    slug = Column(String(200), unique=True, nullable=False)
    description = Column(Text)
    difficulty_level = Column(String(20))  # beginner, intermediate, advanced
    estimated_duration_hours = Column(Integer)
    prerequisites = Column(Text)  # JSON array of prerequisite topics
    learning_objectives = Column(Text)  # JSON array of objectives
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relationships
    articles = relationship("Article", secondary=tutorial_cluster_articles, back_populates="tutorial_clusters")
    
    def __repr__(self):
        return f"<TutorialCluster(id={self.id}, name='{self.name}')>"


class KnowledgeTopic(Base):
    """Knowledge graph topics"""
    __tablename__ = 'knowledge_topics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    slug = Column(String(200), unique=True, nullable=False, index=True)
    description = Column(Text)
    topic_type = Column(String(50))  # concept, technology, threat, tool, etc.
    parent_id = Column(Integer, ForeignKey('knowledge_topics.id'), nullable=True)
    relevance_score = Column(Float, default=1.0)
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationships
    parent = relationship("KnowledgeTopic", remote_side=[id], backref="children")
    
    def __repr__(self):
        return f"<KnowledgeTopic(id={self.id}, name='{self.name}')>"


    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    url = Column(String(500), nullable=False)
    source_type = Column(String(50))  # rss, website, api, github
    category_id = Column(Integer, ForeignKey('categories.id'))
    is_active = Column(Boolean, default=True)
    last_crawled = Column(DateTime)
    crawl_frequency_minutes = Column(Integer, default=60)
    priority = Column(Integer, default=5)  # 1-10, higher = more important
    created_at = Column(DateTime, server_default=func.now())
    
    def __repr__(self):
        return f"<CrawlSource(id={self.id}, name='{self.name}')>"


class CrawledItem(Base):
    """Items discovered by crawler"""
    __tablename__ = 'crawled_items'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(Integer, ForeignKey('crawl_sources.id'), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    url = Column(String(500), unique=True, nullable=False, index=True)
    summary = Column(Text)
    content = Column(Text)
    published_date = Column(DateTime)
    crawled_at = Column(DateTime, server_default=func.now())
    processed = Column(Boolean, default=False)
    processed_at = Column(DateTime)
    article_id = Column(Integer, ForeignKey('articles.id'), nullable=True)
    
    # Relationships
    source = relationship("CrawlSource")
    article = relationship("Article")
    
    def __repr__(self):
        return f"<CrawledItem(id={self.id}, title='{self.title[:50]}...')>"


class AIModelConfig(Base):
    """AI model configurations"""
    __tablename__ = 'ai_model_configs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    provider = Column(String(50), nullable=False)  # nvidia, gemini, etc.
    model_name = Column(String(100), nullable=False)
    api_key_encrypted = Column(Text)
    endpoint_url = Column(String(500))
    max_tokens = Column(Integer, default=4096)
    temperature = Column(Float, default=0.7)
    top_p = Column(Float, default=0.9)
    is_active = Column(Boolean, default=True)
    is_primary = Column(Boolean, default=False)
    rate_limit_per_minute = Column(Integer, default=60)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<AIModelConfig(id={self.id}, provider='{self.provider}')>"


class AIAgentLog(Base):
    """Logs for AI agent activities"""
    __tablename__ = 'ai_agent_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_name = Column(String(100), nullable=False, index=True)
    action = Column(String(100), nullable=False)
    status = Column(String(50), default='success')  # success, error, warning
    message = Column(Text)
    input_data = Column(Text)  # JSON
    output_data = Column(Text)  # JSON
    execution_time_ms = Column(Integer)
    tokens_used = Column(Integer)
    model_used = Column(String(100))
    created_at = Column(DateTime, server_default=func.now(), index=True)
    
    def __repr__(self):
        return f"<AIAgentLog(id={self.id}, agent='{self.agent_name}', action='{self.action}')>"


class SystemSetting(Base):
    """System-wide settings"""
    __tablename__ = 'system_settings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    value_type = Column(String(20), default='string')  # string, int, float, bool, json
    description = Column(Text)
    is_public = Column(Boolean, default=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<SystemSetting(key='{self.key}')>"


class SEOConfiguration(Base):
    """SEO configuration per page/article"""
    __tablename__ = 'seo_configurations'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    entity_type = Column(String(50), nullable=False)  # article, category, tag, page
    entity_id = Column(Integer, nullable=False, index=True)
    meta_title = Column(String(200))
    meta_description = Column(String(500))
    meta_keywords = Column(String(500))
    og_image = Column(String(500))
    twitter_card = Column(String(50), default='summary_large_image')
    schema_markup = Column(Text)  # JSON-LD
    canonical_url = Column(String(500))
    robots_meta = Column(String(100), default='index, follow')
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<SEOConfiguration(entity_type='{self.entity_type}', entity_id={self.entity_id})>"
