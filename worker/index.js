// Cloudflare Worker: serves the game files and keeps each player's save in a
// D1 database, so a cleared browser or a new phone picks up the same game.
//
// Who is playing comes from Cloudflare Access, which sits in front of the
// whole site. Access signs a token (Cf-Access-Jwt-Assertion) for every request
// it lets through; this Worker checks that signature before trusting the
// email inside it.

export { LinkCable } from './link.js';
export { Presence } from './presence.js';
import { avatarByKey } from '../web/avatars.js';

const FLASH_SIZE = 128 * 1024;
const LINK_CABLES = 3;
const HISTORY_KEEP = 20;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === '/admin' || url.pathname.startsWith('/admin/')) {
      // The page itself holds nothing secret, but only the admin needs it.
      try {
        if (!(await isAdmin(await playerEmail(request, env), env))) {
          return new Response('This page is for the game admin only.', { status: 403 });
        }
      } catch (error) {
        if (error instanceof HttpError) return new Response(error.message, { status: error.status });
        throw error;
      }
      return env.ASSETS.fetch(request);
    }
    if (url.pathname.startsWith('/api/')) {
      try {
        return await handleApi(request, env, url);
      } catch (error) {
        if (error instanceof HttpError) return json({ error: error.message }, error.status);
        console.error(error);
        return json({ error: 'server error' }, 500);
      }
    }
    return env.ASSETS.fetch(request);
  },
};

async function handleApi(request, env, url) {
  const email = await playerEmail(request, env);

  if (url.pathname === '/api/whoami' && request.method === 'GET') {
    return json({ email, admin: await isAdmin(email, env), picker: await isPicker(env, email) });
  }

  if (url.pathname.startsWith('/api/admin/')) {
    if (!(await isAdmin(email, env))) throw new HttpError(403, 'admin only');
    return handleAdmin(request, env, url);
  }

  if (url.pathname === '/api/profiles') {
    if (request.method === 'GET') {
      // Every sign-in can hold several players. "picker" (a shared login the
      // admin marked) only means the game asks who's playing on every visit.
      return json({ picker: await isPicker(env, email), profiles: await listProfiles(env, email) });
    }
    if (request.method === 'POST') return addProfile(request, env, email);
    throw new HttpError(405, 'method not allowed');
  }

  // Everything below belongs to one player: the signed-in account, or one of
  // the extra players ("Who's playing?") made under it.
  const profile = await requestProfile(request, env, email, url);

  if (url.pathname === '/api/rules' && request.method === 'GET') {
    return json(await rulesFor(env, profile.key));
  }

  if (url.pathname === '/api/link') {
    // The Cable Club's link cable; see worker/link.js.
    if (request.headers.get('Upgrade') !== 'websocket') throw new HttpError(426, 'expected a WebSocket');
    const cable = Math.min(LINK_CABLES, Math.max(1, Number(url.searchParams.get('cable')) || 1));
    const headers = new Headers(request.headers);
    let name = profile.name;
    if (env.DEV_PLAYER_EMAIL && url.searchParams.get('name')) name = url.searchParams.get('name').slice(0, 20);
    headers.set('X-Player-Name', name);
    // A private cable for two players who linked up by talking on the map.
    const room = url.searchParams.get('room') || '';
    const cableName = /^[a-z0-9]{6,16}$/.test(room) ? `room-${room}` : `cable-${cable}`;
    const stub = env.LINK.get(env.LINK.idFromName(cableName));
    return stub.fetch(new Request(request, { headers }));
  }

  if (url.pathname === '/api/avatar') {
    // How this player looks to the others on the map (web/avatars.js).
    if (request.method === 'GET') return json({ avatar: avatarByKey(await avatarFor(env, profile.key)).key });
    if (request.method === 'PUT') {
      const body = await request.json().catch(() => ({}));
      const avatar = avatarByKey(String(body.avatar || ''));
      await ensureAvatarsTable(env);
      await env.DB.prepare('INSERT INTO avatars (player, avatar, updated_at) VALUES (?, ?, ?) '
        + 'ON CONFLICT(player) DO UPDATE SET avatar = excluded.avatar, updated_at = excluded.updated_at')
        .bind(profile.key, avatar.key, Date.now()).run();
      return json({ avatar: avatar.key });
    }
    throw new HttpError(405, 'method not allowed');
  }

  if (url.pathname === '/api/presence') {
    // Other players walking around the map; see worker/presence.js.
    if (request.headers.get('Upgrade') !== 'websocket') throw new HttpError(426, 'expected a WebSocket');
    const headers = new Headers(request.headers);
    let name = profile.name;
    if (env.DEV_PLAYER_EMAIL && url.searchParams.get('name')) name = url.searchParams.get('name').slice(0, 20);
    headers.set('X-Player-Name', name);
    headers.set('X-Player-Avatar', String(avatarByKey(await avatarFor(env, profile.key)).gfx));
    const stub = env.PRESENCE.get(env.PRESENCE.idFromName('family'));
    return stub.fetch(new Request(request, { headers }));
  }

  if (url.pathname === '/api/save') {
    if (request.method === 'GET') return getSave(env, profile.key);
    if (request.method === 'PUT') return putSave(request, env, profile.key);
    throw new HttpError(405, 'method not allowed');
  }

  throw new HttpError(404, 'not found');
}

