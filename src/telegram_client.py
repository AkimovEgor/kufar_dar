import httpx


class TelegramClient:
    def __init__(self, bot_token: str, chat_id: str, timeout: float = 30.0) -> None:
        self.api_url = f"https://api.telegram.org/bot{bot_token}"
        self.chat_id = chat_id
        self.timeout = timeout

    def send_message(self, text: str) -> None:
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.api_url}/sendMessage",
                json={
                    "chat_id": self.chat_id,
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
            )
            response.raise_for_status()

    def send_messages(self, messages: list[str]) -> None:
        for message in messages:
            self.send_message(message)
