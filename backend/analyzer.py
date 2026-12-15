import asyncio
import ipaddress
import socket
import httpx

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit

MAX_HTML_BYTES = 2 * 1024 * 1024


def normalize_url(value: str) -> str:
    value = value.strip()

    if not value or len(value) > 2048:
        raise ValueError("Invalid URL")

    if "://" not in value:
        value = "https://" + value

    parsed = urlsplit(value)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS are allowed")

    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise ValueError("Invalid hostname")

    if parsed.port not in (None, 80, 443):
        raise ValueError("Invalid port")

    if "\\" in value or any(c.isspace() for c in value):
        raise ValueError("Invalid URL")

    return str(httpx.URL(value).copy_with(fragment=None))


async def public_request(url: str, method: str = "GET"):
    url = normalize_url(url)

    for _ in range(6):
        target = httpx.URL(url)
        host = target.raw_host.decode("ascii")
        port = target.port or (443 if target.scheme == "https" else 80)

        addresses = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(
                host, port, type=socket.SOCK_STREAM
            ),
            timeout=5
        )

        ips = [ipaddress.ip_address(a[4][0]) for a in addresses]

        if not ips or any(
            not ip.is_global or ip.is_multicast for ip in ips
        ):
            raise ValueError("Only public websites are allowed")

        ip = next((ip for ip in ips if ip.version == 4), ips[0])
        destination = target.copy_with(host=str(ip))

        async with httpx.AsyncClient(
            timeout=10,
            trust_env=False
        ) as client:
            async with client.stream(
                method,
                destination,
                headers={"Host": target.netloc.decode("ascii"), "Accept-Encoding": "identity"},
                extensions={"sni_hostname": host}
            ) as response:
                if response.has_redirect_location:
                    url = normalize_url(urljoin(url, response.headers["location"]))
                    continue
                if method == "HEAD" or not response.is_success:
                    return response, url
                if response.headers.get("content-encoding", "identity").lower() != "identity":
                    raise ValueError("Unsupported content encoding")
                body = bytearray()
                async for chunk in response.aiter_raw():
                    if len(body) + len(chunk) > MAX_HTML_BYTES:
                        raise ValueError("Website exceeds the 2 MiB download limit")
                    body.extend(chunk)
                return httpx.Response(
                    response.status_code, headers=response.headers,
                    content=bytes(body), request=response.request
                ), url

    raise ValueError("Too many redirects")


async def fetch_website(url: str) -> tuple[str, str]:
    response, final_url = await public_request(url)
    response.raise_for_status()

    if "text/html" not in response.headers.get("content-type", ""):
        raise ValueError("URL does not point to an HTML website")

    return response.text, final_url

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