async function getSave(env, email) {
  const row = await env.DB.prepare('SELECT data, saved_at FROM saves WHERE email = ?').bind(email).first();
  if (!row) return json({ error: 'no save yet' }, 404);
  return new Response(new Uint8Array(row.data), {
    headers: {
      'Content-Type': 'application/octet-stream',
      'X-Saved-At': String(row.saved_at),
      'Cache-Control': 'no-store',
    },
  });
}

async function putSave(request, env, email) {
  const data = new Uint8Array(await request.arrayBuffer());
  if (data.length !== FLASH_SIZE) throw new HttpError(400, `save must be ${FLASH_SIZE} bytes`);

  const savedAt = Number(request.headers.get('X-Saved-At')) || Date.now();
  const now = Date.now();
  const current = await env.DB.prepare('SELECT saved_at FROM saves WHERE email = ?').bind(email).first();
  if (current && current.saved_at > savedAt) {
    // A newer save from another phone is already here; tell the page.
    return json({ ok: false, reason: 'server has a newer save', savedAt: current.saved_at }, 409);
  }

  await env.DB.batch([
    // Keep older copies, so a bad save can be rolled back by hand.
    env.DB.prepare('INSERT INTO save_history (email, data, saved_at) SELECT email, data, saved_at FROM saves WHERE email = ?').bind(email),
    env.DB.prepare(
      'INSERT INTO saves (email, data, saved_at, updated_at) VALUES (?, ?, ?, ?) '
      + 'ON CONFLICT(email) DO UPDATE SET data = excluded.data, saved_at = excluded.saved_at, updated_at = excluded.updated_at',
    ).bind(email, data, savedAt, now),
    env.DB.prepare(
      'DELETE FROM save_history WHERE email = ? AND id NOT IN (SELECT id FROM save_history WHERE email = ? ORDER BY id DESC LIMIT ?)',
    ).bind(email, email, HISTORY_KEEP),
  ]);

  return json({ ok: true, savedAt });
}

// ---- Game rules ------------------------------------------------------------
// House rules the game reads at start-up and every few minutes (web/app.js
// writes them into gWasmRules, see src/wasm_rules.c). One row holds the rules
// for everyone ('*'); a row per player can override any of them.

const RULE_DEFAULTS = {
  expPercent: 100, // EXP from battles
  moneyPercent: 100, // prize money from trainers
  catchPercent: 100, // Poke Ball catch odds; 10000 = always catch
  encounterPercent: 100, // how often wild Pokemon appear in grass, caves and water
  clockMode: 'real', // 'real' | 'shift' | 'lock'
  clockShiftHours: 0, // clockMode 'shift': hours added to the real time
  clockLockHour: 12, // clockMode 'lock': the hour the game always shows
  dayNight: true, // darken outdoor maps in the evening and at night
  holiday: 'auto', // holiday mode: 'auto' (Dec 1 to New Year's Day) | 'on' | 'off'
};

