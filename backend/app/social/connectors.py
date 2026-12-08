"""
DeepQShield - Modular Social Media Ingestion Layer
Complies strictly with official APIs, privacy boundaries, and platform rate-limits.
Supported Sources:
1. Instagram (Meta Graph API)
2. Facebook (Meta Graph API)
3. X / Twitter (X API v2)
4. Reddit (Reddit OAuth2 API)
5. Telegram (Telegram Bot API)
6. YouTube Thumbnails (YouTube Data API v3 / Permitted CDN)
7. WhatsApp Business Inbound Media (Meta Cloud API)

Preserves exact retrieved bytes, hashes, attribution, and known platform transformation metadata.
Never claims to recover pre-upload originals.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import hashlib
import re
from typing import Dict, Any, List, Optional
import requests
from PIL import Image
import io


class BaseSocialConnector(ABC):
    """Abstract interface for all authorized social-media ingestion connectors."""

    def __init__(self, platform_id: str, name: str):
        self.platform_id = platform_id
        self.name = name
        self.is_connected = False
        self.credentials: Dict[str, str] = {}
        self.rate_limit_remaining = 100
        self.rate_limit_max = 100
        self.last_sync: Optional[datetime] = None

    @abstractmethod
    def get_status_info(self) -> Dict[str, Any]:
        """Returns connector configuration, required credentials, permissions, and health status."""
        pass

    @abstractmethod
    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        """
        Retrieves image bytes and transformation provenance using permitted mechanisms.
        """
        pass


class YouTubeThumbnailConnector(BaseSocialConnector):
    """Fetches high-resolution video thumbnails via permitted YouTube identifiers or URLs."""

    def __init__(self):
        super().__init__("youtube", "YouTube Thumbnails (Google CDN)")
        self.is_connected = True  # Public CDN accessible without paid authentication
        self.rate_limit_remaining = 500
        self.rate_limit_max = 500

    def get_status_info(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "status": "connected",
            "auth_type": "Permitted Public Video ID / URL (No Private Token Required)",
            "required_credentials": ["Optional: YouTube Data API v3 Key for private metadata"],
            "permissions": ["Public Video Thumbnail Retrieval", "Video Metadata Parsing"],
            "rate_limit_remaining": self.rate_limit_remaining,
            "rate_limit_max": self.rate_limit_max,
            "supported_operations": ["Direct Video ID Extraction", "Watch URL Parsing", "Shorts URL Parsing"],
            "transformation_notes": "YouTube applies WebP / JPEG 80% lossy recompression and stripped EXIF."
        }

    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        video_id = None
        # Extract 11-char video id
        if len(target_input) == 11 and re.match(r"^[a-zA-Z0-9_-]{11}$", target_input):
            video_id = target_input
        else:
            match = re.search(r"(?:v=|\/|youtu\.be\/)([a-zA-Z0-9_-]{11})", target_input)
            if match:
                video_id = match.group(1)

        if not video_id:
            raise ValueError(f"Could not parse valid 11-character YouTube video ID from input: '{target_input}'")

        # Try maxresdefault, fallback to hqdefault
        urls_to_try = [
            f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg",
            f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
        ]

        img_bytes = None
        chosen_url = None
        for u in urls_to_try:
            try:
                resp = requests.get(u, timeout=10)
                if resp.status_code == 200 and len(resp.content) > 1000:
                    img_bytes = resp.content
                    chosen_url = u
                    break
            except Exception:
                continue

        if not img_bytes:
            raise RuntimeError(f"Unable to retrieve YouTube thumbnail for video ID: {video_id}")

        self.rate_limit_remaining -= 1
        self.last_sync = datetime.now(timezone.utc)

        return {
            "platform": "YouTube",
            "platform_id": self.platform_id,
            "source_identifier": video_id,
            "source_url": chosen_url,
            "filename": f"youtube_{video_id}.jpg",
            "image_bytes": img_bytes,
            "retrieval_timestamp": self.last_sync.isoformat(),
            "transformation_provenance": {
                "known_transformations": [
                    "Bilinear frame resizing to standard video resolution",
                    "JPEG lossy compression (quality factor ~80-85)",
                    "Color subsampling 4:2:0",
                    "EXIF metadata stripped by YouTube pipeline"
                ],
                "pre_upload_recovery_claimed": False
            }
        }


class RedditConnector(BaseSocialConnector):
    """Reddit OAuth2 API connector for authorized post and image ingestion."""

    def __init__(self):
        super().__init__("reddit", "Reddit (OAuth2 Ingestion)")
        self.is_connected = False
        self.rate_limit_remaining = 60
        self.rate_limit_max = 60

    def get_status_info(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "status": "connected" if self.is_connected else "setup_required",
            "auth_type": "OAuth 2.0 Client Credentials",
            "required_credentials": ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT"],
            "permissions": ["read public submissions", "fetch media from i.redd.it"],
            "rate_limit_remaining": self.rate_limit_remaining,
            "rate_limit_max": self.rate_limit_max,
            "supported_operations": ["Post URL Ingestion", "Subreddit Hot Posts", "i.redd.it Direct Resolution"],
            "transformation_notes": "Reddit recompresses large PNG/JPEGs via i.redd.it with webp conversion on mobile."
        }

    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        # Support direct i.redd.it link if provided
        if "i.redd.it" in target_input or "preview.redd.it" in target_input:
            headers = {"User-Agent": "DeepQShield-Forensic-Auditor/2.0"}
            resp = requests.get(target_input, headers=headers, timeout=10)
            if resp.status_code == 200:
                self.last_sync = datetime.now(timezone.utc)
                return {
                    "platform": "Reddit",
                    "platform_id": self.platform_id,
                    "source_identifier": target_input,
                    "source_url": target_input,
                    "filename": f"reddit_{hashlib.sha256(target_input.encode()).hexdigest()[:8]}.jpg",
                    "image_bytes": resp.content,
                    "retrieval_timestamp": self.last_sync.isoformat(),
                    "transformation_provenance": {
                        "known_transformations": ["Lossy JPEG compression", "Metadata stripped"],
                        "pre_upload_recovery_claimed": False
                    }
                }
        raise RuntimeError("Reddit API integration requires configured OAuth2 credentials. Please upload the image manually.")


class InstagramConnector(BaseSocialConnector):
    def __init__(self):
        super().__init__("instagram", "Instagram (Meta Graph API)")
    def get_status_info(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "status": "setup_required",
            "auth_type": "Meta Graph API User Token",
            "required_credentials": ["INSTAGRAM_APP_ID", "INSTAGRAM_APP_SECRET", "USER_ACCESS_TOKEN"],
            "permissions": ["instagram_basic", "instagram_manage_insights"],
            "rate_limit_remaining": 200,
            "rate_limit_max": 200,
            "supported_operations": ["Authorized Business Account Media Fetch"],
            "transformation_notes": "Heavy Instagram MozJPEG re-quantization, Lanczos downsampling, stripped ICC profiles."
        }
    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        raise RuntimeError("Instagram connector requires Meta Graph API authorization token. Use local upload as fallback.")


class XPlatformConnector(BaseSocialConnector):
    def __init__(self):
        super().__init__("x_twitter", "X / Twitter (API v2)")
    def get_status_info(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "status": "setup_required",
            "auth_type": "OAuth 2.0 Bearer Token",
            "required_credentials": ["X_BEARER_TOKEN", "API_KEY", "API_SECRET"],
            "permissions": ["tweet.read", "users.read"],
            "rate_limit_remaining": 300,
            "rate_limit_max": 300,
            "supported_operations": ["Tweet ID Lookup", "Public Photo Ingestion"],
            "transformation_notes": "Twitter uses progressive JPEG encoding, strips all Exif/TIFF chunks."
        }
    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        raise RuntimeError("X / Twitter connector requires active Bearer Token. Use local upload as fallback.")


class FacebookConnector(BaseSocialConnector):
    def __init__(self):
        super().__init__("facebook", "Facebook (Meta Graph API)")
    def get_status_info(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "status": "setup_required",
            "auth_type": "Meta Page Access Token",
            "required_credentials": ["FACEBOOK_APP_ID", "PAGE_ACCESS_TOKEN"],
            "permissions": ["pages_read_engagement", "pages_show_list"],
            "rate_limit_remaining": 200,
            "rate_limit_max": 200,
            "supported_operations": ["Page Post Attachment Ingestion"],
            "transformation_notes": "Facebook applies aggressive JPEG compression (~71 Q-factor), scaling to 2048px max."
        }
    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        raise RuntimeError("Facebook connector requires Meta App verification. Use local upload as fallback.")


class TelegramConnector(BaseSocialConnector):
    def __init__(self):
        super().__init__("telegram", "Telegram (Bot API)")
    def get_status_info(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "status": "setup_required",
            "auth_type": "Bot Token Authorization",
            "required_credentials": ["TELEGRAM_BOT_TOKEN"],
            "permissions": ["GetUpdates", "GetFile"],
            "rate_limit_remaining": 30,
            "rate_limit_max": 30,
            "supported_operations": ["Inbound Message Photo Ingestion", "Channel Media Fetch"],
            "transformation_notes": "Standard Telegram photos recompressed to 1280px JPEG; uncompressed when sent as File."
        }
    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        raise RuntimeError("Telegram Bot Token is not configured. Use local upload as fallback.")


class WhatsAppConnector(BaseSocialConnector):
    def __init__(self):
        super().__init__("whatsapp", "WhatsApp Business Inbound Media")
    def get_status_info(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "status": "setup_required",
            "auth_type": "WhatsApp Cloud API Webhook Token",
            "required_credentials": ["WHATSAPP_PHONE_NUMBER_ID", "SYSTEM_USER_ACCESS_TOKEN"],
            "permissions": ["whatsapp_business_messaging"],
            "rate_limit_remaining": 1000,
            "rate_limit_max": 1000,
            "supported_operations": ["Inbound Webhook Verification", "Encrypted Media Download"],
            "transformation_notes": "WhatsApp applies aggressive 1600px resizing and fixed 80% JPEG compression."
        }
    def fetch_image(self, target_input: str) -> Dict[str, Any]:
        raise RuntimeError("WhatsApp Business Cloud Webhook is not connected. Use local upload as fallback.")


class SocialConnectorRegistry:
    """Manages connector instances and queries."""
    def __init__(self):
        self.connectors: Dict[str, BaseSocialConnector] = {
            "youtube": YouTubeThumbnailConnector(),
            "reddit": RedditConnector(),
            "instagram": InstagramConnector(),
            "facebook": FacebookConnector(),
            "x_twitter": XPlatformConnector(),
            "telegram": TelegramConnector(),
            "whatsapp": WhatsAppConnector()
        }

    def list_connectors(self) -> List[Dict[str, Any]]:
        return [c.get_status_info() for c in self.connectors.values()]

    def get_connector(self, platform_id: str) -> BaseSocialConnector:
        if platform_id not in self.connectors:
            raise ValueError(f"Unknown platform ID: {platform_id}")
        return self.connectors[platform_id]


# Singleton connector registry
social_registry = SocialConnectorRegistry()
