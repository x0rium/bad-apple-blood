# BAD APPLE!! — Dual-Math Audiovisual Showcase in Blood (`wasm32`)

**[▶ Live Demo on GitHub Pages](https://x0rium.github.io/bad-apple-blood/)**

Every silhouette of the full 3:39 *Bad Apple!!* shadow-art video is reconstructed in real time by **two independent mathematical engines + a 3,200-particle fluid physics solver running in parallel** inside a **9.0 KB gzipped freestanding [Blood](https://github.com/blood-lang/blood) 0.0.25 WebAssembly module** — with **`0 unsafe`**, **`0` host imports**, and **`@budget(max_heap_allocs: 0)`**.

<p align="center">
  <img src="media/standby.jpg" width="49%" alt="Standby — Shu-iro Cinnabar on Matte Obsidian" />
  <img src="media/ivory.jpg" width="49%" alt="Act 0 — Archival Washi Paper & Sumi-e Urushi" />
  <img src="media/flandre_white.jpg" width="49%" alt="Act 2 — Chorus Polarity Inversion in Prussian Cobalt" />
  <img src="media/kintsugi.jpg" width="49%" alt="Act 3 — Kintsugi 24K Gold on Raku Ceramic" />
</p>

<p align="center">
  <img src="media/morph.jpg" width="76%" alt="Act 2 — 3,200 Blood-WASM Particles Swirling in 2D Sine Curl Field Around Flandre" />
</p>

## Three Parallel Engines in Pure Blood WASM

Both mathematical datasets are extracted independently from the raw video frames (`4,382` frames @ `20 FPS`) and drive a real-time 3,200-particle physics engine inside [`src/badapple_fourier.blood`](src/badapple_fourier.blood):

1. **Engine 1 (`BF01`) — 1D Complex Boundary Fourier Series**
   $$z(\theta) = c_0 + \sum_{m=1}^{160} c_m e^{i k_m \theta}$$
   - Native `512×384` sub-pixel grayscale-interpolated Marching Squares (`tools/fourier_extract.c`)
   - `DFT_N = 1024` arclength sampling, frequencies `k ∈ [-127, +127]`, `quant14` (`×8192`) precision, up to `160` harmonics/contour & `28` contours/frame
   - Evaluated in Blood WASM at `768` points/contour via $O(1)$ phasor angle-addition recurrence in **~0.245 ms/frame (~4,084 FPS)**

2. **Engine 2 (`BS01`) — 2D Real Discrete Sine Transform Force Field (2D DST-I)**
   $$\Phi(x, y) = \sum_{m=1}^{48} a_m \sin(\pi u_m x)\,\sin(\pi v_m y)$$
   - Independent standing-wave eigenmode decomposition of each frame (`tools/dst_extract.c`)
   - Evaluated in Blood WASM via separable 2D IDST-I (`96 × 56` continuous field) in **~0.089 ms/frame (~11,285 FPS)**

3. **Engine 3 — 3,200-Particle Fluid & Contour Physics (`bf_step_particles`)**
   - Runs directly in pure Blood WASM in **~0.039 ms/frame (~25,594 FPS)** with zero heap allocations
   - Combines **1D Complex Fourier orbital springs** (perimeter-balanced across contours), **divergence-free 2D DST curl vortices** $(-\partial_y\Phi, +\partial_x\Phi)$, **gradient attraction**, **WebAudio bass-kick radial impulses**, and **physical stage-floor bouncing**
   - Uploaded zero-copy from WASM linear memory straight into a WebGL2 `gl.POINTS` VBO + live mirror floor reflection

## Visual Direction & WebGL2 Compositor

- **Single self-contained `docs/index.html` (`4.98 MiB`)** — works both on GitHub Pages and offline via `file://` double-click (zero external requests, zero UI chrome).
- **5-Act Gallery Materiality:** Standby *Shu-iro* cinnabar on matte obsidian → Archival *washi* paper & *urushi* lacquer → Chronophotographic vermilion echoes → Lunar platinum / Prussian cobalt chorus with authentic *Bad Apple!!* polarity inversions → *Kintsugi* 24K gold on black *raku* ceramic → Minimalist finale.
- **Architectural `4:3` Projection Monolith:** Crisp `fwidth`-antialiased projection plane, glossy floor reflection with strict horizon clipping, scene-cut echo flushing, and a 1.8-second dual-math breathing morph (`1D Fourier ↔ 2D Chladni`) on musical act transitions.

## Controls (Zero UI Chrome)

| Input | Action |
| --- | --- |
| **`▶` / `Space`** | Start / Pause-Resume (synced to the *Bad Apple!!* audio track) |
| **`M`** / corner icon | Mute / Unmute |
| **Scroll wheel** | Sweep harmonic order live (`4` → `160` Fourier harmonics & 2D DST radial frequency simultaneously) |
| **`1` / `2` / `3`** | Dual (Silhouette + 3,200 Particles) / Pure Particle Swarm + Wireframe / Pure 1D Fourier Silhouette |
| **Double-click** | Reset harmonics & view mode |

## Repository Layout

```text
├── package.blood                 # Blood 0.0.25 freestanding WASM package manifest
├── src/
│   ├── badapple_fourier.blood    # Dual-math WASM engine (1D Fourier + 2D DST-I)
│   └── badapple_fourier_tests.blood
├── tools/
│   ├── fourier_extract.c         # 512x384 sub-pixel Complex Fourier encoder (BF01)
│   ├── dst_extract.c             # 2D Discrete Sine Transform encoder (BS01)
│   └── build_single_html.py      # Bundles WASM + BF01 + BS01 + WebGL2 + audio -> docs/index.html
├── docs/
│   ├── index.html                # Standalone GitHub Pages showcase
│   └── badapple_fourier.wasm     # Compiled Blood 0.0.25 wasm32 binary (21 KB raw / 7.0 KB gzip)
└── media/                        # Exhibition stills
```

## Build & Verify from Blood Source

```sh
# Type-check, lint, and run unit tests (Blood 0.0.25)
blood check && blood lint && blood test

# Compile freestanding wasm32-unknown-unknown module (requires clang + wasm-ld)
blood build badapple.fourier.root \
  -o docs/badapple_fourier.wasm \
  --emit cdylib \
  --target wasm32-unknown-unknown
```

## License

MIT — see [`LICENSE`](LICENSE). *Bad Apple!!* audio/shadow-art belongs to its original creators (ZUN / Alstroemeria Records / Anira); this repository is a non-commercial mathematical & graphics study in Blood WebAssembly.
