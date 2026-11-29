"""One embedding per card, read from the vectors M6 stored for its chunks (collection `chunks`)."""

import json
import urllib.request
from collections.abc import Callable
from typing import Any

from scd_analyst.cluster import Vector, normalised
from scd_analyst.store import Unavailable

PAGE = 256
Send = Callable[[str, Any], Any]  # url, body -> the answer's "result"


def post(url: str, body: Any) -> Any:
    if not url.startswith(("http://", "https://")):
        raise ValueError("the vector store address starts with http:// or https://")
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as reply:  # nosec B310
        return json.load(reply)["result"]


class Vectors:
    def __init__(self, base: str, send: Send = post) -> None:
        self.url = f"{base.rstrip('/')}/collections/chunks/points/scroll"
        self.send = send

    def by_card(self) -> dict[str, Vector]:
        """card id -> the normalised mean of its chunk vectors."""
        sums: dict[str, Vector] = {}
        offset = None
        try:
            while True:
                body = {"limit": PAGE, "with_payload": ["card_id"], "with_vector": True}
                page = self.send(self.url, body | ({"offset": offset} if offset else {}))
                for point in page["points"]:  # added up page by page, so only one page is held at a time
                    card, vector = point["payload"]["card_id"], normalised(point["vector"])
                    held = sums.get(card)
                    sums[card] = vector if held is None else Vector(
                        "d", [a + b for a, b in zip(held, vector, strict=True)])
                offset = page.get("next_page_offset")
                if not offset:
                    break
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise Unavailable(f"vector store: {type(error).__name__}") from error
        return {card: normalised(total) for card, total in sums.items()}
