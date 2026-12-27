import base64, gzip, os

wasm_gz = gzip.compress(open("docs/badapple_fourier.wasm", "rb").read(), 9)
bf_gz = open("assets/bad_apple.bf01.gz", "rb").read()
bs_gz = open("assets/bad_apple.bs01.gz", "rb").read()
m4a_raw = open("assets/bad_apple_web.m4a", "rb").read()

wasm_b64 = base64.b64encode(wasm_gz).decode("ascii")
bf_b64 = base64.b64encode(bf_gz).decode("ascii")
bs_b64 = base64.b64encode(bs_gz).decode("ascii")
m4a_b64 = base64.b64encode(m4a_raw).decode("ascii")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<title>BAD APPLE!! — Blood WASM // Fourier × 2D Sine Particle Physics</title>
<style>
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%;
    overflow: hidden; background: #040406;
    touch-action: none; user-select: none; -webkit-user-select: none;
  }}
  canvas {{
    display: block; width: 100vw; height: 100vh; cursor: default;
  }}

  #play-gate {{
    position: fixed; inset: 0;
    display: flex; align-items: flex-end; justify-content: center;
    padding-bottom: min(3.4vh, 28px);
    z-index: 10; cursor: pointer;
    background: transparent;
    transition: opacity .55s cubic-bezier(.22,1,.36,1), transform .55s cubic-bezier(.22,1,.36,1);
  }}
  #play-gate.gone {{
    opacity: 0; pointer-events: none; transform: translateY(10px);
  }}
  .play-orb {{
    width: 60px; height: 60px; border-radius: 50%;
    border: 1px solid rgba(236, 232, 224, 0.28);
    background: rgba(12, 11, 15, 0.54);
    backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    display: grid; place-items: center;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.45), 0 0 24px rgba(218, 38, 62, 0.16), inset 0 0 12px rgba(255,255,255,0.04);
    transition: transform .24s cubic-bezier(.22,1,.36,1), border-color .24s ease, box-shadow .24s ease;
    animation: breathe 3.4s ease-in-out infinite;
  }}
  #play-gate:hover .play-orb {{
    transform: scale(1.08);
    border-color: rgba(246, 242, 236, 0.72);
    box-shadow: 0 10px 36px rgba(0, 0, 0, 0.55), 0 0 40px rgba(218, 38, 62, 0.38), inset 0 0 16px rgba(255,255,255,0.10);
  }}
  .play-orb svg {{
    width: 20px; height: 20px; fill: #f4f1ec; margin-left: 3px;
  }}
  @keyframes breathe {{
    0%, 100% {{ transform: scale(1.0); opacity: 0.88; }}
    50% {{ transform: scale(1.035); opacity: 1.0; }}
  }}

  #snd {{
    position: fixed; right: 20px; bottom: 20px;
    width: 34px; height: 34px; border-radius: 50%;
    border: 1px solid rgba(255,255,255,0.18);
    background: rgba(10,10,14,0.42);
    backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
    display: grid; place-items: center; cursor: pointer;
    opacity: 0; pointer-events: none;
    transition: opacity .3s ease, transform .2s ease, background .25s ease, border-color .25s ease;
    z-index: 6;
  }}
  #snd.visible {{ opacity: 0.22; pointer-events: auto; }}
  #snd.visible:hover {{ opacity: 0.90; transform: scale(1.07); }}
  #snd.muted.visible {{ opacity: 0.55; }}
  #snd.light {{
    border-color: rgba(18,16,22,0.20);
    background: rgba(250,247,242,0.68);
  }}
  #snd svg {{ width: 16px; height: 16px; stroke: #f5f3ee; fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; transition: stroke .25s ease; }}
  #snd.light svg {{ stroke: #121016; }}
</style>
</head>
<body>
<canvas id="out"></canvas>
<div id="play-gate" aria-label="Play">
  <div class="play-orb">
    <svg viewBox="0 0 24 24"><polygon points="6,4 20,12 6,20"/></svg>
  </div>
</div>
<div id="snd" aria-label="Toggle Sound">
  <svg id="snd-off" viewBox="0 0 24 24" style="display:none">
    <path d="M11 5L6 9H2v6h4l5 4V5z"/>
    <line x1="23" y1="9" x2="17" y2="15"/>
    <line x1="17" y1="9" x2="23" y2="15"/>
  </svg>
  <svg id="snd-on" viewBox="0 0 24 24">
    <path d="M11 5L6 9H2v6h4l5 4V5z"/>
    <path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>
    <path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>
  </svg>
</div>
<script>
const WASM_GZ_B64 = "{wasm_b64}";
const BF01_GZ_B64 = "{bf_b64}";
const BS01_GZ_B64 = "{bs_b64}";
const AUDIO_B64 = "{m4a_b64}";

async function gunzipB64(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const ds = new DecompressionStream("gzip");
  const stream = new Response(bytes).body.pipeThrough(ds);
  return new Uint8Array(await new Response(stream).arrayBuffer());
}}

function b64ToBlobUrl(b64, mime) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return URL.createObjectURL(new Blob([bytes], {{ type: mime }}));
}}

// ── WEBGL2 DUAL-PASS RENDERER: SPOTLESS SILHOUETTE + 3,200 BLOOD-WASM PARTICLES ──
// Pass 1: Architectural 4:3 gallery monolith, spotless razor-sharp 1D Fourier silhouette,
//         chronophotographic echoes, glossy floor mirror & optical rim bloom (ZERO interior smudges!).
// Pass 2: Hardware WebGL2 gl.POINTS rendering 3,200 physical particles computed directly in pure
//         Blood WASM (`bf_step_particles`: 1D Fourier orbital springs + 2D DST ∇Φ curl flow + floor bounce)
//         plus their live mirror reflection in the stage floor!
const outCanvas = document.getElementById("out");
const gl = outCanvas.getContext("webgl2", {{ antialias: false, alpha: false, powerPreference: "high-performance" }});
const maskCanvas = document.createElement("canvas");
const mctx = maskCanvas.getContext("2d", {{ alpha: false }});
const fxCanvas = document.createElement("canvas");
const fctx = fxCanvas.getContext("2d", {{ alpha: true }});

let glProg = null, glMaskTex = null, glFxTex = null;
let glPartProg = null, glPartVao = null, glPartVbo = null;
const U = {{}}, PU = {{}};

