//! What the robot can do. Every operation advances physics by a fixed number of substeps that depends only on the request.
use crate::sim::*;

#[derive(Clone, Copy)]
pub struct Goal { pub tip: V, pub yaw: f32, pub speed: f32 }
pub const YAW: [(f32, f32); 2] = [(105.0, 255.0), (-75.0, 75.0)];
pub const BY: [&str; 2] = ["left", "right"];

impl Sim {
    /// Straight-line motion of one or both tools, together. Returns substeps used.
    pub fn travel(&mut self, goals: [Option<Goal>; 2]) -> u64 {
        let s0 = self.step; let mut left = [0f32; 2]; let mut from = [([0f32; 3], 0f32); 2]; let mut total = [0f32; 2];
        for t in 0..2 { if let Some(g) = goals[t] { let tl = &mut self.tools[t]; tl.parked = false; tl.slipped = false; tl.peak = 0.0; tl.floor = false; from[t] = (tl.tip, tl.yaw); let dy = (g.yaw - tl.yaw).abs() * 4.0; left[t] = len(sub(g.tip, tl.tip)).max(dy).max(0.001); total[t] = left[t]; } }
        self.near = [true; 2]; let mut guard = 0;
        while (left[0] > 0.0 || left[1] > 0.0) && guard < 6000 { guard += 1;
            for t in 0..2 { self.tv[t] = [0.0; 3]; if left[t] <= 0.0 { continue; } let g = goals[t].unwrap(); let cap = if self.near[t] || !self.tools[t].held.is_empty() { 8.0 } else { 45.0 };
                let d = (g.speed * DT).min(cap).min(left[t]); left[t] -= d; let f = 1.0 - left[t] / total[t]; let tl = &mut self.tools[t]; let old = tl.tip;
                let mut p = add(from[t].0, mul(sub(g.tip, from[t].0), f)); if p[2] < 5.0 { p[2] = 5.0; tl.floor = true; } tl.tip = p; tl.yaw = from[t].1 + (g.yaw - from[t].1) * f; tl.frame(); self.tv[t] = sub(p, old); }
            self.substep(); }
        self.tv = [[0.0; 3]; 2]; self.settle(12); self.step - s0
    }
    pub fn settle(&mut self, k: usize) { for _ in 0..k { self.substep(); if !self.awake.iter().any(|&a| a > 0) { break; } } }
    fn local(&self, t: usize, p: V) -> V { let tl = &self.tools[t]; let d = sub(p, tl.tip); let b = dot(d, tl.side); let h = [-tl.side[1] * -1.0, -tl.side[0], 0.0]; let cp = (1.0 - tl.u[2] * tl.u[2]).sqrt(); let a = dot(d, h) / cp; [a, b, d[2] - a * tl.u[2]] }
    /// Close the forceps until the pads press with `force` mN. Returns (particles held, aperture um, worst squeeze strain).
    pub fn close(&mut self, t: usize, force: f32) -> (u32, f32, f32) {
        if self.tools[t].kind != Kind::Forceps || self.tools[t].parked { return (0, 0.0, 0.0); }
        self.tools[t].held.clear(); self.tools[t].base = 0.0; self.tools[t].slipped = false; self.tools[t].peak = 0.0; let half = self.tools[t].open * 0.5 + 4.0;
        let mut got: Vec<(u32, V)> = vec![]; let (mut lo, mut hi, mut smin, mut smax) = (f32::MAX, f32::MIN, f32::MAX, f32::MIN);
        for i in 0..self.x.len() { let q = self.local(t, self.x[i]); if q[0] > -12.0 && q[0] < 120.0 && q[1].abs() < half && q[2].abs() < 30.0 && self.w[i] > 0.0 { got.push((i as u32, q)); lo = lo.min(q[1] - self.r[i]); hi = hi.max(q[1] + self.r[i]); smin = smin.min(q[0]); smax = smax.max(q[0]); } }
        if got.is_empty() { let o = self.tools[t].open; for k in 0..10 { self.tools[t].open = o * (1.0 - (k + 1) as f32 / 10.0); self.substep(); } return (0, 0.0, 0.0); }
        let area = ((smax - smin + 20.0) * 52.0 / 1000.0).max(1.0); let stress = force / area; let mut worst = 0f32; let mut mean = 0f32;
        let mut hits: Vec<(usize, f32)> = vec![];
        for &(i, _) in &got { let o = &self.organs[self.organ[i as usize] as usize]; let c = (stress / o.hard).min(0.9); worst = worst.max(c / o.squeeze.max(0.01)); mean += c; if c > o.squeeze { hits.push((i as usize, ((c - o.squeeze) / o.squeeze * 1.2).min(1.0))); } }
        mean /= got.len() as f32; let th = hi - lo; let mid = (hi + lo) * 0.5; let ap = (th * (1.0 - mean)).max(4.0); let o0 = self.tools[t].open; let steps = 14;
        self.tools[t].force = force * 50.0; // the pads are closing, nothing can slip yet
        self.tools[t].held = got.iter().map(|&(i, q)| (i, q)).collect();
        for k in 0..steps { let f = (k + 1) as f32 / steps as f32; self.tools[t].open = o0 + (ap - o0) * f; for (h, &(_, q)) in self.tools[t].held.iter_mut().zip(&got) { h.1[1] = (q[1] - mid * f) * (1.0 - mean * f); } self.substep(); }
        for (i, d) in hits { self.dmg_by(i, d, BY[t]); }
        self.tools[t].force = force * 50.0; self.tools[t].base = 0.0; self.settle(6); let b = self.tools[t].load; self.tools[t].base = b; self.tools[t].load = 0.0; self.tools[t].peak = 0.0; self.tools[t].force = force; (self.tools[t].held.len() as u32, ap, worst)
    }
    fn dmg_by(&mut self, i: usize, d: f32, by: &'static str) { let was = self.dmg[i] < 1.0; self.dmg[i] = (self.dmg[i] + d).min(1.0); if was && self.dmg[i] >= 1.0 { let o = self.organ[i]; self.events.push(Event { step: self.step, kind: "crush", organ: o, n: 1, by }); } }
    pub fn open(&mut self, t: usize, gap: f32) { self.tools[t].held.clear(); self.tools[t].force = 0.0; self.tools[t].load = 0.0; let o = self.tools[t].open; let g = gap.max(20.0).min(600.0); for k in 0..10 { self.tools[t].open = o + (g - o) * (k + 1) as f32 / 10.0; self.substep(); } self.settle(20); }
    pub fn swap(&mut self, t: usize, k: Kind) { self.tools[t].held.clear(); let y = self.tools[t].yaw; let mut n = Tool::new(k, [if t == 0 { -2500.0 } else { 2500.0 }, -1500.0, 900.0], y); n.pitch = match k { Kind::Scissors => 14.0, Kind::Needle => 50.0, _ => 42.0 }; n.frame(); self.tools[t] = n; }
    pub fn park(&mut self, t: usize) { let k = self.tools[t].kind; self.swap(t, k); self.settle(30); }
    /// One cut. The lower blade lies at the tip height; everything from there up to the upper blade, over `length` um back from the tip, is severed.
    pub fn snip(&mut self, t: usize, length: f32) -> u32 {
        if self.tools[t].kind != Kind::Scissors || self.tools[t].parked { return 0; }
        let tl = self.tools[t].clone(); let h = [tl.side[1], -tl.side[0], 0.0]; let mut n = 0;
        for b in 0..self.bi.len() { if !self.alive[b] { continue; } let (p, q) = (self.x[self.bi[b] as usize], self.x[self.bj[b] as usize]); let (a, c) = (dot(sub(p, tl.tip), tl.side), dot(sub(q, tl.tip), tl.side)); if (a > 0.0) == (c > 0.0) { continue; }
            let f = a / (a - c); let m = sub(add(p, mul(sub(q, p), f)), tl.tip); let s = dot(m, h); let base = s.max(0.0) * 0.2; if s < -8.0 || s > length || m[2] < base * 0.0 - 12.0 || m[2] > 60.0 + length * 0.9 { continue; }
            self.snap(b, "cut"); n += 1; }
        self.settle(20); n
    }
    /// Drive a minuten pin straight down through whatever lies under the tip.
    pub fn pin(&mut self, t: usize) -> u32 { let p = self.tools[t].tip; let mut n = 0; for i in 0..self.x.len() { let d = [self.x[i][0] - p[0], self.x[i][1] - p[1]]; if d[0] * d[0] + d[1] * d[1] < 24.0 * 24.0 && self.x[i][2] < p[2] + 20.0 { self.pin[i] = self.pins.len() as u8 + 1; self.dmg_by(i, 0.45, BY[t]); n += 1; } } self.pins.push([p[0], p[1], 0.0]); n }
    pub fn unpin(&mut self, k: usize) -> bool { if k >= self.pins.len() || self.pins[k][2] < 0.0 { return false; } for i in 0..self.x.len() { if self.pin[i] as usize == k + 1 { self.pin[i] = 0; self.awake[i] = 24; } } self.pins[k][2] = -1.0; self.settle(20); true }
    /// FNV-1a over every position, damage value and bond: the fingerprint compared across machines.
    pub fn hash(&self) -> String { let mut h: u64 = 0xcbf29ce484222325; let mut f = |v: u32| { for k in 0..4 { h ^= ((v >> (8 * k)) & 255) as u64; h = h.wrapping_mul(0x100000001b3); } }; for p in &self.x { for k in 0..3 { f(p[k].to_bits()); } } for d in &self.dmg { f(d.to_bits()); } for &a in &self.alive { f(a as u32); } format!("{:016x}", h) }
}
