# Playing Emerald in a phone browser

This branch compiles the game's C source straight to WebAssembly (based on
[tripplyons/pokeemerald-wasm](https://github.com/tripplyons/pokeemerald-wasm)).
There is no emulator: the browser runs the game's own code, and a small layer
in `src/wasm_display.c`, `include/wasm/` and `web/` stands in for the Game Boy
hardware.

## Build

On Ubuntu 24.04 (other systems: same tools, different install command):

```sh
sudo apt-get install -y build-essential libpng-dev clang-20 lld-20 binutils-arm-none-eabi nodejs
curl -LsSf https://astral.sh/uv/install.sh | sh   # Python runner used by the asset scripts
make -j4 tools
make -j4 wasm            # writes build/wasm/pokeemerald.wasm
make serve-wasm          # play at http://localhost:8000
make wrangler-site       # copies the playable site into dist/cloudflare
```

Use clang 20 or newer. Ubuntu's default clang 18 builds a file that runs but
shows only a black screen. The Makefile picks `clang-20` automatically when
it is installed.

The normal GBA build (`make`) still works and still matches the original ROM.

## Host it

There are two ways. Both are free on Cloudflare, and neither needs a server
of your own.

### Option A: quick, saves stay on each phone

`dist/cloudflare` is a plain folder of files (about 12 MB), so any static
host works.

1. Create a free Cloudflare account.
2. **Workers & Pages → Create → Pages → Upload assets**: name the project, drag
   in the contents of `dist/cloudflare`, deploy.
3. In the project, **Custom domains → Set up a custom domain**. Then add the
   family login as in step 6 below (only the Access application and policy;
   the `[vars]` part is for Option B).

Saves live only in each phone's browser (see Saves below).

### Option B: family site with account saves (recommended)

The game is served by a small Cloudflare Worker (`worker/index.js`) that also
keeps every player's save in a Cloudflare D1 database, keyed by the email
they sign in with. A cleared browser or a new phone continues the same game,
and the last 20 saves per player are kept for rolling back. GitHub rebuilds
and republishes the site every time the `web` branch changes.

1. **Cloudflare account.** Create one, and add your domain to it (or plan to
   use a subdomain such as `emerald.example.com`).
2. **Database.** **Storage & Databases → D1 → Create**, name it
   `emerald-saves`. Open its **Console** tab, paste the contents of
   `worker/schema.sql`, and run it. Copy the database's **ID** into
   `database_id` in `wrangler.toml`.
3. **Deploy key for GitHub.** In Cloudflare, **My Profile → API Tokens → Create
   Token → "Edit Cloudflare Workers" template → Create**. Copy the token. Also
   copy your **Account ID** (shown on the Workers & Pages overview page).
   Put the Account ID in `account_id` in `wrangler.toml`. In GitHub, open the
   repository's **Settings → Secrets and variables → Actions → New repository
   secret** and add `CLOUDFLARE_API_TOKEN`.
4. **First deploy.** Push any change to `web`. From then on every change to
   `web` deploys by itself. (**Actions → Run workflow** only appears once the
   workflow is on the default branch.)
5. **Your address.** The Worker is served at
   `emerald.<your-account>.workers.dev`. If your domain's DNS is on Cloudflare,
   you can instead add it under **Workers & Pages → emerald → Settings →
   Domains & Routes → Custom domain**. If your DNS stays elsewhere (for
   example IONOS), add a plain HTTP redirect there from your subdomain to the
   workers.dev address. Don't use "masked" or framed forwarding: the sign-in
   page and Add to Home Screen don't work inside a frame.
6. **Family login.** On a workers.dev address, open **Workers & Pages →
   emerald → Settings → Domains & Routes**, and turn on **Cloudflare Access**
   for the workers.dev route. On a custom domain, use **Zero Trust → Access →
   Applications → Add → Self-hosted** with that address. Either way, and add a policy that allows your family's email
   addresses (one-time code by email, free for up to 50 people). Then copy two
   values into `wrangler.toml` under `[vars]`:
   - `ACCESS_TEAM_DOMAIN`: your team domain, like `yourfamily.cloudflareaccess.com`
     (Zero Trust → Settings → Custom pages).
   - `ACCESS_AUD`: the application's **Application Audience (AUD) Tag**
     (on the application's Overview tab).
   The Worker checks Access's signed sign-in token, so saves are only read or
   written for the person actually signed in.
7. **Phones.** Open the address, sign in, then **Share → Add to Home Screen**
   (iPhone) or **⋮ → Add to Home screen** (Android).

To try the Worker locally: put `DEV_PLAYER_EMAIL=you@example.com` in a
`.dev.vars` file (it skips the sign-in check, so never deploy it), run
`npx wrangler d1 execute emerald-saves --local --file worker/schema.sql`, then
`npx wrangler dev`.

The built game contains Nintendo's graphics, music and text. Keep it behind
the family login; do not publish it openly.

## Admin page and house rules

`/admin` (for example `https://emerald.wardtechnet.com/admin`) is for the
game admin only. The Worker lets a signed-in family member through only if
the SHA-256 of their email is in `ADMIN_EMAIL_SHA256` in `wrangler.toml`
(hashes keep the address out of this public repository). Make one with
`printf '%s' you@example.com | sha256sum`.

The **Game rules** section sets, for everyone or for one player:

- EXP from battles, prize money from trainers and the wild encounter rate,
  each as a percent of normal (0% encounters turns wild battles off).
- The game clock: the device's real time, shifted by some hours, or locked
  to one hour of the day (the day still changes at midnight). Berries,
  tides and daily events follow it.
- A day and night look: outdoor maps get an evening or night tint.

The **Wild Pokémon** section replaces who appears in grass, caves and
surfing on any route or area, for everyone or one player: check Pokémon
and each gets an equal share, at the area's usual levels (fishing and Rock
Smash stay as they are). Stored as `encounters` in the rules
(`{"group:num": [species ids]}`) and written into `gWasmEncounterOverrides`.
The route and species lists come from `tools/generate_admin_data.mjs`.

The **Logins** section marks shared logins (a `pickers` table): a family
email the kids share, which asks "Who's playing?" when the game opens. The
profiles behind that picker come with the multiplayer work.

Rules live in the `rules` table of the D1 database (the Worker creates it).
The game reads them at start-up, every 5 minutes and whenever it comes back
to the front; `web/app.js` writes them into `gWasmRules`
(`include/wasm_rules.h`), and small `#if WASM` hooks apply them. The browser
also feeds the game's real-time clock, which had no real time behind it in
the web build before. Replays (`?automate=1`) skip rules and the clock so
they stay deterministic; add `&rules=1` to test with them.

## Saves

Saving in the game writes the save into that browser. On the Option B site it
is also sent to your account a moment later, and when the game opens it uses
whichever copy is newer. **More** shows whether the account copy is up to
date. **More → Back up save** downloads a copy; **Restore save** loads one,
including a `.sav` from a real cartridge or an emulator.

## Sound

The game's own sound engine runs in the browser: music, sound effects and
Pokémon cries are mixed in C (a portable rewrite of the GBA engine, from the
pokeemerald-multiplatform project) and played through Web Audio. The song and
instrument data are assembled into `build/wasm/sound.bin` (which is why the
build needs `binutils-arm-none-eabi`), and the page loads it into the game's
memory at start. Sound starts on the first tap or key press, because browsers
don't allow pages to make noise before that. **More → Sound** turns it off.
It is muted at faster speeds.

## Battles and trades with family

On the Option B site, the Cable Club in every Pokémon Center works over the
internet, as if the phones were joined by a link cable. Both players go
upstairs in any Pokémon Center (it opens once you have the Pokédex), talk to
the lady at the right-hand counter at about the same time, and pick the same
thing (Trade Center or Colosseum). The first player to talk is the leader and
presses A to start the link. Up to four players can share a cable; **More →
Link cable** picks cable 1, 2 or 3, so two pairs can play at once. A note over
the screen shows who is plugged in.

How it works: `src/wasm_link.c` takes the game's link-cable blocks (one per
frame, the same as the real cable) and `web/link.js` sends them over a
WebSocket to `/api/link`. There a Durable Object (`worker/link.js`) acts as the
cable: it puts one block from each player into a "round" and sends every round
to every player, so all games see the same data in the same order, as on the
GBA. Everything else (trading, battles, saving after a trade) is the game's
own code. `wrangler deploy` creates the Durable Object the first time, from
the `[[migrations]]` entry in `wrangler.toml`; it runs on the Workers Free
plan.