function cleanRules(input) {
  const out = {};
  if (!input || typeof input !== 'object') return out;
  const int = (value, min, max) => Math.min(max, Math.max(min, Math.round(Number(value))));
  if (Number.isFinite(Number(input.expPercent))) out.expPercent = int(input.expPercent, 0, 10000);
  if (Number.isFinite(Number(input.moneyPercent))) out.moneyPercent = int(input.moneyPercent, 0, 1000);
  if (Number.isFinite(Number(input.catchPercent))) out.catchPercent = int(input.catchPercent, 0, 10000);
  if (Number.isFinite(Number(input.encounterPercent))) out.encounterPercent = int(input.encounterPercent, 0, 400);
  if (['real', 'shift', 'lock'].includes(input.clockMode)) out.clockMode = input.clockMode;
  if (Number.isFinite(Number(input.clockShiftHours))) out.clockShiftHours = int(input.clockShiftHours, -23, 23);
  if (Number.isFinite(Number(input.clockLockHour))) out.clockLockHour = int(input.clockLockHour, 0, 23);
  if (typeof input.dayNight === 'boolean') out.dayNight = input.dayNight;
  if (['auto', 'on', 'off'].includes(input.holiday)) out.holiday = input.holiday;
  if (input.encounters && typeof input.encounters === 'object') {
    // { "group:num": [species ids] } -- see gWasmEncounterOverrides.
    const encounters = {};
    for (const [key, list] of Object.entries(input.encounters).slice(0, 64)) {
      if (!/^\d{1,3}:\d{1,3}$/.test(key) || !Array.isArray(list)) continue;
      const ids = [...new Set(list.map(Number))]
        // 252-276 are the unused "old Unown" slots; 252-258 now hold the new
        // Pokemon (Obsidillo and the Zero team), the rest are still empty.
        .filter((id) => Number.isInteger(id) && id >= 1 && id <= 411 && !(id >= 259 && id <= 276))
        .slice(0, 32);
      encounters[key] = ids; // an empty list means "the map's normal Pokémon"
    }
    out.encounters = encounters;
  }
  return out;
}

let rulesTableReady = false;

async function ensureRulesTable(env) {
  if (rulesTableReady) return;
  await env.DB.prepare(
    'CREATE TABLE IF NOT EXISTS rules (email TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at INTEGER NOT NULL)',
  ).run();
  rulesTableReady = true;
}

async function rulesRows(env) {
  await ensureRulesTable(env);
  const { results } = await env.DB.prepare('SELECT email, data, updated_at FROM rules').all();
  return results.map((row) => ({ email: row.email, rules: cleanRules(safeJson(row.data)), updatedAt: row.updated_at }));
}

async function rulesFor(env, email) {
  const rows = await rulesRows(env);
  const everyone = rows.find((row) => row.email === '*')?.rules || {};
  const mine = rows.find((row) => row.email === email)?.rules || {};
  const encounters = { ...(everyone.encounters || {}), ...(mine.encounters || {}) };
  return { ...RULE_DEFAULTS, ...everyone, ...mine, encounters };
}

async function handleAdmin(request, env, url) {
  if (url.pathname === '/api/admin/pickers') {
    await ensurePickersTable(env);
    if (request.method === 'GET') {
      const { results } = await env.DB.prepare('SELECT email, added_at FROM pickers ORDER BY email').all();
      return json({ pickers: results.map((row) => ({ email: row.email, addedAt: row.added_at })) });
    }
    if (request.method === 'PUT' || request.method === 'DELETE') {
      const body = await request.json().catch(() => null);
      const email = String(body?.email || '').trim().toLowerCase();
      if (!email.includes('@')) throw new HttpError(400, 'email must be an address');
      if (request.method === 'PUT') {
        await env.DB.prepare('INSERT OR IGNORE INTO pickers (email, added_at) VALUES (?, ?)').bind(email, Date.now()).run();
      } else {
        await env.DB.prepare('DELETE FROM pickers WHERE email = ?').bind(email).run();
      }
      return json({ ok: true });
    }
    throw new HttpError(405, 'method not allowed');
  }
  if (url.pathname === '/api/admin/rules') {
    if (request.method === 'GET') {
      const rows = await rulesRows(env);
      const { results } = await env.DB.prepare('SELECT email, saved_at FROM saves ORDER BY email').all();
      // Names for players who share a sign-in (keys like email#id).
      const names = {};
      try {
        const { results: profiles } = await env.DB.prepare('SELECT email, id, name FROM profiles').all();
        for (const p of profiles) names[p.id === 'main' ? p.email : `${p.email}#${p.id}`] = p.name;
      } catch { /* no profiles table yet */ }
      return json({
        defaults: RULE_DEFAULTS,
        rows,
        players: results.map((row) => ({ email: row.email, savedAt: row.saved_at, name: names[row.email] || null })),
        names,
      });
    }
    if (request.method === 'PUT') {
      const body = await request.json().catch(() => null);
      const email = String(body?.email || '').trim().toLowerCase();
      if (!email || (email !== '*' && !email.includes('@'))) throw new HttpError(400, 'email must be * or an address');
      await ensureRulesTable(env);
      if (body.rules === null) {
        await env.DB.prepare('DELETE FROM rules WHERE email = ?').bind(email).run();
        return json({ ok: true });
      }
      const rules = cleanRules(body.rules);
      await env.DB.prepare(
        'INSERT INTO rules (email, data, updated_at) VALUES (?, ?, ?) '
        + 'ON CONFLICT(email) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at',
      ).bind(email, JSON.stringify(rules), Date.now()).run();
      return json({ ok: true, rules });
    }
    throw new HttpError(405, 'method not allowed');
  }
  throw new HttpError(404, 'not found');
}

