from html import escape

from kufar_client import FILTER_URL, Listing

TELEGRAM_MAX_LENGTH = 4096


def _format_price(listing: Listing) -> str:
    parts: list[str] = []
    if listing.price_usd is not None:
        usd = int(listing.price_usd) if listing.price_usd == int(listing.price_usd) else listing.price_usd
        parts.append(f"{usd} $")
    if listing.price_byn is not None:
        byn = int(listing.price_byn) if listing.price_byn == int(listing.price_byn) else listing.price_byn
        parts.append(f"{byn} BYN")
    return " / ".join(parts) if parts else "цена не указана"


def _format_details(listing: Listing) -> str:
    parts: list[str] = []
    if listing.rooms:
        parts.append(f"{listing.rooms} комн")
    if listing.size:
        parts.append(f"{listing.size} м²")
    return " · ".join(parts)


def format_listing_block(index: int, listing: Listing) -> str:
    lines = [f"{index}. {_format_price(listing)}"]
    details = _format_details(listing)
    if details:
        lines[0] += f" · {details}"

    if listing.address:
        lines.append(f"   {escape(listing.address)}")

    title = listing.subject or listing.body_short
    if title:
        lines.append(f"   {escape(title[:200])}")

    lines.append(
        f'   <a href="{escape(listing.ad_link, quote=True)}">{escape(listing.ad_link)}</a>'
    )
    return "\n".join(lines)


def format_startup_message(
    total: int,
    sample: Listing | None,
    poll_min: int,
    poll_max: int,
    seed_on_start: bool,
) -> str:
    poll_min_min = poll_min // 60
    poll_max_min = poll_max // 60
    seed_note = (
        "При первом запуске сохраню текущие объявления без уведомлений."
        if seed_on_start
        else "Новые объявления буду отправлять сразу."
    )

    lines = [
        "<b>Kufar-нотификатор запущен</b>",
        "",
        "<b>Фильтр:</b>",
        "• Минск, аренда квартир",
        "• 2–3 комнаты",
        "• до 550 $",
        f'• <a href="{escape(FILTER_URL, quote=True)}">открыть на Kufar</a>',
        "",
        f"Kufar API: OK, сейчас <b>{total}</b> объявлений по фильтру",
        f"Опрос: каждые {poll_min_min}–{poll_max_min} мин",
        seed_note,
    ]

    if sample:
        lines.extend(["", "<b>Последнее объявление по фильтру:</b>", format_listing_block(1, sample)])

    return "\n".join(lines)


def format_batch_message(listings: list[Listing]) -> list[str]:
    if not listings:
        return []

    header = f"Новые квартиры на Kufar ({len(listings)})"
    messages: list[str] = []
    current = header

    for index, listing in enumerate(listings, start=1):
        block = format_listing_block(index, listing)
        candidate = f"{current}\n\n{block}" if current else block
        if len(candidate) > TELEGRAM_MAX_LENGTH and current != header:
            messages.append(current)
            current = f"{header} (продолжение)\n\n{block}"
        elif len(candidate) > TELEGRAM_MAX_LENGTH:
            messages.append(candidate[:TELEGRAM_MAX_LENGTH])
            current = ""
        else:
            current = candidate

    if current:
        messages.append(current)

    return messages
