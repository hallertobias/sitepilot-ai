import asyncio
import httpx

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from analyzer import public_request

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

async def check_link(url: str) -> dict:
    try:
        response, _ = await public_request(url, "HEAD")

        if response.status_code == 405:
            response, _ = await public_request(url)

        return {
            "url": url,
            "status": response.status_code
        }

    except (httpx.HTTPError, ValueError, OSError, TimeoutError):
        return {
            "url": url,
            "status": None
        }


async def check_links(html: str, base_url: str) -> list[dict]:
    links = extract_links(html, base_url)

    results = await asyncio.gather(
        *(check_link(url) for url in links)
    )

    return [
        result for result in results
        if result["status"] in (404, 410)
    ]