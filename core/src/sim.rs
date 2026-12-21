//! Deterministic particle tissue. Only + - * / sqrt on f32 (IEEE exact), fixed iteration order,
//! one thread, no clock, no RNG. Trig goes through the pure-Rust `libm` crate. Same bits on any CPU.
use serde::{Deserialize, Serialize};

pub type V = [f32; 3];
#[inline(always)] pub fn sub(a: V, b: V) -> V { [a[0] - b[0], a[1] - b[1], a[2] - b[2]] }
#[inline(always)] pub fn add(a: V, b: V) -> V { [a[0] + b[0], a[1] + b[1], a[2] + b[2]] }
#[inline(always)] pub fn mul(a: V, s: f32) -> V { [a[0] * s, a[1] * s, a[2] * s] }
#[inline(always)] pub fn dot(a: V, b: V) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
#[inline(always)] pub fn len(a: V) -> f32 { dot(a, a).sqrt() }

#[derive(Clone, Serialize, Deserialize, Default)]
#[serde(default)]
pub struct Organ {
    pub name: String,
    pub color: [f32; 3],
    /// optical density per particle; 0 = opaque
    pub clear: f32,
    pub gloss: f32,
    pub noise: f32,
    /// contact hardness, mN per 1000 um^2 at full strain
    pub hard: f32,
    /// squeeze strain tolerated before the tissue is crushed
    pub squeeze: f32,
    /// tool push (um of correction in one substep) tolerated before bruising
    pub push: f32,
    /// content that leaks when the named wall is breached
    pub fluid: bool,
    /// small structures that must stay identifiable in a picture
    pub min_px: u32,
    /// setae: length in um, share of particles carrying one
    pub hair: f32, pub hairy: f32, pub hair_color: [f32; 3],
}
#[derive(Clone, Serialize, Deserialize, Default)]
pub struct Mat { pub k: f32, pub brk: f32, pub ten: f32 } // PBD stiffness, break strain, mN per unit strain per bond

#[derive(Deserialize)]
pub struct Spec {
    pub organs: Vec<Organ>, pub mats: Vec<Mat>,
    pub x: Vec<f32>, pub r: Vec<f32>, pub organ: Vec<u8>, pub tint: Vec<u8>, #[serde(default)] pub feat: Vec<u8>,
    pub bi: Vec<u32>, pub bj: Vec<u32>, pub bm: Vec<u8>,
    #[serde(default)] pub fixed: Vec<u32>,
}

#[derive(Clone, Copy, PartialEq, Debug, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Kind { Forceps, Needle, Scissors }

#[derive(Clone)]
pub struct Tool {
    pub kind: Kind, pub tip: V, pub yaw: f32, pub pitch: f32, pub open: f32, pub parked: bool,
    pub held: Vec<(u32, V)>, pub force: f32, pub load: f32, pub base: f32, pub peak: f32, pub slipped: bool, pub floor: bool, pub contact: u32,
    pub u: V, pub side: V,
}
impl Tool {
    pub fn new(kind: Kind, tip: V, yaw: f32) -> Self {
        let mut t = Tool { kind, tip, yaw, pitch: 42.0, open: 220.0, parked: true, held: vec![], force: 0.0, load: 0.0, base: 0.0, peak: 0.0, slipped: false, floor: false, contact: 0, u: [0.0; 3], side: [0.0; 3] };
        t.frame(); t
    }
    pub fn frame(&mut self) {
        let d = 0.017453292f32; let (sy, cy) = (libm::sinf(self.yaw * d), libm::cosf(self.yaw * d)); let (sp, cp) = (libm::sinf(self.pitch * d), libm::cosf(self.pitch * d));
        self.u = [cy * cp, sy * cp, sp]; self.side = [-sy, cy, 0.0];
    }
    /// (origin, radius at tip, taper) of every shaft
    pub fn shafts(&self) -> Vec<(V, f32, f32)> {
        match self.kind {
            Kind::Needle => vec![(self.tip, 14.0, 0.035)],
            Kind::Scissors => vec![(self.tip, 9.0, 0.03)],
            _ => { let h = self.open * 0.5 + 11.0; vec![(add(self.tip, mul(self.side, h)), 11.0, 0.075), (add(self.tip, mul(self.side, -h)), 11.0, 0.075)] }
        }
    }
}

