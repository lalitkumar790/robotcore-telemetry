"""Local-only read-only receiver. No pairing, tokens or remote control."""
import argparse
import asyncio
import os
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn
from bridge import ReceiverWorker, select_receiver_port, RADIO_DEFAULTS

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=None)
    parser.add_argument("--experiment-id", default=None)
    args = parser.parse_args()
    label = args.experiment_id or datetime.now().strftime("MANIT-%Y%m%d-%H%M%S")
    port = select_receiver_port(args.port)
    clients = set()
    loop = None
    last = {}
    async def publish(record):
        for ws in list(clients):
            try:
                await ws.send_json({"type":"telemetry","record":record})
            except Exception:
                clients.discard(ws)
    def packet(record):
        last.update(record)
        if loop and not loop.is_closed():
            asyncio.run_coroutine_threadsafe(publish(dict(record)), loop)
    @asynccontextmanager
    async def lifespan(app):
        nonlocal loop
        loop = asyncio.get_running_loop()
        worker = ReceiverWorker(port=port, log_dir="logs", radio=dict(RADIO_DEFAULTS),
            on_packet=packet, on_status=lambda:None, experiment_id=label,
            managed_sessions=False, auto_detect_port=not args.port)
        worker.start()
        print("Local receiver started:", port, label, flush=True)
        try:
            yield
        finally:
            worker.stop()
            await asyncio.to_thread(worker.join, 3)
    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    @app.websocket("/ws")
    async def endpoint(ws: WebSocket):
        if ws.headers.get("origin") not in {"http://localhost:5173","http://127.0.0.1:5173"}:
            await ws.close(code=4403)
            return
        await ws.accept()
        clients.add(ws)
        try:
            if last:
                await ws.send_json({"type":"telemetry","record":dict(last)})
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            pass
        finally:
            clients.discard(ws)
    uvicorn.run(app, host="127.0.0.1", port=8765)
if __name__ == "__main__":
    main()
