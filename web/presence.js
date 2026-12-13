// Other family players on the map.
//
// Keeps a WebSocket open to /api/presence (worker/presence.js). After every
// game frame it sends this game's spot on the map when it changes, and hands
// the other players' spots to the game (src/wasm_presence.c), which shows
// each one on the same map as a trainer walking where they walk. Their names
// float above them in a layer over the canvas.
//
// Talking to another player's trainer in the game asks them to trade or
// battle: the game puts the invite in its mailbox (sMail in
// src/wasm_presence.c), this file sends it through the presence server, and
// the other game asks its player. A yes moves both games onto their own
// private link cable (web/link.js) for the Cable Club's normal linkup.
//
// "Show other players" in More turns it all off (localStorage
// pokeemerald.presence = off): this game is then neither shown nor shows
// anyone.

const STORAGE_KEY = 'pokeemerald.presence';
const STATE_FIELDS = 9;
const SELF_FIELDS = 16;
const REMOTE_FIELDS = 16;
// Field indexes; see the enums in src/wasm_presence.c.
const SELF_VALID = 0;
const REMOTE_ACTIVE = 0;
const REMOTE_SHOWN = 10;
const REMOTE_SCREEN_X = 11;
const REMOTE_SCREEN_Y = 12;
const REMOTE_READY = 13;
const REMOTE_AVATAR = 14;
const MAIL_FIELDS = 16;
const MAIL_INVITE_OUT = 0;
const MAIL_INVITE_SLOT = 1;
const MAIL_INVITE_KIND = 2;
const MAIL_INVITE_IN = 3;
const MAIL_INVITE_IN_KIND = 4;
const MAIL_REPLY_OUT = 5;
const MAIL_REPLY_ACCEPTED = 6;
const MAIL_DECLINED = 7;
const MAIL_FREE = 8;
// An invite the other game hasn't shown by then is answered "no".
const INVITE_EXPIRES_MS = 60000;
// Back walking around, link closed, for this many frames: the private link is done.
const ROOM_DONE_FRAMES = 120;
// More queued steps than this and the walker skips to the newest spot.
const MAX_QUEUE = 6;
const RETRY_MS = [1000, 3000, 10000, 30000];
const PING_MS = 25000;

