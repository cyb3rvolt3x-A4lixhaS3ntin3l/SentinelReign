"""
AI Agent Manager
Coordinates multiple AI agents for content generation pipeline
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from backend.ai.nvidia_client import get_nvidia_client
from backend.ai.gemini_client import get_gemini_client
from backend.models import AIAgentLog
from config.settings import settings

logger = logging.getLogger(__name__)


class AIAgentManager:
    """Manages AI agents and coordinates the content generation pipeline"""
    
    def __init__(self, db_session: Session):
        self.db = db_session
        self.nvidia_client = get_nvidia_client()
        self.gemini_client = get_gemini_client()
        self.primary_provider = "nvidia" if self.nvidia_client.is_available() else "gemini"
    
    def _get_active_client(self):
        """Get the active AI client based on availability"""
        if self.nvidia_client.is_available():
            return self.nvidia_client, "nvidia"
        elif self.gemini_client.is_available():
            return self.gemini_client, "gemini"
        else:
            raise Exception("No AI provider configured. Please configure NVIDIA API or Gemini OAuth.")
    
    async def _log_agent_action(
        self,
        agent_name: str,
        action: str,
        status: str,
        message: str,
        input_data: Optional[Dict] = None,
        output_data: Optional[Dict] = None,
        execution_time_ms: int = 0,
        tokens_used: int = 0,
        model_used: Optional[str] = None
    ):
        """Log agent action to database"""
        try:
            log_entry = AIAgentLog(
                agent_name=agent_name,
                action=action,
                status=status,
                message=message,
                input_data=json.dumps(input_data) if input_data else None,
                output_data=json.dumps(output_data) if output_data else None,
                execution_time_ms=execution_time_ms,
                tokens_used=tokens_used,
                model_used=model_used
            )
            self.db.add(log_entry)
            self.db.commit()
        except Exception as e:
            logger.error(f"Failed to log agent action: {e}")
            self.db.rollback()
    
    async def research_agent(self, topic: str, sources: List[str]) -> Dict:
        """
        Research Agent: Analyzes sources and extracts key information
        
        Args:
            topic: Research topic
            sources: List of source URLs/content
            
        Returns:
            Research findings with key points, facts, and citations
        """
        import time
        start_time = time.time()
        
        client, provider = self._get_active_client()
        
        system_prompt = """You are a research analyst for SentinelReign.
Analyze the provided information and extract:
1. Key facts and claims
2. Technical details
3. Statistics and data points
4. Expert opinions
5. Controversial or disputed points
6. Source credibility assessment

Be thorough, accurate, and objective."""

        user_prompt = f"""Research Topic: {topic}

Sources to analyze:
{chr(10).join(sources)}

Provide comprehensive research findings in JSON format:
{{
    "key_facts": ["...", "..."],
    "technical_details": ["...", "..."],
    "statistics": ["...", "..."],
    "expert_opinions": ["...", "..."],
    "controversies": ["...", "..."],
    "source_credibility": {{"source_url": "credibility_score"}}
}}"""

        try:
            response = await client.generate_content(user_prompt, system_message=system_prompt)
            
            # Parse JSON response
            try:
                start_idx = response.find('{')
                end_idx = response.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    result = json.loads(response[start_idx:end_idx])
                else:
                    result = {"raw_research": response}
            except:
                result = {"raw_research": response}
            
            execution_time = int((time.time() - start_time) * 1000)
            
            await self._log_agent_action(
                agent_name="research_agent",
                action="research_analysis",
                status="success",
                message=f"Research completed for topic: {topic}",
                input_data={"topic": topic, "source_count": len(sources)},
                output_data=result,
                execution_time_ms=execution_time,
                model_used=provider
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Research agent failed: {e}")
            await self._log_agent_action(
                agent_name="research_agent",
                action="research_analysis",
                status="error",
                message=str(e),
                input_data={"topic": topic},
                model_used=provider
            )
            raise
    
    async def writer_agent(
        self,
        topic: str,
        research_data: Dict,
        outline: str,
        category: str,
        tone: str = "professional"
    ) -> Dict:
        """
        Writer Agent: Generates article content from research
        
        Args:
            topic: Article topic
            research_data: Research findings
            outline: Article outline
            category: Article category
            tone: Writing tone
            
        Returns:
            Complete article with title, content, metadata
        """
        import time
        start_time = time.time()
        
        client, provider = self._get_active_client()
        
        system_prompt = f"""You are a senior technology writer for SentinelReign.