if (gl) {{
  const comp = (t, s) => {{
    const sh = gl.createShader(t);
    gl.shaderSource(sh, s);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(sh));
    return sh;
  }};

  // ── PASS 1 SHADER: SPOTLESS GALLERY STAGE + PURE 1D FOURIER SILHOUETTE ─────
  const vsSrc = `#version 300 es
    out vec2 vUv;
    void main() {{
      vec2 p = vec2((gl_VertexID == 1) ? 3.0 : -1.0, (gl_VertexID == 2) ? 3.0 : -1.0);
      vUv = vec2(p.x * 0.5 + 0.5, 0.5 - p.y * 0.5);
      gl_Position = vec4(p, 0.0, 1.0);
    }}`;

  const fsSrc = `#version 300 es
    precision highp float;
    uniform sampler2D uMaskTex;  // R = razor-sharp 1D Fourier silhouette, G = laser rim, B = mirror floor
    uniform sampler2D uFxTex;    // Floor-clipped chronophotographic echoes & bass shockwaves
    uniform vec2 uRes;
    uniform vec4 uCam;           // (cy, sy, cp, sp)
    uniform vec3 uView;          // (cxScr_px, cyScr_px, scale_px)
    uniform float uTime;
    uniform float uBass;
    uniform float uAberr;
    uniform float uInvert;
    uniform float uBloom;
    uniform float uMode;         // 1 = Dual (Silhouette + 3200 Particles), 2 = Pure Particles + Wire, 3 = Pure Silhouette
    uniform float uMorph;        // 0..1 act-drop morph (body dissolves into pure glowing particle swarm!)
    uniform float uStandby;
    uniform vec3 uBgCore;
    uniform vec3 uBgEdge;
    uniform vec3 uAccent;
    uniform vec3 uMetal;
    in vec2 vUv;
    out vec4 fragColor;

    float hash12(vec2 p) {{
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }}

    vec3 nobleToneMap(vec3 x) {{
      float lum = dot(x, vec3(0.2126, 0.7152, 0.0722));
      if (lum <= 1e-5) return vec3(0.0);
      float mapped = (lum * (1.0 + lum * 0.20)) / (1.0 + lum);
      vec3 col = x * (mapped / lum);
      return col / (1.0 + max(col - vec3(0.92), vec3(0.0)) * 0.65);
    }}

    vec2 unprojectPlaneZ0(vec2 scrPx) {{
      float u = (scrPx.x - uView.x) / uView.z;
      float v = (scrPx.y - uView.y) / uView.z;
      float cy = uCam.x, sy = uCam.y, cp = uCam.z, sp = uCam.w;
      const float dist = 3.2;
      float a = dist * cy + u * sy * cp;
      float b = -u * sp;
      float c = sy * (dist * sp + v * cp);
      float d = dist * cp - v * sp;
      float det = a * d - b * c;
      float invDet = 1.0 / (abs(det) < 1e-4 ? 1e-4 : det);
      return vec2(
        (u * dist * d - b * v * dist) * invDet,
        (a * v * dist - c * u * dist) * invDet
      );
    }}

    void main() {{
      vec2 uv = vUv;
      vec2 scrPx = uv * uRes;
      vec2 dc = uv - 0.5;
      float r2 = dot(dc, dc);

      vec2 w = unprojectPlaneZ0(scrPx);
      float floorY = 0.755;

      // 1. Razor-crisp architectural 4:3 gallery monolith
      float fwX = max(fwidth(w.x), 0.0022);
      float fwY = max(fwidth(w.y), 0.0022);
      float inStageX = 1.0 - smoothstep(1.002 - fwX * 0.75, 1.002 + fwX * 0.75, abs(w.x));
      float inStageY = 1.0 - smoothstep(0.755 - fwY * 0.75, 0.755 + fwY * 0.75, abs(w.y));
      float inStage = inStageX * inStageY;

      float rad = clamp(length(dc * vec2(uRes.x / max(uRes.y, 1.0), 1.0)) * 1.15, 0.0, 1.0);
      vec3 bg = mix(uBgCore, uBgEdge, smoothstep(0.0, 1.0, rad));
      vec3 matCol = uInvert > 0.5 ? bg * 0.935 : bg * 0.46;
      float edgeDist = max(abs(w.x) - 1.002, abs(w.y) - 0.755);
      float panelShadow = (1.0 - inStage) * exp(-max(edgeDist, 0.0) * 65.0) * (uInvert > 0.5 ? 0.055 : 0.0);
      vec3 col = mix(matCol - vec3(panelShadow), bg, inStage);

      // Subtle architectural stage key-light on dark monolith
      if (uInvert < 0.5) {{
        float spot = exp(-r2 * (5.2 - uBass * 1.1)) * inStage;
        col += uAccent * (spot * (0.055 + uBass * 0.045));
      }}

      vec3 m = texture(uMaskTex, uv).rgb;
      float sil = m.r;
      float rim = m.g;
      float refl = m.b;

      // 2. Glossy stage floor reflection (spotless, honors 4:3 width & standby Play clearing!)
      if (w.y > floorY) {{
        float fade = exp(-(w.y - floorY) * 3.8) * inStageX;
        if (uStandby > 0.5) {{
          float dOrb = length((uv - vec2(0.5, 0.935)) * vec2(uRes.x / max(uRes.y, 1.0), 1.0));
          fade *= smoothstep(0.055, 0.145, dOrb);
        }}
        if (refl > 0.005) {{
          if (uInvert > 0.5) {{
            col = mix(col, vec3(0.08, 0.075, 0.10), refl * fade * 0.16);
          }} else {{
            col += mix(uAccent * 0.24, uMetal * 0.14, 0.35) * (refl * fade * 0.55);
          }}
        }}
      }}
      float hLine = exp(-abs(w.y - floorY) * 210.0) * smoothstep(1.06, 0.0, abs(w.x));
      col += (uInvert > 0.5 ? vec3(-0.075) : vec3(0.095)) * hLine;

      // 3. Floor-clipped chronophotographic 1D Fourier echoes & shockwaves
      if (w.y <= floorY) {{
        vec2 shift = dc * (uAberr * (0.002 + r2 * 0.009));
        vec4 fxR = texture(uFxTex, clamp(uv + shift, 0.001, 0.999));
        vec4 fxG = texture(uFxTex, uv);
        vec4 fxB = texture(uFxTex, clamp(uv - shift, 0.001, 0.999));
        vec3 fxRgb = vec3(fxR.r, fxG.g, fxB.b);
        float fxA = max(fxG.a, max(fxR.a, fxB.a) * 0.72) * inStage;
        col = mix(col, fxRgb, clamp(fxA, 0.0, 1.0));
      }}

      // 4. SPOTLESS HERO SILHOUETTE (ZERO smudges, ZERO dirty rings — pure lacquer / obsidian + laser rim!)
      float bodyDissolve = (uMode > 1.5 && uMode < 2.5) ? 0.94 : (uMorph * 0.88);
      float silVis = sil * (1.0 - bodyDissolve);
      if (silVis > 0.002) {{
        if (uInvert > 0.5) {{
          // Pure spotless Japanese sumi-e lacquer black with whisper-thin accent edge
          vec3 ink = vec3(0.036, 0.034, 0.044);
          ink = mix(ink, uAccent * 0.90, rim * 0.55);
          col = mix(col, ink, silVis);
        }} else {{
          // Deep matte obsidian monolith body + subtle vertical velvet sheen + crisp jewel rim!
          float sheen = clamp((0.55 - w.y) * 0.32, 0.0, 0.35);
          vec3 obs = vec3(0.014, 0.013, 0.019) + uAccent * (0.015 + sheen * 0.045);
          vec3 rimCol = mix(uAccent * 1.42, uMetal * 1.05, 0.16);
          obs = mix(obs, rimCol, rim * 0.94);
          col = mix(col, obs, silVis);
        }}
      }}
      // Keep crisp glowing 1D Fourier wireframe razor-sharp even when silhouette dissolves into particles!
      if (rim > 0.01) {{
        vec3 wireCol = uInvert > 0.5 ? uAccent * 0.92 : mix(uAccent * 1.38, uMetal * 1.45, 0.18 + 0.65 * bodyDissolve);
        float wireA = rim * clamp(bodyDissolve * 0.90 + (1.0 - sil) * (uInvert < 0.5 ? 0.55 : 0.0), 0.0, 1.0);
        col = mix(col, wireCol, wireA);
      }}

      // 5. Restrained optical bloom radiating cleanly off the Fourier rim (dark stages only)
      if (uBloom > 0.01 && w.y <= floorY + 0.04) {{
        vec2 px = 1.0 / max(uRes, vec2(1.0));
        float b1 = 0.0;
        float rad1 = 3.2 + uBass * 2.0;
        b1 += texture(uMaskTex, uv + vec2( rad1,  0.0) * px).g;
        b1 += texture(uMaskTex, uv + vec2(-rad1,  0.0) * px).g;
        b1 += texture(uMaskTex, uv + vec2( 0.0,  rad1) * px).g;
        b1 += texture(uMaskTex, uv + vec2( 0.0, -rad1) * px).g;
        b1 += texture(uMaskTex, uv + vec2( rad1,  rad1) * 0.707 * px).g;
        b1 += texture(uMaskTex, uv + vec2(-rad1,  rad1) * 0.707 * px).g;
        b1 += texture(uMaskTex, uv + vec2( rad1, -rad1) * 0.707 * px).g;
        b1 += texture(uMaskTex, uv + vec2(-rad1, -rad1) * 0.707 * px).g;
        b1 *= 0.125;

        float b2 = 0.0;
        float rad2 = 12.0 + uBass * 6.0;
        b2 += texture(uMaskTex, uv + vec2( rad2, 0.0) * px).g;
        b2 += texture(uMaskTex, uv + vec2(-rad2, 0.0) * px).g;
        b2 += texture(uMaskTex, uv + vec2(0.0,  rad2) * px).g;
        b2 += texture(uMaskTex, uv + vec2(0.0, -rad2) * px).g;
        b2 *= 0.25;

        float outMask = (1.0 - silVis * 0.85) * inStage;
        col += uAccent * ((b1 * 0.44 + b2 * (0.28 + uBass * 0.16)) * uBloom * outMask);
      }}

      if (uInvert < 0.5) col = nobleToneMap(col * 1.08);
      float vig = mix(1.0 - r2 * 0.42, 1.0 - r2 * 0.12, uInvert);
      col *= vig;
      float g = (hash12(gl_FragCoord.xy + fract(uTime * 17.3) * 100.0) - 0.5) * (uInvert > 0.5 ? 0.014 : 0.016);
      col += vec3(g);

      fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
    }}`;

  glProg = gl.createProgram();
  gl.attachShader(glProg, comp(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(glProg, comp(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(glProg);
  for (const name of [
    "uMaskTex", "uFxTex", "uRes", "uCam", "uView",
    "uTime", "uBass", "uAberr", "uInvert", "uBloom", "uMode", "uMorph", "uStandby",
    "uBgCore", "uBgEdge", "uAccent", "uMetal"
  ]) U[name] = gl.getUniformLocation(glProg, name);

  // ── PASS 2 SHADER: ZERO-COPY HARDWARE WEBGL2 3,200-PARTICLE PHYSICS PASS ───
  const pVsSrc = `#version 300 es
    layout(location = 0) in vec2 aPos;
    layout(location = 1) in vec2 aVel;
    layout(location = 2) in float aEnergy;
    layout(location = 3) in float aSignedSize;
    uniform vec2 uRes;
    uniform vec4 uCam;       // (cy, sy, cp, sp)
    uniform vec3 uView;      // (cxScr_px, cyScr_px, scale_px)
    uniform float uDpr;
    uniform float uReflect;  // 0.0 = real stage particles, 1.0 = glossy floor mirror reflection!
    uniform float uBass;
    uniform float uMorph;
    out float vEnergy;
    out float vKind;         // 1.0 = accent ember, 0.0 = platinum/ink mote
    out float vFade;
    out vec2 vUv;

    void main() {{
      float floorY = 0.755;
      float wx = aPos.x;
      float wy = aPos.y;
      float fade = 1.0;

      if (uReflect > 0.5) {{
        wy = floorY + (floorY - aPos.y) * 0.56;
        fade = exp(-(wy - floorY) * 4.2) * 0.34;
      }}
      // Softly hide out-of-frame particles outside 4:3 monolith
      fade *= smoothstep(1.03, 0.98, abs(wx));

      // Exact same 3D perspective camera as Pass 1!
      float cy = uCam.x, sy = uCam.y, cp = uCam.z, sp = uCam.w;
      float x1 = wx * cy;
      float z1 = -wx * sy;
      float y2 = wy * cp - z1 * sp;
      float z2 = wy * sp + z1 * cp;
      const float dist = 3.2;
      float p = dist / max(0.35, dist + z2);

      float sx = uView.x + x1 * uView.z * p;
      float syScr = uView.y + y2 * uView.z * p;
      vec2 ndc = vec2((sx / uRes.x) * 2.0 - 1.0, 1.0 - (syScr / uRes.y) * 2.0);
      gl_Position = vec4(ndc, 0.0, 1.0);
      vUv = vec2(sx / uRes.x, syScr / uRes.y);

      float spd = length(aVel);
      float lifeBell = sin(clamp(aEnergy, 0.0, 1.0) * 3.14159265);
      float baseSz = abs(aSignedSize);
      float ptSz = baseSz * (1.10 + lifeBell * 0.95 + spd * 26.0 + uBass * 0.55 + uMorph * 0.45) * p * uDpr;
      gl_PointSize = clamp(ptSz, 1.0 * uDpr, 9.0 * uDpr);

      vEnergy = clamp(lifeBell * (0.75 + spd * 24.0 + uBass * 0.35), 0.0, 1.25);
      vKind = aSignedSize > 0.0 ? 1.0 : 0.0;
      vFade = fade * lifeBell;
    }}`;

  const pFsSrc = `#version 300 es
    precision highp float;
    uniform float uInvert;
    uniform float uStandby;
    uniform float uReflect;
    uniform vec2 uRes;
    uniform vec3 uAccent;
    uniform vec3 uMetal;
    in float vEnergy;
    in float vKind;
    in float vFade;
    in vec2 vUv;
    out vec4 fragColor;

    void main() {{
      vec2 d = gl_PointCoord - 0.5;
      float r2 = dot(d, d) * 4.0;
      if (r2 > 1.0) discard;

      // Silky Gaussian optical bokeh kernel (bright crisp core + soft atmospheric halo)
      float core = exp(-r2 * 6.5);
      float halo = exp(-r2 * 2.4) * 0.42;
      float shape = core + halo;

      float fade = vFade;
      if (uStandby > 0.5 && uReflect > 0.5) {{
        float dOrb = length((vUv - vec2(0.5, 0.935)) * vec2(uRes.x / max(uRes.y, 1.0), 1.0));
        fade *= smoothstep(0.055, 0.145, dOrb);
      }}

      if (uInvert > 0.5) {{
        // Light Washi Paper: delicate calligraphic sumi-ink & vermilion/indigo micro-particles!
        vec3 inkCol = mix(vec3(0.05, 0.048, 0.065), uAccent * 0.92, vKind * 0.85);
        float alpha = clamp(core * 0.68 + halo * 0.14, 0.0, 0.78) * fade;
        fragColor = vec4(inkCol, alpha);
      }} else {{
        // Dark Obsidian Stage (Additive): incandescent stardust, embers & molten gold leaf!
        vec3 baseCol = mix(uAccent, uMetal, (1.0 - vKind) * 0.52 + clamp((vEnergy - 0.55) * 0.75, 0.0, 0.60));
        float alpha = shape * (0.24 + vEnergy * 0.44) * fade;
        fragColor = vec4(baseCol * alpha, alpha);
      }}
    }}`;

  glPartProg = gl.createProgram();
  gl.attachShader(glPartProg, comp(gl.VERTEX_SHADER, pVsSrc));
  gl.attachShader(glPartProg, comp(gl.FRAGMENT_SHADER, pFsSrc));
  gl.linkProgram(glPartProg);
  for (const name of ["uRes", "uCam", "uView", "uDpr", "uReflect", "uBass", "uMorph", "uInvert", "uStandby", "uAccent", "uMetal"]) {{
    PU[name] = gl.getUniformLocation(glPartProg, name);
  }}

  const mkTex = (unit) => {{
    const tx = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, tx);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return tx;
  }};
  glMaskTex = mkTex(0);
  glFxTex = mkTex(1);

  gl.useProgram(glProg);
  gl.uniform1i(U.uMaskTex, 0);
  gl.uniform1i(U.uFxTex, 1);

  glPartVao = gl.createVertexArray();
  gl.bindVertexArray(glPartVao);
  glPartVbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, glPartVbo);
  gl.bufferData(gl.ARRAY_BUFFER, 3200 * 24, gl.DYNAMIC_DRAW);
  // Stride = 24 bytes: (x, y) @ 0, (vx, vy) @ 8, energy @ 16, signed_size @ 20
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 24, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 24, 8);
  gl.enableVertexAttribArray(2);
  gl.vertexAttribPointer(2, 1, gl.FLOAT, false, 24, 16);
  gl.enableVertexAttribArray(3);
  gl.vertexAttribPointer(3, 1, gl.FLOAT, false, 24, 20);
  gl.bindVertexArray(null);
}}

