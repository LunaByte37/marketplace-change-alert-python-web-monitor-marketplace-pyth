import json
from pathlib import Path

from src.marketplace_monitor import BuyerUpdate, InfraiClient, SellerAsset, decide_handoff, page_digest


def test_changed_listing_creates_buyer_handoff() -> None:
    old = SellerAsset("https://shop.example/item", page_digest("price 10"))
    new = SellerAsset("https://shop.example/item", page_digest("price 11"))
    handoff = decide_handoff(old, new, BuyerUpdate("buyer@example.org", "changed", "new price"))
    assert handoff.changed is True
    assert handoff.asset.page_hash == page_digest("price 11")


def test_scrape_request_uses_documented_fields() -> None:
    seen = {}

    class Response:
        status = 200

        def read(self) -> bytes:
            return json.dumps({"ok": True, "data": "listing text", "error": None, "metadata": {}}).encode()

    def transport(request, timeout):
        seen["method"] = request.method
        seen["body"] = json.loads(request.data)
        return Response()

    assert InfraiClient("from-env", transport).scrape("https://shop.example/item") == "listing text"
    assert seen == {"method": "POST", "body": {"url": "https://shop.example/item", "format": "text"}}