#[derive(Clone, Serialize)]
pub struct Event { pub step: u64, pub kind: &'static str, pub organ: u8, pub n: u32, pub by: &'static str }

/// Optional camera for replays: rendering never touches the physics state, so a filmed session has the same fingerprint as an unfilmed one.
pub struct Film { pub out: std::io::BufWriter<std::fs::File>, pub every: u64, pub cam: crate::render::Cam, pub goal: [f32; 4], pub ease: f32, pub frames: u64 }

pub struct Sim {
    pub film: Option<Film>,
    pub organs: Vec<Organ>, pub mats: Vec<Mat>,
    pub x: Vec<V>, pub xp: Vec<V>, pub x0: Vec<V>, pub r: Vec<f32>, pub organ: Vec<u8>, pub tint: Vec<u8>, pub feat: Vec<u8>,
    pub w: Vec<f32>, pub dmg: Vec<f32>, pub awake: Vec<u8>, pub pin: Vec<u8>,
    pub bi: Vec<u32>, pub bj: Vec<u32>, pub bm: Vec<u8>, pub rest: Vec<f32>, pub alive: Vec<bool>,
    pub tools: [Tool; 2], pub tv: [V; 2], pub near: [bool; 2], pub pins: Vec<V>, pub step: u64, pub events: Vec<Event>,
    pub nb0: Vec<u32>, pairs: Vec<(u32, u32, f32)>, pair_age: u32, act: Vec<u32>, push: Vec<f32>, adj_s: Vec<u32>, adj: Vec<u32>,
}
pub const DT: f32 = 1.0 / 60.0;
const ITER: usize = 10;