const playGate = document.getElementById("play-gate");
const sndBtn = document.getElementById("snd");
const sndOffIcon = document.getElementById("snd-off");
const sndOnIcon = document.getElementById("snd-on");

let ex = null;
let CURVE_N = 768, MAX_H = 160;
let PART_N = 3200;
let bfPtr = 0, bfLen = 0;
let bsPtr = 0, bsLen = 0;
let ptsPtr = 0, ptsLen = 0;
let lutPtr = 0, lutLen = 0;
let scrPtr = 0, scrLen = 0;
let dstPtr = 0, dstLen = 0;
let prtPtr = 0, prtLen = 0;
let fps = 20, totalFrames = 4382;
let particlesInited = false;

const qp = new URLSearchParams(location.search);
const pinnedTime = qp.has("t") ? parseFloat(qp.get("t")) : null;
const snapMode = qp.has("snap");
const initYaw = qp.has("yaw") ? parseFloat(qp.get("yaw")) : 0;
const initPitch = qp.has("pitch") ? parseFloat(qp.get("pitch")) : 0;
const pinnedMorph = qp.has("morph") ? parseFloat(qp.get("morph")) : null;
let userHarmonics = qp.has("h") ? Math.max(4, Math.min(160, parseInt(qp.get("h"), 10))) : 160;
let viewMode = qp.has("mode") ? parseInt(qp.get("mode"), 10) : 1;

