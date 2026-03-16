"""
Categories API Router
Endpoints for category management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from slugify import slugify

from backend.init_db import get_db
from backend.models import Category, Article
from pydantic import BaseModel

router = APIRouter()


class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = "#00E5FF"
    parent_id: Optional[int] = None


class CategoryResponse(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str]
    icon: Optional[str]
    color: Optional[str]
    article_count: int = 0
    
    class Config:
        from_attributes = True


@router.get("/", response_model=List[CategoryResponse])
async def list_categories(db: Session = Depends(get_db)):
    """List all categories with article counts"""
    categories = db.query(Category).filter(Category.is_active == True).order_by(Category.display_order).all()
    
    result = []
    for cat in categories:
        article_count = db.query(Article).filter(
            Article.category_id == cat.id,
            Article.status == "published"
        ).count()
        
        cat_dict = {
            "id": cat.id,
            "name": cat.name,
            "slug": cat.slug,
            "description": cat.description,
            "icon": cat.icon,
            "color": cat.color,
            "article_count": article_count
        }
        result.append(cat_dict)
    
    return result


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(category_id: int, db: Session = Depends(get_db)):
    """Get a single category by ID"""
    category = db.query(Category).filter(Category.id == category_id).first()
    
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    article_count = db.query(Article).filter(
        Article.category_id == category.id,
        Article.status == "published"
    ).count()
    
    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "icon": category.icon,
        "color": category.color,
        "article_count": article_count
    }


@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db)
):
    """Create a new category"""
    # Check if name already exists
    existing = db.query(Category).filter(Category.name == category_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category name already exists")
    
    # Generate slug
    slug = slugify(category_data.name)
    
    # Verify parent exists if provided
    if category_data.parent_id:
        parent = db.query(Category).filter(Category.id == category_data.parent_id).first()
        if not parent:
            raise HTTPException(status_code=400, detail="Parent category not found")
    
    category = Category(
        name=category_data.name,
        slug=slug,
        description=category_data.description,
        icon=category_data.icon,
        color=category_data.color or "#00E5FF",
        parent_id=category_data.parent_id
    )
    
    db.add(category)
    db.commit()
    db.refresh(category)
    
    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "icon": category.icon,
        "color": category.color,
        "article_count": 0
    }


@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    category_data: CategoryCreate,
    db: Session = Depends(get_db)
):
    """Update a category"""
    category = db.query(Category).filter(Category.id == category_id).first()
    
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Update fields
    category.name = category_data.name
    category.slug = slugify(category_data.name)
    category.description = category_data.description
    category.icon = category_data.icon
    category.color = category_data.color
    category.parent_id = category_data.parent_id
    
    db.commit()
    db.refresh(category)
    
    article_count = db.query(Article).filter(
        Article.category_id == category.id,
        Article.status == "published"
    ).count()
    
    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "icon": category.icon,
        "color": category.color,
        "article_count": article_count
    }


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: int, db: Session = Depends(get_db)):
    """Delete a category (only if no articles)"""
    category = db.query(Category).filter(Category.id == category_id).first()
    
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Check if category has articles
    article_count = db.query(Article).filter(Article.category_id == category_id).count()
    if article_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete category with {article_count} articles"
        )
    
    db.delete(category)
    db.commit()
    
    return None
