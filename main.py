import os
import logging
from fastapi import FastAPI, Request, Response
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("whatsapp-webhook")

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")


@app.get("/")
async def root():
    return {"status": "alive"}


@app.get("/webhook")
async def verify_webhook(request: Request):
    """Meta calls this once when you click 'Verify and Save' in the dashboard."""
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        logger.info("Webhook verified successfully")
        return Response(content=challenge, media_type="text/plain")

    logger.warning("Webhook verification failed")
    return Response(content="Verification failed", status_code=403)


@app.post("/webhook")
async def receive_message(request: Request):
    """Meta calls this every time a message/event happens."""
    body = await request.json()

    logger.info("Incoming webhook payload:")
    logger.info(body)

    try:
        entry = body["entry"][0]
        change = entry["changes"][0]
        value = change["value"]

        if "messages" in value:
            message = value["messages"][0]
            from_number = message["from"]
            msg_type = message["type"]

            if msg_type == "text":
                text_body = message["text"]["body"]
                logger.info(f"Message from {from_number}: {text_body}")
            else:
                logger.info(f"Received non-text message of type '{msg_type}' from {from_number}")
        else:
            # Could be a status update (sent/delivered/read) instead of a message
            logger.info("No 'messages' key — likely a status update payload")

    except (KeyError, IndexError) as e:
        logger.warning(f"Unexpected payload shape: {e}")

    # Always return 200 quickly, or Meta will retry/flag your webhook
    return Response(status_code=200)