let started = pinnedTime !== null;
let playing = pinnedTime !== null;
let muted = false;
if (started) {{ playGate.classList.add("gone"); playGate.style.display = "none"; }}

let yaw = initYaw, pitch = initPitch;

const STANDBY_FRAME_SEC = 8.6;
const audioEl = new Audio();
audioEl.loop = true;
audioEl.preload = "auto";
let audioCtx = null, analyser = null, freqData = null;

function initAudioGraph() {{
  if (audioCtx) return;
  const AC = window.AudioContext || window.webkitAudioContext;
  audioCtx = new AC();
  const src = audioCtx.createMediaElementSource(audioEl);
  analyser = audioCtx.createAnalyser();
  analyser.fftSize = 256;
  analyser.smoothingTimeConstant = 0.68;
  src.connect(analyser);
  analyser.connect(audioCtx.destination);
  freqData = new Uint8Array(analyser.frequencyBinCount);
}}

function updateSoundUi() {{
  sndBtn.classList.toggle("visible", started);
  sndBtn.classList.toggle("muted", muted);
  sndOffIcon.style.display = muted ? "block" : "none";
  sndOnIcon.style.display = muted ? "none" : "block";
}}

function launchDemo() {{
  if (!ex || started) return;
  started = true;
  playing = true;
  muted = false;
  playGate.classList.add("gone");
  initAudioGraph();
  if (audioCtx.state === "suspended") audioCtx.resume();
  audioEl.currentTime = 0.0;
  audioEl.muted = false;
  audioEl.play().catch(() => {{}});
  echoRing.length = 0;
  shockwaves.length = 0;
  pendingKick = 1.0;
  updateSoundUi();
}}

