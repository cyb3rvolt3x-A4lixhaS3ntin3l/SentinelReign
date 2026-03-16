"""
Admin API Router
Administrative endpoints for content management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from passlib.hash import bcrypt
import json

from backend.init_db import get_db
from backend.models import User, Article, Category, SystemSetting, AIModelConfig, AIAgentLog
from pydantic import BaseModel

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class DashboardStats(BaseModel):
    total_articles: int
    published_articles: int
    draft_articles: int
    total_views: int
    ai_generated_count: int
    pending_verification: int


@router.post("/login", response_model=LoginResponse)
async def admin_login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """Admin login"""
    user = db.query(User).filter(User.email == login_data.email).first()
    
    if not user or not bcrypt.verify(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled"
        )
    
    # Update last login
    user.last_login = datetime.now()
    user.login_attempts = 0
    db.commit()
    
    # Generate simple token (use JWT in production)
    import secrets
    token = secrets.token_urlsafe(32)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "role": user.role
        }
    }


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get dashboard statistics"""
    total_articles = db.query(Article).count()
    published_articles = db.query(Article).filter(Article.status == "published").count()
    draft_articles = db.query(Article).filter(Article.status == "draft").count()
    total_views = db.query(Article).with_entities(func.sum(Article.views)).scalar() or 0
    ai_generated_count = db.query(Article).filter(Article.is_ai_generated == True).count()
    pending_verification = db.query(Article).filter(
        Article.verification_status == "pending"
    ).count()
    
    return {
        "total_articles": total_articles,
        "published_articles": published_articles,
        "draft_articles": draft_articles,
        "total_views": total_views,
        "ai_generated_count": ai_generated_count,
        "pending_verification": pending_verification
    }


@router.get("/articles")
async def admin_list_articles(
    skip: int = 0,
    limit: int = 50,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all articles for admin"""
    query = db.query(Article)
    
    if status_filter:
        query = query.filter(Article.status == status_filter)
    
    articles = query.order_by(Article.created_at.desc()).offset(skip).limit(limit).all()
    return articles


@router.get("/ai-logs")
async def get_ai_logs(
    skip: int = 0,
    limit: int = 100,
    agent_name: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get AI agent logs"""
    query = db.query(AIAgentLog)
    
    if agent_name:
        query = query.filter(AIAgentLog.agent_name == agent_name)
    
    logs = query.order_by(AIAgentLog.created_at.desc()).offset(skip).limit(limit).all()
    return logs


@router.get("/settings")
async def get_settings(db: Session = Depends(get_db)):
    """Get system settings"""
    settings = db.query(SystemSetting).all()
    return {s.key: {"value": s.value, "type": s.value_type, "description": s.description} for s in settings}


@router.put("/settings/{key}")
async def update_setting(
    key: str,
    value: str,
    db: Session = Depends(get_db)
):
    """Update a system setting"""
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    
    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")
    
    setting.value = value
    setting.updated_at = datetime.now()
    db.commit()
    
    return {"key": key, "value": value}


@router.get("/ai-config")
async def get_ai_config(db: Session = Depends(get_db)):
    """Get AI model configurations"""
    configs = db.query(AIModelConfig).all()
    return [
        {
            "id": c.id,
            "provider": c.provider,
            "model_name": c.model_name,
            "is_active": c.is_active,
            "is_primary": c.is_primary
        }
        for c in configs
    ]


@router.post("/ai/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_article_ai(
    topic: str,
    category_id: int,
    auto_publish: bool = False,
    db: Session = Depends(get_db)
):
    """Generate article using AI agents"""
    from backend.agents.agent_manager import get_ai_agent_manager
    
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Get sources (in real implementation, fetch from crawler)
    sources = ["AI-generated research"]
    
    agent_manager = get_ai_agent_manager(db)
    
    try:
        article_data = await agent_manager.generate_complete_article(
            topic=topic,
            category=category.name,
            sources=sources,
            auto_publish=auto_publish
        )
        
        # Create article in database
        article = Article(
            title=article_data.get("title", topic),
            slug=slugify(article_data.get("title", topic)),
            content=article_data.get("content", ""),
            summary=article_data.get("summary", ""),
            meta_title=article_data.get("meta_description", ""),
            meta_description=article_data.get("meta_description", ""),
            category_id=category_id,
            is_ai_generated=True,
            verification_status=article_data.get("verification_status", "pending"),
            verification_score=article_data.get("verification_score", 0),
            status="published" if article_data.get("ready_for_publication") else "draft",
            published_at=datetime.now() if article_data.get("ready_for_publication") else None
        )
        
        db.add(article)
        db.commit()
        db.refresh(article)
        
        return {"success": True, "article_id": article.id, "data": article_data}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
