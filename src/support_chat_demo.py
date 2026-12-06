import os

from marketplace_support import InfraiClient, SupportRequest, leave_chat, open_support_chat


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    recipient = os.environ["SUPPORT_CHAT_RECIPIENT"]
    request = SupportRequest(
        order_id="ORD-2048", buyer_id="buyer-17", seller_id="seller-8",
        seller_assets=("manual.pdf", "setup-photo.jpg"),
        buyer_update="The replacement part arrived; I need setup help.",
        buyer_email=recipient,
    )
    client = InfraiClient(key)
    channel = open_support_chat(client, request)
    message_id = leave_chat(client, request, channel)
    print(f"channel={channel} transcript_message_id={message_id}")


if __name__ == "__main__":
    main()