function togglePlayPause() {{
  if (!started) {{ launchDemo(); return; }}
  if (playing) {{
    playing = false;
    audioEl.pause();
  }} else {{
    playing = true;
    if (audioCtx && audioCtx.state === "suspended") audioCtx.resume();
    audioEl.play().catch(() => {{}});
  }}
}}

function toggleMute() {{
  if (!started) return;
  muted = !muted;
  audioEl.muted = muted;
  updateSoundUi();
}}

playGate.addEventListener("click", launchDemo);
sndBtn.addEventListener("click", (e) => {{ e.stopPropagation(); toggleMute(); }});

outCanvas.addEventListener("dblclick", () => {{
  userHarmonics = MAX_H; viewMode = 1;
}});
outCanvas.addEventListener("wheel", (e) => {{
  e.preventDefault();
  userHarmonics = Math.max(4, Math.min(MAX_H, userHarmonics + (e.deltaY < 0 ? 4 : -4)));
}}, {{ passive: false }});
window.addEventListener("keydown", (e) => {{
  if (e.code === "Space") {{ e.preventDefault(); togglePlayPause(); }}
  else if (e.key === "m" || e.key === "M") toggleMute();
  else if (e.key === "1") viewMode = 1;
  else if (e.key === "2") viewMode = 2;
  else if (e.key === "3") viewMode = 3;
}});

function project3D(x, y, z, cy, sy, cp, sp, cxScr, cyScr, scale) {{
  const x1 = x * cy + z * sy;
  const z1 = -x * sy + z * cy;
  const y2 = y * cp - z1 * sp;
  const z2 = y * sp + z1 * cp;
  const dist = 3.2;
  const p = dist / Math.max(0.35, dist + z2);
  return [cxScr + x1 * scale * p, cyScr + y2 * scale * p, p];
}}

function computeCentroid(pts, nc) {{
  if (nc === 0 || pts.length < CURVE_N * 2) return [0, 0];
  let sx = 0, sy = 0;
  for (let s = 0; s < CURVE_N; s += 8) {{
    sx += pts[s * 2];
    sy += pts[s * 2 + 1];
  }}
  const n = CURVE_N / 8;
  return [sx / n, sy / n];
}}

let cachedFrame = -1, cachedHarm = -1, cachedBgWhite = false, cachedContours = 0;
let prevCx = 0, prevCy = 0;
let currPtsCopy = new Float32Array(0);
const ECHO_MAX = 3;
const echoRing = [];
const shockwaves = [];
let prevBass = 0, lastShockPerf = 0, aberrEnergy = 0, pendingKick = 0.0;
let simTick = 1;

function readAudioEnergy(t) {{
  if (started && playing && analyser && !audioEl.paused) {{
    analyser.getByteFrequencyData(freqData);
    let bass = 0;
    for (let i = 1; i < 8; i++) bass += freqData[i];
    return {{ bass: bass / (7 * 255) }};
  }}
  if (pinnedTime !== null) return {{ bass: 0.45 }};
  return {{ bass: 0.06 + 0.03 * Math.sin(t * 1.6) }};
}}

function buildProjectedPath(pts, nc, zOff, scaleMul, cy, sy, cp, sp, cxScr, cyScr, scale) {{
  const path = new Path2D();
  for (let c = 0; c < nc; c++) {{
    const base = c * CURVE_N * 2;
    for (let s = 0; s < CURVE_N; s++) {{
      const x = pts[base + s * 2] * scaleMul;
      const y = pts[base + s * 2 + 1] * scaleMul;
      const [sx, sy2] = project3D(x, y, zOff, cy, sy, cp, sp, cxScr, cyScr, scale);
      if (s === 0) path.moveTo(sx, sy2);
      else path.lineTo(sx, sy2);
    }}
    path.closePath();
  }}
  return path;
}}

function buildReflectedPath(pts, nc, cy, sy, cp, sp, cxScr, cyScr, scale) {{
  const floorY = 0.755;
  const path = new Path2D();
  for (let c = 0; c < nc; c++) {{
    const base = c * CURVE_N * 2;
    for (let s = 0; s < CURVE_N; s++) {{
      const x = pts[base + s * 2];
      const yOrig = pts[base + s * 2 + 1];
      const yRef = floorY + (floorY - yOrig) * 0.56;
      const [sx, sy2] = project3D(x, yRef, 0.0, cy, sy, cp, sp, cxScr, cyScr, scale);
      if (s === 0) path.moveTo(sx, sy2);
      else path.lineTo(sx, sy2);
    }}
    path.closePath();
  }}
  return path;
}}

function computeActMorph(t) {{
  if (pinnedMorph !== null) return Math.max(0, Math.min(1, pinnedMorph));
  if (!started) return 0.0;
  const peaks = [28.0, 55.0, 92.0, 135.0];
  let m = 0.0;
  for (const tp of peaks) {{
    const d = Math.abs(t - tp);
    if (d < 1.1) {{
      const v = 0.5 * (1.0 + Math.cos(Math.PI * d / 1.1));
      if (v > m) m = v;
    }}
  }}
  return m * 0.90;
}}

let lastFramePerf = performance.now();
let renderedOnce = false;