// ---- Picker logins ---------------------------------------------------------
// A picker email is a shared family login: the game asks who is playing
// instead of treating the login as one player. The admin page manages them.

let pickersTableReady = false;

async function ensurePickersTable(env) {
  if (pickersTableReady) return;
  await env.DB.prepare('CREATE TABLE IF NOT EXISTS pickers (email TEXT PRIMARY KEY, added_at INTEGER NOT NULL)').run();
  pickersTableReady = true;
}

async function isPicker(env, email) {
  await ensurePickersTable(env);
  return Boolean(await env.DB.prepare('SELECT 1 FROM pickers WHERE email = ?').bind(email).first());
}

function safeJson(text) {
  try { return JSON.parse(text); } catch { return {}; }
}

// ---- Players on one account ("Who's playing?") ----------------------------
//
// Kids often share one phone and one family sign-in, so an account can hold
// up to MAX_PROFILES players, each with their own save. Any sign-in can add
// players (More > Switch or add player). A device remembers who last played on it;
// sign-ins the admin marks as "picker" accounts (a shared family login) ask
// "Who's playing?" on every visit instead. The account's own
// player has id "main" and keeps its saves under the plain email (so saves
// made before profiles existed stay put); the others are stored under
// "email#id". Everything keyed by player (saves, save history) uses that key.

let avatarsTableReady = false;

async function ensureAvatarsTable(env) {
  if (avatarsTableReady) return;
  await env.DB.prepare('CREATE TABLE IF NOT EXISTS avatars (player TEXT PRIMARY KEY, avatar TEXT NOT NULL, updated_at INTEGER NOT NULL)').run();
  avatarsTableReady = true;
}

async function avatarFor(env, player) {
  await ensureAvatarsTable(env);
  const row = await env.DB.prepare('SELECT avatar FROM avatars WHERE player = ?').bind(player).first();
  return row ? row.avatar : 'default';
}

const MAX_PROFILES = 8;
let profilesTableReady = false;

async function ensureProfilesTable(env) {
  if (profilesTableReady) return;
  await env.DB.prepare(
    'CREATE TABLE IF NOT EXISTS profiles (email TEXT NOT NULL, id TEXT NOT NULL, name TEXT NOT NULL, '
    + 'created_at INTEGER NOT NULL, PRIMARY KEY (email, id))',
  ).run();
  profilesTableReady = true;
}

async function listProfiles(env, email) {
  await ensureProfilesTable(env);
  const { results } = await env.DB.prepare('SELECT id, name FROM profiles WHERE email = ? ORDER BY created_at').bind(email).all();
  const main = results.find((row) => row.id === 'main');
  return [
    { id: 'main', name: main ? main.name : displayName(email) },
    ...results.filter((row) => row.id !== 'main').map((row) => ({ id: row.id, name: row.name })),
  ];
}

