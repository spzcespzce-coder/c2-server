from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn
import os

app = FastAPI()
clients = {}   # name -> {"ws": websocket, "ip": ip}
admins = []
watching = {}
aliases = {}   # name -> new_name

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
            if msg == "12901290":
                await websocket.send_text("AUTH_OK")
                continue
                
            if msg == "list":
                names = []
                for k in clients.keys():
                    alias = aliases.get(k, k)
                    names.append(f"{k}|{alias}")
                await websocket.send_text(f"list:{','.join(names)}")
                continue
            
            if msg.startswith("WATCH:"):
                watching[websocket] = msg.split(":")[1]
                continue
                
            if msg.startswith("GET_IP:"):
                name = msg.split(":")[1]
                if name in clients:
                    await websocket.send_text(f"IP:{name}:{clients[name]['ip']}")
                continue
                
            if msg.startswith("RENAME:"):
                _, name, new_name = msg.split(":", 2)
                aliases[name] = new_name
                names = []
                for k in clients.keys():
                    alias = aliases.get(k, k)
                    names.append(f"{k}|{alias}")
                await websocket.send_text(f"list:{','.join(names)}")
                continue

            if msg.startswith("KICK:"):
                name = msg.split(":")[1]
                if name in clients:
                    try: await clients[name]["ws"].send_text("KILL")
                    except: pass
                    await clients[name]["ws"].close()
                    del clients[name]
                continue
                
            parts = msg.split(":", 2)
            if len(parts) >= 3 and parts[0] == "CMD":
                name = parts[1]
                cmd = parts[2]
                if name in clients:
                    await clients[name]["ws"].send_text(cmd)
    except WebSocketDisconnect:
        if websocket in admins: admins.remove(websocket)
        if websocket in watching: del watching[websocket]

@app.websocket("/ws/client/{name}")
async def client_ws(websocket: WebSocket, name: str):
    await websocket.accept()
    clients[name] = {"ws": websocket, "ip": websocket.client.host}
    try:
        while True:
            msg = await websocket.receive()
            if "bytes" in msg and msg["bytes"]:
                for admin in admins:
                    if watching.get(admin) == name:
                        try: await admin.send_bytes(msg["bytes"])
                        except: pass
            elif "text" in msg and msg["text"]:
                for admin in admins:
                    try: await admin.send_text(f"RESP:{name}:{msg['text']}")
                    except: pass
    except WebSocketDisconnect:
        if name in clients: del clients[name]

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
