"use strict";
(() => {
  const byID = id => document.getElementById(id);
  const film = byID("film");
  const stage = byID("stage");
  const seek = byID("seek");
  const cues = Array.from(document.querySelectorAll("#cues button"));
  const stems = Array.from(document.querySelectorAll("audio"));
  const fps = 24;
  const frames = Number(seek.max);
  const pad = n => String(n).padStart(3, "0");
  const waitForFrame = t => Math.min(frames, Math.max(1, Math.floor(t * fps + 0.00001) + 1));
  let frame = 1;
  let active = null;
  function reflect(f) {
    frame = f;
    seek.value = f;
    byID("counter").value = pad(f) + " / " + frames;
    const hit = cues.filter(el => Number(el.dataset.frame) <= f).pop();
    if (hit !== active) {
      if (active) active.removeAttribute("aria-current");
      hit.setAttribute("aria-current", "true");
      active = hit;
    }
  }
  function jump(f) {
    const target = Math.min(frames, Math.max(1, f));
    film.pause();
    // Seek inside a frame, avoiding rounding errors near a video's frame boundaries.
    film.currentTime = (target - 1 + 0.12) / fps;
    reflect(target);
  }
  function play() {
    if (!film.paused) return film.pause();
    if (film.ended) film.currentTime = 0;
    film.play().catch(error => {
      if (error.name !== "AbortError") byID("playError").hidden = false;
    });
  }
  function playback() {
    const paused = film.paused || film.ended;
    byID("playIcon").setAttribute("d", paused ? "M5 3 21 12 5 21Z" : "M5 4h5v16H5zM14 4h5v16h-5z");
    byID("toggle").setAttribute("aria-label", paused ? "Play" : "Pause");
    byID("bigPlay").hidden = !(paused && (film.currentTime < 0.001 || film.ended));
  }
  function showCurrent() {
    if (!film.seeking) reflect(waitForFrame(film.currentTime));
  }
  function tick() {
    if (film.paused) return;
    showCurrent();
    requestAnimationFrame(tick);
  }
  film.addEventListener("play", () => {
    stems.forEach(s => s.pause());
    playback();
    requestAnimationFrame(tick);
  });
  film.addEventListener("pause", playback);
  film.addEventListener("ended", playback);
  film.addEventListener("seeked", () => { showCurrent(); playback(); });
  film.addEventListener("error", () => { byID("playError").hidden = false; });
  film.addEventListener("volumechange", () => {
    byID("mute").setAttribute("aria-label", film.muted ? "Unmute" : "Mute");
    byID("waves").setAttribute("d", film.muted ? "M15 8l7 8M22 8l-7 8" : "M15 8q4 4 0 8M18 5q7 7 0 14");
  });
  for (const el of [film, byID("toggle"), byID("bigPlay")]) el.addEventListener("click", play);
  byID("prev").onclick = () => jump(frame-1);
  byID("next").onclick = () => jump(frame+1);
  byID("mute").onclick = () => { film.muted = !film.muted; };
  seek.oninput = () => jump(Number(seek.value));
  cues.forEach(button => { button.onclick = () => jump(Number(button.dataset.frame)); });
  if (stage.requestFullscreen && document.fullscreenEnabled) {
    byID("full").onclick = () => document.fullscreenElement ? document.exitFullscreen() : stage.requestFullscreen();
  } else if (film.webkitEnterFullscreen) {
    byID("full").onclick = () => film.webkitEnterFullscreen();
  } else {
    byID("full").hidden = true;
  }
  document.addEventListener("keydown", event => {
    if (event.ctrlKey || event.metaKey || event.altKey ||
        event.target.closest("input, button, a, audio, form, [contenteditable]")) return;
    if (event.key === " ") play();
    else if (event.key === "ArrowLeft") jump(frame - 1);
    else if (event.key === "ArrowRight") jump(frame + 1);
    else return;
    event.preventDefault();
  });
  stems.forEach(stem => stem.addEventListener("play", () => {
    film.pause();
    stems.filter(s => s !== stem).forEach(s => s.pause());
  }));
  film.controls = false;
  byID("controls").hidden = false;
  if (film.error) byID("playError").hidden = false;
  reflect(1);
  playback();

  const form = byID("preset");
  const colors = [...form.querySelectorAll('input[type="color"]')];
  const ranges = [...form.querySelectorAll('input[type="range"]')];
  function readPreset() {
    const data = {};
    colors.forEach(input => { data[input.id] = input.value.slice(1); });
    ranges.forEach(input => {
      const unit = input.id === "wheel_speed" ? " rad/s" : input.id === "exposure" ? " EV" : "";
      input.parentElement.querySelector("output").value = input.value + unit;
      data[input.id] = Number(input.value);
    });
    data.initial_dust = byID("initial_dust").checked;
    return data;
  }
  form.addEventListener("input", readPreset);
  const help = byID("saved").textContent;
  form.addEventListener("reset", () => {
    requestAnimationFrame(() => { readPreset(); byID("saved").textContent = help; });
  });
  form.onsubmit = event => {
    event.preventDefault();
    const blob = new Blob([JSON.stringify(readPreset(), null, 2) + "\n"], {type:"application/json"});
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "preset.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 4000);
    byID("saved").textContent = "Preset prepared. " + help;
  };
  readPreset();
})();
