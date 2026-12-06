from src.marketplace_support import InfraiClient, SupportRequest, leave_chat, open_support_chat


class Response:
    status = 200

    class Headers:
        def get(self, _name):
            return None

    headers = Headers()

    def __init__(self, data):
        self.data = data

    def read(self):
        import json
        return json.dumps(self.data).encode()


def test_order_update_and_leave_create_one_handoff_and_transcript():
    calls = []

    def transport(request, timeout):
        import json
        calls.append((request.method, request.full_url, json.loads(request.data) if request.data else None))
        if request.full_url.endswith("/email/send"):
            return Response({"ok": True, "data": {"message_id": "msg-1"}, "error": None, "metadata": {}})
        return Response({"ok": True, "data": {}, "error": None, "metadata": {}})

    item = SupportRequest("ORD-1", "buyer-1", "seller-1", ("photo.jpg",), "Need help", "b@example.com")
    client = InfraiClient("test-key", transport)
    channel = open_support_chat(client, item)
    message_id = leave_chat(client, item, channel)

    assert channel == "order-ORD-1"
    assert message_id == "msg-1"
    assert [call[0] for call in calls] == ["POST", "POST", "GET", "POST", "POST"]
    assert calls[1][2]["data"]["seller_assets"] == ["photo.jpg"]
    assert calls[-1][2]["to"] == "b@example.com"
