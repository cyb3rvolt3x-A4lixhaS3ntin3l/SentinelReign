"""
Web Crawler Module
Automatically crawls RSS feeds and websites for content discovery
"""

import asyncio
import aiohttp
import feedparser
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
import logging
import re
from urllib.parse import urljoin, urlparse

from backend.models import CrawlSource, CrawledItem, Category
from config.settings import settings

logger = logging.getLogger(__name__)


class WebCrawler:
    """Web crawler for discovering content from RSS feeds and websites"""
    
    def __init__(self, db_session: Session):
        self.db = db_session
        self.user_agent = settings.CRAWLER_USER_AGENT
        self.max_pages = settings.CRAWLER_MAX_PAGES_PER_RUN
        self.timeout = 30  # seconds
        self.semaphore = asyncio.Semaphore(10)  # Limit concurrent requests
    
    async def fetch_url(self, session: aiohttp.ClientSession, url: str) -> Optional[str]:
        """Fetch URL content with rate limiting"""
        async with self.semaphore:
            try:
                headers = {
                    'User-Agent': self.user_agent,
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                }
                
                async with session.get(
                    url,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                    allow_redirects=True
                ) as response:
                    if response.status == 200:
                        return await response.text()
                    else:
                        logger.warning(f"Failed to fetch {url}: {response.status}")
                        return None
            except Exception as e:
                logger.error(f"Error fetching {url}: {e}")
                return None
    
    async def parse_rss_feed(self, feed_url: str) -> List[Dict]:
        """Parse RSS feed and extract items"""
        try:
            async with aiohttp.ClientSession() as session:
                content = await self.fetch_url(session, feed_url)
                
                if not content:
                    return []
                
                feed = feedparser.parse(content)
                items = []
                
                for entry in feed.entries[:20]:  # Limit to 20 items per feed
                    item = {
                        'title': entry.get('title', ''),
                        'url': entry.get('link', ''),
                        'summary': entry.get('summary', entry.get('description', '')),
                        'published': None,
                        'author': entry.get('author', ''),
                        'categories': [tag.term for tag in entry.get('tags', [])]
                    }
                    
                    # Parse published date
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        try:
                            item['published'] = datetime(*entry.published_parsed[:6])
                        except:
                            pass
                    
                    if item['title'] and item['url']:
                        items.append(item)
                
                return items
                
        except Exception as e:
            logger.error(f"Error parsing RSS feed {feed_url}: {e}")
            return []
    
    async def extract_content_from_url(self, url: str) -> Optional[Dict]:
        """Extract main content from a webpage"""
        try:
            async with aiohttp.ClientSession() as session:
                html = await self.fetch_url(session, url)
                
                if not html:
                    return None
                
                soup = BeautifulSoup(html, 'lxml')
                
                # Remove script and style elements
                for script in soup(['script', 'style', 'nav', 'footer', 'header']):
                    script.decompose()
                
                # Try to find main content
                main_content = None
                
                # Common content selectors
                content_selectors = [
                    'article',
                    '.post-content',
                    '.article-content',
                    '.entry-content',
                    '#content',
                    '.content',
                    'main'
                ]
                
                for selector in content_selectors:
                    element = soup.select_one(selector)
                    if element:
                        main_content = element
                        break
                
                if not main_content:
                    # Fallback to body or first large text block
                    main_content = soup.body or soup.find('div', string=re.compile(r'.{200,}'))
                
                if not main_content:
                    return None
                
                # Extract title
                title = soup.find('h1')
                title_text = title.get_text(strip=True) if title else soup.title.string if soup.title else ''
                
                # Extract text content
                text_content = main_content.get_text(separator='\n', strip=True)
                
                # Limit content length
                if len(text_content) > 10000:
                    text_content = text_content[:10000] + '...'
                
                return {
                    'title': title_text,
                    'content': text_content,
                    'url': url
                }
                
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            return None
    
    async def crawl_rss_sources(self) -> int:
        """Crawl all active RSS sources"""
        sources = self.db.query(CrawlSource).filter(
            CrawlSource.is_active == True,
            CrawlSource.source_type == 'rss'
        ).all()
        
        total_items = 0
        
        async with aiohttp.ClientSession() as session:
            for source in sources:
                # Check if it's time to crawl this source
                if source.last_crawled:
                    next_crawl = source.last_crawled + timedelta(minutes=source.crawl_frequency_minutes)
                    if datetime.now() < next_crawl:
                        continue
                
                logger.info(f"Crawling RSS source: {source.name}")
                items = await self.parse_rss_feed(source.url)
                
                for item_data in items:
                    # Check if item already exists
                    existing = self.db.query(CrawledItem).filter_by(url=item_data['url']).first()
                    if existing:
                        continue
                    
                    # Create new crawled item
                    crawled_item = CrawledItem(
                        source_id=source.id,
                        title=item_data['title'],
                        url=item_data['url'],
                        summary=item_data['summary'][:2000] if item_data['summary'] else '',
                        published_date=item_data['published'],
                        processed=False
                    )
                    
                    self.db.add(crawled_item)
                    total_items += 1
                
                # Update last crawled timestamp
                source.last_crawled = datetime.now()
                
                if total_items >= self.max_pages:
                    break
        
        self.db.commit()
        logger.info(f"Crawled {total_items} new items from RSS feeds")
        return total_items
    
    async def process_discovered_items(self) -> int:
        """Process unprocessed crawled items"""
        unprocessed = self.db.query(CrawledItem).filter(
            CrawledItem.processed == False
        ).limit(self.max_pages).all()
        
        processed_count = 0
        
        for item in unprocessed:
            try:
                # Extract full content if we only have summary
                if len(item.summary or '') < 500 and item.url:
                    content_data = await self.extract_content_from_url(item.url)
                    if content_data:
                        if not item.summary:
                            item.summary = content_data['title']
                        item.content = content_data['content']
                
                # Mark as processed
                item.processed = True
                item.processed_at = datetime.now()
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing item {item.id}: {e}")
                # Still mark as processed to avoid infinite loop
                item.processed = True
                item.processed_at = datetime.now()
        
        self.db.commit()
        logger.info(f"Processed {processed_count} crawled items")
        return processed_count
    
    async def run_crawl_cycle(self) -> Dict:
        """Run a complete crawl cycle"""
        logger.info("Starting crawl cycle")
        
        start_time = datetime.now()
        
        # Crawl RSS sources
        rss_items = await self.crawl_rss_sources()
        
        # Process discovered items
        processed_items = await self.process_discovered_items()
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        result = {
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_seconds': duration,
            'rss_items_discovered': rss_items,
            'items_processed': processed_items,
            'status': 'success'
        }
        
        logger.info(f"Crawl cycle completed in {duration:.2f}s")
        return result


async def run_crawler():
    """Main entry point for running the crawler"""
    from backend.init_db import get_db
    
    with get_db() as db:
        crawler = WebCrawler(db)
        result = await crawler.run_crawl_cycle()
        print(f"Crawler result: {result}")
        return result


if __name__ == "__main__":
    asyncio.run(run_crawler())
