import json
import math
from fractions import Fraction

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import gear_engine as ge

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Gear Train Ratio Calculator | Mr. Pythons",
    page_icon="⚙️",
    layout="wide",
)

# ------------------------------------------------------------------
# TEAM DETAILS  (edit names / enrollment numbers here)
# ------------------------------------------------------------------
TEAM = [
    {"name": "Lalluvadiya Jenil", "enrollment": "25012251210001"},
    {"name": "Valand Akshit", "enrollment": "25012251210007"},
    {"name": "Talsaniya Daksh", "enrollment": "25012251210006"},
    {"name": "Shaikh Mohammed Jalis", "enrollment": "24012250670909"},
]
PROGRAM = "Diploma in Automation & Robotics Engineering"
COLLEGE = "Lok Jagruti Kendra University"
CLASS_NAME = "Mech-Robo-3B"
GUIDE_NAME = ""  # optional: type the guide's name here and it will be shown in the Team tab

DEPTH = 4.0      # gear face width in 3D (module = 1)
MAX_3D = 24      # max gears drawn in 3D (the calculator itself has no limit)


# ------------------------------------------------------------------
# 3D LAYOUT
# ------------------------------------------------------------------
def build_layout(kind, teeth):
    """Positions for simple / compound / reverted trains (module = 1)."""
    gears = []
    if kind == "simple":
        x = 0.0
        for i, n in enumerate(teeth):
            if i > 0:
                x += teeth[i - 1] / 2 + n / 2
            gears.append({"N": n, "x": x, "z": 0.0, "mesh": i - 1 if i > 0 else -1, "same": -1, "side": 1})
    else:
        z, side, prev_driven = 0.0, 1, -1
        for k in range(len(teeth) // 2):
            nd, nn = teeth[2 * k], teeth[2 * k + 1]
            if k == 0:
                gears.append({"N": nd, "x": 0.0, "z": 0.0, "mesh": -1, "same": -1, "side": 1})
            else:
                z += DEPTH + 1.5
                if kind == "reverted":
                    side = -side
                gears.append({"N": nd, "x": gears[prev_driven]["x"], "z": z, "mesh": -1,
                              "same": prev_driven, "side": 1})
            d_idx = len(gears) - 1
            x = gears[d_idx]["x"] + side * (nd / 2 + nn / 2)
            gears.append({"N": nn, "x": x, "z": z, "mesh": d_idx, "same": -1, "side": side})
            prev_driven = len(gears) - 1
    return gears


# ------------------------------------------------------------------
# 3D VIEWER (Three.js) – gear trains + planetary
# ------------------------------------------------------------------
def viewer_3d(cfg, speed=1.0, height=540):
    html = """
<style>
  html,body{margin:0;padding:0;background:#0e1117;overflow:hidden;}
  #c{width:100%;height:100vh;cursor:grab;}
  #hint{position:absolute;left:10px;bottom:8px;color:#9aa4ad;font:12px sans-serif;}
</style>
<div id="c"></div>
<div id="hint">Drag to rotate &bull; Scroll to zoom</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
const CFG = _CFG_;
const DEPTH = _DEPTH_;
const SPEED = _SPEED_;
const m = 1;
const el = document.getElementById('c');
const W = () => el.clientWidth || 800;
const H = () => el.clientHeight || 500;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0e1117);
const camera = new THREE.PerspectiveCamera(40, W() / H(), 0.1, 4000);
const renderer = new THREE.WebGLRenderer({antialias: true});
renderer.setPixelRatio(window.devicePixelRatio || 1);
renderer.setSize(W(), H());
el.appendChild(renderer.domElement);

scene.add(new THREE.AmbientLight(0xffffff, 0.55));
const l1 = new THREE.DirectionalLight(0xffffff, 0.9); l1.position.set(30, 40, 60); scene.add(l1);
const l2 = new THREE.DirectionalLight(0x88aaff, 0.5); l2.position.set(-50, -20, 30); scene.add(l2);
const l3 = new THREE.DirectionalLight(0xffeedd, 0.4); l3.position.set(0, -50, -40); scene.add(l3);

function addProfile(s, N, ro, rr) {
  const p = 2 * Math.PI / N;
  for (let i = 0; i < N; i++) {
    const a = i * p;
    [[rr, -0.30], [ro, -0.15], [ro, 0.15], [rr, 0.30], [rr, 0.5]].forEach((q, k) => {
      const x = q[0] * Math.cos(a + q[1] * p), y = q[0] * Math.sin(a + q[1] * p);
      (i === 0 && k === 0) ? s.moveTo(x, y) : s.lineTo(x, y);
    });
  }
}
function extrude(s) {
  const g = new THREE.ExtrudeGeometry(s, {depth: DEPTH, bevelEnabled: true, bevelThickness: 0.2,
    bevelSize: 0.15, bevelSegments: 2, curveSegments: 12});
  g.translate(0, 0, -DEPTH / 2);
  return g;
}
function makeGear(N, color) {
  const r = m * N / 2, ro = r + m, rr = r - 1.25 * m;
  const s = new THREE.Shape();
  addProfile(s, N, ro, rr);
  s.closePath();
  const bore = new THREE.Path(); bore.absarc(0, 0, Math.max(r * 0.16, 0.9), 0, Math.PI * 2, true);
  s.holes.push(bore);
  if (N >= 20) {
    for (let i = 0; i < 6; i++) {
      const a = i * Math.PI / 3, h = new THREE.Path();
      h.absarc(rr * 0.62 * Math.cos(a), rr * 0.62 * Math.sin(a), rr * 0.16, 0, Math.PI * 2, true);
      s.holes.push(h);
    }
  }
  const grp = new THREE.Group();
  grp.add(new THREE.Mesh(extrude(s), new THREE.MeshPhongMaterial({color: color, shininess: 90, specular: 0xffffff})));
  const hubG = new THREE.CylinderGeometry(Math.max(r * 0.28, 1.4), Math.max(r * 0.28, 1.4), DEPTH + 1, 40);
  hubG.rotateX(Math.PI / 2);
  grp.add(new THREE.Mesh(hubG, new THREE.MeshPhongMaterial({color: 0x9aa4ad, shininess: 120})));
  const shG = new THREE.CylinderGeometry(0.8, 0.8, DEPTH + 5, 24);
  shG.rotateX(Math.PI / 2);
  grp.add(new THREE.Mesh(shG, new THREE.MeshPhongMaterial({color: 0x4a5056, shininess: 150})));
  return grp;
}
function makeRing(N, color) {            // internal (annulus) gear
  const r = m * N / 2, Ro = r + 1.25 * m + 3;
  const s = new THREE.Shape(); s.absarc(0, 0, Ro, 0, Math.PI * 2, false);
  const h = new THREE.Path(); addProfile(h, N, r - m, r + 1.25 * m); h.closePath();
  s.holes.push(h);
  const grp = new THREE.Group();
  grp.add(new THREE.Mesh(extrude(s), new THREE.MeshPhongMaterial({color: color, shininess: 80, specular: 0xffffff})));
  return grp;
}

const palette = [0xc0792b, 0x5b8db8, 0x6aa84f, 0xb5495b, 0x8e7cc3, 0xd6a23a, 0x3fa7a3, 0x999999];
const world = new THREE.Group();
let minX = 1e9, maxX = -1e9, minZ = 1e9, maxZ = -1e9, maxR = 0;
let animate;

if (CFG.type === 'train') {
  CFG.gears.forEach(g => {
    minX = Math.min(minX, g.x - g.N / 2 - 1); maxX = Math.max(maxX, g.x + g.N / 2 + 1);
    minZ = Math.min(minZ, g.z - DEPTH / 2); maxZ = Math.max(maxZ, g.z + DEPTH / 2);
    maxR = Math.max(maxR, g.N / 2 + 1);
  });
  const cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2;
  const objs = CFG.gears.map((g, i) => {
    const o = makeGear(g.N, palette[i % palette.length]);
    o.position.set(g.x - cx, 0, g.z - cz);
    world.add(o);
    if (g.same >= 0) {                       // shared shaft between compound stages
      const pg = CFG.gears[g.same];
      const len = Math.abs(g.z - pg.z) + DEPTH;
      const sg = new THREE.CylinderGeometry(0.9, 0.9, len, 24); sg.rotateX(Math.PI / 2);
      const sh = new THREE.Mesh(sg, new THREE.MeshPhongMaterial({color: 0x6b727a, shininess: 150}));
      sh.position.set(g.x - cx, 0, (g.z + pg.z) / 2 - cz);
      world.add(sh);
    }
    return o;
  });
  const ang = [];
  animate = function (t) {
    CFG.gears.forEach((g, i) => {
      if (i === 0) ang[i] = t;
      else if (g.same >= 0) ang[i] = ang[g.same];
      else if (g.mesh >= 0) {
        const p = CFG.gears[g.mesh];
        if (g.side >= 0) ang[i] = Math.PI + Math.PI / g.N - ang[g.mesh] * p.N / g.N;
        else ang[i] = Math.PI * (p.N - 1) / g.N - ang[g.mesh] * p.N / g.N;
      } else ang[i] = 0;
      objs[i].rotation.z = ang[i];
    });
  };
} else {                                      // planetary
  const Zs = CFG.Zs, Zr = CFG.Zr, Zp = (Zr - Zs) / 2, n = CFG.n, R = (Zs + Zp) / 2, w = CFG.w;
  const Ro = Zr / 2 + 1.25 + 3;
  minX = -Ro; maxX = Ro; minZ = -DEPTH / 2 - 2; maxZ = DEPTH / 2; maxR = Ro;
  const sun = makeGear(Zs, 0xc0792b); world.add(sun);
  const ring = makeRing(Zr, 0x5b8db8); world.add(ring);
  const thr0 = Math.PI * (Zp - 2) / Zr;       // ring phase so teeth mesh
  const planets = [], phi0 = [], thp0 = [];
  const carrier = new THREE.Group();
  const plate = new THREE.Mesh(new THREE.CylinderGeometry(R + 3, R + 3, 0.6, 48),
    new THREE.MeshPhongMaterial({color: 0x888888, transparent: true, opacity: 0.35}));
  plate.rotation.x = Math.PI / 2; plate.position.z = -DEPTH / 2 - 1.5; carrier.add(plate);
  for (let j = 0; j < n; j++) {
    const ph = 2 * Math.PI * j / n;
    phi0.push(ph);
    thp0.push(((Zs + Zp) * ph + Math.PI * (Zp - 1)) / Zp);   // planet phase so teeth mesh with sun
    const p = makeGear(Zp, palette[(j + 2) % palette.length]); world.add(p); planets.push(p);
    const pg = new THREE.CylinderGeometry(0.8, 0.8, 1.8, 20); pg.rotateX(Math.PI / 2);
    const pin = new THREE.Mesh(pg, new THREE.MeshPhongMaterial({color: 0x4a5056}));
    pin.position.set(R * Math.cos(ph), R * Math.sin(ph), -DEPTH / 2 - 0.8); carrier.add(pin);
  }
  world.add(carrier);
  animate = function (t) {
    const ths = t * w.sun, thr = t * w.ring, thc = t * w.carrier;
    sun.rotation.z = ths;
    ring.rotation.z = thr + thr0;
    carrier.rotation.z = thc;
    planets.forEach((p, j) => {
      const phi = thc + phi0[j];
      p.position.set(R * Math.cos(phi), R * Math.sin(phi), 0);
      p.rotation.z = thc - (ths - thc) * Zs / Zp + thp0[j];
    });
  };
}
scene.add(world);
world.rotation.x = -0.35; world.rotation.y = 0.45;

let dist = 100;
function fit() {
  const aspect = W() / H();
  const t = Math.tan(20 * Math.PI / 180);
  dist = Math.max((maxX - minX) / aspect, 2 * maxR) / (2 * t) * 1.15 + (maxZ - minZ) / 2 + 5;
  camera.aspect = aspect; camera.updateProjectionMatrix();
  camera.position.set(0, 0, dist);
}
fit();

let drag = false, px = 0, py = 0;
const cv = renderer.domElement;
cv.addEventListener('mousedown', e => { drag = true; px = e.clientX; py = e.clientY; cv.style.cursor = 'grabbing'; });
window.addEventListener('mouseup', () => { drag = false; cv.style.cursor = 'grab'; });
window.addEventListener('mousemove', e => {
  if (!drag) return;
  world.rotation.y += (e.clientX - px) * 0.01; world.rotation.x += (e.clientY - py) * 0.01;
  px = e.clientX; py = e.clientY;
});
cv.addEventListener('touchstart', e => { drag = true; px = e.touches[0].clientX; py = e.touches[0].clientY; });
cv.addEventListener('touchend', () => drag = false);
cv.addEventListener('touchmove', e => {
  if (!drag) return;
  world.rotation.y += (e.touches[0].clientX - px) * 0.01; world.rotation.x += (e.touches[0].clientY - py) * 0.01;
  px = e.touches[0].clientX; py = e.touches[0].clientY;
});
cv.addEventListener('wheel', e => {
  e.preventDefault();
  camera.position.z = Math.min(Math.max(camera.position.z + e.deltaY * 0.05, dist * 0.3), dist * 2.5);
}, {passive: false});
window.addEventListener('resize', () => { renderer.setSize(W(), H()); fit(); });

let t = 0;
(function loop() {
  requestAnimationFrame(loop);
  t += 0.01 * SPEED;
  animate(t);
  renderer.render(scene, camera);
})();
</script>
"""
    html = (html.replace("_CFG_", json.dumps(cfg)).replace("_DEPTH_", str(DEPTH))
            .replace("_SPEED_", str(float(speed))))
    components.html(html, height=height)


# ------------------------------------------------------------------
# HEADER
# ------------------------------------------------------------------
st.title("⚙️ Gear Train Ratio Calculator")
st.caption("Mr. Pythons  |  Simple · Compound · Reverted · Epicyclic trains with Spur, Helical, Bevel, "
           "Rack & Pinion, Worm and Internal gears — any number of gears, 3D meshing model included")

# ------------------------------------------------------------------
# SIDEBAR
# ------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")
    mode = st.radio("Gear train type", ["Simple gear train", "Compound gear train",
                                        "Reverted gear train", "Epicyclic (Planetary) gear train"])
    input_rpm = st.number_input("Input speed (RPM)", min_value=0.1, value=1000.0, step=10.0)
    input_torque = st.number_input("Input torque (N·m)", min_value=0.001, value=5.0, step=0.5)
    eff_mesh = st.slider("Efficiency per gear mesh (%)", 80, 100, 98)
    anim_speed = st.slider("3D animation speed", 0.1, 5.0, 1.0, 0.1)
    with st.expander("Special mesh settings"):
        bevel_sigma = st.number_input("Bevel shaft angle Σ (°)", 10.0, 170.0, 90.0)
        worm_q = st.number_input("Worm diameter quotient q (d1 = q·m)", 5.0, 20.0, 10.0)
        mu = st.number_input("Worm friction μ", 0.01, 0.30, 0.05, 0.005, format="%.3f")
        phi_n = st.number_input("Normal pressure angle (°)", 14.5, 25.0, 20.0)

EFF = {k: eff_mesh / 100 for k in ge.DEFAULT_EFF}
P_IN_KW = input_torque * 2 * math.pi * input_rpm / 60 / 1000


# ------------------------------------------------------------------
# TABLE HELPERS (any number of rows)
# ------------------------------------------------------------------
def editor(key, n, builder, finalize, cfg, fill_col=None):
    """Data editor that resizes to n rows while keeping rows already typed."""
    bkey, ekey = f"{key}_base_{n}", f"{key}_ed_{n}"
    if bkey not in st.session_state:
        df = builder(n)
        last = st.session_state.get(f"{key}_last")
        if last is not None:
            k = min(len(last), n)
            df = pd.concat([last.iloc[:k], df.iloc[k:]], ignore_index=True)
        st.session_state[bkey] = finalize(df)
    df = st.session_state[bkey]
    if fill_col:
        with st.expander(f"Quick fill '{fill_col}' (comma-separated, repeats to fill all rows)"):
            txt = st.text_input("Values", "20, 40", key=f"{key}_fill_txt")
            if st.button("Apply", key=f"{key}_fill_btn"):
                try:
                    vals = [int(float(v)) for v in txt.split(",") if v.strip()]
                    new = df.copy()
                    new[fill_col] = [vals[i % len(vals)] for i in range(len(new))]
                    st.session_state[bkey] = new
                    st.session_state.pop(ekey, None)
                    st.rerun()
                except Exception:
                    st.error("Enter numbers separated by commas.")
    edited = st.data_editor(df, key=ekey, num_rows="fixed", hide_index=True,
                            use_container_width=True, column_config=cfg,
                            height=min(600, 38 + 35 * len(df)))
    st.session_state[f"{key}_last"] = edited
    return edited


TEETH_PATTERN = {"simple": [20, 30, 40, 25, 35, 45],
                 "comp": [20, 40, 18, 36, 20, 30, 18, 27],
                 "rev": [20, 60, 30, 50]}


def gear_builder(pat_key):
    def build(n):
        pat = TEETH_PATTERN[pat_key]
        return pd.DataFrame({"Gear": [""] * n, "Role": [""] * n, "Mesh with previous": ["Spur"] * n,
                             "Teeth": [pat[i % len(pat)] for i in range(n)],
                             "Module (mm)": [2.0] * n, "Helix β (°)": [15.0] * n})
    return build


def gear_finalize(kind):
    def fin(df):
        df = df.copy()
        n = len(df)
        df["Gear"] = [f"G{i + 1}" for i in range(n)]
        roles = []
        for i in range(n):
            if i == 0:
                roles.append("Driver (input)")
            elif kind == "simple":
                roles.append("Output" if i == n - 1 else "Idler")
            else:
                roles.append("Driven" if i % 2 else f"Driver (shaft of G{i})")
        df["Role"] = roles
        return df
    return fin


GEAR_CFG = {
    "Gear": st.column_config.TextColumn(disabled=True),
    "Role": st.column_config.TextColumn(disabled=True),
    "Mesh with previous": st.column_config.SelectboxColumn(
        options=ge.MESH_TYPES, required=True,
        help="How this gear is driven by the previous driver. Worm: the driver's 'Teeth' = number of starts. "
             "Rack & Pinion: this row is the rack (it ends the chain)."),
    "Teeth": st.column_config.NumberColumn(min_value=1, step=1, format="%d"),
    "Module (mm)": st.column_config.NumberColumn(min_value=0.05, step=0.05, format="%g"),
    "Helix β (°)": st.column_config.NumberColumn(min_value=0.0, max_value=45.0, step=1.0, format="%g"),
}


def to_rows(df):
    return [{"Gear": r["Gear"], "Mesh": r["Mesh with previous"], "Teeth": r["Teeth"],
             "Module": r["Module (mm)"], "Helix": r["Helix β (°)"]} for _, r in df.iterrows()]


def show_train(df, kind, key):
    rows, summ, warns, extra = ge.compute_train(to_rows(df), kind, input_rpm, P_IN_KW, EFF,
                                                bevel_sigma, worm_q, mu, phi_n)
    for w in dict.fromkeys(warns):
        st.warning(w)
    st.divider()
    st.subheader("Results")
    m1, m2, m3, m4 = st.columns(4)
    cum = summ["ratio"]
    m1.metric("Gear ratio (i)", f"{ge.fmt_frac(1 / cum)} : 1" if cum else "∞")
    if summ["rack"]:
        m2.metric("Rack speed", f"{ge.fmt_log(summ['rack'][0])} m/s")
        m3.metric("Rack force", f"{ge.fmt_log(summ['rack'][1])} N")
    else:
        m2.metric("Output speed", f"{ge.fmt_frac(summ['speed'])} RPM")
        m3.metric("Output torque", f"{ge.fmt_log(summ['lg_t_out'])} N·m")
    m4.metric("Overall efficiency", f"{summ['eff_total'] * 100:.2f} %")
    m5, m6, m7 = st.columns(3)
    m5.metric("Output direction", "Same as input" if summ["sign"] > 0 else "Opposite to input")
    m6.metric("Input power", f"{P_IN_KW * 1000:.1f} W")
    m7.metric("Output power", f"{ge.fmt_log(summ['lg_p_out'] + 3)} W")
    if cum < 1:
        st.info("Speed reduction (torque increases).")
    elif cum > 1:
        st.info("Speed increase (torque decreases).")
    else:
        st.info("Ratio is 1:1.")
    if cum.numerator < 10 ** 15 and cum.denominator < 10 ** 15:
        st.caption(f"Exact velocity ratio (output / input) = {cum.numerator}/{cum.denominator}")

    res = pd.DataFrame(rows)
    cols = [c for c in ["Gear", "Mesh", "Teeth", "Shaft", "Stage ratio", "Speed (rpm)", "Direction",
                        "Power (kW)", "Torque (N·m)", "Efficiency", "Centre dist (mm)", "Note"] if c in res]
    st.dataframe(res[cols], use_container_width=True, hide_index=True, height=min(600, 38 + 35 * len(res)))
    st.download_button("⬇ Download results (CSV)", res[cols].to_csv(index=False), f"{key}_results.csv")

    pl = pd.DataFrame(extra["plot"])
    if not pl.empty:
        if len(pl) <= 60 and pl["Speed (RPM)"].notna().all():
            st.bar_chart(pl.set_index("Gear")["Speed (RPM)"])
        else:
            st.caption("Speed along the train (log10 of |RPM| keeps huge / tiny speeds readable)")
            st.line_chart(pl.set_index("Gear")["log10 |rpm|"])
    return extra


def viz_teeth(df, kind):
    """Teeth list for the 3D view (stops at a rack or worm, capped at MAX_3D)."""
    teeth, note = [], ""
    for i, (_, r) in enumerate(df.iterrows()):
        meshing = i >= 1 and (kind == "simple" or i % 2 == 1)
        if meshing and r["Mesh with previous"] in ("Rack & Pinion", "Worm"):
            if kind != "simple" and teeth:
                teeth.pop()                       # drop the driver too so pairs stay complete
            note = (f"3D view stops at {r['Gear']} ({r['Mesh with previous']} mesh is not drawn); "
                    "the calculator still uses it.")
            break
        teeth.append(int(r["Teeth"]))
    if len(teeth) > MAX_3D:
        teeth = teeth[:MAX_3D]
        note = f"3D view shows the first {MAX_3D} gears only (the calculator uses all of them)."
    if kind != "simple" and len(teeth) % 2:
        teeth = teeth[:-1]
    return teeth, note


# ------------------------------------------------------------------
# TABS
# ------------------------------------------------------------------
tab_calc, tab_3d, tab_design, tab_formula, tab_about = st.tabs(
    ["🧮 Calculator", "🛠️ 3D Gear Model", "📐 Gear Designer", "📘 Formulas", "👥 Team"]
)

train_df, train_kind, pl_df = None, None, None

with tab_calc:
    # ---------------------------------------------------------- simple
    if mode == "Simple gear train":
        st.write("Enter the number of gears (**any number – try 100**). Gear 1 is the driver, the last gear is the "
                 "output, gears in between are idlers. Choose the mesh type, teeth, module and helix angle for each gear.")
        n = int(st.number_input("Number of gears", 2, 100000, 3, key="n_simple"))
        train_df = editor("simple", n, gear_builder("simple"), gear_finalize("simple"), GEAR_CFG, "Teeth")
        train_kind = "simple"
        if min(train_df["Teeth"]) < 17:
            st.warning("Gears with fewer than 17 teeth may suffer undercutting (20° pressure angle).")
        show_train(train_df, "simple", "simple")

    # ---------------------------------------------------------- compound
    elif mode == "Compound gear train":
        st.write("Each stage has a driver and a driven gear. The driven gear of one stage sits on the same shaft "
                 "as the driver of the next stage. Enter **any number of stages** (each stage = 2 gears).")
        n_st = int(st.number_input("Number of stages", 1, 50000, 2, key="n_comp"))
        train_df = editor("comp", 2 * n_st, gear_builder("comp"), gear_finalize("compound"), GEAR_CFG, "Teeth")
        train_kind = "compound"
        show_train(train_df, "compound", "compound")

    # ---------------------------------------------------------- reverted
    elif mode == "Reverted gear train":
        st.write("A compound train whose input and output shafts are **coaxial**. Every mesh must have the same "
                 "centre distance, e.g. for 2 stages  m(Z₁+Z₂) = m(Z₃+Z₄). Use an even number of stages for coaxial shafts.")
        n_st = int(st.number_input("Number of stages (2 = classic reverted train)", 1, 50000, 2, key="n_rev"))
        train_df = editor("rev", 2 * n_st, gear_builder("rev"), gear_finalize("compound"), GEAR_CFG, "Teeth")
        train_kind = "reverted"
        extra = show_train(train_df, "compound", "reverted")
        cds = extra["cds"]
        if cds:
            if max(cds) - min(cds) < 1e-6:
                st.success(f"✔ All {len(cds)} stage(s) have centre distance {cds[0]:.3f} mm. "
                           + ("Input and output shafts are coaxial." if len(cds) % 2 == 0
                              else "Odd number of stages: input and output shafts are NOT coaxial."))
            else:
                st.error(f"✘ Not a reverted train – centre distances differ (min {min(cds):.3f} mm, "
                         f"max {max(cds):.3f} mm). For 2 stages with equal modules: Z4 = Z1 + Z2 − Z3.")
        with st.expander("🔎 Reverted-train designer – find tooth counts for a target ratio"):
            c1, c2, c3, c4 = st.columns(4)
            tgt = c1.number_input("Target ratio (in : out)", 1.0, 1e6, 10.0, key="rv_t")
            tot = c2.number_input("Z1+Z2 = Z3+Z4", 20, 1000, 100, key="rv_s")
            zlo = c3.number_input("Min teeth", 8, 100, 17, key="rv_lo")
            zhi = c4.number_input("Max teeth", 20, 500, 100, key="rv_hi")
            st.dataframe(pd.DataFrame(ge.solve_reverted(tgt, int(tot), int(zlo), int(zhi))),
                         hide_index=True, use_container_width=True)

    # ---------------------------------------------------------- planetary
    else:
        st.latex(r"Z_s N_s + Z_r N_r = (Z_s + Z_r)\,N_c \qquad Z_p = \dfrac{Z_r - Z_s}{2}")
        st.write("Choose which member (sun / ring / carrier) is the input, which is fixed and which is the output. "
                 "Enter **any number of planetary stages** – the output of each stage drives the next one.")
        ns = int(st.number_input("Number of planetary stages", 1, 100000, 1, key="n_pl"))

        def pl_build(n):
            return pd.DataFrame({"Stage": list(range(1, n + 1)), "Zs": [20] * n, "Zr": [60] * n,
                                 "Planets": [4] * n, "Module": [2.0] * n,
                                 "Mode": ["Sun in · Ring fixed · Carrier out"] * n})

        def pl_fin(df):
            df = df.copy(); df["Stage"] = range(1, len(df) + 1); return df

        pcfg = {"Stage": st.column_config.NumberColumn(disabled=True),
                "Zs": st.column_config.NumberColumn("Sun teeth Zs", min_value=6, step=1, format="%d"),
                "Zr": st.column_config.NumberColumn("Ring teeth Zr", min_value=12, step=1, format="%d"),
                "Planets": st.column_config.NumberColumn("No. of planets", min_value=1, step=1, format="%d"),
                "Module": st.column_config.NumberColumn("Module (mm)", min_value=0.05, step=0.05, format="%g"),
                "Mode": st.column_config.SelectboxColumn(options=list(ge.PLANET_MODES), required=True)}
        pl_df = editor("pl", ns, pl_build, pl_fin, pcfg, "Zs")
        prow, psum, pwarn = ge.planetary_cascade(pl_df.to_dict("records"), input_rpm, P_IN_KW, eff_mesh / 100)
        for w in dict.fromkeys(pwarn):
            st.warning(w)
        st.divider()
        st.subheader("Results")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Overall ratio (out / in)", ge.fmt_frac(psum["ratio"]))
        c2.metric("Final output speed", f"{ge.fmt_frac(psum['speed'])} RPM")
        c3.metric("Output power", f"{ge.fmt_log(psum['lg_p'] + 3)} W")
        c4.metric("Output torque", f"{ge.fmt_log(ge.torque_log(psum['lg_p'], psum['speed']))} N·m")
        if prow:
            pout = pd.DataFrame(prow)
            st.dataframe(pout, use_container_width=True, hide_index=True, height=min(600, 38 + 35 * len(pout)))
            st.download_button("⬇ Download results (CSV)", pout.to_csv(index=False), "planetary_results.csv")
        st.caption("Negative speed = rotation opposite to the first stage's input.")

# ------------------------------------------------------------------
# 3D TAB
# ------------------------------------------------------------------
with tab_3d:
    st.subheader("Real 3D meshing gears")
    st.caption("Drag to rotate the model, scroll to zoom. Gears are drawn as spur-style gears (module 1) so "
               "diameters are proportional to tooth counts; helical / bevel / internal meshes use the same shape.")
    if mode == "Epicyclic (Planetary) gear train":
        r0 = pl_df.iloc[0]
        Zs, Zr, npl = int(r0["Zs"]), int(r0["Zr"]), int(r0["Planets"])
        if Zr <= Zs or (Zr - Zs) % 2:
            st.warning("3D planetary view needs Zr > Zs and (Zr − Zs) even. Showing stage 1 only.")
        elif Zr > 400:
            st.info("Stage 1 is very large for the 3D view (Zr > 400).")
        else:
            sp, _, _ = ge.planetary_stage(Zs, Zr, r0["Mode"], Fraction(str(input_rpm)))
            vals = {k: float(sp[k]) for k in ("sun", "ring", "carrier")}
            mx = max(abs(v) for v in vals.values()) or 1.0
            st.caption(f"Showing stage 1: sun = {Zs}, planets = {npl} × {(Zr - Zs) // 2}, ring = {Zr}. "
                       "Speeds are in true proportion.")
            viewer_3d({"type": "planetary", "Zs": Zs, "Zr": Zr, "n": npl,
                       "w": {k: v / mx for k, v in vals.items()}}, anim_speed)
    else:
        teeth3d, note3d = viz_teeth(train_df, train_kind)
        if note3d:
            st.info(note3d)
        if len(teeth3d) >= 2:
            viewer_3d({"type": "train", "gears": build_layout(train_kind, teeth3d)}, anim_speed)
        else:
            st.warning("Need at least two drawable gears for the 3D view.")

# ------------------------------------------------------------------
# GEAR DESIGNER
# ------------------------------------------------------------------
with tab_design:
    st.subheader("Gear designer – dimensions of one gear / pair")
    kind = st.selectbox("Gear type", ["Spur", "Helical", "Bevel (straight)", "Rack & Pinion",
                                      "Worm & Wheel", "Internal"])
    c = st.columns(4)
    p = {"m": c[0].number_input("Module m (mm)", 0.1, 100.0, 2.0, 0.1),
         "alpha": c[1].number_input("Pressure angle α (°)", 14.5, 25.0, 20.0),
         "Z": int(c[2].number_input("Teeth Z" if kind != "Bevel (straight)" else "Pinion teeth Z1", 1, 10000, 20))}
    if kind == "Helical":
        p["beta"] = c[3].number_input("Helix angle β (°)", 1.0, 45.0, 15.0)
    elif kind == "Bevel (straight)":
        p["Z2"] = int(c[3].number_input("Gear teeth Z2", 1, 10000, 40))
        p["sigma"] = st.number_input("Shaft angle Σ (°)", 10.0, 170.0, 90.0, key="sg_d")
    elif kind == "Rack & Pinion":
        p["rpm"] = c[3].number_input("Pinion rpm", 0.0, 1e6, 100.0)
    elif kind == "Worm & Wheel":
        p["z1"] = int(c[3].number_input("Worm starts z1", 1, 8, 1))
        p["Z"] = int(st.number_input("Wheel teeth Z2", 5, 10000, 40, key="wz"))
        p["q"], p["mu"] = worm_q, mu
        st.caption(f"Using q = {worm_q:g} and μ = {mu:g} from the sidebar.")
    st.dataframe(pd.DataFrame(ge.gear_geometry(kind, p)), hide_index=True, use_container_width=True)

# ------------------------------------------------------------------
# FORMULAS
# ------------------------------------------------------------------
with tab_formula:
    st.subheader("Formulas used")
    st.latex(r"i = \frac{N_{\text{driven}}}{N_{\text{driver}}} = \frac{\omega_{\text{in}}}{\omega_{\text{out}}}")
    st.latex(r"i_{\text{compound}} = \frac{N_2}{N_1} \times \frac{N_4}{N_3} \times \cdots")
    st.latex(r"T_{\text{out}} = T_{\text{in}} \times i \times \eta^{\,m}")
    st.latex(r"P = \frac{2\pi N T}{60}")
    st.markdown("**Reverted train** – coaxial shafts need equal centre distances:")
    st.latex(r"m_1(Z_1 + Z_2) = m_2(Z_3 + Z_4)")
    st.markdown("**Epicyclic (Willis) equation:**")
    st.latex(r"Z_s N_s + Z_r N_r = (Z_s + Z_r) N_c, \qquad N_p = N_c - (N_s - N_c)\frac{Z_s}{Z_p}")
    st.latex(r"\text{Assembly: } \frac{Z_s + Z_r}{\text{planets}} \in \mathbb{Z}")
    st.markdown("**Helical / Bevel / Worm / Rack:**")
    st.latex(r"a_{\text{helical}} = \frac{m_n (Z_1 + Z_2)}{2\cos\beta} \qquad \tan\delta_1 = \frac{\sin\Sigma}{Z_2/Z_1 + \cos\Sigma}")
    st.latex(r"i_{\text{worm}} = \frac{Z_{\text{wheel}}}{z_{\text{starts}}} \qquad \tan\lambda = \frac{z_{\text{starts}}}{q} \qquad "
             r"\eta = \frac{\cos\varphi_n - \mu\tan\lambda}{\cos\varphi_n + \mu\cot\lambda}")
    st.latex(r"v_{\text{rack}} = \frac{\pi\, m\, Z\, n}{60\,000}\ \text{m/s}")
    st.markdown(
        """
- *Simple train:* idler gears change direction but do not change the ratio.
- *Compound train:* two gears on one shaft rotate at the same speed, which gives large ratios in less space.
- *Direction:* every external spur / helical mesh reverses the rotation direction; an internal mesh keeps it.
  Bevel and worm meshes change the shaft axis.
- *η* = efficiency per mesh, *m* = number of meshes.
- *Unlimited gears:* speeds and ratios are kept as exact fractions and power / torque as logarithms,
  so even 1000+ gears never overflow.
- Gear module is taken as 1 in the 3D view, so the gear diameters are proportional to the tooth counts.
"""
    )

# ------------------------------------------------------------------
# TEAM
# ------------------------------------------------------------------
with tab_about:
    st.subheader("Project Team")
    st.write(f"*Program:* {PROGRAM}")
    st.write(f"*College:* {COLLEGE}")
    st.write(f"*Class:* {CLASS_NAME}")
    if GUIDE_NAME:
        st.write(f"*Guide:* {GUIDE_NAME}")
    team_df = pd.DataFrame(
        [{"No.": i + 1, "Name": t["name"], "Enrollment No.": t["enrollment"]}
         for i, t in enumerate(TEAM)]
    )
    st.table(team_df.set_index("No."))