Writing style: {tone}, authoritative, well-researched
Create engaging, informative content that demonstrates expertise.
Use Markdown formatting for structure."""

        user_prompt = f"""Write a complete article about: {topic}

Category: {category}

Research Findings:
{json.dumps(research_data, indent=2)}

Article Outline:
{outline}

Requirements:
- Compelling title (under 70 chars)
- Meta description (150-160 chars)
- Engaging introduction
- Well-structured sections
- Technical accuracy
- Clear conclusion
- 5-10 relevant tags

Respond in JSON format:
{{
    "title": "...",
    "meta_description": "...",
    "summary": "...",
    "content": "...",
    "tags": ["...", "..."],
    "word_count": 0,
    "reading_time_minutes": 0
}}"""

        try:
            response = await client.generate_content(user_prompt, system_message=system_prompt)
            
            # Parse JSON
            try:
                start_idx = response.find('{')
                end_idx = response.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    article = json.loads(response[start_idx:end_idx])
                else:
                    article = {
                        "title": topic,
                        "content": response,
                        "tags": [category.lower()]
                    }
            except:
                article = {
                    "title": topic,
                    "content": response,
                    "tags": [category.lower()]
                }
            
            execution_time = int((time.time() - start_time) * 1000)
            
            await self._log_agent_action(
                agent_name="writer_agent",
                action="article_generation",
                status="success",
                message=f"Article generated: {topic}",
                input_data={"topic": topic, "category": category},
                output_data={"title": article.get("title"), "word_count": article.get("word_count")},
                execution_time_ms=execution_time,
                model_used=provider
            )
            
            return article
            
        except Exception as e:
            logger.error(f"Writer agent failed: {e}")
            await self._log_agent_action(
                agent_name="writer_agent",
                action="article_generation",
                status="error",
                message=str(e),
                input_data={"topic": topic},
                model_used=provider
            )
            raise
    
    async def verification_agent(self, article_content: str, sources: List[str]) -> Dict:
        """
        Verification Agent: Fact-checks and verifies article content
        
        Args:
            article_content: Article text to verify
            sources: Source URLs for cross-reference
            
        Returns:
            Verification report with confidence score
        """
        import time
        start_time = time.time()
        
        client, provider = self._get_active_client()
        
        system_prompt = """You are a fact-checking specialist.
Verify claims against provided sources.
Identify potential inaccuracies, exaggerations, or unsupported claims.
Assign confidence scores to factual statements."""

        user_prompt = f"""Verify this article content:

{article_content[:8000]}  # Limit context size

Reference Sources:
{chr(10).join(sources)}

Provide verification report in JSON:
{{
    "overall_confidence": 0.0-1.0,
    "verified_claims": ["...", "..."],
    "questionable_claims": ["...", "..."],
    "missing_citations": ["...", "..."],
    "factual_accuracy_score": 0.0-1.0,
    "recommendations": ["...", "..."]
}}"""

        try:
            response = await client.generate_content(user_prompt, system_message=system_prompt)
            
            try:
                start_idx = response.find('{')
                end_idx = response.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    verification = json.loads(response[start_idx:end_idx])
                else:
                    verification = {
                        "overall_confidence": 0.5,
                        "recommendations": ["Manual review recommended"]
                    }
            except:
                verification = {
                    "overall_confidence": 0.5,
                    "recommendations": ["Manual review recommended"]
                }
            
            execution_time = int((time.time() - start_time) * 1000)
            
            await self._log_agent_action(
                agent_name="verification_agent",
                action="content_verification",
                status="success",
                message=f"Verification completed, confidence: {verification.get('overall_confidence', 0)}",
                input_data={"content_length": len(article_content)},
                output_data=verification,
                execution_time_ms=execution_time,
                model_used=provider
            )
            
            return verification
            
        except Exception as e:
            logger.error(f"Verification agent failed: {e}")
            await self._log_agent_action(
                agent_name="verification_agent",
                action="content_verification",
                status="error",
                message=str(e),
                model_used=provider
            )
            raise
    
    async def seo_agent(self, article_data: Dict, target_keywords: List[str]) -> Dict:
        """
        SEO Agent: Optimizes content for search engines
        
        Args:
            article_data: Article content and metadata
            target_keywords: Keywords to optimize for
            
        Returns:
            SEO recommendations and optimized metadata
        """
        import time
        start_time = time.time()
        
        client, provider = self._get_active_client()
        
        system_prompt = """You are an SEO specialist.