To try it locally, run `npx wrangler dev` with `DEV_PLAYER_EMAIL` set in
`.dev.vars`, and open two windows with `?player=Dad` and `?player=Kid` so the
names differ.

## Seeing family on the map

Everyone playing at the same time shows up in everyone else's game: anyone on
the same map appears as a trainer (the rival Brendan or May, on a bike or
surfing when they are) who walks where that player walks, with their name over
their head. Up to seven others are shown at once. You walk through them, and
talking to them does nothing. **More → Show other players** turns it off on
that device: you are then hidden from others too, and the list under it shows
who is playing right now.

How it works: `src/wasm_presence.c` reports this game's map, tile, facing and
bike or surf state each frame, and shows the other players as object events
with local ids no map uses (0xE0 and up). It leaves the last four object slots
free for the map's own scripts, and adds only new ones while no script is
running. `web/presence.js` sends this game's spot to `/api/presence` when it
changes and queues each other player's steps so their trainer walks the same
path. The server side is one Durable Object (`worker/presence.js`) that relays
the spots. It uses WebSocket hibernation, so it sleeps between messages.

**Talking to another player** (face their trainer and press A) asks "Link up
with NAME?" with the Cable Club's own Trade Center / Colosseum menu. After
saving, the other player's game says "NAME wants to battle! Will you battle?"
(or trade) as soon as they are free to move. If they say yes and save, both
games run the Cable Club's normal linkup on a private link cable and walk
straight into the Colosseum (single battle) or Trade Center; leaving the room
puts each player back where they stood. A "no", or the other player leaving,
cancels the waiting player's linkup with "NAME can't link up right now."
Scripts: `data/wasm/presence_scripts.s` (WASM build only); invites pass
through `worker/presence.js`; the private cable is `/api/link?room=...`.

