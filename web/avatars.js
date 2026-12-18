// Trainer looks a player can walk as, in their own game and as the rest of
// the family sees them on the map (More > Your trainer look). gfx is the game's OBJ_EVENT_GFX_* id
// (include/constants/event_objects.h); every one here is a standard walking
// trainer. On a bike or surfing everyone still shows as Brendan or May.
// Shared by the page (web/app.js) and the server (worker/index.js).
export const AVATARS = [
  { key: 'default', name: 'Brendan or May (your own)', gfx: 0 },
  { key: 'youngster', name: 'Youngster', gfx: 35 },
  { key: 'lass', name: 'Lass', gfx: 47 },
  { key: 'bug-catcher', name: 'Bug Catcher', gfx: 36 },
  { key: 'camper', name: 'Camper', gfx: 31 },
  { key: 'picnicker', name: 'Picnicker', gfx: 32 },
  { key: 'hiker', name: 'Hiker', gfx: 55 },
  { key: 'black-belt', name: 'Black Belt', gfx: 44 },
  { key: 'beauty', name: 'Beauty', gfx: 45 },
  { key: 'ninja-boy', name: 'Ninja Boy', gfx: 5 },
  { key: 'twin', name: 'Twin', gfx: 6 },
  { key: 'little-boy', name: 'Little Boy', gfx: 11 },
  { key: 'little-girl', name: 'Little Girl', gfx: 12 },
  { key: 'expert-m', name: 'Expert (man)', gfx: 21 },
  { key: 'expert-f', name: 'Expert (woman)', gfx: 22 },
  { key: 'fisherman', name: 'Fisherman', gfx: 50 },
  { key: 'sailor', name: 'Sailor', gfx: 49 },
  { key: 'scientist', name: 'Scientist', gfx: 46 },
  { key: 'psychic', name: 'Psychic', gfx: 37 },
  { key: 'hex-maniac', name: 'Hex Maniac', gfx: 40 },
  { key: 'cook', name: 'Cook', gfx: 27 },
  { key: 'gentleman', name: 'Gentleman', gfx: 48 },
  { key: 'old-man', name: 'Old Man', gfx: 29 },
  { key: 'aqua', name: 'Team Aqua Grunt', gfx: 117 },
  { key: 'magma', name: 'Team Magma Grunt', gfx: 119 },
];

export function avatarByKey(key) {
  return AVATARS.find((a) => a.key === key) || AVATARS[0];
}