Optimize content for search engines while maintaining readability.
Focus on keyword placement, meta tags, internal linking opportunities, and schema markup."""

        user_prompt = f"""Optimize this article for SEO:

Title: {article_data.get('title', '')}
Content Preview: {article_data.get('content', '')[:2000]}
Target Keywords: {', '.join(target_keywords)}

Provide SEO optimization in JSON:
{{
    "optimized_title": "...",
    "optimized_meta_description": "...",
    "keyword_density": {{"keyword": "count"}},
    "heading_structure": ["H1", "H2", "..."],
    "internal_link_suggestions": ["...", "..."],
    "schema_markup": {{JSON-LD}},
    "readability_score": 0-100,
    "seo_score": 0-100,
    "improvements": ["...", "..."]
}}"""

        try:
            response = await client.generate_content(user_prompt, system_message=system_prompt)
            
            try:
                start_idx = response.find('{')
                end_idx = response.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    seo_data = json.loads(response[start_idx:end_idx])
                else:
                    seo_data = {"seo_score": 50, "improvements": ["Manual SEO review recommended"]}
            except:
                seo_data = {"seo_score": 50, "improvements": ["Manual SEO review recommended"]}
            
            execution_time = int((time.time() - start_time) * 1000)
            
            await self._log_agent_action(
                agent_name="seo_agent",
                action="seo_optimization",
                status="success",
                message=f"SEO optimization completed, score: {seo_data.get('seo_score', 0)}",
                input_data={"keywords": target_keywords},
                output_data=seo_data,
                execution_time_ms=execution_time,
                model_used=provider
            )
            
            return seo_data
            
        except Exception as e:
            logger.error(f"SEO agent failed: {e}")
            await self._log_agent_action(
                agent_name="seo_agent",
                action="seo_optimization",
                status="error",
                message=str(e),
                model_used=provider
            )
            raise
    
    async def generate_complete_article(
        self,
        topic: str,
        category: str,
        sources: List[str],
        auto_publish: bool = False
    ) -> Dict:
        """
        Complete article generation pipeline
        
        Args:
            topic: Article topic
            category: Article category
            sources: Source materials
            auto_publish: Whether to auto-publish after generation
            
        Returns:
            Complete article ready for publication
        """
        logger.info(f"Starting article generation pipeline for: {topic}")
        
        try:
            # Step 1: Research
            logger.info("Step 1: Research analysis")
            research_data = await self.research_agent(topic, sources)
            
            # Step 2: Generate outline (simple version)
            outline = f"""I. Introduction to {topic}
II. Background and Context
III. Technical Analysis
IV. Key Findings
V. Implications
VI. Conclusion"""
            
            # Step 3: Write article
            logger.info("Step 2: Article writing")
            article = await self.writer_agent(
                topic=topic,
                research_data=research_data,
                outline=outline,
                category=category
            )
            
            # Step 4: Verify content
            logger.info("Step 3: Content verification")
            verification = await self.verification_agent(
                article_content=article.get('content', ''),
                sources=sources
            )
            
            # Step 5: SEO optimization
            logger.info("Step 4: SEO optimization")
            seo_data = await self.seo_agent(
                article_data=article,
                target_keywords=[topic.lower(), category.lower()]
            )
            
            # Merge all data
            final_article = {
                **article,
                "verification_status": "verified" if verification.get('overall_confidence', 0) > 0.7 else "pending_review",
                "verification_score": verification.get('overall_confidence', 0),
                "verification_report": verification,
                "seo_data": seo_data,
                "sources": sources,
                "ready_for_publication": auto_publish and verification.get('overall_confidence', 0) > 0.7
            }
            
            logger.info(f"Article generation complete: {final_article.get('title', topic)}")
            
            return final_article
            
        except Exception as e:
            logger.error(f"Article generation pipeline failed: {e}")
            raise


def get_ai_agent_manager(db_session: Session) -> AIAgentManager:
    """Get an AI Agent Manager instance"""
    return AIAgentManager(db_session)
