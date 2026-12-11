// The catalog page (/listen/catalog): every song the studio has, searched, browsed by style, zone, kind of place, moment and
// date, and played. (2026-12-11, Sky: "design a /listen/catalog which is a nice user interface and player ... which lets us nicely
// search by categories, date, and warcraft locations", "this way we can always see the whole catalog and show it off".)
//
// It loads the whole list once (GET /api/catalog: a few thousand rows), filters it here as fast as typing, and asks every half
// minute whether the catalog's version moved. One song's sheet history and traits come when it is opened (/api/catalog/song).
// Good and Bad go to the server as a page of takes sends them (POST /api/verdict, from "listen"). A song is played from its
// whole-track file (tools/listen.py writes it): a plain audio element, as the gaming PC's Firefox plays it.
(() => {
  "use strict";

  const STYLE = { knight: "Knight Rock", warcraft: "Warcraft", house: "House" };
  const ROLE = { wander: "On the road", town: "Towns", ember: "Inns and quiet hours", depths: "Caves and halls", night: "Night", camp: "Camps",
                 storm: "Storms", battle: "Fights", boss: "Bosses", battleground: "Battlegrounds" };
  const ROLE_SAID = { wander: "walking the land", town: "a town", ember: "an inn or a quiet hour", depths: "a cave or a hall", night: "the night",
                      camp: "a camp", storm: "a storm", battle: "a fight", boss: "a boss", battleground: "a battleground" };
  const ROLES = Object.keys(ROLE);
  const STAND = { player: "In the player", coming: "Coming in", resting: "Resting", bad: "Out on a Bad", "left out": "Left out", paper: "On paper" };
  const STAND_SAID = { player: "In the player: the game can play it now.", coming: "Recorded and sound: it comes into the player at the next build.",
                       resting: "Resting: staged and kept out of the player.", bad: "Out of the player on your Bad.",
                       "left out": "Left out of the player for a plain fault in its recordings.", paper: "On paper: its sheet is written and nothing is recorded." };
  const TAGS = { "old-1204": "the old writer's song, resting since December 4; it comes back only reworked", "audit-1126": "rested by the audit of November 26",
                 "retold-1126": "its theme was retold upside down (the audit of November 26)", "bands-1202": "a band's song, rested on December 2",
                 "unheld-1127": "an act's song let go on November 27", "fiddle-1203": "rested with the fiddle's songs on December 3", bad: "you called it Bad" };
  const TRAIT = { character: "Character", kind: "Kind of place", role: "Written for", weight: "Weight", mode: "Mode", pace: "Pace", metre: "Metre", length: "Length",
                  players: "Played by", lead: "Lead", rhythm: "Rhythm", bass: "Bass", bed: "Bed", kit: "Kit", "drums beside": "Drums beside the kit",
                  "tune range": "The tune's range", "tune motion": "The tune's motion", "tune pace": "The tune's notes", "tune height": "The tune sits",
                  summit: "Summit", solo: "Solo", swing: "Levels", chords: "The theme's chords", form: "Summits", writer: "Writer" };
  const SORTS = { new: "Newest first", title: "By title", long: "Longest first", fast: "Fastest first", heard: "Most heard", lean: "Closest to your taste" };
  const ART = "/listen/catalog-art/";
  // Which of Forever's loading-screen drawings stands behind a page's title: by the color of the place or the moment.
  const BEHIND = { pastoral: "excavation", highland: "zephras-isle", haunted: "ruins-of-lordaeron", desert: "kalimdor", jungle: "excavation", infernal: "kalimdor",
                   regal: "old-ironforge", mystic: "dalaran", marsh: "ruins-of-lordaeron", coast: "eastern-kingdoms", frozen: "zephras-isle",
                   wander: "eastern-kingdoms", town: "old-ironforge", ember: "old-ironforge", depths: "old-ironforge", night: "dalaran", camp: "excavation",
                   storm: "eastern-kingdoms", battle: "kalimdor", boss: "ruins-of-lordaeron", battleground: "kalimdor",
                   knight: "kalimdor", warcraft: "eastern-kingdoms", house: "dalaran" };
  const PAGE = 200;

  const $ = (selector, root) => (root || document).querySelector(selector);
  const esc = (text) => String(text === null || text === undefined ? "" : text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const cap = (text) => String(text || "").replace(/(^|[\s-])([a-z])/g, (m, a, b) => a + b.toUpperCase());
  const clock = (seconds) => { const s = Math.max(0, Math.round(seconds || 0)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const LONG_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const day = (iso, long) => {
    const [y, m, d] = String(iso || "").slice(0, 10).split("-").map(Number);
    if (!y || !m || !d) return "";
    return long ? LONG_MONTHS[m - 1] + " " + d + ", " + y : MONTHS[m - 1] + " " + d + (y === new Date().getFullYear() ? "" : ", " + y);
  };
  const stagedDay = (song) => { const t = new Date(song.staged * 1000); return t.getFullYear() + "-" + String(t.getMonth() + 1).padStart(2, "0") + "-" + String(t.getDate()).padStart(2, "0"); };
  const ICON = {
    play: '<svg viewBox="0 0 20 20"><path d="M6 3.500v13l11-6.500z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 20 20"><path d="M5 3.500h3.500v13H5zM11.500 3.500H15v13h-3.500z" fill="currentColor"/></svg>',
  };

  const state = {
    songs: [], byTrack: new Map(), zones: [], bySlug: new Map(), patterns: [], queue: [], kinds: [], version: 0, synced: "",
    art: { zones: {}, kinds: {}, roles: {}, styles: {}, hero: {}, credit: "" },
    filters: { style: null, stand: null, sort: "new" },       // stand: the listener's choice of which songs show; null for the view's own
    lists: new Map(), limits: new Map(), open: null, live: null, liveOff: false,
  };
  const player = { list: [], index: -1, track: null, shuffle: false, again: false };
  const audio = $("#audio");

  // --- what a song is, in words -----------------------------------------------------------
  const fit = (song, zone) => {
    // As the player reckons it (forever.js, _mood): written for this kind of place first; lists it; shares its second kind.
    if (!zone.kinds.length || !song.kinds.length) return null;
    const own = song.kinds.length < 5 ? song.kinds[0] : null;
    if (own === zone.kinds[0]) return 0;
    if (song.kinds.includes(zone.kinds[0])) return 1;
    if (song.kinds.some((kind) => zone.kinds.includes(kind))) return 2;
    return null;
  };
  const picture = (group, name) => (state.art[group] && state.art[group][name] ? ART + state.art[group][name] : "");
  // A song's picture: a zone it is written for first (one of them, the same one every time for that song, so that forty
  // pastoral songs are not forty pictures of Elwynn); for a song written for anywhere, its moment's.
  const pick = (text, among) => { let sum = 0; for (let i = 0; i < text.length; i++) sum = (sum * 31 + text.charCodeAt(i)) >>> 0; return among[sum % among.length]; };
  const songPlace = (song) => {
    if (song.kinds.length >= 5 || !song.kinds.length) return "";
    const zones = state.zones.filter((zone) => zone.kinds[0] === song.kinds[0] && picture("zones", zone.slug));
    return zones.length ? picture("zones", pick(song.family, zones).slug) : picture("kinds", song.kinds[0]);
  };
  const songPicture = (song) => songPlace(song) || picture("roles", song.role) || picture("styles", song.style);
  // A tile: a picture in its frame; where there is none (the game's art was not fetched: tools/catalog_art.py), the page's own
  // color for the kind of place, the moment or the style (`tint`), with a letter on it.
  const tile = (url, letter, inner, tint) => '<div class="tile' + (url ? "" : " t-" + esc(tint || "none")) + '"' + (url ? ' style="background-image:url(\'' + esc(url) + '\')"' : ' data-letter="' + esc(letter || "♪") + '"') + ">" + (inner || "") + "</div>";
  const cover = (song, inner) => tile(songPicture(song), song.title.slice(0, 1), '<span class="ring ' + song.style + '"></span>'
    + (songPlace(song) && picture("roles", song.role) ? '<span class="badge" style="background-image:url(\'' + esc(picture("roles", song.role)) + '\')"></span>' : "") + (inner || ""),
    song.kinds.length && song.kinds.length < 5 ? song.kinds[0] : song.style);
  const under = (song) => (song.character ? cap(song.character) : cap(song.family.replace(/-\d+$/, "").replace(/-/g, " "))) + " · take " + song.take;
  const places = (song) => (song.kinds.length >= 5 ? ["anywhere"] : song.kinds);

  function prepare(data) {
    state.songs = data.songs;
    state.zones = data.zones;
    state.patterns = data.patterns;
    state.queue = data.queue;
    state.kinds = data.kinds;
    state.version = data.version;
    state.synced = data.synced;
    state.byTrack = new Map(state.songs.map((song) => [song.track, song]));
    state.bySlug = new Map(state.zones.map((zone) => [zone.slug, zone]));
    for (const song of state.songs) {
      song.zones = state.zones.filter((zone) => { const f = fit(song, zone); return f !== null && f <= 1; }).map((zone) => zone.slug);
      song.day = song.written || stagedDay(song);
      song.hay = [song.title, song.family, song.character, STYLE[song.style], song.style, ROLE[song.role], song.role, places(song).join(" "), song.mode, song.metre,
                  Math.round(song.tempo) + " bpm", song.lead, song.players, song.writer, STAND[song.state], song.tag, song.verdict, song.day, day(song.day, true),
                  song.zones.map((slug) => state.bySlug.get(slug).name).join(" "), "take " + song.take, song.light ? "light" : "heavy"].join(" ").toLowerCase();
    }
  }

  // --- the lists ----------------------------------------------------------------------------
  // Which songs a list shows. "current" is the catalog as the game has it or is about to: in the player, or recorded and coming in.
  const stands = (song, stand) => stand === "all" ? true : stand === "current" ? song.state === "player" || song.state === "coming" : stand === "paper" ? !song.recorded
    : stand === "resting" ? song.recorded && (song.state === "resting" || song.state === "bad" || song.state === "left out") : song.state === stand;
  const sorted = (songs, how) => {
    const by = { new: (a, b) => b.staged - a.staged, title: (a, b) => a.title.localeCompare(b.title), long: (a, b) => b.seconds - a.seconds, fast: (a, b) => b.tempo - a.tempo,
                 heard: (a, b) => b.hearings - a.hearings || b.staged - a.staged, lean: (a, b) => b.lean - a.lean || b.staged - a.staged }[how] || null;
    return by ? [...songs].sort(by) : songs;
  };
  const standing = (usual) => state.filters.stand || usual || "current";
  const filtered = (songs, usual) => sorted(songs.filter((song) => (!state.filters.style || song.style === state.filters.style) && stands(song, standing(usual))), state.filters.sort);
  const count = (stand, songs) => (songs || state.songs).filter((song) => (!state.filters.style || song.style === state.filters.style) && stands(song, stand)).length;

  function tools(songs, usual) {
    const chips = [["current", "Current"], ["player", "In the player"], ["coming", "Coming in"], ["resting", "Resting, recorded"], ["paper", "Sheets only"], ["all", "Everything"]]
      .map(([key, label]) => '<button class="chip' + (standing(usual) === key ? " on" : "") + '" data-stand="' + key + '">' + label + " <span class=\"dim\">" + count(key, songs) + "</span></button>").join("");
    const styles = Object.keys(STYLE).map((key) => '<button class="chip ' + key + (state.filters.style === key ? " on" : "") + '" data-style="' + key + '">' + STYLE[key] + "</button>").join("");
    const sorts = Object.entries(SORTS).map(([key, label]) => '<option value="' + key + '"' + (state.filters.sort === key ? " selected" : "") + ">" + label + "</option>").join("");
    return '<div class="tools">' + styles + '<span class="gap"></span>' + chips + '<span class="gap"></span><select data-sort aria-label="Order">' + sorts + "</select></div>";
  }

  function table(songs, key, options) {
    options = options || {};
    state.lists.set(key, songs.filter((song) => song.listen).map((song) => song.track));
    const limit = state.limits.get(key) || options.limit || PAGE;
    const rows = songs.slice(0, limit).map((song, index) => {
      const where = places(song).slice(0, 3).map((kind) => '<span class="tag">' + esc(kind) + "</span>").join("") + (places(song).length > 3 ? '<span class="tag">+' + (places(song).length - 3) + "</span>" : "");
      return '<tr data-song="' + esc(song.track) + '" class="' + (player.track === song.track ? "playing " : "") + (song.listen ? "" : "mute") + '">'
        + '<td class="n">' + (index + 1) + "</td>"
        + '<td class="cov">' + cover(song, song.listen ? '<span class="play" data-play="' + esc(song.track) + '" data-list="' + esc(key) + '">' + ICON.play + "</span>" : "") + "</td>"
        + '<td class="title"><b>' + esc(song.title) + "</b><span>" + esc(under(song)) + "</span></td>"
        + '<td class="c-style"><span class="tag ' + song.style + '">' + STYLE[song.style] + "</span></td>"
        + '<td class="c-where">' + where + "</td>"
        + '<td class="c-role dim">' + esc(ROLE[song.role] || song.role) + "</td>"
        + '<td class="c-mode dim">' + esc(song.mode) + " · " + Math.round(song.tempo) + "</td>"
        + '<td class="c-len num">' + clock(song.seconds) + "</td>"
        + '<td class="c-date dim">' + esc(day(song.day)) + "</td>"
        + '<td class="dim"><span class="dot ' + esc(song.state) + '"></span>' + esc(STAND[song.state] || song.state) + (song.verdict ? ' <span class="tag ' + song.verdict + '">' + cap(song.verdict) + "</span>" : "") + "</td></tr>";
    }).join("");
    if (!songs.length) return '<p class="empty">' + esc(options.empty || "No song here with these choices. Try Everything.") + "</p>";
    return '<table class="songs"><thead><tr><th class="n">#</th><th class="cov"></th><th>Song</th><th class="c-style">Style</th><th class="c-where">For</th><th class="c-role">Moment</th>'
      + '<th class="c-mode">Mode · bpm</th><th class="c-len">Length</th><th class="c-date">Written</th><th>Where it stands</th></tr></thead><tbody>' + rows + "</tbody></table>"
      + (songs.length > limit ? '<button class="btn more" data-more="' + esc(key) + '">Show ' + Math.min(PAGE, songs.length - limit) + " more of " + songs.length + "</button>" : "");
  }

  const card = (song, key) => '<div class="card" data-song="' + esc(song.track) + '">' + cover(song)
    + (song.listen ? '<span class="go" data-play="' + esc(song.track) + '" data-list="' + esc(key) + '">' + ICON.play + "</span>" : "")
    + "<b>" + esc(song.title) + "</b><span>" + STYLE[song.style] + " · " + esc(ROLE[song.role] || song.role) + "</span></div>";
  function rail(title, songs, key, more, note) {
    if (!songs.length) return "";
    state.lists.set(key, songs.filter((song) => song.listen).map((song) => song.track));
    return '<div class="section"><h2>' + esc(title) + (note ? " <small>" + esc(note) + "</small>" : "") + (more ? '<a href="' + more + '">See all</a>' : "") + '</h2><div class="rail">'
      + songs.map((song) => card(song, key)).join("") + "</div></div>";
  }
  // The songs the game can play in a zone now: in the player, and written for its kind of place or listing it.
  const zoneSongs = (zone) => state.songs.filter((song) => song.state === "player" && fit(song, zone) !== null && fit(song, zone) <= 1);
  const place = (href, url, letter, name, line, tint) => '<a class="place' + (url ? "" : " t-" + esc(tint || "none")) + '" href="' + href + '"' + (url ? ' style="background-image:url(\'' + esc(url) + '\')"' : "") + ">"
    + tile(url, letter, "", tint) + "<div><b>" + esc(name) + "</b><span>" + line + "</span></div></a>";
  const zonePlace = (zone) => place("#/zone/" + zone.slug, picture("zones", zone.slug), zone.name.slice(0, 1), zone.name,
                                    "<em>" + zoneSongs(zone).length + "</em> songs · " + esc(zone.kinds.join(", ") || "any country"), zone.kinds[0]);
  const hours = (songs) => Math.round(songs.reduce((sum, song) => sum + song.seconds, 0) / 360) / 10;
  const hero = (art, eyebrow, title, text, extra, small, lead) => '<div class="hero' + (small ? " small" : "") + '"' + (picture("hero", art) ? ' style="background-image:url(\'' + esc(picture("hero", art)) + '\')"' : "") + ">"
    + (lead || "") + "<div><div class=\"eyebrow\">" + esc(eyebrow) + "</div><h1>" + esc(title) + "</h1>" + (text ? "<p>" + text + "</p>" : "") + (extra || "") + "</div></div>";
  const stat = (number, label) => "<div><b>" + esc(number) + "</b><span>" + esc(label) + "</span></div>";
  const playAll = (key, label) => '<button class="btn gold" data-playall="' + esc(key) + '">' + ICON.play + " " + esc(label || "Play") + '</button><button class="btn" data-playall="' + esc(key) + '" data-shuffled="1">Shuffle</button>';

  // --- the views ----------------------------------------------------------------------------
  const views = {
    home() {
      const recorded = state.songs.filter((song) => song.recorded);
      const current = state.songs.filter((song) => stands(song, "current"));
      const playable = current.filter((song) => song.listen);
      const fresh = sorted(playable, "new").slice(0, 18);
      const good = sorted(state.songs.filter((song) => song.verdict === "good"), "new");
      const heard = [...state.songs].filter((song) => song.last_heard).sort((a, b) => (a.last_heard < b.last_heard ? 1 : -1)).slice(0, 18);
      const taste = sorted(playable.filter((song) => !song.verdict && !song.hearings && song.lean > 0), "lean").slice(0, 18);
      const heroes = Object.keys(state.art.hero);
      const art = heroes.length ? heroes[Math.floor(Date.now() / 86400000) % heroes.length] : "";
      const busiest = [...state.zones].map((zone) => [zoneSongs(zone).length, zone]).sort((a, b) => b[0] - a[0]).slice(0, 12).map((pair) => pair[1]);
      state.lists.set("everything", sorted(playable, "new").map((song) => song.track));
      return hero(art, "Music written and performed by our own studio", "Every song, in one place",
                  "Search it, walk it zone by zone, and play any of it. What the game can play right now, what is coming in, and what rests.",
                  '<div class="stats">' + stat(state.songs.filter((song) => song.state === "player").length.toLocaleString(), "songs in the player")
                  + stat(hours(current).toLocaleString(), "hours of music") + stat(state.zones.length, "zones scored")
                  + stat(state.queue.length.toLocaleString(), "waiting to be recorded") + stat(recorded.length.toLocaleString(), "recorded since the start")
                  + '</div><div class="actions">' + playAll("everything", "Play the newest") + "</div>")
        + rail("New", fresh, "home-new", "#/new", "the latest recorded")
        + rail("Songs you called Good", good, "home-good", "#/good")
        + rail("Close to your taste, not heard yet", taste, "home-taste", "#/taste", "by what your Good songs share")
        + rail("Heard lately", heard, "home-heard", "#/heard")
        + '<div class="section"><h2>Zones <small>where the game plays them</small><a href="#/zones">All ' + state.zones.length + '</a></h2><div class="grid wide">' + busiest.map(zonePlace).join("") + "</div></div>"
        + '<div class="section"><h2>Moments</h2><div class="grid wide">' + ROLES.map((role) => place("#/moment/" + role, picture("roles", role), ROLE[role].slice(0, 1), ROLE[role],
            "<em>" + current.filter((song) => song.role === role).length + "</em> songs", "moment")).join("") + "</div></div>"
        + '<div class="section"><h2>Kinds of place</h2><div class="grid wide">' + state.kinds.map((kind) => place("#/kind/" + kind, picture("kinds", kind), kind.slice(0, 1).toUpperCase(), cap(kind),
            "<em>" + current.filter((song) => song.kinds.includes(kind) && song.kinds.length < 5).length + "</em> songs", kind)).join("") + "</div></div>"
        + '<div class="section"><h2>Styles</h2><div class="grid wide">' + Object.keys(STYLE).map((style) => place("#/style/" + style, picture("styles", style), STYLE[style].slice(0, 1), STYLE[style],
            "<em>" + current.filter((song) => song.style === style).length + "</em> songs · " + hours(current.filter((song) => song.style === style)) + " hours", style)).join("") + "</div></div>";
    },
    zones() {
      const groups = ["Eastern Kingdoms", "Kalimdor", "New in Forever", "Seen in play"];
      return hero("eastern-kingdoms", "Warcraft locations", "Zones", "Music is written for a kind of place, and every zone is one or two kinds. Open a zone to hear what the game plays there.", "", true)
        + groups.map((group) => {
          const zones = state.zones.filter((zone) => zone.continent === group);
          return zones.length ? '<div class="section"><h2>' + esc(group) + " <small>" + zones.length + ' zones</small></h2><div class="grid wide">' + zones.map(zonePlace).join("") + "</div></div>" : "";
        }).join("");
    },
    zone(slug) {
      const zone = state.bySlug.get(slug);
      if (!zone) return '<p class="empty">The catalog has no zone ' + esc(slug) + ".</p>";
      const mine = state.songs.filter((song) => fit(song, zone) !== null);
      const shown = filtered(mine).sort((a, b) => fit(a, zone) - fit(b, zone));
      const art = zone.slug === "zephras-isle" ? "zephras-isle" : zone.slug.includes("dalaran") ? "dalaran" : zone.slug === "ironforge" ? "old-ironforge"
        : zone.slug === "tirisfal-glades" || zone.slug === "undercity" ? "ruins-of-lordaeron" : BEHIND[zone.kinds[0]] || (zone.continent === "Kalimdor" ? "kalimdor" : "eastern-kingdoms");
      const key = "zone-" + slug;
      state.lists.set(key, shown.filter((song) => song.listen && fit(song, zone) <= 1).map((song) => song.track));
      const sections = ROLES.map((role) => {
        const songs = shown.filter((song) => song.role === role && fit(song, zone) <= 1);
        return songs.length ? '<div class="section"><h2>' + esc(ROLE[role]) + " <small>" + songs.length + " songs</small></h2>" + table(songs, key + "-" + role) + "</div>" : "";
      }).join("");
      const also = shown.filter((song) => fit(song, zone) === 2);
      return hero(art, zone.continent, zone.name,
                  "A " + esc(zone.kinds.join(" and ") || "plain") + " place" + (zone.light ? ", and a light one" : "") + ". " + (zone.tonic ? "The atlas hears it in " + esc(zone.tonic) + " near " + zone.bpm + " bpm. " : ""),
                  (zone.mood.length || zone.colours.length ? '<p class="said">' + esc([...zone.mood, ...zone.colours].join(" · ")) + "</p>" : "")
                  + '<div class="stats">' + stat(zoneSongs(zone).length, "songs the game plays here") + stat(zoneSongs(zone).filter((song) => fit(song, zone) === 0).length, "written for it first")
                  + stat(hours(zoneSongs(zone)), "hours") + '</div><div class="actions">' + playAll(key, "Play the zone") + "</div>",
                  true, tile(picture("zones", zone.slug), zone.name.slice(0, 1), "", zone.kinds[0]))
        + tools(mine) + (sections || '<p class="empty">No song for this zone with these choices.</p>')
        + (also.length ? '<div class="section"><h2>Also heard here <small>written for its second kind of place</small></h2>' + table(also, key + "-also") + "</div>" : "");
    },
    style(style) { return listing(state.songs.filter((song) => song.style === style), "style-" + style, hero(BEHIND[style], "Style", STYLE[style] || style, "", "", true, tile(picture("styles", style), "♪", "", style))); },
    kind(kind) {
      const zones = state.zones.filter((zone) => zone.kinds[0] === kind);
      return listing(state.songs.filter((song) => song.kinds.includes(kind) && song.kinds.length < 5), "kind-" + kind,
                     hero(BEHIND[kind], "Kind of place", cap(kind), zones.length ? "The country of " + esc(zones.map((zone) => zone.name).join(", ")) + "." : "", "", true, tile(picture("kinds", kind), kind.slice(0, 1).toUpperCase(), "", kind)));
    },
    moment(role) { return listing(state.songs.filter((song) => song.role === role), "moment-" + role, hero(BEHIND[role], "Moment", ROLE[role] || role, "Songs written for " + esc(ROLE_SAID[role] || role) + ".", "", true, tile(picture("roles", role), "♪", "", "moment"))); },
    good() { return listing(state.songs.filter((song) => song.verdict === "good"), "good", hero("excavation", "Your verdicts", "Songs you called Good", "A Good song comes back on another evening, once it has rested.", "", true), "all"); },
    bad() { return listing(state.songs.filter((song) => song.verdict === "bad"), "bad", hero("ruins-of-lordaeron", "Your verdicts", "Songs you called Bad", "Out of the player, and kept.", "", true), "all"); },
    heard() {
      const songs = state.songs.filter((song) => song.last_heard).sort((a, b) => (a.last_heard < b.last_heard ? 1 : -1));
      return hero("eastern-kingdoms", "In the game", "Heard lately", "The songs the game has played, the last first.", "", true) + table(songs, "heard");
    },
    taste() {
      const fors = state.patterns.filter((pattern) => pattern.effect > 0).slice(0, 14), against = state.patterns.filter((pattern) => pattern.effect < 0).slice(0, 14);
      const songs = sorted(state.songs.filter((song) => stands(song, "current") && song.listen && !song.verdict), "lean").slice(0, 60);
      const line = (pattern, cls) => '<li class="' + cls + '">' + esc(pattern.said) + "</li>";
      return hero("dalaran", "Learned from your Good and Bad", "Your taste so far", "What the songs you liked share, and the ones you did not. New songs are recorded first where these lean.", "", true)
        + '<div class="section"><h2>What the songs you liked have in common</h2><ul class="lines">' + (fors.map((p) => line(p, "for")).join("") || "<li>Nothing yet: a pattern needs two verdicts.</li>") + "</ul></div>"
        + '<div class="section"><h2>What the songs you did not like have in common</h2><ul class="lines">' + (against.map((p) => line(p, "against")).join("") || "<li>Nothing yet.</li>") + "</ul></div>"
        + '<div class="section"><h2>Closest to your taste <small>not judged yet</small></h2>' + table(songs, "taste") + "</div>";
    },
    new() {
      const songs = filtered(state.songs);
      const days = new Map();
      for (const song of [...songs].sort((a, b) => (a.day < b.day ? 1 : a.day > b.day ? -1 : b.staged - a.staged))) {
        if (!days.has(song.day)) days.set(song.day, []);
        days.get(song.day).push(song);
      }
      let shown = 0;
      const parts = [];
      for (const [date, list] of days) {
        if (shown > 400) break;
        shown += list.length;
        parts.push('<div class="day">' + esc(day(date, true) || "Before the sheets were kept") + " <small>" + list.length + " songs written</small></div>" + table(list, "day-" + date, { limit: 60 }));
      }
      return hero("zephras-isle", "By date", "Day by day", "Every song under the day its sheet was first written.", "", true) + tools(state.songs) + (parts.join("") || '<p class="empty">Nothing with these choices.</p>');
    },
    queue() {
      const lanes = { "lane-first": "By day", "lane-tonight": "Tonight", "lane-more": "Tonight, the second lane" };
      const parts = Object.keys(lanes).map((lane) => {
        const words = state.queue.filter((entry) => entry.lane === lane);
        return words.length ? '<div class="section"><h2>' + lanes[lane] + " <small>" + words.length + ' songs</small></h2><div class="wrap">' + words.map((entry) => '<span class="chip">' + esc(cap(entry.word.replace(/-(\d+)\/(\d+)$/, " $1, take $2").replace(/-/g, " "))) + "</span>").join("") + "</div></div>" : "";
      }).join("");
      return hero("old-ironforge", "The studio", "Waiting to be recorded", "Written on paper and listed for the studio's lanes. Each comes into the catalog when it is recorded.", "", true) + (parts || '<p class="empty">Nothing waits.</p>');
    },
    song(track) { setTimeout(() => openSong(track), 0); return views.home(); },      // (#/song/<style>/<family>/<take>: the song opened over the home)
    all() { return listing(state.songs, "all", hero("eastern-kingdoms", "The whole catalog", "Every song", "", "", true)); },
    search(query) {
      const words = query.toLowerCase().split(/\s+/).filter(Boolean);
      const found = state.songs.filter((song) => words.every((word) => song.hay.includes(word)));
      const zones = words.length ? state.zones.filter((zone) => words.every((word) => zone.name.toLowerCase().includes(word))) : [];
      // In the order of how well a song answers: its title says a word; it is written first for a zone that was named, or lists
      // it; it is in the catalog now. The newest first among equals; any other order chosen is kept.
      const named = state.zones.filter((zone) => words.some((word) => zone.name.toLowerCase().includes(word)));
      const rank = (song) => {
        let score = stands(song, "current") ? 0 : 0.5;
        for (const word of words) if (song.title.toLowerCase().includes(word)) score -= 4;
        if (named.length) score += Math.min(3, ...named.map((zone) => fit(song, zone)).filter((value) => value !== null));
        return score;
      };
      const mine = found.filter((song) => !state.filters.style || song.style === state.filters.style);
      const shown = state.filters.sort === "new" ? mine.map((song) => [rank(song), song]).sort((a, b) => a[0] - b[0] || b[1].staged - a[1].staged).map((pair) => pair[1])
        : sorted(mine, state.filters.sort);
      return '<div class="section"><h2>' + found.length.toLocaleString() + " songs for “" + esc(query) + "” <small>recorded or not</small></h2></div>"
        + (zones.length ? '<div class="grid wide">' + zones.map(zonePlace).join("") + "</div>" : "")
        + table(shown, "search", { empty: "No song has every one of those words. Try a zone, a mood, an instrument or a date." });
    },
  };

  function listing(songs, key, head, usual) {
    const shown = filtered(songs, usual);           // (`usual`: which songs the view shows until the listener chooses: a list of verdicts, all of them)
    state.lists.set(key, shown.filter((song) => song.listen).map((song) => song.track));
    const playable = songs.filter((song) => song.listen);
    return head.replace("</h1>", "</h1>" + '<div class="stats">' + stat(songs.filter((song) => song.state === "player").length.toLocaleString(), "in the player")
                        + stat(hours(songs.filter((song) => stands(song, "current"))), "hours") + stat(playable.length.toLocaleString(), "recorded in all")
                        + '</div><div class="actions">' + playAll(key) + "</div>")
      + tools(songs, usual) + table(shown, key);
  }

  // --- the side, the route -----------------------------------------------------------------
  function side(route) {
    const playable = state.songs.filter((song) => stands(song, "current"));
    const link = (href, label, number, url, tint) => '<a href="' + href + '"' + (route === href ? ' class="on"' : "") + ">" + (url !== undefined ? '<i' + (url ? ' style="background-image:url(\'' + esc(url) + '\')"' : ' class="t-' + esc(tint || "none") + '"') + "></i>" : "") + esc(label)
      + (number !== undefined ? "<em>" + number.toLocaleString() + "</em>" : "") + "</a>";
    $("#nav").innerHTML = link("#/", "Home") + link("#/all", "Every song", state.songs.length) + link("#/new", "Day by day") + link("#/zones", "Zones", state.zones.length)
      + link("#/good", "Good", state.songs.filter((song) => song.verdict === "good").length) + link("#/bad", "Bad", state.songs.filter((song) => song.verdict === "bad").length)
      + link("#/heard", "Heard lately") + link("#/taste", "Your taste so far") + link("#/queue", "Waiting to be recorded", state.queue.length)
      + "<h4>Styles</h4>" + Object.keys(STYLE).map((style) => link("#/style/" + style, STYLE[style], playable.filter((song) => song.style === style).length, picture("styles", style), style)).join("")
      + "<h4>Moments</h4>" + ROLES.map((role) => link("#/moment/" + role, ROLE[role], playable.filter((song) => song.role === role).length, picture("roles", role), "moment")).join("")
      + "<h4>Kinds of place</h4>" + state.kinds.map((kind) => link("#/kind/" + kind, cap(kind), playable.filter((song) => song.kinds.includes(kind) && song.kinds.length < 5).length, picture("kinds", kind), kind)).join("");
    $("#sideFoot").innerHTML = "<b>" + state.songs.length.toLocaleString() + "</b> songs · read " + esc((state.synced || "").slice(11, 16) || "never")
      + '<br><a href="/player" target="freerock-player">The game’s player</a> · <a href="/now">Phone</a> · <a href="/listen/now.html">New</a>';
  }

  function route() {
    const hash = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
    const [name, ...rest] = hash.split("/");
    const argument = rest.join("/");
    const view = views[name || "home"] ? name || "home" : "home";
    state.lists = new Map([...state.lists].filter(([key]) => player.listKey === key));       // (the list that is playing is kept)
    if (view !== "search" && $("#search").value && document.activeElement !== $("#search")) $("#search").value = "";
    const top = state.keep === location.hash ? $("#view").scrollTop : 0;
    $("#view").innerHTML = views[view](argument) + '<footer id="credit">' + esc(state.art.credit || "") + "</footer>";
    $("#view").scrollTop = top;
    state.keep = location.hash;
    side("#/" + (view === "home" ? "" : hash));
    $("#side").classList.remove("open");
  }
  const again = () => { state.keep = location.hash; route(); };

  // --- one song ---------------------------------------------------------------------------
  async function openSong(track) {
    const song = state.byTrack.get(track);
    if (!song) return;
    state.open = track;
    const drawer = $("#drawer");
    const head = (more) => '<div class="head"' + (songPicture(song) ? ' style="background-image:url(\'' + esc(songPicture(song)) + '\')"' : "") + '><button class="close" data-close aria-label="Close">×</button>' + cover(song)
      + "<h2>" + esc(song.title) + '</h2><div class="sub">' + STYLE[song.style] + " · " + esc(under(song)) + " · " + clock(song.seconds) + "</div>"
      + '<div class="stand"><span class="dot ' + esc(song.state) + '"></span>' + esc(STAND_SAID[song.state] || song.state) + (song.tag && TAGS[song.tag] ? " (" + esc(TAGS[song.tag]) + ")" : "")
      + (song.queued ? " It is listed to be recorded again, " + (song.queued === "lane-first" ? "by day" : "tonight") + "." : "") + "</div>"
      + '<div class="actions">' + (song.listen ? '<button class="btn gold" data-play="' + esc(track) + '">' + ICON.play + " Play</button>" : '<span class="dim">No listening file: ' + (song.recorded ? "it is written at the next build" : "nothing is recorded") + "</span>")
      + (song.state === "player" ? '<a class="btn" href="/player?cue=' + encodeURIComponent(track) + '" target="freerock-player" title="The game\'s player opens with this song first">In the game’s player</a>' : "")
      + '<span class="verdicts"><button class="vb good' + (song.verdict === "good" ? " on" : "") + '" data-verdict="good" data-track="' + esc(track) + '">Good</button><button class="vb bad' + (song.verdict === "bad" ? " on" : "")
      + '" data-verdict="bad" data-track="' + esc(track) + '">Bad</button></span></div></div><div class="body">' + more + "</div>";
    const zones = song.zones.map((slug) => state.bySlug.get(slug));
    const where = '<h3>Where the game plays it</h3><div class="wrap">' + (zones.length ? zones.map((zone) => '<a class="chip" href="#/zone/' + zone.slug + '" data-close><i' + (picture("zones", zone.slug) ? ' style="background-image:url(\'' + esc(picture("zones", zone.slug)) + '\')"' : ' class="t-' + esc(zone.kinds[0] || "none") + '"') + '></i>' + esc(zone.name) + "</a>").join("")
      : '<span class="dim">' + (song.kinds.length >= 5 ? "Anywhere: it is written for every kind of place." : "No zone of the atlas is this kind of place.") + "</span>") + "</div>";
    drawer.innerHTML = head(where + '<p class="empty">Reading its sheet.</p>');
    drawer.classList.add("open");
    let whole;
    try {
      const answer = await fetch("/api/catalog/song?track=" + encodeURIComponent(track));
      if (!answer.ok) throw new Error(await answer.text() || String(answer.status));
      whole = await answer.json();
    } catch (error) {
      if (state.open === track) drawer.innerHTML = head(where + '<p class="empty">Its sheet could not be read: ' + esc(error.message) + "</p>");
      return;
    }
    if (state.open !== track) return;
    const traits = whole.traits || {};
    const facts = Object.keys(TRAIT).filter((name) => traits[name]).map((name) => "<dt>" + TRAIT[name] + "</dt><dd>" + esc(name === "role" ? ROLE_SAID[traits[name]] || traits[name] : traits[name]) + "</dd>").join("");
    const dates = "<dt>Key</dt><dd>" + esc(whole.tonic) + ", " + Math.round(whole.tempo) + " bpm, " + esc(whole.metre) + "</dd>"
      + "<dt>Written</dt><dd>" + (esc(day(whole.written, true)) || "before the sheets were kept") + (whole.reworked ? ", reworked " + esc(day(whole.reworked, true)) : "") + "</dd>"
      + "<dt>Recorded</dt><dd>" + (whole.recorded ? esc(day(stagedDay(whole), true)) : "not yet") + "</dd>"
      + (whole.hearings ? "<dt>Heard</dt><dd>" + whole.hearings + " times in the game, " + clock(whole.heard) + " in all, the last on " + esc(day(whole.last_heard, true)) + "</dd>" : "<dt>Heard</dt><dd>not in the game yet</dd>")
      + (whole.verdict ? "<dt>Verdict</dt><dd>" + cap(whole.verdict) + (whole.verdict_at ? " on " + esc(day(whole.verdict_at, true)) : "") + (whole.verdict_zone ? ", in " + esc(whole.verdict_zone) : "") + "</dd>" : "")
      + (whole.settings && whole.settings.length ? "<dt>Ground</dt><dd>" + esc(whole.settings.join(", ")) + "</dd>" : "");
    const sisters = (whole.sisters || []).map((each) => '<li><div class="sis" data-song="' + esc(each.track) + '"><b>' + esc(each.title) + "</b><small>take " + each.take + " · " + esc(STAND[each.state] || each.state)
      + (each.verdict ? " · " + cap(each.verdict) : "") + (each.written ? " · " + esc(day(each.written)) : "") + "</small></div></li>").join("");
    const history = (whole.history || []).map((entry) => "<li><b>" + (esc(day(entry.when, true)) || "undated") + "</b><small>" + esc(entry.what) + "</small></li>").join("");
    const lean = (whole.lean_why || []).map((line) => '<li class="' + (line.includes("(for,") ? "for" : "against") + '">' + esc(line) + "</li>").join("");
    drawer.innerHTML = head(where
      + (whole.why && whole.state !== "player" ? "<h3>Why it is not in the player</h3><ul class=\"lines\"><li>" + esc(whole.why) + "</li></ul>" : "")
      + '<h3>The song, as a musician reads its sheet</h3><dl class="facts">' + dates + facts + "</dl>"
      + (lean ? "<h3>How your taste leans on it (" + (whole.lean > 0 ? "+" : "") + whole.lean.toFixed(2) + ')</h3><ul class="lines">' + lean + "</ul>" : "")
      + (sisters ? '<h3>Its family’s other takes</h3><ul class="lines">' + sisters + "</ul>" : "")
      + (history ? '<h3>Its sheet’s history</h3><ul class="lines">' + history + "</ul>" : "")
      + '<h3>Its name in the studio</h3><div class="wrap"><span class="mono">' + esc(track) + "</span></div>");
  }
  const closeSong = () => { state.open = null; $("#drawer").classList.remove("open"); };

  // --- playing ------------------------------------------------------------------------------
  const say = (text, bad) => { const toast = $("#toast"); toast.textContent = text; toast.className = "show" + (bad ? " bad" : ""); clearTimeout(say.timer); say.timer = setTimeout(() => { toast.className = ""; }, bad ? 7000 : 3200); };
  function mark() {
    for (const row of document.querySelectorAll("tr.playing")) row.classList.remove("playing");
    if (player.track) for (const row of document.querySelectorAll('tr[data-song="' + CSS.escape(player.track) + '"]')) row.classList.add("playing");
    const song = state.byTrack.get(player.track);
    $("#nowTitle").textContent = song ? song.title : "Nothing is playing";
    $("#nowSub").textContent = song ? STYLE[song.style] + " · " + under(song) : "Choose a song";
    $("#nowTile").outerHTML = song ? cover(song).replace('class="tile ', 'id="nowTile" class="tile ') : '<div class="tile" id="nowTile" data-letter="♪"></div>';
    for (const id of ["play", "seek", "good", "bad"]) $("#" + id).disabled = !song;
    $("#prev").disabled = $("#next").disabled = !song || player.list.length < 2;
    $("#good").classList.toggle("on", Boolean(song && song.verdict === "good"));
    $("#bad").classList.toggle("on", Boolean(song && song.verdict === "bad"));
    $("#playIcon").outerHTML = (audio.paused ? ICON.play : ICON.pause).replace("<svg ", '<svg id="playIcon" ');
    document.title = song && !audio.paused ? song.title + " · FreeRock" : "FreeRock: the catalog";
  }
  function start(track, key) {
    const song = state.byTrack.get(track);
    if (!song || !song.listen) { say("That song has no listening file yet.", true); return; }
    const list = key && state.lists.get(key);
    if (list && list.includes(track)) { player.list = [...list]; player.listKey = key; } else if (!player.list.includes(track)) { player.list = [track]; player.listKey = null; }
    player.index = player.list.indexOf(track);
    player.track = track;
    audio.src = song.listen;
    audio.play().catch((error) => say("It would not play: " + error.message, true));
    if ("mediaSession" in navigator) {
      const art = songPicture(song);
      navigator.mediaSession.metadata = new MediaMetadata({ title: song.title, artist: "FreeRock · " + STYLE[song.style], album: cap(song.character || song.family), artwork: art ? [{ src: art, sizes: "256x256", type: "image/png" }] : [] });
    }
    mark();
  }
  function step(by) {
    if (!player.list.length) return;
    let next = player.index + by;
    if (player.shuffle && by > 0 && player.list.length > 2) { do { next = Math.floor(Math.random() * player.list.length); } while (next === player.index); }
    if (next < 0 || next >= player.list.length) { if (by > 0) { audio.pause(); mark(); } return; }
    start(player.list[next], player.listKey);
  }
  audio.addEventListener("ended", () => { if (player.again) { audio.currentTime = 0; audio.play(); } else step(1); });
  audio.addEventListener("play", mark);
  audio.addEventListener("pause", mark);
  audio.addEventListener("error", () => { if (player.track) say("The listening file of " + (state.byTrack.get(player.track) || {}).title + " would not play.", true); });
  audio.addEventListener("timeupdate", () => {
    const song = state.byTrack.get(player.track);
    const whole = isFinite(audio.duration) && audio.duration ? audio.duration : song ? song.seconds : 0;
    $("#at").textContent = clock(audio.currentTime);
    $("#of").textContent = clock(whole);
    if (!$("#seek").matches(":active")) { $("#seek").value = whole ? Math.round(1000 * audio.currentTime / whole) : 0; $("#seek").style.setProperty("--at", ($("#seek").value / 10) + "%"); }
  });
  $("#seek").addEventListener("input", (event) => {
    const song = state.byTrack.get(player.track);
    const whole = isFinite(audio.duration) && audio.duration ? audio.duration : song ? song.seconds : 0;
    if (whole) audio.currentTime = whole * event.target.value / 1000;
    event.target.style.setProperty("--at", (event.target.value / 10) + "%");
  });
  const volume = (value) => { audio.volume = Math.pow(value / 100, 2); $("#vol").value = value; $("#vol").style.setProperty("--at", value + "%"); try { localStorage.setItem("freerock.catalog.volume", String(value)); } catch (error) { /* a private window keeps nothing: the volume is as set, for this visit */ } };
  $("#vol").addEventListener("input", (event) => volume(Number(event.target.value)));
  $("#play").addEventListener("click", () => { if (audio.paused) audio.play().catch((error) => say("It would not play: " + error.message, true)); else audio.pause(); });
  $("#next").addEventListener("click", () => step(1));
  $("#prev").addEventListener("click", () => { if (audio.currentTime > 4) audio.currentTime = 0; else step(-1); });
  for (const [id, name] of [["shuffle", "shuffle"], ["again", "again"]]) {
    $("#" + id).addEventListener("click", (event) => { player[name] = !player[name]; event.currentTarget.classList.toggle("on", player[name]); event.currentTarget.setAttribute("aria-pressed", String(player[name])); });
  }
  $("#now").addEventListener("click", () => { if (player.track) openSong(player.track); });
  if ("mediaSession" in navigator) {
    navigator.mediaSession.setActionHandler("nexttrack", () => step(1));
    navigator.mediaSession.setActionHandler("previoustrack", () => step(-1));
  }

  // --- Good and Bad -------------------------------------------------------------------------
  async function judge(track, word) {
    const song = state.byTrack.get(track);
    if (!song) return;
    const asked = song.verdict === word ? "clear" : word;        // (pressed again, a verdict is taken back)
    let told;
    try {
      const answer = await fetch("/api/verdict", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ verdict: asked, from: "listen", track }) });
      if (!answer.ok) throw new Error((await answer.text()) || "the server answered " + answer.status);
      told = await answer.json();
    } catch (error) {
      say("The verdict was not recorded: " + error.message, true);
      return;
    }
    song.verdict = told.verdict || "";
    say(song.verdict ? song.title + " is called " + cap(song.verdict) + "." : song.title + ": the verdict is taken back.");
    mark();
    if (state.open === track) openSong(track);
    again();
  }
  $("#good").addEventListener("click", () => player.track && judge(player.track, "good"));
  $("#bad").addEventListener("click", () => player.track && judge(player.track, "bad"));

  // --- what is clicked ------------------------------------------------------------------------
  document.addEventListener("click", (event) => {
    const at = (name) => event.target.closest("[" + name + "]");
    let hit;
    if ((hit = at("data-play"))) { event.preventDefault(); event.stopPropagation(); start(hit.dataset.play, hit.dataset.list); return; }
    if ((hit = at("data-playall"))) {
      const list = state.lists.get(hit.dataset.playall) || [];
      if (!list.length) { say("Nothing here has a listening file.", true); return; }
      if (hit.dataset.shuffled && !player.shuffle) $("#shuffle").click();
      start(hit.dataset.shuffled ? list[Math.floor(Math.random() * list.length)] : list[0], hit.dataset.playall);
      return;
    }
    if ((hit = at("data-verdict"))) { judge(hit.dataset.track, hit.dataset.verdict); return; }
    if (at("data-close")) { closeSong(); if (!event.target.closest("a")) return; }
    if ((hit = at("data-more"))) { state.limits.set(hit.dataset.more, (state.limits.get(hit.dataset.more) || PAGE) + PAGE); again(); return; }
    if ((hit = at("data-stand"))) { state.filters.stand = hit.dataset.stand; again(); return; }       // (kept from view to view once chosen)
    if ((hit = at("data-style"))) { state.filters.style = state.filters.style === hit.dataset.style ? null : hit.dataset.style; again(); return; }
    if ((hit = at("data-song"))) { openSong(hit.dataset.song); return; }
    if (event.target.closest("#menu")) { $("#side").classList.toggle("open"); return; }
    if (state.open && !event.target.closest("#drawer") && !event.target.closest("#bar")) closeSong();
  });
  document.addEventListener("change", (event) => { if (event.target.matches("[data-sort]")) { state.filters.sort = event.target.value; again(); } });
  document.addEventListener("keydown", (event) => {
    const typing = event.target.matches("input, select, textarea");
    if (event.key === "Escape") { closeSong(); if (typing) event.target.blur(); return; }
    if (typing) return;
    if (event.key === " " && player.track) { event.preventDefault(); $("#play").click(); }
    else if (event.key === "/") { event.preventDefault(); $("#search").focus(); }
    else if (event.key === "n") step(1);
    else if (event.key === "p") step(-1);
  });
  let typed = null;
  $("#search").addEventListener("input", (event) => {
    clearTimeout(typed);
    typed = setTimeout(() => {
      const query = event.target.value.trim();
      const hash = query ? "#/search/" + encodeURIComponent(query) : "#/";
      if (location.hash.startsWith("#/search/") && query) history.replaceState(null, "", hash); else location.hash = hash;
      if (location.hash.startsWith("#/search/")) route();
    }, 140);
  });
  window.addEventListener("hashchange", route);

  // --- keeping current ------------------------------------------------------------------------
  async function load(since) {
    const answer = await fetch("/api/catalog" + (since ? "?since=" + since : ""), { cache: "no-store" });
    if (!answer.ok) throw new Error((await answer.text()) || "the server answered " + answer.status);
    const data = await answer.json();
    if (data.unchanged) return false;
    prepare(data);
    return true;
  }
  async function watch() {
    try {
      if (await load(state.version)) { again(); mark(); if (state.open) openSong(state.open); }
    } catch (error) {
      say("The catalog could not be asked: " + error.message, true);
    }
  }
  async function live() {
    if (state.liveOff) return;
    try {
      const answer = await fetch("/api/music", { cache: "no-store" });
      if (answer.status === 404) { state.liveOff = true; return; }       // (the page shown on its own, with no game beside it)
      if (!answer.ok) return;
      const song = (await answer.json()).song;
      $("#live").hidden = !song;
      if (song) { $("#liveTitle").textContent = song.title; $("#liveTitle").dataset.song = song.track; }
    } catch (error) {
      $("#live").hidden = true;                                           // (the server is away for a moment: a build's swap; asked again in six seconds)
    }
  }

  (async () => {
    // ?still in the address: nothing slides or fades (a picture of the page, or a test, is taken at any moment).
    if (new URLSearchParams(location.search).has("still")) document.documentElement.classList.add("still");
    let kept = 80;
    try { kept = Number(localStorage.getItem("freerock.catalog.volume") || 80); } catch (error) { /* as above */ }
    volume(isFinite(kept) ? kept : 80);
    // The game's pictures, where they were fetched (tools/catalog_art.py); ?plain in the address shows the page without them.
    if (!new URLSearchParams(location.search).has("plain")) {
      try {
        const art = await fetch(ART + "manifest.json", { cache: "no-store" });
        if (art.ok) state.art = Object.assign(state.art, await art.json());
      } catch (error) { /* none fetched: every tile is the page's own */ }
    }
    try {
      await load();
    } catch (error) {
      $("#view").innerHTML = '<p class="empty">The catalog could not be opened: ' + esc(error.message) + "</p>";
      return;
    }
    route();
    mark();
    if ($("#search").value.trim() === "" && location.hash.startsWith("#/search/")) $("#search").value = decodeURIComponent(location.hash.slice(9));
    setInterval(watch, 30000);
    setInterval(live, 6000);
    live();
  })();
})();