impl Sim {
    pub fn new(s: Spec) -> Self {
        let n = s.r.len(); let x: Vec<V> = (0..n).map(|i| [s.x[3 * i], s.x[3 * i + 1], s.x[3 * i + 2]]).collect();
        let rest: Vec<f32> = s.bi.iter().zip(&s.bj).map(|(&i, &j)| len(sub(x[i as usize], x[j as usize]))).collect();
        let mut nb0 = vec![0u32; n]; for (&i, &j) in s.bi.iter().zip(&s.bj) { nb0[i as usize] += 1; nb0[j as usize] += 1; }
        let mut adj_s = vec![0u32; n + 1]; for i in 0..n { adj_s[i + 1] = adj_s[i] + nb0[i]; }
        let mut fill = adj_s.clone(); let mut adj = vec![0u32; s.bi.len() * 2];
        for b in 0..s.bi.len() { for &p in &[s.bi[b], s.bj[b]] { adj[fill[p as usize] as usize] = b as u32; fill[p as usize] += 1; } }
        let mut w = vec![1.0; n]; for &f in &s.fixed { w[f as usize] = 0.0; }
        let nb = s.bi.len(); let feat = if s.feat.len() == n { s.feat } else { vec![0; n] };
        Sim { film: None, organs: s.organs, mats: s.mats, xp: x.clone(), x0: x.clone(), x, r: s.r, organ: s.organ, tint: s.tint, feat, w, dmg: vec![0.0; n], awake: vec![0; n], pin: vec![0; n],
            bi: s.bi, bj: s.bj, bm: s.bm, rest, alive: vec![true; nb], tools: [Tool::new(Kind::Forceps, [-2500.0, -1500.0, 900.0], 205.0), Tool::new(Kind::Forceps, [2500.0, -1500.0, 900.0], 335.0)],
            tv: [[0.0; 3]; 2], near: [false; 2], pins: vec![], step: 0, events: vec![], nb0, pairs: vec![], pair_age: 99, act: vec![], push: vec![0.0; n], adj_s, adj }
    }
    pub fn bonds_of(&self, i: usize) -> &[u32] { &self.adj[self.adj_s[i] as usize..self.adj_s[i + 1] as usize] }
    fn ev(&mut self, kind: &'static str, organ: u8, by: &'static str) {
        if let Some(e) = self.events.iter_mut().rev().take(24).find(|e| e.step + 60 > self.step && e.kind == kind && e.organ == organ && e.by == by) { e.n += 1; return; }
        self.events.push(Event { step: self.step, kind, organ, n: 1, by });
    }
    fn wake(&mut self, i: usize) { if self.awake[i] == 0 { self.pair_age = 99; } self.awake[i] = 24; }
    fn hurt(&mut self, i: usize, d: f32, by: &'static str) {
        let was = self.dmg[i] < 1.0; self.dmg[i] = (self.dmg[i] + d).min(1.0);
        if was && self.dmg[i] >= 1.0 { let o = self.organ[i]; self.ev("crush", o, by); }
    }
    pub fn snap(&mut self, b: usize, by: &'static str) {
        if !self.alive[b] { return; } self.alive[b] = false; let (i, j) = (self.bi[b] as usize, self.bj[b] as usize);
        self.wake(i); self.wake(j); let (a, c) = (self.organ[i], self.organ[j]);
        if a == c { self.ev(by, a, "bond"); } else { self.ev(by, a.max(c), "joint"); }
    }
    fn build_pairs(&mut self) {
        self.pairs.clear(); self.pair_age = 0; let n = self.x.len(); if !self.awake.iter().any(|&a| a > 0) { return; }
        let cell = 2.0 * self.r.iter().fold(0f32, |a, &b| a.max(b)) + 10.0; let inv = 1.0 / cell;
        let (mut lo, mut hi) = ([f32::MAX; 3], [f32::MIN; 3]);
        for i in 0..n { if self.awake[i] > 0 { for k in 0..3 { lo[k] = lo[k].min(self.x[i][k]); hi[k] = hi[k].max(self.x[i][k]); } } }
        for k in 0..3 { lo[k] -= cell; hi[k] += cell; }
        let d = [(((hi[0] - lo[0]) * inv) as usize + 1).min(400), (((hi[1] - lo[1]) * inv) as usize + 1).min(400), (((hi[2] - lo[2]) * inv) as usize + 1).min(120)];
        let cid = |p: V| -> Option<[usize; 3]> { let mut c = [0usize; 3]; for k in 0..3 { let f = (p[k] - lo[k]) * inv; if !(f >= 0.0) { return None; } c[k] = f as usize; if c[k] >= d[k] { return None; } } Some(c) };
        let m = d[0] * d[1] * d[2]; let mut st = vec![0u32; m + 1]; let mut ids: Vec<(u32, u32)> = Vec::with_capacity(n);
        for i in 0..n { if let Some(c) = cid(self.x[i]) { let q = (c[2] * d[1] + c[1]) * d[0] + c[0]; st[q + 1] += 1; ids.push((q as u32, i as u32)); } }
        for q in 0..m { st[q + 1] += st[q]; } let mut f = st.clone(); let mut ord = vec![0u32; ids.len()]; for &(q, i) in &ids { ord[f[q as usize] as usize] = i; f[q as usize] += 1; }
        for &(_, i) in &ids {
            let i = i as usize; if self.awake[i] == 0 { continue; } let c = cid(self.x[i]).unwrap();
            for dz in 0..3 { let z = c[2] + dz; if z == 0 || z > d[2] { continue; } for dy in 0..3 { let y = c[1] + dy; if y == 0 || y > d[1] { continue; } for dx in 0..3 { let xx = c[0] + dx; if xx == 0 || xx > d[0] { continue; }
                let q = ((z - 1) * d[1] + y - 1) * d[0] + xx - 1;
                for &j in &ord[st[q] as usize..st[q + 1] as usize] { let j = j as usize; if j == i || (self.awake[j] > 0 && j < i) { continue; }
                    let s = 0.92 * (self.r[i] + self.r[j]); let dd = sub(self.x[i], self.x[j]); let reach = s + 9.0; if dot(dd, dd) > reach * reach { continue; }
                    let d0 = len(sub(self.x0[i], self.x0[j])) * 0.95; let m = s.min(d0); if m > 4.0 { self.pairs.push((i as u32, j as u32, m)); } }
            } } }
        }
    }
    pub fn substep(&mut self) {
        let n = self.x.len(); self.step += 1;
        // tool candidates
        let mut cand: Vec<(u32, u8, u8)> = vec![]; let sh: [Vec<(V, f32, f32)>; 2] = [self.tools[0].shafts(), self.tools[1].shafts()];
        let mut near = [false; 2];
        for t in 0..2 { if self.tools[t].parked { continue; } let u = self.tools[t].u; for (k, &(o, r0, tp)) in sh[t].iter().enumerate() {
            for i in 0..n { let d = sub(self.x[i], o); let s = dot(d, u).max(0.0).min(2600.0); let q = sub(d, mul(u, s)); let reach = self.r[i] + r0 + tp * s + 10.0; let qq = dot(q, q); if qq < (reach + 60.0) * (reach + 60.0) { near[t] = true; } if qq < reach * reach { cand.push((i as u32, t as u8, k as u8)); } } } }
        self.near = near; for t in 0..2 { self.tools[t].contact = cand.iter().filter(|c| c.1 as usize == t).count() as u32; }
        for &(i, _, _) in &cand { self.wake(i as usize); }
        for t in 0..2 { for k in 0..self.tools[t].held.len() { let i = self.tools[t].held[k].0 as usize; self.wake(i); } }
        if self.pair_age >= 5 { self.build_pairs(); } self.pair_age += 1;
        self.act.clear(); for b in 0..self.bi.len() { if self.alive[b] && (self.awake[self.bi[b] as usize] | self.awake[self.bj[b] as usize]) > 0 { self.act.push(b as u32); } }
        // predict: heavily damped, tissue sits in saline
        for i in 0..n { if self.awake[i] == 0 { continue; } let v = mul(sub(self.x[i], self.xp[i]), 0.55); self.xp[i] = self.x[i]; if self.w[i] > 0.0 && self.pin[i] == 0 { let l = len(v); let v = if l > 6.0 { mul(v, 6.0 / l) } else { v }; self.x[i] = add(self.x[i], v); self.x[i][2] -= 0.035; } }
        let mut wt = self.w.clone(); for i in 0..n { if self.pin[i] > 0 { wt[i] = 0.0; } }
        for t in 0..2 { let tl = &self.tools[t]; for &(i, off) in &tl.held { let i = i as usize; wt[i] = 0.0; self.x[i] = add(tl.tip, add(mul(tl.u, off[0]), add(mul(tl.side, off[1]), [0.0, 0.0, off[2]]))); } }
        for &(i, _, _) in &cand { self.push[i as usize] = 0.0; }
        for it in 0..ITER {
            let m = self.act.len();
            for q in 0..m { let b = self.act[if it & 1 == 0 { q } else { m - 1 - q }] as usize; let (i, j) = (self.bi[b] as usize, self.bj[b] as usize); let s = wt[i] + wt[j]; if s == 0.0 { continue; }
                let d = sub(self.x[j], self.x[i]); let l = len(d); if l < 1e-3 { continue; } let mt = &self.mats[self.bm[b] as usize]; let c = l - self.rest[b]; let k = if c > 0.0 { mt.k } else { mt.k * 0.6 };
                let g = mul(d, k * c / (l * s)); let (wi, wj) = (wt[i], wt[j]); self.x[i] = add(self.x[i], mul(g, wi)); self.x[j] = sub(self.x[j], mul(g, wj)); }
            if it & 1 == 1 { for &(i, j, m) in &self.pairs { let (i, j) = (i as usize, j as usize); let d = sub(self.x[j], self.x[i]); let q = dot(d, d); if q >= m * m || q < 1e-6 { continue; } let s = wt[i] + wt[j]; if s == 0.0 { continue; } let l = q.sqrt(); let g = mul(d, 0.8 * (l - m) / (l * s)); self.x[i] = add(self.x[i], mul(g, wt[i])); self.x[j] = sub(self.x[j], mul(g, wt[j])); } }
            for &(i, t, k) in &cand { let i = i as usize; if wt[i] == 0.0 { continue; } let (o, r0, tp) = sh[t as usize][k as usize]; let u = self.tools[t as usize].u; let d = sub(self.x[i], o); let s = dot(d, u).max(0.0).min(2600.0); let q = sub(d, mul(u, s)); let l = len(q); let m = self.r[i] * 0.9 + r0 + tp * s;
                if l < m && l > 1e-3 { let pen = m - l; let nrm = mul(q, 1.0 / l); self.x[i] = add(self.x[i], mul(nrm, pen)); self.push[i] += pen;
                    // friction against the moving shaft: drag the particle with the tool in the tangent plane
                    let rel = sub(sub(self.x[i], self.xp[i]), self.vel_at(t as usize)); let tn = sub(rel, mul(nrm, dot(rel, nrm))); let tl = len(tn); if tl > 1e-4 { let g = (0.7 * pen / tl).min(0.8); self.x[i] = sub(self.x[i], mul(tn, g)); } } }
            for i in 0..n { if self.awake[i] == 0 || wt[i] == 0.0 { continue; } let f = self.r[i] * 0.9; if self.x[i][2] < f { self.x[i][2] = f; let g = 0.16; self.x[i][0] -= (self.x[i][0] - self.xp[i][0]) * g; self.x[i][1] -= (self.x[i][1] - self.xp[i][1]) * g; } }
        }
        // bruising by contact
        let mut last = u32::MAX; for c in 0..cand.len() { let (i, t, _) = cand[c]; if i == last { continue; } last = i; let i = i as usize; let tol = self.organs[self.organ[i] as usize].push; if self.push[i] > tol { let d = ((self.push[i] - tol) / tol * 0.35).min(0.5); self.hurt(i, d, if t == 0 { "left" } else { "right" }); } self.push[i] = 0.0; }
        // tearing
        for q in 0..self.act.len() { let b = self.act[q] as usize; let (i, j) = (self.bi[b] as usize, self.bj[b] as usize); let l = len(sub(self.x[j], self.x[i])); let st = l / self.rest[b] - 1.0; let mt = &self.mats[self.bm[b] as usize]; let weak = 1.0 - 0.75 * self.dmg[i].max(self.dmg[j]);
            if st > mt.brk * weak { self.snap(b, "tear"); } }
        // load on each grip, and slipping
        for t in 0..2 { if self.tools[t].held.is_empty() { self.tools[t].load = 0.0; continue; } let mut f = [0f32; 3];
            for h in 0..self.tools[t].held.len() { let i = self.tools[t].held[h].0 as usize; for &b in &self.adj[self.adj_s[i] as usize..self.adj_s[i + 1] as usize] { let b = b as usize; if !self.alive[b] { continue; } let j = if self.bi[b] as usize == i { self.bj[b] } else { self.bi[b] } as usize; if self.tools[t].held.binary_search_by(|p| p.0.cmp(&(j as u32))).is_ok() { continue; }
                let d = sub(self.x[j], self.x[i]); let l = len(d); let st = l / self.rest[b] - 1.0; if st > 0.0 { f = add(f, mul(d, self.mats[self.bm[b] as usize].ten * st / l)); } } }
            let l = (len(f) - self.tools[t].base).max(0.0); let tl = &mut self.tools[t]; tl.load = l; tl.peak = tl.peak.max(l); if l > 1.4 * tl.force { tl.held.clear(); tl.slipped = true; tl.force = 0.0; } }
        // sleep bookkeeping
        for i in 0..n { if self.awake[i] == 0 { continue; } let d = sub(self.x[i], self.xp[i]); if dot(d, d) > 0.0036 { self.awake[i] = 24; for a in self.adj_s[i]..self.adj_s[i + 1] { let b = self.adj[a as usize] as usize; if self.alive[b] { let j = (self.bi[b] ^ self.bj[b] ^ i as u32) as usize; if self.awake[j] == 0 { self.awake[j] = 12; self.pair_age = 99; } } } } else { self.awake[i] -= 1; if self.awake[i] == 0 { self.xp[i] = self.x[i]; } } }
        if let Some(f) = &self.film { if self.step % f.every == 0 { self.frame(); } }
    }
    pub fn frame(&mut self) { if let Some(mut f) = self.film.take() { use std::io::Write; let e = f.ease; f.cam.cx += (f.goal[0] - f.cam.cx) * e; f.cam.cy += (f.goal[1] - f.cam.cy) * e; f.cam.width += (f.goal[2] - f.cam.width) * e; f.cam.focus += (f.goal[3] - f.cam.focus) * e; f.cam.seed = f.frames as u32; let (im, _, _) = crate::render::render(self, &f.cam); f.out.write_all(&im).ok(); f.frames += 1; self.film = Some(f); } }
    fn vel_at(&self, t: usize) -> V { self.tv[t] }
}
