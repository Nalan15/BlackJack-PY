from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .game import Game, Player
import json
import os
import asyncio

app = FastAPI()
game = Game()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "client", "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "client", "static")), name="static")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/game", response_class=HTMLResponse)
async def game_page(request: Request):
    return templates.TemplateResponse("game.html", {"request": request})

async def handle_game_end():
    game.dealer_play()
    await broadcast_state()
    await asyncio.sleep(5)
    game.reset_game()
    await broadcast_state()

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    name = await ws.receive_text()
    player = Player(name, ws)
    game.players.append(player)

    if len(game.players) == 1:
        game.reset_game()
    elif game.started and not game.finished:
        player.hand.append(game.draw())
        player.hand.append(game.draw())
        if game.is_blackjack(player.hand):
            player.stand = True

    await broadcast_state()

    try:
        while True:
            msg = await ws.receive_text()

            if game.finished:
                continue

            if game.players[game.turn] != player:
                continue

            if msg == "hit":
                # Pesca carta
                player.hand.append(game.draw())

                # Controlla punteggio dopo il hit
                current_score = game.score(player.hand)
                if current_score > 21:
                    player.bust = True
                    game.next_turn()  # Passa turno
                elif current_score == 21:
                    player.stand = True
                    game.next_turn()  # Passa turno automaticamente su 21 esatto
                # Se <21, rimane il turno al giocatore

                await broadcast_state()

                if game.finished:
                    asyncio.create_task(handle_game_end())

            elif msg == "stand":
                player.stand = True
                game.next_turn()
                await broadcast_state()

                if game.finished:
                    asyncio.create_task(handle_game_end())

    except WebSocketDisconnect:
        if player in game.players:
            game.players.remove(player)
        if not game.players:
            game.__init__()
        if game.players:
            await broadcast_state()

async def broadcast_state():
    if not game.players:
        return

    state = {
        "players": [
            {
                "name": p.name,
                "hand": [str(c) for c in p.hand],
                "score": game.score(p.hand),
                "bust": p.bust,
                "stand": p.stand
            } for p in game.players
        ],
        "dealer": {
            "hand": [str(c) for c in game.dealer],
            "score": game.score(game.dealer) if game.finished else "?"
        },
        "turn": game.turn,
        "finished": game.finished,
        "results": game.calculate_results() if game.finished else {}
    }

    disconnected = []
    for p in game.players:
        try:
            await p.ws.send_text(json.dumps(state))
        except:
            disconnected.append(p)

    for p in disconnected:
        if p in game.players:
            game.players.remove(p)
    if not game.players:
        game.__init__()