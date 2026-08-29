from dataclasses import dataclass
from typing import Any

import httpx

DEFAULT_SEARCH_URL = "https://api.kufar.by/search-api/v2/search/rendered-paginated"
FILTER_URL = (
    "https://re.kufar.by/l/minsk/snyat/kvartiru"
    "?cur=USD&prc=r%3A0%2C550&rms=v.or%3A2%2C3"
)

SEARCH_PARAMS = {
    "cat": "1010",
    "typ": "let",
    "cur": "USD",
    "prc": "r:0,550",
    "rms": "v.or:2,3",
    "gtsy": "country-belarus~province-minsk~locality-minsk",
    "lang": "ru",
    "sort": "lst.d",
    "size": "30",
}

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
    "Origin": "https://re.kufar.by",
    "Referer": "https://re.kufar.by/",
}


@dataclass(frozen=True)
class SearchResult:
    listings: list["Listing"]
    total: int


@dataclass(frozen=True)
class Listing:
    ad_id: int
    list_time: str
    subject: str
    body_short: str
    ad_link: str
    price_usd: float | None
    price_byn: float | None
    rooms: str | None
    size: str | None
    address: str | None


def _param_value(ad: dict[str, Any], key: str) -> str | None:
    for param in ad.get("ad_parameters", []):
        if param.get("p") == key:
            value = param.get("v") or param.get("vl")
            if value:
                return str(value)
    return None


def _account_address(ad: dict[str, Any]) -> str | None:
    for param in ad.get("account_parameters", []):
        if param.get("p") == "address":
            value = param.get("v")
            if value:
                return str(value)
    return None


def _parse_price(raw: str | int | float | None) -> float | None:
    if raw is None:
        return None
    try:
        return int(raw) / 100
    except (TypeError, ValueError):
        return None


def parse_listing(ad: dict[str, Any]) -> Listing:
    return Listing(
        ad_id=int(ad["ad_id"]),
        list_time=str(ad.get("list_time", "")),
        subject=str(ad.get("subject", "")).strip(),
        body_short=str(ad.get("body_short", "")).strip(),
        ad_link=str(ad.get("ad_link", "")),
        price_usd=_parse_price(ad.get("price_usd")),
        price_byn=_parse_price(ad.get("price_byn")),
        rooms=_param_value(ad, "rooms"),
        size=_param_value(ad, "size"),
        address=_account_address(ad),
    )


class KufarClient:
    def __init__(
        self,
        search_url: str = DEFAULT_SEARCH_URL,
        timeout: float = 30.0,
    ) -> None:
        self.search_url = search_url
        self.timeout = timeout

    def fetch(self) -> SearchResult:
        with httpx.Client(timeout=self.timeout, headers=DEFAULT_HEADERS) as client:
            response = client.get(self.search_url, params=SEARCH_PARAMS)
            response.raise_for_status()
            data = response.json()

        ads = data.get("ads", [])
        listings = [parse_listing(ad) for ad in ads]
        total = int(data.get("total", len(listings)))
        return SearchResult(listings=listings, total=total)

    def fetch_listings(self) -> list[Listing]:
        return self.fetch().listings
