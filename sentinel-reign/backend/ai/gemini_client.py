"""
Gemini AI Client with OAuth Integration
Fallback AI model when NVIDIA API is unavailable
"""

import os
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from pathlib import Path
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


class GeminiClient:
    """Client for Google Gemini AI with OAuth authentication"""
    
    def __init__(self):
        self.client_id = settings.GEMINI_CLIENT_ID
        self.client_secret = settings.GEMINI_CLIENT_SECRET
        self.redirect_uri = settings.GEMINI_REDIRECT_URI
        self.model_name = settings.GEMINI_MODEL
        self.token_file = Path("config/gemma_tokens.json")
        self.access_token = None
        self.token_expiry = None
        self._client = None
    
    def _load_tokens(self) -> Optional[Dict]:
        """Load stored OAuth tokens"""
        if self.token_file.exists():
            try:
                with open(self.token_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load tokens: {e}")
        return None
    
    def _save_tokens(self, tokens: Dict):
        """Save OAuth tokens to file"""
        try:
            self.token_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_file, 'w') as f:
                json.dump(tokens, f, indent=2)
            logger.info("Tokens saved successfully")
        except Exception as e:
            logger.error(f"Failed to save tokens: {e}")
    
    def get_oauth_url(self) -> str:
        """Generate OAuth authorization URL"""
        from urllib.parse import urlencode
        
        params = {
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'response_type': 'code',
            'scope': 'https://www.googleapis.com/auth/generative-language',
            'access_type': 'offline',
            'prompt': 'consent'
        }
        
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
    
    async def exchange_code_for_token(self, auth_code: str) -> Dict:
        """Exchange authorization code for access token"""
        import aiohttp
        
        token_url = "https://oauth2.googleapis.com/token"
        
        data = {
            'code': auth_code,
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'redirect_uri': self.redirect_uri,
            'grant_type': 'authorization_code'
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=data) as response:
                    if response.status == 200:
                        tokens = await response.json()
                        # Calculate expiry time
                        expires_in = tokens.get('expires_in', 3600)
                        self.token_expiry = datetime.now() + timedelta(seconds=expires_in)
                        tokens['expiry'] = self.token_expiry.isoformat()
                        self.access_token = tokens.get('access_token')
                        self._save_tokens(tokens)
                        return {"success": True, "message": "Authentication successful"}
                    else:
                        error = await response.text()
                        return {"success": False, "error": error}
        except Exception as e:
            logger.error(f"Token exchange failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _ensure_authenticated(self) -> bool:
        """Ensure we have a valid access token"""
        # Try to load existing tokens
        tokens = self._load_tokens()
        
        if tokens:
            # Check if token is still valid
            expiry_str = tokens.get('expiry')
            if expiry_str:
                expiry = datetime.fromisoformat(expiry_str)
                if datetime.now() < expiry:
                    self.access_token = tokens.get('access_token')
                    self.token_expiry = expiry
                    return True
        
        # Check if we have client credentials for service account flow
        if not (self.client_id and self.client_secret):
            return False
        
        return False
    
    async def _refresh_token(self) -> bool:
        """Refresh the access token"""
        import aiohttp
        
        tokens = self._load_tokens()
        if not tokens or 'refresh_token' not in tokens:
            return False
        
        token_url = "https://oauth2.googleapis.com/token"
        
        data = {
            'refresh_token': tokens['refresh_token'],
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'grant_type': 'refresh_token'
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=data) as response:
                    if response.status == 200:
                        new_tokens = await response.json()
                        expires_in = new_tokens.get('expires_in', 3600)
                        self.token_expiry = datetime.now() + timedelta(seconds=expires_in)
                        new_tokens['expiry'] = self.token_expiry.isoformat()
                        # Preserve refresh token
                        new_tokens['refresh_token'] = tokens.get('refresh_token')
                        self.access_token = new_tokens.get('access_token')
                        self._save_tokens(new_tokens)
                        return True
                    else:
                        return False
        except Exception as e:
            logger.error(f"Token refresh failed: {e}")
            return False
    
    async def generate_content(
        self,
        prompt: str,
        system_instruction: str = "You are a helpful AI assistant.",
        **kwargs
    ) -> str:
        """
        Generate content using Gemini API
        
        Args:
            prompt: User prompt
            system_instruction: System instruction
            **kwargs: Additional parameters
            
        Returns:
            Generated text
        """
        # Ensure authenticated
        if not self._ensure_authenticated():
            if not await self._refresh_token():
                raise Exception("Gemini authentication required. Please authenticate in admin panel.")
        
        import aiohttp
        
        url = f"https://generativelanguage.googleapis.com/v1/models/{self.model_name}:generateContent"
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        # Build request body
        contents = [
            {
                "parts": [{"text": f"{system_instruction}\n\n{prompt}"}]
            }
        ]
        
        generation_config = {
            "temperature": kwargs.get('temperature', 0.7),
            "topP": kwargs.get('top_p', 0.9),
            "maxOutputTokens": kwargs.get('max_tokens', 4096),
        }
        
        payload = {
            "contents": contents,
            "generationConfig": generation_config
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=120)
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        try:
                            content = result['candidates'][0]['content']['parts'][0]['text']
                            return content
                        except (KeyError, IndexError) as e:
                            logger.error(f"Failed to extract content: {result}")
                            raise Exception(f"Invalid response format: {str(e)}")
                    else:
                        error_text = await response.text()
                        logger.error(f"Gemini API error: {response.status} - {error_text}")
                        
                        # Handle authentication errors
                        if response.status == 401:
                            self.access_token = None
                            if await self._refresh_token():
                                # Retry once with refreshed token
                                return await self.generate_content(prompt, system_instruction, **kwargs)
                        
                        raise Exception(f"Gemini API error: {response.status}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"Gemini connection error: {e}")
            raise Exception(f"Connection error: {str(e)}")
    
    async def generate_article(
        self,
        topic: str,
        outline: str,
        sources: List[str],
        category: str,
        **kwargs
    ) -> Dict:
        """Generate a complete article using Gemini"""
        
        system_prompt = """You are an expert technology writer for SentinelReign.
Write authoritative, well-researched content that is clear and accessible."""

        user_prompt = f"""Write a comprehensive article about: {topic}

Category: {category}

Sources:
{chr(10).join(f'- {source}' for source in sources)}

Outline:
{outline}

Provide JSON response with: title, meta_description, summary, content, tags"""

        response_text = await self.generate_content(
            user_prompt,
            system_message=system_prompt,
            **kwargs
        )
        
        # Parse JSON response
        try:
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "title": topic,
            "meta_description": f"Analysis of {topic}",
            "summary": response_text[:500],
            "content": response_text,
            "tags": [category.lower().replace(' ', '-')]
        }
    
    def is_available(self) -> bool:
        """Check if Gemini is configured and authenticated"""
        has_credentials = bool(self.client_id and self.client_secret)
        is_authenticated = self._ensure_authenticated()
        return has_credentials and is_authenticated


# Global client instance
gemini_client = GeminiClient()


def get_gemini_client() -> GeminiClient:
    """Get the Gemini client instance"""
    return gemini_client
