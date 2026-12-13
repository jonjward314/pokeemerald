// Who else is playing, and where: a Durable Object that lets every family
// game see the other players walking around the map (src/wasm_presence.c,
// web/presence.js).
//
// One object ("family") holds every open game. It uses the WebSocket
// Hibernation API, so it sleeps between messages instead of staying awake
// for as long as someone is playing.
//
// Messages from a page:
//   JSON {t:'pos', s:[mapGroup, mapNum, x, y, facing, gender, form, speed, elevation]}
//   'ping'  answered with 'pong' without waking the object
//   JSON {t:'invite', to, kind, room}   ask a player to trade or battle
//   JSON {t:'reply', to, ok}            answer an invite
//   JSON {t:'cancel', to}               take an invite back
//
// Messages to a page:
//   JSON {t:'hello', you, players:[{id, name, a, s}]}   on connect: everyone else
//   JSON {t:'pos', id, name, a, s}                       someone moved
// a = the trainer look the player picked (OBJ_EVENT_GFX_* id, 0 = Brendan/May)
//   JSON {t:'leave', id}                              someone closed the game
//   JSON {t:'invite'|'reply'|'cancel', from, name, ...}   passed on from one player

const MAX_PLAYERS = 16;
const STATE_FIELDS = 9;

export class Presence {
  constructor(state, env) {
    this.state = state;
    this.env = env;
    this.state.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong'));
  }

  async fetch(request) {
    if (request.headers.get('Upgrade') !== 'websocket') {
      return new Response('expected a WebSocket', { status: 426 });
    }
    const pair = new WebSocketPair();
    const [client, server] = Object.values(pair);
    const others = this.state.getWebSockets();
    if (others.length >= MAX_PLAYERS) {
      server.accept();
      server.close(1013, 'too many players');
      return new Response(null, { status: 101, webSocket: client });
    }

    const me = {
      id: crypto.randomUUID().slice(0, 8),
      name: (request.headers.get('X-Player-Name') || 'Player').slice(0, 20),
      a: Math.max(0, Math.min(255, Number(request.headers.get('X-Player-Avatar')) || 0)),
      s: null,
    };
    this.state.acceptWebSocket(server);
    server.serializeAttachment(me);
    const players = others.map(info).filter((p) => p && p.s);
    send(server, { t: 'hello', you: me.id, players });
    return new Response(null, { status: 101, webSocket: client });
  }

  webSocketMessage(ws, data) {
    if (typeof data !== 'string') return;
    let message;
    try {
      message = JSON.parse(data);
    } catch {
      return;
    }
    if (message.t === 'invite' || message.t === 'reply' || message.t === 'cancel') {
      this.passOn(ws, message);
      return;
    }
    if (message.t !== 'pos' || !Array.isArray(message.s) || message.s.length !== STATE_FIELDS) return;
    const s = message.s.map((n) => (Number.isInteger(n) ? Math.max(-32768, Math.min(32767, n)) : 0));
    const me = info(ws);
    if (!me) return;
    me.s = s;
    ws.serializeAttachment(me);
    this.broadcast(ws, { t: 'pos', id: me.id, name: me.name, a: me.a || 0, s });
  }

  // Invites go to one player only.
  passOn(from, message) {
    const me = info(from);
    if (!me || typeof message.to !== 'string') return;
    const target = this.state.getWebSockets().find((ws) => ws !== from && info(ws)?.id === message.to);
    if (!target) {
      if (message.t === 'invite') send(from, { t: 'reply', from: message.to, ok: false });
      return;
    }
    const out = { t: message.t, from: me.id, name: me.name };
    if (message.t === 'invite') {
      out.kind = Number(message.kind) | 0;
      out.room = String(message.room || '').slice(0, 16);
    }
    if (message.t === 'reply') out.ok = !!message.ok;
    send(target, out);
  }

  webSocketClose(ws) {
    this.leave(ws);
  }

  webSocketError(ws) {
    this.leave(ws);
  }

  leave(ws) {
    const me = info(ws);
    if (!me) return;
    this.broadcast(ws, { t: 'leave', id: me.id });
    try {
      ws.close(1000, 'bye');
    } catch {
      // Already closed.
    }
  }

  broadcast(from, message) {
    const text = JSON.stringify(message);
    for (const ws of this.state.getWebSockets()) {
      if (ws === from) continue;
      try {
        ws.send(text);
      } catch {
        // Its close handler will clean up.
      }
    }
  }
}

function info(ws) {
  try {
    return ws.deserializeAttachment();
  } catch {
    return null;
  }
}

function send(ws, message) {
  try {
    ws.send(JSON.stringify(message));
  } catch {
    // The socket is closing.
  }
}
