"""
External GPT Researcher Client

This module provides an HTTP client for connecting to an externally hosted
GPT Researcher instance, allowing the MCP server to delegate research tasks
to a remote server instead of running them locally.
"""

import os
import logging
from typing import Dict, Any, List, Optional
import httpx

logger = logging.getLogger(__name__)


class ExternalGPTResearcherClient:
    """
    HTTP client for connecting to an external GPT Researcher server.

    This client mimics the interface of the local GPTResearcher class
    but makes HTTP requests to a remote instance instead.
    """

    def __init__(self, query: str, base_url: Optional[str] = None, timeout: int = 300):
        """
        Initialize the external client.

        Args:
            query: The research query or topic
            base_url: The base URL of the external GPT Researcher server
            timeout: Request timeout in seconds (default: 300s/5min for research)
        """
        self.query = query
        self.base_url = base_url or os.getenv("GPTR_EXTERNAL_URL", "http://localhost:8000")
        self.timeout = timeout
        self.context = None
        self.sources = []
        self.source_urls = []

        # Validate base URL
        if not self.base_url:
            raise ValueError("GPTR_EXTERNAL_URL environment variable must be set")

        # Remove trailing slash
        self.base_url = self.base_url.rstrip('/')

        logger.info(f"Initialized external client connecting to: {self.base_url}")

    async def conduct_research(self) -> None:
        """
        Conduct research by calling the external GPT Researcher API.

        This method should be called before accessing context or sources.
        """
        endpoint = f"{self.base_url}/api/research"

        payload = {
            "query": self.query,
            "report_type": "research_report",
            "report_source": "web"
        }

        logger.info(f"Sending research request to {endpoint}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(endpoint, json=payload)
                response.raise_for_status()

                data = response.json()

                # Store the results
                self.context = data.get("context", "")
                self.sources = data.get("sources", [])
                self.source_urls = data.get("source_urls", [])

                logger.info(f"Research completed successfully. Found {len(self.sources)} sources")

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error during research: {e.response.status_code} - {e.response.text}")
            raise Exception(f"External research failed: {e.response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"Request error during research: {str(e)}")
            raise Exception(f"Failed to connect to external researcher: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during research: {str(e)}")
            raise

    async def quick_search(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Perform a quick search using the external API.

        Args:
            query: Optional query (defaults to self.query if not provided)

        Returns:
            List of search results
        """
        search_query = query or self.query
        endpoint = f"{self.base_url}/api/search"

        payload = {
            "query": search_query
        }

        logger.info(f"Sending quick search request to {endpoint}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(endpoint, json=payload)
                response.raise_for_status()

                data = response.json()
                return data.get("results", [])

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error during quick search: {e.response.status_code}")
            raise Exception(f"External quick search failed: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Error during quick search: {str(e)}")
            raise

    async def write_report(self, custom_prompt: Optional[str] = None) -> str:
        """
        Generate a report using the external API.

        Args:
            custom_prompt: Optional custom prompt for report generation

        Returns:
            Generated report content
        """
        endpoint = f"{self.base_url}/api/report"

        payload = {
            "query": self.query,
            "context": self.context,
            "custom_prompt": custom_prompt
        }

        logger.info(f"Sending report generation request to {endpoint}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(endpoint, json=payload)
                response.raise_for_status()

                data = response.json()
                return data.get("report", "")

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error during report generation: {e.response.status_code}")
            raise Exception(f"External report generation failed: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Error during report generation: {str(e)}")
            raise

    def get_research_context(self) -> str:
        """
        Get the research context.

        Returns:
            The research context string
        """
        if self.context is None:
            logger.warning("Context requested but research hasn't been conducted yet")
            return ""
        return self.context

    def get_research_sources(self) -> List[Dict[str, Any]]:
        """
        Get the research sources.

        Returns:
            List of source dictionaries
        """
        return self.sources

    def get_source_urls(self) -> List[str]:
        """
        Get the source URLs.

        Returns:
            List of source URL strings
        """
        return self.source_urls

    def get_costs(self) -> Dict[str, float]:
        """
        Get the research costs (if available from external API).

        Returns:
            Dictionary with cost information
        """
        # This would need to be implemented based on your external API
        return {"total_cost": 0.0}

    async def health_check(self) -> bool:
        """
        Check if the external GPT Researcher server is reachable.

        Returns:
            True if server is healthy, False otherwise
        """
        endpoint = f"{self.base_url}/health"

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(endpoint)
                response.raise_for_status()
                logger.info(f"External server health check passed: {self.base_url}")
                return True
        except Exception as e:
            logger.error(f"External server health check failed: {str(e)}")
            return False