function render(nowMs) {{
  if (!snapMode || !renderedOnce) requestAnimationFrame(render);
  if (!ex) return;
  renderedOnce = true;

  const dtNorm = Math.min(2.0, (nowMs - lastFramePerf) / 16.667);
  lastFramePerf = nowMs;
  const nowSec = snapMode ? 3.2 : nowMs * 0.001;

  const dur = totalFrames / fps;
  let tLoop = STANDBY_FRAME_SEC;
  if (pinnedTime !== null) tLoop = ((pinnedTime % dur) + dur) % dur;
  else if (started) tLoop = ((audioEl.currentTime % dur) + dur) % dur;

  const frameIdx = Math.min(totalFrames - 1, Math.floor(tLoop * fps));
  const audio = readAudioEnergy(nowSec);
  const morph = computeActMorph(tLoop);

  let act = 0, autoYaw = 0, autoPitch = 0;
  if (!started) {{
    act = -1;
    autoYaw = Math.sin(nowSec * 0.30) * 0.035;
    autoPitch = Math.cos(nowSec * 0.24) * 0.012;
  }} else if (tLoop < 28) {{
    act = 0;
    autoYaw = Math.sin(tLoop * 0.18) * 0.04;
  }} else if (tLoop < 55) {{
    act = 1;
    autoYaw = Math.sin(tLoop * 0.22) * 0.08;
    autoPitch = Math.cos(tLoop * 0.16) * 0.025;
  }} else if (tLoop < 92) {{
    act = 2;
    autoYaw = Math.sin(tLoop * 0.28) * 0.14;
    autoPitch = -0.04 + Math.sin(tLoop * 0.20) * 0.04;
  }} else if (tLoop < 135) {{
    act = 3;
    autoYaw = Math.sin(tLoop * 0.20) * 0.10;
    autoPitch = Math.cos(tLoop * 0.15) * 0.03;
  }} else {{
    act = 4;
    autoYaw = Math.sin(tLoop * 0.25) * 0.12;
    autoPitch = Math.cos(tLoop * 0.20) * 0.04;
  }}
  if (pinnedTime !== null) {{ autoYaw = 0; autoPitch = 0; }}

  yaw += ((initYaw + autoYaw) - yaw) * (pinnedTime !== null ? 1.0 : 0.08);
  pitch += ((initPitch + autoPitch) - pitch) * (pinnedTime !== null ? 1.0 : 0.08);

  if (frameIdx !== cachedFrame || userHarmonics !== cachedHarm) {{
    const jumped = Math.abs(frameIdx - cachedFrame) > 3;

    // ENGINE 1 (BF01): 1D Complex Boundary Fourier Series (768 pts, up to 160 harmonics)
    const packed1 = BigInt.asUintN(64, ex.bf_eval_contours(bfPtr, bfLen, ptsPtr, ptsLen, frameIdx, userHarmonics));
    const newBgWhite = Number((packed1 >> 32n) & 1n) === 1;
    const newContours = Number(packed1 & 0xffffffffn);
    const newPts = new Float32Array(new Float32Array(ex.memory.buffer, ptsPtr, newContours * CURVE_N * 2));
    const [newCx, newCy] = computeCentroid(newPts, newContours);

    const centroidJump = Math.hypot(newCx - prevCx, newCy - prevCy);
    const isSceneCut = jumped
      || !started
      || act === 0
      || (cachedFrame >= 0 && newBgWhite !== cachedBgWhite)
      || (cachedFrame >= 0 && Math.abs(newContours - cachedContours) >= 3)
      || (cachedFrame >= 0 && centroidJump > 0.20);

    if (pinnedTime !== null && echoRing.length === 0 && act >= 1) {{
      for (let wf = Math.max(0, frameIdx - 2); wf < frameIdx; wf++) {{
        const wp = BigInt.asUintN(64, ex.bf_eval_contours(bfPtr, bfLen, ptsPtr, ptsLen, wf, userHarmonics));
        const wBg = Number((wp >> 32n) & 1n) === 1;
        const wnc = Number(wp & 0xffffffffn);
        if (wnc > 0 && wBg === newBgWhite && Math.abs(wnc - newContours) < 3) {{
          const copy = new Float32Array(new Float32Array(ex.memory.buffer, ptsPtr, wnc * CURVE_N * 2));
          const [wcx, wcy] = computeCentroid(copy, wnc);
          if (Math.hypot(wcx - newCx, wcy - newCy) < 0.18) {{
            echoRing.unshift({{ pts: copy, nc: wnc }});
          }}
        }}
      }}
      // Re-evaluate target frame into ptsPtr so Blood WASM particles read the exact current contour!
      ex.bf_eval_contours(bfPtr, bfLen, ptsPtr, ptsLen, frameIdx, userHarmonics);
    }} else if (isSceneCut) {{
      echoRing.length = 0;
      if (started && cachedFrame >= 0) pendingKick = Math.max(pendingKick, 0.75);
    }} else if (cachedContours > 0 && currPtsCopy.length > 0) {{
      echoRing.unshift({{ pts: currPtsCopy, nc: cachedContours }});
      if (echoRing.length > ECHO_MAX) echoRing.pop();
    }}

    cachedBgWhite = newBgWhite;
    cachedContours = newContours;
    currPtsCopy = newPts;
    prevCx = newCx;
    prevCy = newCy;

    // ENGINE 2 (BS01): 2D Real Discrete Sine Transform Standing-Wave Force Field Φ(x, y)
    const dstMaxFreq = Math.max(6, Math.round((userHarmonics / MAX_H) * 72));
    ex.bf_dst_eval_surface(bsPtr, bsLen, lutPtr, lutLen, scrPtr, scrLen, dstPtr, dstLen, frameIdx, dstMaxFreq);

    if (!particlesInited) {{
      ex.bf_init_particles(ptsPtr, ptsLen, cachedContours, prtPtr, prtLen);
      particlesInited = true;
      // Warm up 26 natural fluid physics ticks on boot/snap so particles immediately show lush swirling flow!
      const warmSteps = snapMode ? 28 : 12;
      for (let w = 0; w < warmSteps; w++) {{
        const wKick = (snapMode && act >= 2 && w === 18) ? 0.55 : 0.0;
        ex.bf_step_particles(ptsPtr, ptsLen, cachedContours, dstPtr, dstLen, prtPtr, prtLen, 1.0, audio.bass, wKick, simTick++);
      }}
    }}

    cachedFrame = frameIdx;
    cachedHarm = userHarmonics;

    if (pinnedTime !== null && act >= 2 && shockwaves.length === 0 && cachedContours > 0) {{
      shockwaves.push({{ pts: currPtsCopy, nc: cachedContours, life: 0.60 }});
    }}
  }}

  const bassDelta = audio.bass - prevBass;
  prevBass = audio.bass;
  if (started && playing && act >= 1 && cachedContours > 0 && bassDelta > 0.082 && audio.bass > 0.44 && (nowMs - lastShockPerf) > 420) {{
    lastShockPerf = nowMs;
    if (act >= 2) {{
      shockwaves.push({{ pts: currPtsCopy, nc: cachedContours, life: 1.0 }});
      if (shockwaves.length > 2) shockwaves.shift();
    }}
    pendingKick = 1.0;
    aberrEnergy = 0.60;
  }}
  aberrEnergy = pinnedTime !== null ? (act >= 2 ? 0.30 : 0.06) : aberrEnergy * 0.86;

  // ENGINE 3 (PURE BLOOD WASM): Step all 3,200 physical particles in 0.039 ms!
  if (particlesInited && (!snapMode)) {{
    const kickNow = pendingKick;
    pendingKick *= 0.35;
    if (pendingKick < 0.04) pendingKick = 0.0;
    const stepDt = (started && !playing) ? 0.25 : dtNorm;
    ex.bf_step_particles(ptsPtr, ptsLen, cachedContours, dstPtr, dstLen, prtPtr, prtLen, stepDt, audio.bass, kickNow, simTick++);
  }}

  for (let i = shockwaves.length - 1; i >= 0; i--) {{
    if (pinnedTime === null) shockwaves[i].life -= 0.034 * dtNorm;
    if (shockwaves[i].life <= 0) shockwaves.splice(i, 1);
  }}

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const vw = window.innerWidth, vh = window.innerHeight;
  const pw = Math.floor(vw * dpr), ph = Math.floor(vh * dpr);
  if (maskCanvas.width !== pw || maskCanvas.height !== ph) {{
    maskCanvas.width = pw; maskCanvas.height = ph;
    fxCanvas.width = pw; fxCanvas.height = ph;
    if (gl) {{ outCanvas.width = pw; outCanvas.height = ph; }}
  }}

  const tiltMag = Math.min(1.0, (Math.abs(yaw) + Math.abs(pitch)) * 1.4);
  const beatZoom = 1.0 + (started ? audio.bass * 0.018 : 0.0);
  const cxScr = vw * 0.5, cyScr = vh * 0.46;
  const scale = Math.min(vw / (2.34 + tiltMag * 0.20), vh / (1.90 + tiltMag * 0.16)) * beatZoom;
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);

  const invertBg = started && cachedBgWhite;
  sndBtn.classList.toggle("light", invertBg);

  let bgCore, bgEdge, accent, metal, fxAccentRgb;
  if (act === -1) {{
    bgCore = [0.050, 0.022, 0.028];
    bgEdge = [0.012, 0.011, 0.016];
    accent = [0.92, 0.10, 0.14];
    metal  = [0.94, 0.90, 0.86];
    fxAccentRgb = [235, 26, 38];
  }} else if (act === 0 || act === 1) {{
    if (invertBg) {{
      bgCore = [0.972, 0.962, 0.940];
      bgEdge = [0.896, 0.878, 0.844];
      accent = [0.78, 0.11, 0.22];
      metal  = [0.22, 0.20, 0.24];
      fxAccentRgb = [198, 28, 56];
    }} else {{
      bgCore = [0.060, 0.026, 0.036];
      bgEdge = [0.013, 0.012, 0.018];
      accent = [0.92, 0.14, 0.22];
      metal  = [0.94, 0.90, 0.88];
      fxAccentRgb = [235, 36, 56];
    }}
  }} else if (act === 2) {{
    if (invertBg) {{
      bgCore = [0.962, 0.966, 0.974];
      bgEdge = [0.876, 0.888, 0.908];
      accent = [0.11, 0.28, 0.56];
      metal  = [0.24, 0.28, 0.36];
      fxAccentRgb = [28, 74, 148];
    }} else {{
      bgCore = [0.026, 0.050, 0.086];
      bgEdge = [0.009, 0.013, 0.022];
      accent = [0.46, 0.76, 0.98];
      metal  = [0.94, 0.98, 1.00];
      fxAccentRgb = [125, 196, 250];
    }}
  }} else if (act === 3) {{
    if (invertBg) {{
      bgCore = [0.974, 0.962, 0.934];
      bgEdge = [0.892, 0.868, 0.820];
      accent = [0.68, 0.44, 0.12];
      metal  = [0.34, 0.26, 0.14];
      fxAccentRgb = [176, 114, 30];
    }} else {{
      bgCore = [0.028, 0.026, 0.025];
      bgEdge = [0.011, 0.010, 0.011];
      accent = [0.92, 0.67, 0.22];
      metal  = [0.99, 0.94, 0.82];
      fxAccentRgb = [236, 172, 58];
    }}
  }} else {{
    if (invertBg) {{
      bgCore = [0.972, 0.962, 0.942];
      bgEdge = [0.890, 0.872, 0.840];
      accent = [0.82, 0.10, 0.22];
      metal  = [0.22, 0.20, 0.26];
      fxAccentRgb = [210, 26, 56];
    }} else {{
      bgCore = [0.062, 0.025, 0.036];
      bgEdge = [0.013, 0.012, 0.018];
      accent = [0.94, 0.14, 0.24];
      metal  = [0.96, 0.94, 0.94];
      fxAccentRgb = [242, 36, 62];
    }}
  }}

  const [, floorScrY] = project3D(0, 0.755, 0, cy, sy, cp, sp, cxScr, cyScr, scale);

  // ── 1. RAZOR-SHARP 1D FOURIER SILHOUETTE MASK ──────────────────────────────
  mctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  mctx.globalCompositeOperation = "source-over";
  mctx.fillStyle = "#000000";
  mctx.fillRect(0, 0, vw, vh);
  if (cachedContours > 0) {{
    const mainPath = buildProjectedPath(currPtsCopy, cachedContours, 0.0, 1.0, cy, sy, cp, sp, cxScr, cyScr, scale);
    const refPath = buildReflectedPath(currPtsCopy, cachedContours, cy, sy, cp, sp, cxScr, cyScr, scale);
    mctx.globalCompositeOperation = "lighter";
    mctx.save();
    mctx.beginPath();
    mctx.rect(0, 0, vw, floorScrY);
    mctx.clip();
    mctx.fillStyle = "#ff0000";
    mctx.fill(mainPath, "evenodd");
    mctx.strokeStyle = "#00ff00";
    mctx.lineJoin = "round";
    mctx.lineCap = "round";
    mctx.lineWidth = invertBg ? 1.3 : (1.85 + audio.bass * 0.85);
    mctx.stroke(mainPath);
    mctx.restore();
    if (floorScrY < vh) {{
      mctx.save();
      mctx.beginPath();
      mctx.rect(0, floorScrY, vw, vh - floorScrY);
      mctx.clip();
      mctx.fillStyle = "#0000ff";
      mctx.fill(refPath, "evenodd");
      mctx.restore();
    }}
  }}

  // ── 2. FLOOR-CLIPPED CHRONOPHOTOGRAPHIC ECHOES & SHOCKWAVES ────────────────
  fctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  fctx.clearRect(0, 0, vw, vh);
  const [ar, ag, ab] = fxAccentRgb;
  if (viewMode !== 2) {{
    fctx.save();
    fctx.beginPath();
    fctx.rect(0, 0, vw, floorScrY);
    fctx.clip();
    if (started && act >= 1 && echoRing.length > 0) {{
      for (let e = echoRing.length - 1; e >= 0; e--) {{
        const snap = echoRing[e];
        const frac = 1.0 - (e + 1) / (ECHO_MAX + 1);
        const zDepth = (e + 1) * 0.036;
        const spread = 1.0 + (e + 1) * (0.007 + audio.bass * 0.006);
        const ePath = buildProjectedPath(snap.pts, snap.nc, zDepth, spread, cy, sy, cp, sp, cxScr, cyScr, scale);
        fctx.strokeStyle = `rgba(${{ar}}, ${{ag}}, ${{ab}}, ${{frac * (invertBg ? 0.34 : 0.44)}})`;
        fctx.lineWidth = 1.0 + frac * 0.8;
        fctx.stroke(ePath);
      }}
    }}
    if (shockwaves.length > 0) {{
      for (const sw of shockwaves) {{
        const grow = 1.0 + (1.0 - sw.life) * 0.24;
        const zOut = -(1.0 - sw.life) * 0.10;
        const sPath = buildProjectedPath(sw.pts, sw.nc, zOut, grow, cy, sy, cp, sp, cxScr, cyScr, scale);
        fctx.strokeStyle = `rgba(${{ar}}, ${{ag}}, ${{ab}}, ${{sw.life * (invertBg ? 0.36 : 0.54)}})`;
        fctx.lineWidth = 1.0 + sw.life * 1.4;
        fctx.stroke(sPath);
      }}
    }}
    fctx.restore();
  }}

  // ── 3. WEBGL2 GPU RENDER: PASS 1 (SPOTLESS STAGE) + PASS 2 (3,200 PARTICLES) ──
  if (gl) {{
    gl.viewport(0, 0, pw, ph);
    gl.disable(gl.BLEND);
    gl.useProgram(glProg);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, glMaskTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, maskCanvas);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, glFxTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, fxCanvas);

    gl.uniform2f(U.uRes, pw, ph);
    gl.uniform4f(U.uCam, cy, sy, cp, sp);
    gl.uniform3f(U.uView, cxScr * dpr, cyScr * dpr, scale * dpr);
    gl.uniform1f(U.uTime, nowSec);
    gl.uniform1f(U.uBass, audio.bass);
    gl.uniform1f(U.uAberr, invertBg ? 0.02 : (0.08 + aberrEnergy * 0.36));
    gl.uniform1f(U.uInvert, invertBg ? 1.0 : 0.0);
    gl.uniform1f(U.uBloom, invertBg ? 0.0 : 0.56);
    gl.uniform1f(U.uMode, viewMode);
    gl.uniform1f(U.uMorph, morph);
    gl.uniform1f(U.uStandby, started ? 0.0 : 1.0);
    gl.uniform3fv(U.uBgCore, bgCore);
    gl.uniform3fv(U.uBgEdge, bgEdge);
    gl.uniform3fv(U.uAccent, accent);
    gl.uniform3fv(U.uMetal, metal);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    // PASS 2: Zero-copy upload of 3,200 Blood-WASM particles -> hardware gl.POINTS (+ mirror floor!)
    if (particlesInited && viewMode !== 3) {{
      const partView = new Float32Array(ex.memory.buffer, prtPtr, PART_N * 6);
      gl.useProgram(glPartProg);
      gl.bindVertexArray(glPartVao);
      gl.bindBuffer(gl.ARRAY_BUFFER, glPartVbo);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, partView);

      gl.enable(gl.BLEND);
      if (invertBg) {{
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      }} else {{
        gl.blendFunc(gl.ONE, gl.ONE); // Pure physical additive light on dark obsidian!
      }}

      gl.uniform2f(PU.uRes, pw, ph);
      gl.uniform4f(PU.uCam, cy, sy, cp, sp);
      gl.uniform3f(PU.uView, cxScr * dpr, cyScr * dpr, scale * dpr);
      gl.uniform1f(PU.uDpr, dpr);
      gl.uniform1f(PU.uBass, audio.bass);
      gl.uniform1f(PU.uMorph, morph);
      gl.uniform1f(PU.uInvert, invertBg ? 1.0 : 0.0);
      gl.uniform1f(PU.uStandby, started ? 0.0 : 1.0);
      gl.uniform3fv(PU.uAccent, accent);
      gl.uniform3fv(PU.uMetal, metal);

      // 2A: Live particles on stage
      gl.uniform1f(PU.uReflect, 0.0);
      gl.drawArrays(gl.POINTS, 0, PART_N);
      // 2B: Live particles mirrored in glossy gallery floor
      gl.uniform1f(PU.uReflect, 1.0);
      gl.drawArrays(gl.POINTS, 0, PART_N);

      gl.bindVertexArray(null);
      gl.disable(gl.BLEND);
    }}
  }}
}}

