#!/usr/bin/env python3
"""Blokkenrace: raceserver voor in de klas.

Levert de pagina uit en geeft elke zet door aan alle verbonden apparaten.
Alles staat in het geheugen: na een herstart is de race leeg.

Starten:  python3 server.py --pin 4711
Daarna:   http://<adres-van-de-pi>:8080/
"""
import argparse
import asyncio
import json
import os
import secrets
import socket
import subprocess
import time
from pathlib import Path

from aiohttp import WSMsgType, web

STATIC = Path(__file__).parent / "static"
RACE_TRACKS = 4          # racebanen 1 t/m 4 (baan 0 is de oefenbaan)
MAX_PLAYERS = 120
MAX_DOC_BYTES = 20000


def now_ms() -> int:
    return int(time.time() * 1000)


def guess_ip() -> str:
    """Zoek het adres waarop studenten de Pi bereiken."""
    try:
        out = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=2).stdout.split()
        ips = [i for i in out if "." in i and not i.startswith("127.")]
        for ip in ips:                      # het hotspot-adres van NetworkManager heeft voorrang
            if ip.startswith("10.42."):
                return ip
        if ips:
            return ips[0]
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class Race:
    def __init__(self, pin: str, port: int, fixed_url: str = ""):
        self.pin = pin
        self.port = port
        self.fixed_url = fixed_url
        self._url = ""
        self._url_at = 0.0
        self.state = {"phase": "lobby", "raceId": "r0", "track": 1, "startedAt": 0}
        self.players = {}
        self.clients = set()

    def join_url(self) -> str:
        """Het adres voor de QR-code. Wordt opnieuw bepaald, want de hotspot kan later starten dan de server."""
        if self.fixed_url:
            return self.fixed_url
        if time.time() - self._url_at > 15:
            port_part = "" if self.port == 80 else f":{self.port}"
            self._url = f"http://{guess_ip()}{port_part}/"
            self._url_at = time.time()
        return self._url

    async def broadcast(self, message: dict):
        message["now"] = now_ms()
        text = json.dumps(message)

        async def send(ws):
            try:
                await asyncio.wait_for(ws.send_str(text), timeout=3)
            except Exception:
                self.clients.discard(ws)

        await asyncio.gather(*(send(ws) for ws in list(self.clients)))


def clean_id(value) -> str:
    text = str(value or "")[:24]
    return text if text.isalnum() and len(text) >= 8 else ""


async def ws_handler(request: web.Request):
    race: Race = request.app["race"]
    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=65536)
    await ws.prepare(request)
    pid = ""
    teacher = False
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                m = json.loads(msg.data)
            except ValueError:
                continue
            if not isinstance(m, dict):
                continue
            kind = m.get("type")

            if kind == "hello":
                pid = clean_id(m.get("pid"))
                teacher = bool(race.pin) and str(m.get("pin", "")) == race.pin
                race.clients.add(ws)
                await ws.send_str(json.dumps({
                    "type": "init", "now": now_ms(), "state": race.state,
                    "players": race.players, "teacher": teacher, "joinUrl": race.join_url(),
                }))

            elif kind == "auth":
                teacher = bool(race.pin) and str(m.get("pin", "")) == race.pin
                await ws.send_str(json.dumps({"type": "auth", "ok": teacher, "now": now_ms()}))

            elif kind == "player" and pid:
                doc = m.get("doc")
                if not isinstance(doc, dict) or len(msg.data) > MAX_DOC_BYTES:
                    continue
                if pid not in race.players and len(race.players) >= MAX_PLAYERS:
                    continue
                doc["name"] = str(doc.get("name", ""))[:16]
                doc["at"] = now_ms()
                race.players[pid] = doc
                await race.broadcast({"type": "player", "id": pid, "doc": doc})

            elif kind == "teacher" and teacher:
                cmd = m.get("cmd")
                if cmd == "start":
                    try:
                        track = int(m.get("track", 1))
                    except (TypeError, ValueError):
                        track = 1
                    track = min(RACE_TRACKS, max(1, track))
                    race.state = {"phase": "racing", "raceId": "r" + secrets.token_hex(4),
                                  "track": track, "rnd": m.get("rnd") is True,
                                  # uit de seed bouwt elke pagina dezelfde willekeurige variant
                                  "seed": secrets.randbelow(2**31 - 1),
                                  "startedAt": now_ms()}
                    await race.broadcast({"type": "state", "state": race.state})
                elif cmd == "stop":
                    race.state = dict(race.state, phase="lobby", startedAt=0)
                    await race.broadcast({"type": "state", "state": race.state})
                elif cmd == "clear":
                    race.players.clear()
                    await race.broadcast({"type": "clear"})
    finally:
        race.clients.discard(ws)
    return ws


async def index(request: web.Request):
    return web.FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})


def main():
    parser = argparse.ArgumentParser(description="Blokkenrace-server")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    parser.add_argument("--pin", default=os.environ.get("BLOKKENRACE_PIN", ""), help="docentcode voor de knoppen op het grote scherm")
    parser.add_argument("--url", default=os.environ.get("BLOKKENRACE_URL") or os.environ.get("RENDER_EXTERNAL_URL", ""), help="adres dat in de QR-code komt (standaard: automatisch)")
    args = parser.parse_args()

    pin = args.pin or f"{secrets.randbelow(10000):04d}"
    app = web.Application()
    race = Race(pin, args.port, args.url.rstrip("/") + "/" if args.url else "")
    app["race"] = race
    join_url = race.join_url()
    app.router.add_get("/", index)
    app.router.add_get("/ws", ws_handler)
    app.router.add_static("/", STATIC)

    print("Blokkenrace draait.")
    print(f"  Studenten:    {join_url}")
    print(f"  Groot scherm: {join_url}#scherm")
    print(f"  Docentcode:   {pin}")
    web.run_app(app, host="0.0.0.0", port=args.port, print=None)


if __name__ == "__main__":
    main()
