"""
Articles API Router
Endpoints for article CRUD operations and retrieval
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Optional
from datetime import datetime
from slugify import slugify

from backend.init_db import get_db
from backend.models import Article, Category, Tag, User
from pydantic import BaseModel, Field

router = APIRouter()


# Pydantic models
class ArticleCreate(BaseModel):
    title: str
    content: str
    category_id: int
    summary: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    tags: Optional[List[str]] = []
    featured_image: Optional[str] = None
    is_ai_generated: bool = True
    verification_status: str = "pending"


class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    status: Optional[str] = None
    is_featured: Optional[bool] = None
    verification_status: Optional[str] = None


class ArticleResponse(BaseModel):
    id: int
    title: str
    slug: str
    summary: Optional[str]
    content: str
    category_id: int
    status: str
    published_at: Optional[datetime]
    created_at: datetime
    views: int
    reading_time_minutes: int
    
    class Config:
        from_attributes = True


@router.get("/", response_model=List[ArticleResponse])
async def list_articles(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    status: Optional[str] = "published",
    db: Session = Depends(get_db)
):
    """List articles with filtering and pagination"""
    query = db.query(Article).filter(Article.status == status if status else True)
    
    if category:
        cat = db.query(Category).filter(Category.slug == category).first()
        if cat:
            query = query.filter(Article.category_id == cat.id)
    
    if tag:
        tag_obj = db.query(Tag).filter(Tag.slug == tag).first()
        if tag_obj:
            query = query.filter(Article.tags.contains(tag_obj))
    
    if search:
        query = query.filter(
            or_(
                Article.title.ilike(f"%{search}%"),
                Article.content.ilike(f"%{search}%"),
                Article.summary.ilike(f"%{search}%")
            )
        )
    
    # Order by published date (newest first)
    query = query.order_by(Article.published_at.desc())
    
    articles = query.offset(skip).limit(limit).all()
    return articles


@router.get("/{article_id}", response_model=ArticleResponse)
async def get_article(article_id: int, db: Session = Depends(get_db)):
    """Get a single article by ID"""
    article = db.query(Article).filter(Article.id == article_id).first()
    
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    # Increment view count
    article.views += 1
    db.commit()
    
    return article


@router.get("/slug/{slug}", response_model=ArticleResponse)
async def get_article_by_slug(slug: str, db: Session = Depends(get_db)):
    """Get a single article by slug"""
    article = db.query(Article).filter(Article.slug == slug).first()
    
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    # Increment view count
    article.views += 1
    db.commit()
    
    return article


@router.post("/", response_model=ArticleResponse, status_code=status.HTTP_201_CREATED)
async def create_article(
    article_data: ArticleCreate,
    db: Session = Depends(get_db)
):
    """Create a new article"""
    # Verify category exists
    category = db.query(Category).filter(Category.id == article_data.category_id).first()
    if not category:
        raise HTTPException(status_code=400, detail="Category not found")
    
    # Generate slug from title
    base_slug = slugify(article_data.title)
    slug = base_slug
    counter = 1
    
    while db.query(Article).filter(Article.slug == slug).first():
        slug = f"{base_slug}-{counter}"
        counter += 1
    
    # Calculate reading time (avg 200 words per minute)
    word_count = len(article_data.content.split())
    reading_time = max(1, word_count // 200)
    
    # Create article
    article = Article(
        title=article_data.title,
        slug=slug,
        content=article_data.content,
        summary=article_data.summary,
        meta_title=article_data.meta_title or article_data.title,
        meta_description=article_data.meta_description,
        category_id=article_data.category_id,
        word_count=word_count,
        reading_time_minutes=reading_time,
        is_ai_generated=article_data.is_ai_generated,
        verification_status=article_data.verification_status,
        status="draft",  # Start as draft
        published_at=None
    )
    
    # Add tags
    if article_data.tags:
        for tag_name in article_data.tags:
            tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if not tag:
                tag = Tag(name=tag_name, slug=slugify(tag_name))
                db.add(tag)
            article.tags.append(tag)
    
    db.add(article)
    db.commit()
    db.refresh(article)
    
    return article


@router.put("/{article_id}", response_model=ArticleResponse)
async def update_article(
    article_id: int,
    article_data: ArticleUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing article"""
    article = db.query(Article).filter(Article.id == article_id).first()
    
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    # Update fields
    update_data = article_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(article, field, value)
    
    # If publishing, set published_at
    if article.status == "published" and not article.published_at:
        article.published_at = datetime.now()
    
    article.updated_at = datetime.now()
    db.commit()
    db.refresh(article)
    
    return article


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_article(article_id: int, db: Session = Depends(get_db)):
    """Delete an article"""
    article = db.query(Article).filter(Article.id == article_id).first()
    
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    db.delete(article)
    db.commit()
    
    return None


@router.get("/featured/list", response_model=List[ArticleResponse])
async def get_featured_articles(limit: int = Query(6, ge=1, le=20), db: Session = Depends(get_db)):
    """Get featured articles"""
    articles = db.query(Article).filter(
        Article.status == "published",
        Article.is_featured == True
    ).order_by(Article.published_at.desc()).limit(limit).all()
    
    return articles


@router.get("/breaking/list", response_model=List[ArticleResponse])
async def get_breaking_news(limit: int = Query(5, ge=1, le=10), db: Session = Depends(get_db)):
    """Get breaking news articles"""
    articles = db.query(Article).filter(
        Article.status == "published",
        Article.is_breaking == True
    ).order_by(Article.published_at.desc()).limit(limit).all()
    
    return articles


@router.get("/category/{category_slug}", response_model=List[ArticleResponse])
async def get_articles_by_category(
    category_slug: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get articles by category"""
    category = db.query(Category).filter(Category.slug == category_slug).first()
    
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    articles = db.query(Article).filter(
        Article.category_id == category.id,
        Article.status == "published"
    ).order_by(Article.published_at.desc()).offset(skip).limit(limit).all()
    
    return articles
