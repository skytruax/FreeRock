// The FreeRock player page: connects the forever song's engine (forever.js) to the FreeRock server.
//
// The server says which bucket to play from and what the target is; this page fetches the
// parts of pieces the engine asks for and shows what is going on. If the server cannot be reached the
// music that is playing carries on, and after a minute it fades out under a notice.
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  let ctx = null, engine = null, socket = null;
  let target = null;            // the last target the server sent, kept for when the engine is made
  let retry = 500;              // milliseconds until the next attempt to reconnect
  let lostAt = null;            // when the server was last lost, if it is lost now
  let gameVolume = null;        // the volume last set from inside the game
  let playing = null;           // the bucket the server last sent
  let version = null;           // the version of this page, as the server named it when it loaded
  let outdated = false;         // the server has been updated since
  const problems = [];
  const unsent = [];            // problems met while the server could not be reached, sent once it can be
  const UNSENT = 200;           // as many of them as are kept; how many more there were is said
  let unkept = 0;
  // The takes each verdict stands for, by track, as the server last said (see "the verdict" below).
  let standing = { good: new Set(), bad: new Set() };

  // Anything that goes wrong is shown on the page and sent to the server, never dropped: what goes wrong while the server
  // is away waits for it (2026-11-23: those had stayed on the page, and no log ever had them).
  function problem(text) {
    const at = new Date().toLocaleTimeString();
    problems.push(at + "  " + text);
    $("problems").hidden = false;
    $("problems").textContent = problems.slice(-6).join("\n");
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: "problem", message: text }));
    } else if (unsent.length < UNSENT) {
      unsent.push(text + " (at " + at + ", with the server out of reach)");
    } else {
      unkept += 1;
    }
  }

  function sendUnsent() {
    for (const text of unsent.splice(0)) socket.send(JSON.stringify({ type: "problem", message: text }));
    if (unkept) socket.send(JSON.stringify({ type: "problem", message: "...and " + unkept + " more problems with the server out of reach" }));
    unkept = 0;
  }
  window.addEventListener("error", (event) => problem(event.message + " (" + event.filename + ":" + event.lineno + ")"));
  window.addEventListener("unhandledrejection", (event) => problem(describe(event.reason)));

  // What went wrong and where. Some browsers leave the message out of the trace, so both are given.
  function describe(error) {
    if (!error) return String(error);
    const said = String(error.message || error), trace = error.stack ? String(error.stack) : "";
    return trace.includes(said) ? trace : (error.name ? error.name + ": " : "") + said + (trace ? "\n" + trace : "");
  }

  function banner(text) {
    $("banner").hidden = !text;
    $("banner").textContent = text || "";
  }

  // One stretch of a part of a piece, from a bucket.
  async function phraseLoader(key, clipId) {
    const response = await fetch("/phrase/" + key + "/" + clipId);
    if (!response.ok) throw new Error("The server would not give the phrase " + clipId + " (" + response.status + "): " + await response.text());
    return response.arrayBuffer();
  }

  function volume() { return Number($("volume").value) / 100; }

  // What the player began lately, kept in this browser between visits to the page, so that a reload does not bring
  // back what was just heard. A browser that keeps nothing (a private window) is said on the page, and the music
  // goes on without it.
  const HEARD = "freerock.heard.v1";
  const heard = {
    load() {
      try {
        const text = window.localStorage.getItem(HEARD);
        return text ? JSON.parse(text) : {};
      } catch (error) {
        problem("This browser does not keep what was played between visits (" + error.message + "): a reload may bring back what was just heard.");
        return {};
      }
    },
    save(kept) {
      try {
        window.localStorage.setItem(HEARD, JSON.stringify(kept));
      } catch (error) {
        problem("This browser could not keep what was played (" + error.message + ").");
      }
    },
  };

  // Whether the takes of a family lend each other their parts, as they did until 2026-12-04: ?lend=1 in the page's
  // address (forever.js, _cast). Without it every song is played whole, each channel from its own take.
  function lendAsked() {
    return new URLSearchParams(window.location.search).get("lend") === "1";
  }

  // A song asked for in the page's address, played once when the music begins: ?cue=<style>/<family>/<take>[&at=climb]
  // (forever.js, _cued).
  function cueAsked() {
    const asked = new URLSearchParams(window.location.search);
    return asked.get("cue") ? { track: asked.get("cue"), at: asked.get("at") } : null;
  }

  // Played or not found, it is asked for once: it leaves the page's address, or every reload would ask for it again
  // (2026-11-22: one song was asked for, and not found, five times in a day).
  function forgetCue() {
    const asked = new URLSearchParams(window.location.search);
    asked.delete("cue");
    asked.delete("at");
    const rest = asked.toString();
    window.history.replaceState(null, "", window.location.pathname + (rest ? "?" + rest : "") + window.location.hash);
  }

  // The server sends the bucket the style plays from, and the five decks play from it.
  async function useBucket(message) {
    const bucket = message.bucket;
    if (!ctx) ctx = new AudioContext({ sampleRate: bucket.rate, latencyHint: "interactive" });
    if (!engine) {
      engine = new FreeRockForever(ctx, phraseLoader, { report: problem, memory: heard, cue: cueAsked(), cueSpent: forgetCue,
                                                       lend: lendAsked() });
      engine.setVolume(volume());
      await engine.setBad(Array.from(standing.bad));      // before the first song is chosen: none of them is one called bad
      await engine.setGood(Array.from(standing.good));    // ...and the good ones come round sooner
      if (target) await engine.setTarget(target);
    }
    await engine.setBucket(bucket);
    playing = bucket;
    musicLine();
    await begin();
  }

  // Browsers only let a page make sound after a click, unless they were started with sound
  // allowed (the FreeRock launcher does that). Until then the Start button is shown.
  async function begin() {
    if (!engine || engine.started) return;
    if (ctx.state !== "running") { $("gate").hidden = false; return; }
    $("gate").hidden = true;
    await engine.start();
  }

  // What the bucket holds: songs, each played whole (2026-12-04: all five channels of one take), chosen for the place and the
  // moment. (2026-12-10, Sky: "it says some text that feels old": it said "a song that never ends ... written pieces, strung
  // together", from before songs were played whole.)
  function musicLine() {
    if (!playing) return;
    const described = engine && engine.bucket && engine.bucket.pieces ? Object.values(engine.bucket.pieces) : [];
    const songs = new Set(described.map((meta) => meta && meta.track).filter(Boolean)).size;
    const style = playing.style || playing.genre;
    $("music").textContent = songs
      ? style + ": " + songs + " songs, each played whole, chosen for the kind of place you are in and what is happening there."
      : style + ": the songs are loading.";
  }

  function show(message) {
    const t = message.target, where = message.where || {};
    $("where").textContent = [where.instance || where.zone, where.subzone].filter(Boolean).join(", ") || "Waiting for the game";
    $("place").textContent = t.silent ? "silence"
      : t.place + ((t.also || []).length ? ", taking turns with " + t.also.join(" and ") : "")
        // The kind of place this is, which is what written pieces are chosen by.
        + ((t.kinds || []).length ? ", in a " + t.kinds.join(" and ") + " place" + (t.light ? " (a light one)" : "") : "");
    for (const name of ["intensity", "bed", "drums", "bass"]) $(name).style.width = Math.round(100 * t[name]) + "%";
    const tone = [];
    if (t.lowpass_hz < 19000) tone.push("muffled above " + Math.round(t.lowpass_hz) + " Hz");
    if (t.highpass_hz > 30) tone.push("thinned below " + Math.round(t.highpass_hz) + " Hz");
    if (t.reverb > 0) tone.push("echo " + Math.round(100 * t.reverb) + "%");
    if (t.volume < 1) tone.push("volume " + Math.round(100 * t.volume) + "%");
    $("tone").textContent = tone.join(", ") || "open";
    $("why").textContent = (t.why || []).join("; ") || "nothing is happening";
    $("link").textContent = message.link === "live" ? "Following the game." : "Game link: " + message.link + ".";
  }

  async function receive(message) {
    if (message.type === "hello" && message.version) {
      if (version === null) version = message.version;
      else if (message.version !== version) outdated = true;
      if (outdated) banner("FreeRock has been updated. Reload this page (F5) to use the new version. The music carries on until you do.");
    }
    if (message.type === "bucket") await useBucket(message);
    else if (message.type === "retired" && engine) { engine.dropClips(message.key, message.ids); musicLine(); }
    else if (message.type === "verdicts") {
      // The verdicts that stand, all of them: a take called bad is left on the look that follows and not chosen again.
      standing = { good: new Set(message.good || []), bad: new Set(message.bad || []) };
      if (engine) await engine.setBad(message.bad || []);
      if (engine) await engine.setGood(message.good || []);
    }
    else if (message.type === "target") {
      target = message.target;
      if (engine) await engine.setTarget(target);
      // /rock volume in the game moves this page's volume control.
      if (message.game_volume !== null && message.game_volume !== gameVolume) {
        gameVolume = message.game_volume;
        $("volume").value = gameVolume;
        $("volumeValue").textContent = gameVolume;
        if (engine) engine.setVolume(volume());
      }
      show(message);
    } else if (message.type === "skip" && engine) await engine.skip();
    else if (message.type === "moment" && engine) await engine.moment(message.name);
    // Every message is also a nudge to look at the queue, so the music never depends on a timer
    // that the browser may slow down while the game is in front.
    if (engine) await engine.tick();
  }

  function connect() {
    const scheme = location.protocol === "https:" ? "wss://" : "ws://";
    socket = new WebSocket(scheme + location.host + "/ws/player");
    socket.onopen = () => {
      retry = 500;
      lostAt = null;
      if (!outdated) banner("");
      $("link").textContent = "Connected. Waiting for the game.";
      sendUnsent();
    };
    socket.onmessage = (event) => { receive(JSON.parse(event.data)).catch((error) => problem(describe(error))); };
    socket.onclose = () => {
      if (lostAt === null) lostAt = Date.now();
      banner("The FreeRock server cannot be reached. The music carries on for a minute; trying again…");
      setTimeout(connect, retry);
      retry = Math.min(retry * 2, 5000);
    };
  }

  $("start").addEventListener("click", () => {
    ctx.resume().then(begin).catch((error) => problem(String(error)));
  });
  $("volume").addEventListener("input", () => {
    $("volumeValue").textContent = $("volume").value;
    if (engine) engine.setVolume(volume());
  });
  $("speakerTest").addEventListener("click", () => {
    if (engine && engine.testSpeakers) engine.testSpeakers((name) => { $("speakerNow").textContent = name ? "now: " + name : ""; });
  });
  $("skip").addEventListener("click", () => {
    if (!engine) return;
    // (The server is told, for its record of what was heard: why the song that is sounding stops here.)
    if (socket && socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify({ type: "skipped" }));
    engine.skip().catch((error) => problem(String(error)));
  });

  // --- the verdict -------------------------------------------------------------------------------
  // One press says whether the song that is sounding is good or bad (2026-12-04: "the music sounds really terrible, i
  // think we need to do an overhaul on how we do taste and judgement"; no page took a verdict, and the game's commands
  // need typing in a game played with a controller). The server records it for the whole take and tells every page
  // what stands: a take called bad is left at once and not played while that stands. What was recorded is said for ten
  // seconds with a way back, which names the song, since another may be sounding by then.
  const UNDO_MS = 10000;
  let saidTimer = null;
  let sending = false;          // a verdict is on its way: a second press waits for its answer

  // A song's title, from the piece of it that plays: a piece is called "<the song> (<its word in the story>)".
  function songTitle(piece) {
    const title = String(piece.title || piece.track), ending = " (" + piece.story + ")";
    return piece.story && title.endsWith(ending) ? title.slice(0, -ending.length) : title;
  }

  function day(iso) {
    const [year, month, date] = String(iso || "").split("-").map(Number);
    if (!year || !month || !date) return "";
    return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][month - 1] + " " + date + ", " + year;
  }

  function when(piece) {
    const written = day(piece.written), reworked = day(piece.reworked);
    if (reworked) return "first written " + (written || "before the sheets were kept") + ", reworked " + reworked;
    return written ? "written " + written : "";
  }

  function showSong(piece) {
    const sounding = piece && piece.track ? { track: piece.track, title: songTitle(piece) } : null;
    const stands = !sounding ? null : standing.good.has(sounding.track) ? "good" : standing.bad.has(sounding.track) ? "bad" : null;
    $("song").textContent = sounding ? sounding.title : "No song is sounding";
    // When it was written (2026-12-10, Sky: "lets see what date each song was written on the player"): its sheet's first day,
    // and for an old song reworked by the composer the day of that rework.
    $("songWhen").textContent = sounding ? when(piece) : "";
    for (const verdict of ["good", "bad"]) {
      $(verdict).disabled = !sounding;
      $(verdict).setAttribute("aria-pressed", stands === verdict ? "true" : "false");
    }
  }

  function sayVerdict(text, undo) {
    clearTimeout(saidTimer);
    $("verdictSaid").hidden = !text;
    $("verdictText").textContent = text || "";
    $("undo").hidden = !undo;
    $("undo").onclick = undo || null;
    if (text) saidTimer = setTimeout(() => sayVerdict(""), UNDO_MS);
  }

  async function sendVerdict(verdict, track) {
    const body = { verdict: verdict, from: "page" };
    if (track) body.track = track;
    const response = await fetch("/api/verdict", { method: "POST", headers: { "Content-Type": "application/json" },
                                                   body: JSON.stringify(body) });
    if (!response.ok) {
      const why = await response.text();
      sayVerdict("Not recorded: " + why);
      // (That no song is sounding is an answer; anything else is a fault, and goes to the server's log as well.)
      if (response.status !== 409) problem("The verdict was not recorded (" + response.status + "): " + why);
      return;
    }
    const recorded = await response.json(), name = recorded.title || recorded.track;
    if (verdict === "clear") sayVerdict("Taken back: " + name + " has no verdict.");
    else sayVerdict("Recorded: " + name + " is " + verdict + ".", () => press("clear", recorded.track));
  }
  function press(verdict, track) {
    if (sending) return;
    sending = true;
    sendVerdict(verdict, track).catch((error) => {
      sayVerdict("Not recorded: the server could not be reached.");
      problem("The verdict could not be sent: " + describe(error));
    }).then(() => { sending = false; });
  }
  $("good").addEventListener("click", () => press("good"));
  $("bad").addEventListener("click", () => press("bad"));

  // --- the style ---------------------------------------------------------------------------------
  // Three kinds of music, each with a bucket of its own: the one in force is what is played.
  function drawStyles(styles) {
    $("styles").replaceChildren(...styles.genres.map((genre) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = genre.label;
      button.title = genre.about;
      button.className = genre.key === styles.genre ? "chosen" : "quiet";
      button.setAttribute("aria-pressed", genre.key === styles.genre ? "true" : "false");
      button.addEventListener("click", () => chooseStyle(genre.key));
      return button;
    }));
    const chosen = styles.genres.find((genre) => genre.key === styles.genre);
    $("styleAbout").textContent = chosen ? chosen.label + ": " + chosen.about + "." : "";
  }
  async function loadStyles() {
    const response = await fetch("/api/style");
    if (!response.ok) throw new Error("The styles could not be fetched (" + response.status + ")");
    drawStyles(await response.json());
  }
  async function chooseStyle(key) {
    const response = await fetch("/api/style", { method: "POST", headers: { "Content-Type": "application/json" },
                                                 body: JSON.stringify({ genre: key }) });
    if (!response.ok) { problem("The style was not changed: " + await response.text()); return; }
    drawStyles(await response.json());
  }
  loadStyles().catch((error) => problem(String(error)));

  // --- the pretend game ----------------------------------------------------------------------
  // Stands in for the game while it is not connected: every change is sent to the server as if
  // the strip had been read.
  function pretendState() {
    const on = (field) => document.querySelector('#pretend [data-field="' + field + '"]').checked;
    const targetClass = $("p-target").value, weather = $("p-weather").value;
    return {
      zone_name: $("p-zone").value, indoors: on("indoors"), resting: on("resting"),
      swimming: on("submerged"), submerged: on("submerged"), mounted: on("mounted"),
      on_taxi: on("on_taxi"), flying: on("on_taxi"), stealthed: on("stealthed"),
      in_combat: on("in_combat"), encounter: on("encounter"), dead: on("dead"),
      daytime: !on("night"), cinematic: on("cinematic"),
      has_target: targetClass !== "none", target_class: targetClass,
      weather: weather, weather_intensity: weather === "clear" ? 0 : Number($("p-strength").value) / 100,
    };
  }
  function sendPretend() {
    fetch("/api/pretend", { method: "POST", headers: { "Content-Type": "application/json" },
                            body: JSON.stringify(pretendState()) })
      .then(async (response) => { if (!response.ok) problem("The pretend game was refused: " + await response.text()); })
      .catch((error) => problem("The pretend game could not reach the server: " + error));
  }
  async function fillZones() {
    const response = await fetch("/api/zones");
    if (!response.ok) throw new Error("The list of zones could not be fetched (" + response.status + ")");
    const chosen = $("p-zone").value;
    $("p-zone").replaceChildren(...(await response.json()).map((name) => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      option.selected = name === (chosen || "Elwynn Forest");
      return option;
    }));
  }
  $("pretend").addEventListener("toggle", () => {
    if ($("pretend").open) fillZones().then(sendPretend).catch((error) => problem(String(error)));
  });
  $("pretend").addEventListener("change", sendPretend);
  $("p-strength").addEventListener("input", () => { $("p-strengthValue").textContent = $("p-strength").value; });

  setInterval(() => {
    if (!engine) return;
    engine.tick().catch((error) => problem(describe(error)));
    const status = engine.status();
    if (status.speakers) {
      // Where the music is going: said on the page, since nothing else shows it.
      $("speakersRow").hidden = false;
      $("speakers").textContent = status.speakers === 6 ? "5.1: the front pair, the centre, the sub and the rear pair"
                                                        : "two (the browser offers no more)";
    }
    // The five decks: which channels can be heard, and how hard each is playing.
    const strength = ["calm", "steady", "hard"];
    const up = Object.entries(status.playing).map(([channel, clip]) => channel + " (" + strength[clip.tier] + ")");
    // The song also rises and falls of its own accord, a turn of its form at a time.
    const wave = status.wave < 0 ? ", easing off for a turn" : status.wave > 0 ? ", leaning in for a turn" : "";
    $("section").textContent = status.resting ? "a moment of silence" : up.length ? up.length + " of 5 channels" + wave : "nothing yet";
    $("decks").textContent = up.join(", ") || "none";
    // A written piece: what it is called and how far through it the music is.
    const piece = status.resting ? null : status.piece;
    showSong(piece);
    $("pieceRow").hidden = !piece;
    if (piece) {
      const clock = (seconds) => Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2, "0");
      const kind = piece.role && piece.role !== "wander" ? ", for " + piece.role : "";
      $("piece").textContent = piece.title + kind + " (" + clock(piece.of > 0 ? piece.at % piece.of : piece.at)
        + " of " + clock(piece.of) + ")";
    }
    if (lostAt !== null && Date.now() - lostAt > 60000 && !engine.target.silent) {
      banner("The FreeRock server has been out of reach for a minute. The music has faded out and returns when the server does.");
      engine.setTarget({ silent: true, fade_s: 2 }).catch((error) => problem(String(error)));
    }
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(Object.assign({ type: "status", context: ctx.state }, status)));
    }
  }, 1000);

  connect();
})();