**More → Your trainer look** picks another trainer to walk as (Hiker, Lass,
Team Aqua Grunt, ...; list in `web/avatars.js`). It changes the player's own
character on foot and how the others see them. It is stored per player on the
server (D1 table `avatars`, `/api/avatar`). On a bike or surfing everyone is
still Brendan or May, and since other trainers have no running frames, running
uses their fast-walk frames.

To try it locally, use the same `wrangler dev` setup as above and open two or
three windows with different `?player=` names.

## Several players on one sign-in

Any sign-in can hold up to 8 players. Open **More → Switch or add player**,
type a name and tap **Add**, then tap the name to play. Every player has
their own game, save and house rules, and their own name in the Cable Club.
Each device remembers who last played on it, so a kid's own tablet opens
straight into their game, even when everyone signs in with the same email.

When one device is passed around, tick **Shared device: ask who's playing
every time** (in the picker, or under **More**). That is remembered on that
device only, and it then opens to **Who's playing?** every time. A shared
device leaves the sign-in's own player (the parent's game) off the list;
untick the box to see it again. Another way
is to mark the sign-in as a *picker* (shared) login on the admin page
(`/admin`), which does the same on every device. A sign-in with only one player skips the question.

On the server, the login's own player keeps its saves under the plain email.
Each extra player is stored under `email#id`, and the `profiles` table holds
their names. The page sends the chosen player as an `X-Profile` header (or
`?profile=` on the link WebSocket).

## Trade evolutions without a partner

Kadabra, Machoke, Graveler, Haunter, and Pokémon holding a trade item (Onix
with a Metal Coat, Seadra with a Dragon Scale, and so on) only evolve when
traded. **More → Trade evolution** lists party Pokémon that would evolve if
traded now. Tap one while you can walk around and the game's own evolution
scene plays, as if it had just come back from a trade. A trade item is used
up, just like a real trade. Pressing B during the scene stops it, as usual.
The game side is `src/wasm_trade_evo.c`.

## Known gaps

- The Union Room, wireless games and Record Corner over the wireless adapter
  are not connected (the game behaves as if no wireless adapter is plugged in).
  Cable Club trades and single battles are tested; double and multi battles
  and the Record Corner use the same link and should work, but are untested.
