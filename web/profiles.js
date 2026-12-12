// "Who's playing?": several players on one family sign-in, each with their
// own save, for kids who share a phone. The list lives on the server
// (worker/index.js, /api/profiles). Any sign-in can add players from
// More > Switch or add player. Once a sign-in has more than one player, each device
// remembers who last played on it and opens straight into their game (so a
// kid's own tablet just works). A device marked "Shared device" (checkbox in
// the picker and in More) asks on every visit and leaves the login's own
// player off the list. Sign-ins the admin marked as shared "picker" accounts
// also ask on every visit. A reload in the same tab remembers the choice.

const SESSION_KEY = 'pokeemerald.profile';
const LAST_KEY = 'pokeemerald.profile.last';
// Per device, set once: 'shared' means a device the kids pass around, which
// asks "Who's playing?" every time the game opens (like a shared login).
const DEVICE_KEY = 'pokeemerald.device';

export function isSharedDevice() {
  return read(localStorage, DEVICE_KEY) === 'shared';
}

function setSharedDevice(shared) {
  write(localStorage, DEVICE_KEY, shared ? 'shared' : null);
  for (const box of document.querySelectorAll('.shared-device-toggle')) box.checked = shared;
}

// Wire every "Shared device" checkbox on the page (picker and More menu).
export function bindSharedDeviceToggles() {
  for (const box of document.querySelectorAll('.shared-device-toggle')) {
    box.checked = isSharedDevice();
    if (box.dataset.bound) continue;
    box.dataset.bound = '1';
    box.addEventListener('change', () => {
      setSharedDevice(box.checked);
      document.dispatchEvent(new Event('shared-device-change'));
    });
  }
}

function read(storage, key) {
  try { return storage.getItem(key); } catch { return null; }
}

function write(storage, key, value) {
  try {
    if (value == null) storage.removeItem(key);
    else storage.setItem(key, value);
  } catch {
    // Storage disabled: the picker just asks again next time.
  }
}

async function fetchProfiles() {
  try {
    const res = await fetch('api/profiles', { cache: 'no-store', credentials: 'same-origin' });
    if (!res.ok || !(res.headers.get('content-type') || '').includes('application/json')) return null;
    const { picker, profiles } = await res.json();
    if (!Array.isArray(profiles) || !profiles.length) return null;
    return { picker: Boolean(picker), profiles };
  } catch {
    return null;
  }
}

async function addProfile(name) {
  const res = await fetch('api/profiles', {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || `could not add (${res.status})`);
  return body.profile;
}

// Resolves to { id, name, profiles } once a player is chosen. Without the
// family server (plain static hosting) it resolves to the only player.
export async function choosePlayer({ forcePicker = false } = {}) {
  const found = await fetchProfiles();
  // No family server (plain static hosting): just this player.
  if (!found) return { id: 'main', name: '', profiles: [] };
  const { profiles } = found;
  const picker = found.picker || isSharedDevice();

  if (!forcePicker) {
    // This tab's choice first; then, unless this is a shared "ask every
    // time" login, whoever last played on this device.
    const remembered = read(sessionStorage, SESSION_KEY) || (picker ? null : read(localStorage, LAST_KEY));
    const chosen = profiles.find((p) => p.id === remembered);
    if (chosen) return { ...chosen, profiles };
    // Only one player and nothing to choose: go straight in.
    if (!picker && profiles.length === 1) return { ...profiles[0], profiles };
  }

  return new Promise((resolve) => showPicker(profiles, (profile, list) => {
    write(sessionStorage, SESSION_KEY, profile.id);
    write(localStorage, LAST_KEY, profile.id);
    resolve({ ...profile, profiles: list });
  }));
}

// Pick someone else: forget this tab's choice and start the page again.
export function switchPlayer() {
  write(sessionStorage, SESSION_KEY, null);
  write(sessionStorage, 'pokeemerald.profile.ask', '1');
  location.reload();
}

export function pickerRequested() {
  const ask = read(sessionStorage, 'pokeemerald.profile.ask') === '1';
  write(sessionStorage, 'pokeemerald.profile.ask', null);
  return ask;
}

function showPicker(profiles, onPick) {
  const root = document.getElementById('player-picker');
  const list = root.querySelector('.player-list');
  const form = root.querySelector('form');
  const input = form.querySelector('input');
  const error = root.querySelector('.player-error');
  const last = read(localStorage, LAST_KEY);
  let current = profiles;

  function render() {
    // A shared device leaves out the login's own player (the parent's game),
    // so kids only see each other. Untick "Shared device" to get it back.
    const shown = isSharedDevice() ? current.filter((p) => p.id !== 'main') : current;
    list.replaceChildren(...shown.map((profile) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'player-button';
      button.textContent = profile.name;
      if (profile.id === last) button.classList.add('last');
      button.addEventListener('click', () => {
        root.hidden = true;
        onPick(profile, current);
      });
      return button;
    }));
    form.hidden = current.length >= 8;
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const name = input.value.trim();
    if (!name) return;
    error.textContent = '';
    try {
      const profile = await addProfile(name);
      current = [...current, profile];
      input.value = '';
      render();
    } catch (err) {
      error.textContent = err.message;
    }
  });

  bindSharedDeviceToggles();
  document.addEventListener('shared-device-change', render);
  render();
  root.hidden = false;
  (list.querySelector('.last') || list.querySelector('button'))?.focus();
}
