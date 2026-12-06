from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    # canonical import: infrai.realtime.channel.create
    def __init__(self, key: str, transport: Callable[..., Any] | None = None):
        self.key = key
        self.transport = transport or urllib.request.urlopen
        self.base_url = "https://api.infrai.cc/v1"

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                 request_id: str = "") -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.key}", "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if request_id:
            headers["Idempotency-Key"] = request_id
        request = urllib.request.Request(self.base_url + path, data=body, headers=headers, method=method)
        for attempt in range(4):
            try:
                response = self.transport(request, timeout=15)
                status = response.status
                raw = response.read()
                retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read()
                retry_after = error.headers.get("Retry-After")
            except (urllib.error.URLError, TimeoutError) as error:
                raise RuntimeError(f"Infrai transport failed: {error}") from error
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if status == 429 and attempt < 3:
                    delay = float(retry_after) if retry_after else 2 ** attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500:
                raise RuntimeError(f"Infrai server response: {status}")
            return envelope
        raise RuntimeError("Infrai rate limit retry budget exhausted")

    def create_channel(self, channel: str, channel_type: str, vendor: str, request_id: str) -> dict[str, Any]:
        return self._request("POST", "/realtime/channel/create", {
            "channel": channel, "type": channel_type, "vendor": vendor,
        }, request_id)

    def publish(self, channel: str, event: str, data: dict[str, Any], account_id: str,
                request_id: str) -> dict[str, Any]:
        return self._request("POST", "/realtime/publish", {
            "channel": channel, "event": event, "data": data, "account_id": account_id,
        }, request_id)

    def presence(self, channel: str) -> dict[str, Any]:
        return self._request("GET", f"/realtime/presence/get/{channel}")

    def send_email(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self._request("POST", "/email/send", {"to": to, "subject": subject, "body": body})


@dataclass(frozen=True)
class SupportRequest:
    order_id: str
    buyer_id: str
    seller_id: str
    seller_assets: tuple[str, ...]
    buyer_update: str
    buyer_email: str


def open_support_chat(client: InfraiClient, request: SupportRequest) -> str:
    channel = f"order-{request.order_id}"
    client.create_channel(channel, "private", "tencent_im", f"channel:{request.order_id}")
    client.publish(channel, "order.update", {
        "order_id": request.order_id,
        "seller_id": request.seller_id,
        "seller_assets": list(request.seller_assets),
        "buyer_update": request.buyer_update,
    }, request.buyer_id, f"update:{request.order_id}")
    return channel


def leave_chat(client: InfraiClient, request: SupportRequest, channel: str) -> str:
    client.presence(channel)
    client.publish(channel, "conversation.handoff", {
        "order_id": request.order_id, "buyer_id": request.buyer_id,
        "seller_id": request.seller_id, "seller_assets": list(request.seller_assets),
    }, request.buyer_id, f"handoff:{request.order_id}")
    transcript = f"Order {request.order_id}\nBuyer update: {request.buyer_update}\nAssets: {', '.join(request.seller_assets)}"
    result = client.send_email(request.buyer_email, f"Support transcript for {request.order_id}", transcript)
    return str(result["data"]["message_id"])