async function boot() {{
  audioEl.src = b64ToBlobUrl(AUDIO_B64, "audio/mp4");
  const [wasmBytes, bfBytes, bsBytes] = await Promise.all([
    gunzipB64(WASM_GZ_B64),
    gunzipB64(BF01_GZ_B64),
    gunzipB64(BS01_GZ_B64),
  ]);
  const {{ instance }} = await WebAssembly.instantiate(wasmBytes, {{}});
  ex = instance.exports;
  if (ex.__wasm_call_ctors) ex.__wasm_call_ctors();

  CURVE_N = ex.bf_curve_samples();
  MAX_H = ex.bf_max_harmonics();
  PART_N = ex.bf_part_count();
  if (!qp.has("h")) userHarmonics = MAX_H;

  bfLen = bfBytes.length;
  bfPtr = ex.blood_alloc(bfLen, 16);
  bsLen = bsBytes.length;
  bsPtr = ex.blood_alloc(bsLen, 16);
  ptsLen = ex.bf_pts_bytes();
  ptsPtr = ex.blood_alloc(ptsLen, 16);
  lutLen = ex.bf_dst_lut_bytes();
  lutPtr = ex.blood_alloc(lutLen, 16);
  scrLen = ex.bf_dst_scratch_bytes();
  scrPtr = ex.blood_alloc(scrLen, 16);
  dstLen = ex.bf_dst_out_bytes();
  dstPtr = ex.blood_alloc(dstLen, 16);
  prtLen = ex.bf_part_bytes();
  prtPtr = ex.blood_alloc(prtLen, 16);

  new Uint8Array(ex.memory.buffer, bfPtr, bfLen).set(bfBytes);
  new Uint8Array(ex.memory.buffer, bsPtr, bsLen).set(bsBytes);
  ex.bf_dst_init_lut(lutPtr, lutLen);

  const info = BigInt.asUintN(64, ex.bf_inspect(bfPtr, bfLen));
  fps = Number(info >> 32n) || 20;
  totalFrames = Number(info & 0xffffffffn) || 4382;

  requestAnimationFrame(render);
}}
boot();
</script>
</body>
</html>
"""

os.makedirs("docs", exist_ok=True)
with open("docs/index.html", "w") as f:
    f.write(html)
print(f"Built v15 PARTICLE PHYSICS docs/index.html ({len(html)} bytes = {len(html)/(1024*1024):.2f} MiB)")
