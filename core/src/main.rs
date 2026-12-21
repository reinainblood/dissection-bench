mod ops; mod render; mod sim;
use ops::*; use serde_json::{json, Value}; use sim::*; use std::io::{BufRead, Write};
fn f(v: &Value, k: &str, d: f32) -> f32 { v.get(k).and_then(|x| x.as_f64()).map(|x| x as f32).unwrap_or(d) }
fn side(v: &Value) -> usize { if v.get("tool").and_then(|x| x.as_str()) == Some("right") { 1 } else { 0 } }
fn tool(t: &Tool) -> Value { json!({"kind": t.kind, "x": t.tip[0], "y": t.tip[1], "z": t.tip[2], "yaw": t.yaw, "gap": t.open, "parked": t.parked, "held": t.held.len(), "load": t.load, "peak": t.peak, "grip": t.force, "slipped": t.slipped, "floor": t.floor, "contact": t.contact}) }
fn main() {
    let stdin = std::io::stdin(); let mut out = std::io::BufWriter::new(std::io::stdout()); let mut s: Option<Sim> = None;
    for line in stdin.lock().lines() { let line = match line { Ok(l) => l, Err(_) => break }; if line.trim().is_empty() { continue; } let v: Value = match serde_json::from_str(&line) { Ok(v) => v, Err(e) => { writeln!(out, "{}", json!({"error": e.to_string()})).unwrap(); out.flush().unwrap(); continue; } };
        let op = v["op"].as_str().unwrap_or(""); let r: Value = if op == "load" { let b = std::fs::read(v["path"].as_str().unwrap_or("")).unwrap_or_default(); match serde_json::from_slice::<Spec>(&b) { Ok(q) => { let m = Sim::new(q); let r = json!({"n": m.x.len(), "bonds": m.bi.len(), "hash": m.hash()}); s = Some(m); r } Err(e) => json!({"error": e.to_string()}) } }
        else if let Some(m) = s.as_mut() { let s0 = m.step; let mut r = match op {
            "travel" => { let mut g = [None, None]; for t in 0..2 { if let Some(q) = v.get(BY[t]) { if q.is_object() { let c = &m.tools[t]; let y = f(q, "yaw", c.yaw); let y = if t == 0 { let y = if y < 0.0 { y + 360.0 } else { y }; y.max(YAW[0].0).min(YAW[0].1) } else { let y = if y > 180.0 { y - 360.0 } else { y }; y.max(YAW[1].0).min(YAW[1].1) }; let cy = if t == 1 && c.yaw > 180.0 { c.yaw - 360.0 } else { c.yaw }; let tip = [f(q, "x", c.tip[0]).max(-9000.0).min(9000.0), f(q, "y", c.tip[1]).max(-6000.0).min(6000.0), f(q, "z", c.tip[2]).max(-20.0).min(2500.0)]; m.tools[t].yaw = cy; g[t] = Some(Goal { tip, yaw: y, speed: f(q, "speed", 300.0).max(10.0).min(3000.0) }); } } } m.travel(g); json!({}) }
            "close" => { let (n, a, c) = m.close(side(&v), f(&v, "force", 1.0).max(0.02).min(30.0)); json!({"held": n, "gap": a, "squeeze": c}) }
            "open" => { m.open(side(&v), f(&v, "gap", 220.0)); json!({}) }
            "swap" => { let k = match v["kind"].as_str().unwrap_or("") { "needle" => Kind::Needle, "scissors" => Kind::Scissors, _ => Kind::Forceps }; m.swap(side(&v), k); m.settle(30); json!({}) }
            "park" => { m.park(side(&v)); json!({}) }
            "snip" => json!({"cut": m.snip(side(&v), f(&v, "length", 200.0).max(20.0).min(600.0))}),
            "pin" => json!({"pinned": m.pin(side(&v)), "pin": m.pins.len() - 1}),
            "unpin" => json!({"ok": m.unpin(f(&v, "pin", 0.0) as usize)}),
            "settle" => { for _ in 0..(f(&v, "n", 30.0) as usize) { m.substep(); } json!({}) }
            "wake" => { for a in m.awake.iter_mut() { *a = 24; } json!({}) }
            "look" => { let z = v["zones"].as_array().map(|a| a.iter().map(|q| (q[0].as_f64().unwrap() as f32, q[1].as_f64().unwrap() as f32, q[2].as_f64().unwrap() as f32)).collect()).unwrap_or_default(); let d = v["dish"].as_array().map(|a| [a[0].as_f64().unwrap() as f32, a[1].as_f64().unwrap() as f32, a[2].as_f64().unwrap() as f32]).unwrap_or([0.10, 0.17, 0.30]);
                let c = render::Cam { cx: f(&v, "cx", 0.0), cy: f(&v, "cy", 0.0), width: f(&v, "width", 4000.0), focus: f(&v, "focus", 150.0), eye: f(&v, "eye", 0.0), trans: v["trans"].as_bool().unwrap_or(false), w: f(&v, "w", 960.0) as usize, h: f(&v, "h", 720.0) as usize, dish: d, zones: z, seed: f(&v, "seed", 1.0) as u32, clean: v["clean"].as_bool().unwrap_or(false), dof: f(&v, "dof", 1.0), ghost: f(&v, "ghost", 0.0) };
                let (img, vis, _) = render::render(m, &c); if let Some(p) = v["out"].as_str() { std::fs::write(p, &img).ok(); }
                let o: serde_json::Map<String, Value> = m.organs.iter().enumerate().filter(|(i, _)| vis.organ[*i][0] > 0).map(|(i, o)| (o.name.clone(), json!(vis.organ[i]))).collect(); let ft: serde_json::Map<String, Value> = vis.feat.iter().enumerate().filter(|(_, q)| q[0] > 0).map(|(i, q)| (i.to_string(), json!(q))).collect(); json!({"vis": o, "feat": ft}) }
            "probe" => { let (x, y) = (f(&v, "x", 0.0), f(&v, "y", 0.0)); let mut z = 0.0f32; for i in 0..m.x.len() { if m.organs[m.organ[i] as usize].clear > 0.35 && m.organs[m.organ[i] as usize].clear < 0.9 { continue; } let d = [m.x[i][0] - x, m.x[i][1] - y]; let q = d[0] * d[0] + d[1] * d[1]; let rr = m.r[i] * 1.3; if q < rr * rr { z = z.max(m.x[i][2] + (rr * rr - q).sqrt() * 0.8); } } json!({"z": z}) }
            "dump" => { let mut b: Vec<u8> = Vec::with_capacity(m.x.len() * 20); for p in &m.x { for k in 0..3 { b.extend_from_slice(&p[k].to_le_bytes()); } } for d in &m.dmg { b.extend_from_slice(&d.to_le_bytes()); } b.extend(m.pin.iter()); b.extend(m.alive.iter().map(|&a| a as u8)); std::fs::write(v["out"].as_str().unwrap_or("/tmp/dump"), &b).ok(); json!({}) }
            "events" => { let a = f(&v, "since", 0.0) as usize; json!({"events": &m.events[a.min(m.events.len())..], "total": m.events.len()}) }
            "film" => { let z = v["zones"].as_array().map(|a| a.iter().map(|q| (q[0].as_f64().unwrap() as f32, q[1].as_f64().unwrap() as f32, q[2].as_f64().unwrap() as f32)).collect()).unwrap_or_default(); let d = v["dish"].as_array().map(|a| [a[0].as_f64().unwrap() as f32, a[1].as_f64().unwrap() as f32, a[2].as_f64().unwrap() as f32]).unwrap_or([0.10, 0.17, 0.30]);
                let g = [f(&v, "cx", 0.0), f(&v, "cy", 0.0), f(&v, "width", 5000.0), f(&v, "focus", 150.0)]; let cam = render::Cam { cx: g[0], cy: g[1], width: g[2], focus: g[3], eye: 0.0, trans: false, w: f(&v, "w", 1280.0) as usize, h: f(&v, "h", 960.0) as usize, dish: d, zones: z, seed: 0, clean: false, dof: f(&v, "dof", 0.6), ghost: f(&v, "ghost", 0.0) };
                m.film = std::fs::OpenOptions::new().write(true).create(true).open(v["path"].as_str().unwrap_or("/tmp/film.rgb")).ok().map(|o| Film { out: std::io::BufWriter::with_capacity(1 << 22, o), every: f(&v, "every", 8.0) as u64, cam, goal: g, ease: f(&v, "ease", 0.06), frames: 0 }); json!({"filming": m.film.is_some()}) }
            "aim" => { if let Some(q) = m.film.as_mut() { q.goal = [f(&v, "cx", q.goal[0]), f(&v, "cy", q.goal[1]), f(&v, "width", q.goal[2]), f(&v, "focus", q.goal[3])]; if let Some(b) = v["trans"].as_bool() { q.cam.trans = b; } } json!({}) }
            "hold" => { for _ in 0..(f(&v, "frames", 1.0) as usize) { m.frame(); } json!({"frames": m.film.as_ref().map(|q| q.frames).unwrap_or(0)}) }
            "unfilm" => { let n = m.film.as_ref().map(|q| q.frames).unwrap_or(0); m.film = None; json!({"frames": n}) }
            "state" => json!({}), _ => json!({"error": format!("unknown op {op}")}) };
            let o = r.as_object_mut().unwrap(); o.insert("steps".into(), json!(m.step - s0)); o.insert("step".into(), json!(m.step)); o.insert("left".into(), tool(&m.tools[0])); o.insert("right".into(), tool(&m.tools[1])); if v["hash"].as_bool().unwrap_or(false) || op == "state" { o.insert("hash".into(), json!(m.hash())); } r }
        else { json!({"error": "no specimen"}) };
        writeln!(out, "{}", r).unwrap(); out.flush().unwrap(); }
}
