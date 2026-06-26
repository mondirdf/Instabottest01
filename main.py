from fastapi import FastAPI, Request, Query
from fastapi.responses import PlainTextResponse
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")   # Instagram User Access Token
IG_USER_ID   = os.getenv("IG_USER_ID")    # رقم حساب الإنستغرام (ليس الـ Page ID)


# ─────────────────────────────────────────
# 1. Webhook Verification (GET)
# ─────────────────────────────────────────
@app.get("/webhook")
async def verify(
    hub_mode:      str = Query(None, alias="hub.mode"),
    hub_token:     str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_token == VERIFY_TOKEN:
        print("✅ Webhook verified")
        return PlainTextResponse(content=hub_challenge)

    print("❌ Verification failed")
    return PlainTextResponse(content="Forbidden", status_code=403)


# ─────────────────────────────────────────
# 2. Receive Messages (POST)
# ─────────────────────────────────────────
@app.post("/webhook")
async def receive(request: Request):
    body = await request.json()
    print(f"\n📬 Webhook received:\n{body}")

    for entry in body.get("entry", []):
        for change in entry.get("changes", []):

            # نتأكد إنه messaging change
            if change.get("field") != "messages":
                continue

            value = change.get("value", {})
            messages = value.get("messages", [])

            for msg in messages:
                # نتجاهل كل شيء غير نص
                if msg.get("type") != "text":
                    continue

                sender_id = msg["from"]["id"]
                text      = msg["text"]["body"]

                print(f"📩 من: {sender_id} | النص: {text}")

                # الرد بنقطة فقط
                await send_reply(sender_id, ".")

    return {"status": "ok"}


# ─────────────────────────────────────────
# 3. Send Reply
# ─────────────────────────────────────────
async def send_reply(recipient_id: str, text: str):
    url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}/messages"
    payload = {
        "recipient": {"id": recipient_id},
        "message":   {"text": text},
    }
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}

    async with httpx.AsyncClient() as client:
        res = await client.post(url, json=payload, headers=headers, timeout=10)
        print(f"📤 Meta response: {res.status_code} — {res.text}")