export function createPresence({ profile = () => 'main', onPlayers = () => {}, link = null } = {}) {
  let exports = null;
  let memory = null;
  let maxRemotes = 0;
  let ws = null;
  let retry = 0;
  let retryTimer = null;
  let pingTimer = null;
  let lastSent = '';
  let enabled = localStorage.getItem(STORAGE_KEY) !== 'off';
  let ownAvatar = 0;
  // id -> { name, queue: [state], slot }
  const players = new Map();
  let slots = [];
  let layer = null;
  let labels = [];
  let nameLength = 0;
  // Invites: the one this game sent, and the one it got.
  let outgoing = null; // { to, room, answered }
  let incoming = null; // { from, room, kind, at }
  let freeFrames = 0;

  function attach(instance, mem) {
    exports = instance.exports.WasmPresenceUpdate ? instance.exports : null;
    memory = mem;
    if (!exports) return;
    maxRemotes = exports.WasmPresenceMaxRemotes();
    nameLength = exports.WasmPresenceNameLength();
    outgoing = null;
    incoming = null;
    exports.WasmPresenceSetOwnAvatar(ownAvatar);
    slots = new Array(maxRemotes).fill(null);
    for (const player of players.values()) player.slot = -1;
    for (const player of players.values()) assignSlot(player);
    buildLabels();
    lastSent = '';
    if (enabled) connect();
  }

  function view(pointer, length) {
    return new Int16Array(memory.buffer, pointer >>> 0, length);
  }

  function connect() {
    if (ws || !enabled) return;
    clearTimeout(retryTimer);
    const url = new URL('api/presence', location.href);
    if (profile() !== 'main') url.searchParams.set('profile', profile());
    const devName = new URLSearchParams(location.search).get('player');
    if (devName) url.searchParams.set('name', devName);
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
    const socket = new WebSocket(url);
    ws = socket;
    socket.addEventListener('open', () => {
      if (ws !== socket) return;
      retry = 0;
      lastSent = '';
      clearInterval(pingTimer);
      pingTimer = setInterval(() => socket.readyState === WebSocket.OPEN && socket.send('ping'), PING_MS);
    });
    socket.addEventListener('message', (event) => {
      if (ws === socket) onMessage(event.data);
    });
    socket.addEventListener('close', () => {
      if (ws !== socket) return;
      ws = null;
      clearInterval(pingTimer);
      clearPlayers();
      if (enabled) retryTimer = setTimeout(connect, RETRY_MS[Math.min(retry++, RETRY_MS.length - 1)]);
    });
  }

  function disconnect() {
    clearTimeout(retryTimer);
    clearInterval(pingTimer);
    const socket = ws;
    ws = null;
    if (socket) socket.close();
    clearPlayers();
  }

  function onMessage(data) {
    if (typeof data !== 'string' || data === 'pong') return;
    let message;
    try {
      message = JSON.parse(data);
    } catch {
      return;
    }
    if (message.t === 'hello') {
      clearPlayers();
      for (const p of message.players || []) addState(p.id, p.name, p.s, p.a);
    } else if (message.t === 'pos') {
      addState(message.id, message.name, message.s, message.a);
    } else if (message.t === 'invite') {
      onInvite(message);
    } else if (message.t === 'reply') {
      if (outgoing && message.from === outgoing.to) {
        outgoing.answered = true;
        if (!message.ok) mail()[MAIL_DECLINED] = 1;
      }
    } else if (message.t === 'cancel') {
      if (incoming && message.from === incoming.from) withdrawIncoming();
    } else if (message.t === 'leave') {
      if (outgoing && message.id === outgoing.to && !outgoing.answered) mail()[MAIL_DECLINED] = 1;
      if (incoming && message.id === incoming.from) withdrawIncoming();
      const player = players.get(message.id);
      if (player) {
        if (player.slot >= 0) slots[player.slot] = null;
        players.delete(message.id);
        assignFreeSlots();
        report();
      }
    }
  }

  function addState(id, name, s, avatar = 0) {
    if (!Array.isArray(s) || s.length !== STATE_FIELDS) return;
    let player = players.get(id);
    if (!player) {
      player = { id, name: name || 'Player', avatar: 0, queue: [], current: null, slot: -1, written: null };
      players.set(id, player);
      assignSlot(player);
      report();
    }
    player.name = name || player.name;
    player.avatar = Number.isInteger(avatar) ? avatar : 0;
    player.queue.push(s);
  }

  function assignSlot(player) {
    if (!maxRemotes || player.slot >= 0) return;
    const free = slots.indexOf(null);
    if (free === -1) return;
    slots[free] = player;
    player.slot = free;
  }

  function assignFreeSlots() {
    for (const player of players.values()) assignSlot(player);
  }

  function clearPlayers() {
    players.clear();
    slots = new Array(maxRemotes).fill(null);
    report();
  }

  function report() {
    onPlayers([...players.values()].map((p) => p.name));
  }

  function afterFrame() {
    if (!exports) return;
    const remotes = view(exports.WasmPresenceRemotes(), maxRemotes * REMOTE_FIELDS);

    for (let slot = 0; slot < maxRemotes; slot++) {
      const base = slot * REMOTE_FIELDS;
      const player = slots[slot];
      if (!player) {
        remotes[base + REMOTE_ACTIVE] = 0;
        continue;
      }
      if (!player.current || remotes[base + REMOTE_READY]) {
        if (player.queue.length > MAX_QUEUE) player.queue.splice(0, player.queue.length - 1);
        if (player.queue.length) player.current = player.queue.shift();
      }
      if (!player.current) {
        remotes[base + REMOTE_ACTIVE] = 0;
        continue;
      }
      remotes[base + REMOTE_ACTIVE] = 1;
      remotes[base + REMOTE_AVATAR] = player.avatar;
      for (let i = 0; i < STATE_FIELDS; i++) remotes[base + 1 + i] = player.current[i];
    }

    // Names for "Link up with ...?" in the game's own text encoding.
    for (let slot = 0; slot < maxRemotes; slot++) {
      const player = slots[slot];
      if (player && player.written !== player.name) {
        writeName(exports.WasmPresenceNames() + slot * nameLength, player.name);
        player.written = player.name;
      }
    }

    exports.WasmPresenceUpdate();
    handleMail();

    const self = view(exports.WasmPresenceSelf(), SELF_FIELDS);
    if (self[SELF_VALID] && ws && ws.readyState === WebSocket.OPEN) {
      const s = Array.from(self.subarray(1, 1 + STATE_FIELDS));
      const key = s.join(',');
      if (key !== lastSent) {
        lastSent = key;
        ws.send(JSON.stringify({ t: 'pos', s }));
      }
    }
  }

  function mail() {
    return view(exports.WasmPresenceMail(), MAIL_FIELDS);
  }

  function send(message) {
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(message));
  }

  function writeName(pointer, name) {
    const bytes = new Uint8Array(memory.buffer, pointer >>> 0, nameLength);
    const encoded = encodeName(name).slice(0, nameLength - 1);
    bytes.set(encoded);
    bytes[encoded.length] = 0xff;
  }

  function onInvite(message) {
    const busy = !exports || incoming || outgoing || (link && link.room()) || mail()[MAIL_INVITE_IN];
    if (busy || !/^[a-z0-9]{6,16}$/.test(String(message.room || ''))) {
      send({ t: 'reply', to: message.from, ok: false });
      return;
    }
    incoming = { from: message.from, room: message.room, at: Date.now() };
    writeName(exports.WasmPresenceInviterName(), message.name || 'Player');
    const m = mail();
    m[MAIL_INVITE_IN_KIND] = message.kind | 0;
    m[MAIL_INVITE_IN] = 1;
  }

  function withdrawIncoming() {
    const m = mail();
    if (m[MAIL_INVITE_IN]) m[MAIL_INVITE_IN] = 0;
    incoming = null;
  }

  function handleMail() {
    const m = mail();
    if (m[MAIL_INVITE_OUT]) {
      m[MAIL_INVITE_OUT] = 0;
      const player = slots[m[MAIL_INVITE_SLOT]];
      if (player && link && ws && ws.readyState === WebSocket.OPEN) {
        const room = randomRoom();
        outgoing = { to: player.id, room, answered: false };
        link.setRoom(room);
        send({ t: 'invite', to: player.id, kind: m[MAIL_INVITE_KIND], room });
      } else {
        m[MAIL_DECLINED] = 1;
      }
    }
    if (m[MAIL_REPLY_OUT]) {
      m[MAIL_REPLY_OUT] = 0;
      if (incoming) {
        const ok = !!m[MAIL_REPLY_ACCEPTED];
        send({ t: 'reply', to: incoming.from, ok });
        if (ok && link) link.setRoom(incoming.room);
        incoming = null;
      }
    }
    if (incoming && m[MAIL_INVITE_IN] && Date.now() - incoming.at > INVITE_EXPIRES_MS) {
      send({ t: 'reply', to: incoming.from, ok: false });
      withdrawIncoming();
    }
    // Once both players are back walking around with the link closed, the
    // private cable is done with.
    if (m[MAIL_FREE] && !exports.WasmLinkState()) freeFrames++;
    else freeFrames = 0;
    if (freeFrames > ROOM_DONE_FRAMES) {
      if (outgoing && !outgoing.answered) send({ t: 'cancel', to: outgoing.to });
      outgoing = null;
      if (link && link.room()) link.setRoom(null);
    }
  }

  function buildLabels() {
    const canvas = document.querySelector('#screen');
    if (!canvas || layer) return;
    layer = document.createElement('div');
    layer.className = 'presence-layer';
    layer.setAttribute('aria-hidden', 'true');
    canvas.after(layer);
    labels = [];
  }

  // Called once per drawn frame, not per game frame.
  function render() {
    if (!exports || !layer) return;
    const canvas = layer.previousElementSibling;
    layer.style.left = `${canvas.offsetLeft}px`;
    layer.style.top = `${canvas.offsetTop}px`;
    layer.style.width = `${canvas.offsetWidth}px`;
    layer.style.height = `${canvas.offsetHeight}px`;
    const remotes = view(exports.WasmPresenceRemotes(), maxRemotes * REMOTE_FIELDS);
    for (let slot = 0; slot < maxRemotes; slot++) {
      let label = labels[slot];
      if (!label) {
        label = document.createElement('span');
        label.className = 'presence-name';
        layer.append(label);
        labels[slot] = label;
      }
      const base = slot * REMOTE_FIELDS;
      const player = slots[slot];
      const shown = enabled && player && remotes[base + REMOTE_ACTIVE] && remotes[base + REMOTE_SHOWN];
      label.hidden = !shown;
      if (!shown) continue;
      if (label.textContent !== player.name) label.textContent = player.name;
      label.style.left = `${(remotes[base + REMOTE_SCREEN_X] / 240) * 100}%`;
      // Keep the name on screen when its trainer is at the top edge.
      label.style.top = `${(Math.max(12, remotes[base + REMOTE_SCREEN_Y]) / 160) * 100}%`;
    }
  }

  function setEnabled(on) {
    enabled = on;
    localStorage.setItem(STORAGE_KEY, on ? 'on' : 'off');
    if (on) connect();
    else disconnect();
  }

  // The trainer this player walks as (web/avatars.js gfx id, 0 = Brendan/May).
  function setOwnAvatar(gfx) {
    ownAvatar = gfx | 0;
    if (exports) exports.WasmPresenceSetOwnAvatar(ownAvatar);
  }

  // Reconnects so the server picks up a new name or look.
  function reconnect() {
    if (!enabled) return;
    disconnect();
    connect();
  }

  return { attach, afterFrame, render, setEnabled, reconnect, setOwnAvatar, enabled: () => enabled };
}

function randomRoom() {
  const bytes = crypto.getRandomValues(new Uint8Array(8));
  return Array.from(bytes, (b) => (b % 36).toString(36)).join('');
}

// Player names in the game's text encoding (charmap.txt). Anything without a
// match becomes '?'.
function encodeName(name) {
  const out = [];
  for (const ch of String(name)) {
    const c = ch.codePointAt(0);
    if (ch === ' ') out.push(0x00);
    else if (c >= 0x30 && c <= 0x39) out.push(0xa1 + c - 0x30);
    else if (c >= 0x41 && c <= 0x5a) out.push(0xbb + c - 0x41);
    else if (c >= 0x61 && c <= 0x7a) out.push(0xd5 + c - 0x61);
    else if (ch === '.') out.push(0xad);
    else if (ch === '-') out.push(0xae);
    else if (ch === "'" || ch === '\u2019') out.push(0xb4);
    else out.push(0xac);
  }
  return out;
}
