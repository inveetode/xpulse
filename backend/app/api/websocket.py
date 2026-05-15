"""WebSocket endpoint for the live feed."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from loguru import logger

from app.core.security import decode_token
from app.ws.manager import ws_manager

router = APIRouter()


@router.websocket("/ws/feed")
async def feed_socket(websocket: WebSocket):
    """JWT-authenticated WS channel.

    Authentication: connect without credentials, then send the first message:
        {"type": "auth", "token": "<JWT access token>"}
    The server responds with {"type": "hello"} on success or closes with 1008 on failure.
    Token in URL query-string is intentionally NOT supported to avoid log leakage.
    """
    await websocket.accept()
    try:
        raw = await asyncio.wait_for(websocket.receive_text(), timeout=10.0)
        data = json.loads(raw)
    except (asyncio.TimeoutError, json.JSONDecodeError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Auth timeout")
        return

    if data.get("type") != "auth" or not data.get("token"):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing auth message")
        return

    try:
        payload = decode_token(data["token"])
        if payload.get("type") != "access":
            raise ValueError("Wrong token type")
    except Exception as e:
        logger.warning(f"WS auth failed: {e}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Bad token")
        return

    await ws_manager.register(websocket)
    try:
        # initial greeting
        await websocket.send_text(json.dumps({"type": "hello", "data": {"user": payload.get("sub")}}))

        while True:
            # honour client-side pings / subscriptions
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                # keepalive
                await websocket.send_text(json.dumps({"type": "ping"}))
                continue
            try:
                data = json.loads(msg)
            except json.JSONDecodeError:
                continue
            mtype = data.get("type")
            if mtype == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.warning(f"WS error: {e}")
    finally:
        await ws_manager.disconnect(websocket)
