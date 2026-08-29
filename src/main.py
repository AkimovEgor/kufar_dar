import logging
import os
import random
import sys
import time
from pathlib import Path

import httpx

from formatter import format_batch_message, format_startup_message
from kufar_client import KufarClient, Listing
from storage import Storage
from telegram_client import TelegramClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

MAX_BACKOFF_SECONDS = 1800


def env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    return int(value)


def load_config() -> dict:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN is required")
    if not chat_id:
        raise ValueError("TELEGRAM_CHAT_ID is required")

    return {
        "bot_token": bot_token,
        "chat_id": chat_id,
        "poll_min": env_int("POLL_MIN_SECONDS", 300),
        "poll_max": env_int("POLL_MAX_SECONDS", 900),
        "seed_on_start": env_bool("SEED_ON_START", True),
        "send_startup_message": env_bool("SEND_STARTUP_MESSAGE", True),
        "search_url": os.getenv(
            "KUFAR_SEARCH_URL",
            "https://api.kufar.by/search-api/v2/search/rendered-paginated",
        ),
        "db_path": os.getenv("DB_PATH", "/data/seen_ads.db"),
    }


def find_new_listings(storage: Storage, listings: list[Listing]) -> list[Listing]:
    new_ids = storage.filter_new([listing.ad_id for listing in listings])
    new_id_set = set(new_ids)
    return [listing for listing in listings if listing.ad_id in new_id_set]


def seed_listings(storage: Storage, listings: list[Listing]) -> None:
    storage.add_ads([(listing.ad_id, listing.list_time) for listing in listings])
    logger.info("Seeded %s existing listings", len(listings))


def process_cycle(
    kufar: KufarClient,
    storage: Storage,
    telegram: TelegramClient,
    seed_on_start: bool,
) -> None:
    listings = kufar.fetch_listings()
    logger.info("Fetched %s listings from Kufar", len(listings))

    if seed_on_start and storage.is_empty():
        seed_listings(storage, listings)
        return

    new_listings = find_new_listings(storage, listings)
    if not new_listings:
        logger.info("No new listings")
        storage.add_ads([(listing.ad_id, listing.list_time) for listing in listings])
        return

    new_listings.sort(key=lambda item: item.list_time, reverse=True)
    messages = format_batch_message(new_listings)
    logger.info("Sending %s new listing(s) in %s message(s)", len(new_listings), len(messages))
    telegram.send_messages(messages)
    storage.add_ads([(listing.ad_id, listing.list_time) for listing in listings])


def send_startup_message(
    kufar: KufarClient,
    telegram: TelegramClient,
    poll_min: int,
    poll_max: int,
    seed_on_start: bool,
) -> None:
    result = kufar.fetch()
    sample = result.listings[0] if result.listings else None
    message = format_startup_message(
        total=result.total,
        sample=sample,
        poll_min=poll_min,
        poll_max=poll_max,
        seed_on_start=seed_on_start,
    )
    telegram.send_message(message)
    logger.info("Startup test message sent (%s listings on filter)", result.total)


def sleep_with_jitter(poll_min: int, poll_max: int) -> None:
    delay = random.randint(poll_min, poll_max)
    logger.info("Sleeping for %s seconds", delay)
    time.sleep(delay)


def run() -> None:
    config = load_config()
    kufar = KufarClient(search_url=config["search_url"])
    storage = Storage(config["db_path"])
    telegram = TelegramClient(config["bot_token"], config["chat_id"])

    if config["poll_min"] > config["poll_max"]:
        raise ValueError("POLL_MIN_SECONDS must be <= POLL_MAX_SECONDS")

    Path(config["db_path"]).parent.mkdir(parents=True, exist_ok=True)
    logger.info("Notifier started (poll %s-%ss)", config["poll_min"], config["poll_max"])

    if config["send_startup_message"]:
        send_startup_message(
            kufar=kufar,
            telegram=telegram,
            poll_min=config["poll_min"],
            poll_max=config["poll_max"],
            seed_on_start=config["seed_on_start"],
        )

    backoff = config["poll_max"]

    while True:
        try:
            process_cycle(
                kufar=kufar,
                storage=storage,
                telegram=telegram,
                seed_on_start=config["seed_on_start"],
            )
            backoff = config["poll_max"]
            sleep_with_jitter(config["poll_min"], config["poll_max"])
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status in {429, 500, 502, 503, 504}:
                logger.warning("Kufar/Telegram HTTP %s, backing off %ss", status, backoff)
                time.sleep(backoff)
                backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)
                continue
            logger.exception("Fatal HTTP error")
            raise
        except httpx.HTTPError:
            logger.warning("Network error, backing off %ss", backoff)
            time.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)
        except Exception:
            logger.exception("Unexpected error")
            time.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)


if __name__ == "__main__":
    run()
