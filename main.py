from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn
import os

app = FastAPI()
clients = {}
admins = []

@app.get("/")
async def get():
    with open("index.html", "r") as f:
        return HTMLResponse(f.read())

@app.websocket("/ws/admin")
async def admin_ws(websocket: WebSocket):
    await websocket.accept()
    admins.append(websocket)
    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "12901290":  # Password
                await websocket.send_text("AUTH_OK")
                continue
            if msg == "list":
                names = ",".join(clients.keys())
                await websocket.send_text(f"list:{names}")
                continue
            
            # msg format: "CMD:client_name:action:args"
            parts = msg.split(":", 2)
            if len(parts) >= 3 and parts[0] == "CMD":
                name = parts[1]
                cmd = parts[2]
                if name in clients:
                    await clients[name].send_text(cmd)
    except WebSocketDisconnect:
        if websocket in admins: admins.remove(websocket)

@app.websocket("/ws/client/{name}")
async def client_ws(websocket: WebSocket, name: str):
    await websocket.accept()
    clients[name] = websocket
    try:
        while True:
            msg = await websocket.receive()
            if "bytes" in msg and msg["bytes"]:
                for admin in admins:
                    try: await admin.send_bytes(msg["bytes"])
                    except: pass
            elif "text" in msg and msg["text"]:
                # Forward client responses (shell, files) to admins
                for admin in admins:
                    try: await admin.send_text(f"RESP:{name}:{msg['text']}")
                    except: pass
    except WebSocketDisconnect:
        if name in clients: del clients[name]

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
