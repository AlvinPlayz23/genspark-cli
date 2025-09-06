from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import os
import requests


@dataclass
class ProviderConfig:
    provider: str
    api_key: str
    model: str
    endpoint: Optional[str] = None

    @staticmethod
    def from_env(provider_override: Optional[str] = None) -> 'ProviderConfig':
        provider = provider_override or os.getenv('GSCLI_PROVIDER', 'openai')
        if provider == 'openai':
            return ProviderConfig(
                provider='openai',
                api_key=os.environ.get('OPENAI_API_KEY', ''),
                model=os.environ.get('GSCLI_OPENAI_MODEL', 'gpt-4o-mini'),
                endpoint=os.environ.get('OPENAI_BASE_URL')
            )
        elif provider == 'openrouter':
            return ProviderConfig(
                provider='openrouter',
                api_key=os.environ.get('OPENROUTER_API_KEY', ''),
                model=os.environ.get('GSCLI_OPENROUTER_MODEL', 'anthropic/claude-3.5-sonnet'),
                endpoint=os.environ.get('OPENROUTER_BASE_URL', 'https://openrouter.ai/api/v1')
            )
        else:
            # Generic OpenAI-compatible endpoint
            return ProviderConfig(
                provider=provider,
                api_key=os.environ.get('GSCLI_API_KEY', ''),
                model=os.environ.get('GSCLI_MODEL', 'gpt-4o-mini'),
                endpoint=os.environ.get('GSCLI_BASE_URL')
            )


class Provider:
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        raise NotImplementedError


class OpenAICompatibleProvider(Provider):
    def __init__(self, cfg: ProviderConfig):
        self.cfg = cfg
        base = cfg.endpoint or 'https://api.openai.com/v1'
        self.chat_url = base.rstrip('/') + '/chat/completions'

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        headers = {
            'Authorization': f'Bearer {self.cfg.api_key}',
            'Content-Type': 'application/json',
        }
        payload = {
            'model': self.cfg.model,
            'messages': messages,
            'temperature': kwargs.get('temperature', 0.2),
        }
        resp = requests.post(self.chat_url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data['choices'][0]['message']['content']


class OpenRouterProvider(Provider):
    def __init__(self, cfg: ProviderConfig):
        self.cfg = cfg
        self.base = cfg.endpoint or 'https://openrouter.ai/api/v1'

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        headers = {
            'Authorization': f'Bearer {self.cfg.api_key}',
            'Content-Type': 'application/json',
        }
        payload = {
            'model': self.cfg.model,
            'messages': messages,
        }
        resp = requests.post(f"{self.base}/chat/completions", headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        return resp.json()['choices'][0]['message']['content']


class ProviderFactory:
    @staticmethod
    def create(cfg: ProviderConfig) -> Provider:
        if cfg.provider == 'openrouter':
            return OpenRouterProvider(cfg)
        # default to OpenAI-compatible
        return OpenAICompatibleProvider(cfg)
