"""
NVIDIA AI API Client
Primary AI model integration for content generation
"""

import aiohttp
import json
from typing import List, Dict, Optional, AsyncGenerator
from config.settings import settings
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class NVIDIAClient:
    """Client for NVIDIA AI API integration"""
    
    def __init__(self):
        self.api_key = settings.NVIDIA_API_KEY
        self.base_url = "https://integrate.api.nvidia.com/v1"
        self.model = settings.NVIDIA_MODEL
        self.max_tokens = settings.NVIDIA_MAX_TOKENS
        self.temperature = settings.NVIDIA_TEMPERATURE
        self.top_p = settings.NVIDIA_TOP_P
        self.timeout = 120  # seconds
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        stream: bool = False
    ) -> Dict:
        """
        Send chat completion request to NVIDIA API
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (overrides default)
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            top_p: Top P sampling
            stream: Whether to stream the response
            
        Returns:
            Response dict with completion data
        """
        url = f"{self.base_url}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        payload = {
            "model": model or self.model,
            "messages": messages,
            "max_tokens": max_tokens or self.max_tokens,
            "temperature": temperature if temperature is not None else self.temperature,
            "top_p": top_p if top_p is not None else self.top_p,
            "stream": stream
        }
        
        # Remove None values
        payload = {k: v for k, v in payload.items() if v is not None}
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        logger.info(f"NVIDIA API request successful")
                        return result
                    else:
                        error_text = await response.text()
                        logger.error(f"NVIDIA API error: {response.status} - {error_text}")
                        raise Exception(f"NVIDIA API error: {response.status} - {error_text}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"NVIDIA API connection error: {str(e)}")
            raise Exception(f"Connection error: {str(e)}")
        except Exception as e:
            logger.error(f"NVIDIA API error: {str(e)}")
            raise
    
    async def chat_completion_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion from NVIDIA API
        
        Yields:
            Chunks of text as they arrive
        """
        url = f"{self.base_url}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream"
        }
        
        payload = {
            "model": model or self.model,
            "messages": messages,
            "max_tokens": kwargs.get('max_tokens', self.max_tokens),
            "temperature": kwargs.get('temperature', self.temperature),
            "top_p": kwargs.get('top_p', self.top_p),
            "stream": True
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    if response.status == 200:
                        async for line in response.content:
                            line = line.decode('utf-8').strip()
                            if line.startswith('data: '):
                                data = line[6:]
                                if data == '[DONE]':
                                    break
                                try:
                                    chunk = json.loads(data)
                                    content = chunk['choices'][0]['delta'].get('content', '')
                                    if content:
                                        yield content
                                except json.JSONDecodeError:
                                    continue
                    else:
                        error_text = await response.text()
                        logger.error(f"NVIDIA streaming error: {response.status} - {error_text}")
                        raise Exception(f"NVIDIA streaming error: {response.status}")
                        
        except Exception as e:
            logger.error(f"NVIDIA streaming error: {str(e)}")
            raise
    
    async def generate_content(
        self,
        prompt: str,
        system_message: str = "You are a helpful AI assistant.",
        **kwargs
    ) -> str:
        """
        Generate content from a single prompt
        
        Args:
            prompt: User prompt
            system_message: System instruction
            **kwargs: Additional parameters
            
        Returns:
            Generated text content
        """
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.chat_completion(messages, **kwargs)
        
        try:
            content = response['choices'][0]['message']['content']
            return content
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to extract content from response: {response}")
            raise Exception(f"Invalid response format: {str(e)}")
    
    async def generate_article(
        self,
        topic: str,
        outline: str,
        sources: List[str],
        category: str,
        **kwargs
    ) -> Dict:
        """
        Generate a complete article
        
        Args:
            topic: Article topic/title
            outline: Article outline
            sources: List of source URLs
            category: Article category
            
        Returns:
            Dict with title, content, summary, etc.
        """
        system_prompt = """You are an expert technology writer and researcher for SentinelReign, 
a cutting-edge technology intelligence platform. Your writing style is:
- Authoritative and well-researched
- Clear and accessible to technical audiences
- Fact-based with proper citations
- Engaging and informative
- SEO-optimized naturally

Always write comprehensive, detailed content that demonstrates deep understanding."""

        user_prompt = f"""Write a comprehensive article about: {topic}

Category: {category}

Sources to reference:
{chr(10).join(f'- {source}' for source in sources)}

Article Outline:
{outline}

Requirements:
1. Write a compelling title (under 70 characters)
2. Create a meta description (150-160 characters)
3. Write an engaging introduction
4. Develop detailed sections following the outline
5. Include technical details and examples
6. Add a conclusion with key takeaways
7. Suggest 5-10 relevant tags

Format the response as JSON with these fields:
{{
    "title": "...",
    "meta_description": "...",
    "summary": "...",
    "content": "...",
    "tags": ["...", "..."]
}}

Use Markdown formatting in the content field for headings, lists, code blocks, etc."""

        try:
            response_text = await self.generate_content(
                user_prompt,
                system_message=system_prompt,
                **kwargs
            )
            
            # Parse JSON response
            try:
                # Try to extract JSON from response
                start_idx = response_text.find('{')
                end_idx = response_text.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = response_text[start_idx:end_idx]
                    article_data = json.loads(json_str)
                    return article_data
                else:
                    raise ValueError("No JSON found in response")
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON: {e}")
                # Return structured response even if JSON parsing fails
                return {
                    "title": topic,
                    "meta_description": f"Comprehensive analysis of {topic}",
                    "summary": response_text[:500],
                    "content": response_text,
                    "tags": [category.lower().replace(' ', '-')]
                }
                
        except Exception as e:
            logger.error(f"Article generation failed: {str(e)}")
            raise
    
    async def analyze_threat(self, threat_name: str, technical_details: str) -> Dict:
        """
        Analyze a cybersecurity threat
        
        Args:
            threat_name: Name of the threat
            technical_details: Technical information about the threat
            
        Returns:
            Analysis with IOCs, mitigation, etc.
        """
        system_prompt = """You are a senior cybersecurity analyst specializing in threat intelligence.
Provide detailed, accurate threat analysis including technical details, indicators of compromise,
and actionable mitigation strategies."""

        user_prompt = f"""Analyze this cybersecurity threat:

Threat Name: {threat_name}

Technical Details:
{technical_details}

Provide a comprehensive analysis including:
1. Threat overview and classification
2. Technical working mechanism
3. Attack vectors used
4. Indicators of Compromise (IOCs) - IPs, domains, hashes, file paths
5. Affected systems and software
6. Mitigation and defense strategies
7. Detection methods

Format as JSON with fields:
{{
    "overview": "...",
    "classification": "...",
    "mechanism": "...",
    "attack_vectors": ["...", "..."],
    "iocs": {{"ips": [], "domains": [], "hashes": [], "file_paths": []}},
    "affected_systems": ["...", "..."],
    "mitigation": ["...", "..."],
    "detection": ["...", "..."]
}}"""

        response_text = await self.generate_content(
            user_prompt,
            system_message=system_prompt,
            **{}
        )
        
        try:
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "overview": response_text,
            "classification": "Unknown",
            "mechanism": "Analysis pending",
            "attack_vectors": [],
            "iocs": {"ips": [], "domains": [], "hashes": [], "file_paths": []},
            "affected_systems": [],
            "mitigation": [],
            "detection": []
        }
    
    def is_available(self) -> bool:
        """Check if NVIDIA API is configured and available"""
        return bool(self.api_key and self.api_key != "your-nvidia-api-key")


# Global client instance
nvidia_client = NVIDIAClient()


def get_nvidia_client() -> NVIDIAClient:
    """Get the NVIDIA client instance"""
    return nvidia_client
