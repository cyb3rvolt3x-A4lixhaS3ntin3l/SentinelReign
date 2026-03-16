"""
SentinelReign Configuration Module
Loads environment variables and provides configuration access
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database Configuration
    DB_HOST: str = Field(default="localhost", description="Database host")
    DB_PORT: int = Field(default=3306, description="Database port")
    DB_NAME: str = Field(default="sentinel_reign", description="Database name")
    DB_USER: str = Field(default="root", description="Database user")
    DB_PASSWORD: str = Field(default="", description="Database password")
    
    # Application Settings
    APP_NAME: str = Field(default="SentinelReign", description="Application name")
    APP_ENV: str = Field(default="production", description="Application environment")
    APP_DEBUG: bool = Field(default=False, description="Debug mode")
    APP_URL: str = Field(default="https://sentinelreign.com", description="Application URL")
    SECRET_KEY: str = Field(default="", description="Secret key for encryption")
    
    # NVIDIA AI API Configuration
    NVIDIA_API_KEY: str = Field(default="", description="NVIDIA API key")
    NVIDIA_MODEL: str = Field(default="meta/llama3-70b-instruct", description="NVIDIA model")
    NVIDIA_MAX_TOKENS: int = Field(default=4096, description="Max tokens for NVIDIA")
    NVIDIA_TEMPERATURE: float = Field(default=0.7, description="Temperature for NVIDIA")
    NVIDIA_TOP_P: float = Field(default=0.9, description="Top P for NVIDIA")
    
    # Gemini CLI Configuration
    GEMINI_CLIENT_ID: str = Field(default="", description="Google Client ID")
    GEMINI_CLIENT_SECRET: str = Field(default="", description="Google Client Secret")
    GEMINI_REDIRECT_URI: str = Field(default="", description="OAuth redirect URI")
    GEMINI_MODEL: str = Field(default="gemini-pro", description="Gemini model")
    
    # Crawler Configuration
    CRAWLER_ENABLED: bool = Field(default=True, description="Enable crawler")
    CRAWLER_INTERVAL_MINUTES: int = Field(default=30, description="Crawler interval")
    CRAWLER_MAX_PAGES_PER_RUN: int = Field(default=50, description="Max pages per crawl")
    CRAWLER_USER_AGENT: str = Field(default="SentinelReign-Crawler/1.0", description="Crawler user agent")
    
    # RSS Feeds
    RSS_FEEDS: str = Field(default="", description="Comma-separated RSS feed URLs")
    
    # SEO Configuration
    SEO_DEFAULT_TITLE: str = Field(default="SentinelReign - Technology Intelligence Platform", description="Default SEO title")
    SEO_DEFAULT_DESCRIPTION: str = Field(default="AI-driven technology intelligence platform", description="Default SEO description")
    SITE_MAP_UPDATE_FREQUENCY: str = Field(default="daily", description="Sitemap update frequency")
    
    # Admin Configuration
    ADMIN_EMAIL: str = Field(default="admin@sentinelreign.com", description="Admin email")
    
    # Security
    SESSION_TIMEOUT_MINUTES: int = Field(default=60, description="Session timeout")
    MAX_LOGIN_ATTEMPTS: int = Field(default=5, description="Max login attempts")
    CSRF_ENABLED: bool = Field(default=True, description="Enable CSRF protection")
    
    # Performance
    CACHE_TTL_SECONDS: int = Field(default=3600, description="Cache TTL")
    
    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Log level")
    LOG_FILE: str = Field(default="logs/sentinel.log", description="Log file path")
    
    class Config:
        env_file = "config/.env"
        case_sensitive = True
        extra = "ignore"
    
    @property
    def database_url(self) -> str:
        """Generate database connection URL"""
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def rss_feed_list(self) -> List[str]:
        """Get RSS feeds as a list"""
        if not self.RSS_FEEDS:
            return []
        return [feed.strip() for feed in self.RSS_FEEDS.split(",")]
    
    @property
    def root_path(self) -> Path:
        """Get the root path of the application"""
        return Path(__file__).parent.parent
    
    @property
    def ai_memory_path(self) -> Path:
        """Get the AI memory directory path"""
        return self.root_path / "ai_memory"
    
    @property
    def logs_path(self) -> Path:
        """Get the logs directory path"""
        return self.root_path / "logs"
    
    @property
    def uploads_path(self) -> Path:
        """Get the uploads directory path"""
        return self.root_path / "uploads"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance"""
    return settings
