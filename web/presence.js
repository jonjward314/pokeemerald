// Other family players on the map.
//
// Keeps a WebSocket open to /api/presence (worker/presence.js). After every
// game frame it sends this game's spot on the map when it changes, and hands
// the other players' spots to the game (src/wasm_presence.c), which shows
// each one on the same map as a trainer walking where they walk. Their names
// float above them in a layer over the canvas.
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
// More queued steps than this and the walker skips to the newest spot.
const MAX_QUEUE = 6;
const RETRY_MS = [1000, 3000, 10000, 30000];
const PING_MS = 25000;

export function createPresence({ profile = () => 'main', onPlayers = () => {} } = {}) {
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

  function attach(instance, mem) {
    exports = instance.exports.WasmPresenceUpdate ? instance.exports : null;
    memory = mem;
    if (!exports) return;
    maxRemotes = exports.WasmPresenceMaxRemotes();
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
    } else if (message.t === 'leave') {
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
      player = { name: name || 'Player', avatar: 0, queue: [], current: null, slot: -1 };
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

    exports.WasmPresenceUpdate();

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
