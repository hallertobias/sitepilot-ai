import asyncio
import httpx

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


def extract_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = set()

    for tag in soup.find_all("a", href=True):
        url = urljoin(base_url, tag["href"]).split("#")[0]
        parsed = urlparse(url)

        if (
            parsed.scheme == "https"
            and parsed.netloc == urlparse(base_url).netloc
        ):
            links.add(url)

    return sorted(links)[:10]

async def check_link(client: httpx.AsyncClient, url: str) -> dict:
    try:
        response = await client.head(url)

        if response.status_code == 405:
            response = await client.get(url)

        return {
            "url": url,
            "status": response.status_code
        }

    except httpx.RequestError:
        return {
            "url": url,
            "status": None
        }

async def check_links(html: str, base_url: str) -> list[dict]:
    links = extract_links(html, base_url)

    async with httpx.AsyncClient(timeout=5) as client:
        tasks = [check_link(client, url) for url in links]
        results = await asyncio.gather(*tasks)

    return [
        result for result in results
        if result["status"] in (404, 410)
    ]