function cleanName(value) {
  const name = String(value || '').replace(/[^\p{L}\p{N} '.-]/gu, '').trim().slice(0, 12);
  if (!name) throw new HttpError(400, 'a name is needed');
  return name;
}

async function addProfile(request, env, email) {
  const body = await request.json().catch(() => ({}));
  const name = cleanName(body.name);
  const profiles = await listProfiles(env, email);
  if (profiles.length >= MAX_PROFILES) throw new HttpError(400, `up to ${MAX_PROFILES} players per sign-in`);
  if (profiles.some((p) => p.name.toLowerCase() === name.toLowerCase())) throw new HttpError(409, 'that name is taken');
  const id = [...crypto.getRandomValues(new Uint8Array(4))].map((b) => b.toString(16).padStart(2, '0')).join('');
  await env.DB.prepare('INSERT INTO profiles (email, id, name, created_at) VALUES (?, ?, ?, ?)').bind(email, id, name, Date.now()).run();
  return json({ profile: { id, name } }, 201);
}

// The player a request is for: X-Profile header, or ?profile= (WebSockets
// can't send headers). Missing means the account's own player.
async function requestProfile(request, env, email, url) {
  const id = request.headers.get('X-Profile') || url.searchParams.get('profile') || 'main';
  const profiles = await listProfiles(env, email);
  const profile = profiles.find((p) => p.id === id);
  if (!profile) throw new HttpError(404, 'no such player on this sign-in');
  return { ...profile, key: profileKey(email, profile.id) };
}

function profileKey(email, id) {
  return id === 'main' ? email : `${email}#${id}`;
}

// ---- Identity -------------------------------------------------------------

async function playerEmail(request, env) {
  if (env.DEV_PLAYER_EMAIL) return env.DEV_PLAYER_EMAIL; // local testing only (.dev.vars)

  const token = request.headers.get('Cf-Access-Jwt-Assertion');
  if (!token) throw new HttpError(401, 'not signed in through Cloudflare Access');
  if (!env.ACCESS_TEAM_DOMAIN || !env.ACCESS_AUD) throw new HttpError(500, 'Access is not configured on the server');

  const claims = await verifyAccessJwt(token, env.ACCESS_TEAM_DOMAIN, env.ACCESS_AUD);
  if (!claims.email) throw new HttpError(401, 'sign-in has no email');
  return String(claims.email).toLowerCase();
}

// Admins are listed in wrangler.toml as SHA-256 hashes of their sign-in
// emails (the repository is public, so the addresses themselves stay out).
async function isAdmin(email, env) {
  const hashes = String(env.ADMIN_EMAIL_SHA256 || '').split(',').map((v) => v.trim().toLowerCase()).filter(Boolean);
  if (!hashes.length || !email) return false;
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(email));
  const hex = [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
  return hashes.includes(hex);
}

let cachedKeys = null;
let cachedKeysAt = 0;

async function accessKeys(teamDomain) {
  if (cachedKeys && Date.now() - cachedKeysAt < 60 * 60 * 1000) return cachedKeys;
  const res = await fetch(`https://${teamDomain}/cdn-cgi/access/certs`);
  if (!res.ok) throw new HttpError(500, 'could not load Access signing keys');
  const { keys } = await res.json();
  cachedKeys = keys;
  cachedKeysAt = Date.now();
  return keys;
}

async function verifyAccessJwt(token, teamDomain, aud) {
  const parts = token.split('.');
  if (parts.length !== 3) throw new HttpError(401, 'bad sign-in token');
  const [headerB64, payloadB64, sigB64] = parts;
  const header = JSON.parse(textFromB64url(headerB64));
  const payload = JSON.parse(textFromB64url(payloadB64));

  if (header.alg !== 'RS256') throw new HttpError(401, 'bad sign-in token');
  const jwk = (await accessKeys(teamDomain)).find((key) => key.kid === header.kid);
  if (!jwk) throw new HttpError(401, 'unknown sign-in key');

  const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  const ok = await crypto.subtle.verify(
    'RSASSA-PKCS1-v1_5', key, bytesFromB64url(sigB64), new TextEncoder().encode(`${headerB64}.${payloadB64}`),
  );
  if (!ok) throw new HttpError(401, 'bad sign-in signature');

  const now = Math.floor(Date.now() / 1000);
  const audiences = Array.isArray(payload.aud) ? payload.aud : [payload.aud];
  if (!audiences.includes(aud)) throw new HttpError(401, 'sign-in is for a different site');
  if (payload.iss !== `https://${teamDomain}`) throw new HttpError(401, 'sign-in from an unknown issuer');
  if (typeof payload.exp !== 'number' || payload.exp < now) throw new HttpError(401, 'sign-in expired');
  return payload;
}

// ---- Helpers --------------------------------------------------------------

// "dad.ward@example.com" -> "Dad"
function displayName(email) {
  const first = email.split('@')[0].split(/[._+-]/)[0] || 'Player';
  return (first[0].toUpperCase() + first.slice(1)).slice(0, 12);
}

class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  });
}

function bytesFromB64url(value) {
  const b64 = value.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((value.length + 3) % 4);
  return Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
}

function textFromB64url(value) {
  return new TextDecoder().decode(bytesFromB64url(value));
}
