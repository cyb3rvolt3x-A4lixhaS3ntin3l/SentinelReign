"""
Search API Router
Intelligent search functionality
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from typing import List, Optional
from datetime import datetime

from backend.init_db import get_db
from backend.models import Article, Category, Tag

router = APIRouter()


class SearchResult(BaseModel):
    id: int
    type: str  # article, category, tag
    title: str
    summary: Optional[str]
    url: str
    category: Optional[str]
    published_at: Optional[datetime]
    score: float
    
    class Config:
        from_attributes = True


@router.get("/")
async def search(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Intelligent search across articles, categories, and tags
    """
    results = []
    
    # Search articles
    article_query = db.query(Article).filter(
        Article.status == "published",
        or_(
            Article.title.ilike(f"%{q}%"),
            Article.content.ilike(f"%{q}%"),
            Article.summary.ilike(f"%{q}%"),
            Article.meta_title.ilike(f"%{q}%"),
            Article.meta_description.ilike(f"%{q}%")
        )
    )
    
    if category:
        cat = db.query(Category).filter(Category.slug == category).first()
        if cat:
            article_query = article_query.filter(Article.category_id == cat.id)
    
    # Order by relevance (simple: featured first, then by date)
    articles = article_query.order_by(
        Article.is_featured.desc(),
        Article.published_at.desc()
    ).limit(limit).all()
    
    for article in articles:
        # Calculate simple relevance score
        score = 1.0
        if q.lower() in article.title.lower():
            score += 2.0
        if article.is_featured:
            score += 0.5
        
        results.append({
            "id": article.id,
            "type": "article",
            "title": article.title,
            "summary": article.summary or article.excerpt or article.content[:200],
            "url": f"/articles/{article.slug}",
            "category": article.category.name if article.category else None,
            "published_at": article.published_at,
            "score": score
        })
    
    # Search categories
    if len(results) < limit:
        categories = db.query(Category).filter(
            Category.is_active == True,
            or_(
                Category.name.ilike(f"%{q}%"),
                Category.description.ilike(f"%{q}%")
            )
        ).limit(limit - len(results)).all()
        
        for cat in categories:
            results.append({
                "id": cat.id,
                "type": "category",
                "title": cat.name,
                "summary": cat.description,
                "url": f"/category/{cat.slug}",
                "category": None,
                "published_at": None,
                "score": 1.5 if q.lower() in cat.name.lower() else 1.0
            })
    
    # Search tags
    if len(results) < limit:
        tags = db.query(Tag).filter(
            Tag.name.ilike(f"%{q}%")
        ).limit(limit - len(results)).all()
        
        for tag in tags:
            results.append({
                "id": tag.id,
                "type": "tag",
                "title": f"Tag: {tag.name}",
                "summary": f"Articles tagged with {tag.name}",
                "url": f"/tag/{tag.slug}",
                "category": None,
                "published_at": None,
                "score": 1.0
            })
    
    # Sort by score
    results.sort(key=lambda x: x["score"], reverse=True)
    
    return {
        "query": q,
        "total_results": len(results),
        "results": results[:limit]
    }


@router.get("/suggestions")
async def search_suggestions(
    q: str = Query(..., min_length=2),
    limit: int = Query(5, ge=1, le=10),
    db: Session = Depends(get_db)
):
    """Get search suggestions/autocomplete"""
    suggestions = []
    
    # Get article titles
    articles = db.query(Article.title).filter(
        Article.status == "published",
        Article.title.ilike(f"{q}%")
    ).distinct().limit(limit).all()
    
    suggestions.extend([a.title for a in articles])
    
    # Get categories
    if len(suggestions) < limit:
        categories = db.query(Category.name).filter(
            Category.is_active == True,
            Category.name.ilike(f"{q}%")
        ).distinct().limit(limit - len(suggestions)).all()
        
        suggestions.extend([c.name for c in categories])
    
    return {"suggestions": suggestions[:limit]}
