// Screen capture through the browser: live mirror (the "Screen mirror" effect) and
// recording for the Playback effect. The colors are reduced to the key grid.
import { h, toast } from "./ui.js";
import { t } from "./i18n.js";
import { ui, api, guarded, refresh } from "./store.js";

export function gridSize() {
  const keys = ui.state.keys;
  return { cols: Math.max(...keys.map((k) => k.column)) + 1, rows: Math.max(...keys.map((k) => k.row)) + 1 };
}

export function makeSampler(stream) {
  const video = h("video", { muted: true, playsinline: true });
  video.srcObject = stream;
  video.play();
  const { cols, rows } = gridSize();
  const canvas = h("canvas", { width: cols, height: rows });
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  return {
    sample() {
      if (video.readyState < 2) return null;
      ctx.drawImage(video, 0, 0, cols, rows);
      const data = ctx.getImageData(0, 0, cols, rows).data;
      const grid = [];
      for (let y = 0; y < rows; y++) {
        const row = [];
        for (let x = 0; x < cols; x++) {
          const i = (y * cols + x) * 4;
          row.push([data[i], data[i + 1], data[i + 2]]);
        }
        grid.push(row);
      }
      return grid;
    },
  };
}

export async function startMirror(fx) {
  stopMirror();
  const stream = await guarded(() =>
    navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 20 }, audio: false }),
  );
  if (!stream) return;
  const sampler = makeSampler(stream);
  const effectId = fx.id;
  const timer = setInterval(() => {
    const grid = sampler.sample();
    // reads the current "vivid" setting on every frame (the user can change it while mirroring)
    const current = ui.state.presets.flatMap((p) => p.effects).find((e) => e.id === effectId);
    if (grid) api("POST", `/api/matrix/${effectId}`, { grid, vivid: Number(current?.vivid ?? 0) }).catch(() => {});
  }, 50);
  stream.getVideoTracks()[0].addEventListener("ended", stopMirror);
  ui.mirror = { effectId, stream, timer };
  refresh("panel");
  toast(t("media.mirroring"), "success");
}

export function stopMirror() {
  if (!ui.mirror) return;
  clearInterval(ui.mirror.timer);
  ui.mirror.stream.getTracks().forEach((track) => track.stop());
  ui.mirror = null;
  refresh("panel");
}

// Records `seconds` seconds of a window/screen (20 frames per second).
export async function recordCapture({ name, seconds, onProgress }) {
  const stream = await guarded(() =>
    navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 20 }, audio: false }),
  );
  if (!stream) return;
  const sampler = makeSampler(stream);
  const frames = [];
  let timer;
  const finish = async () => {
    if (!ui.capture) return;
    clearInterval(timer);
    stream.getTracks().forEach((track) => track.stop());
    ui.capture = null;
    if (!frames.length) {
      toast(t("media.nothingRecorded"));
      refresh("all");
      return;
    }
    const saved = await guarded(() => api("POST", "/api/captures", { name, frames }));
    if (saved) toast(t("media.captureSaved", { name: saved.name }), "success");
    refresh("all");
  };
  ui.capture = { stop: finish };
  refresh("all");
  timer = setInterval(() => {
    const grid = sampler.sample();
    if (grid) frames.push(grid);
    onProgress?.(frames.length);
    if (frames.length >= seconds * 20) finish();
  }, 50);
  stream.getVideoTracks()[0].addEventListener("ended", finish);
}
