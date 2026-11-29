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

@app.websocket("/ws/client/{name}")
async def client_ws(websocket: WebSocket, name: str):
    await websocket.accept()
    clients[name] = websocket
    print(f"[+] Client connected: {name}")
    try:
        while True:
            data = await websocket.receive_bytes()
            for admin in admins:
                try: await admin.send_bytes(data)
                except: pass
    except WebSocketDisconnect:
        if name in clients: del clients[name]
        print(f"[-] Client disconnected: {name}")

@app.websocket("/ws/admin")
async def admin_ws(websocket: WebSocket):
    await websocket.accept()
    admins.append(websocket)
    try:
        while True:
            msg = await websocket.receive_text()
            
            # Handle client list request from the browser
            if msg == "list":
                names = ",".join(clients.keys())
                await websocket.send_text(f"list:{names}")
                continue
                
            # Handle commands (click/keyboard) to specific clients
            parts = msg.split(":")
            if len(parts) > 0:
                name = parts[0]
                if name in clients:
                    await clients[name].send_text(":".join(parts[1:]))
    except WebSocketDisconnect:
        if websocket in admins: admins.remove(websocket)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
