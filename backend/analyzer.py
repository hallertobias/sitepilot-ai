from bs4 import BeautifulSoup
import httpx

async def fetch_website(url: str) -> str:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text

def analyze_html(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    title = soup.find("title")
    description = soup.find("meta", attrs={"name": "description"})
    headings = soup.find_all("h1")
    images = soup.find_all("img")

    images_without_alt = [
        image for image in images if not image.has_attr("alt")
    ]

    return {
        "title": title.get_text(strip=True) if title else None,
        "meta_description": description.get("content") if description else None,
        "h1_count": len(headings),
        "image_count": len(images),
        "images_without_alt": len(images_without_alt)
    }