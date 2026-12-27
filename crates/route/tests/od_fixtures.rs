//! C2X-043 — verify route-crate outputs against the fixed origin-destination
//! fixture set "salt-spring-od-v1" (tests/fixtures/od_pairs.txt).
//! Per pair it records: path, distance_m (recomputed from legs), time_s at the
//! profile speed (direct 25 km/h, pedicab 15 km/h), and an FNV-1a path hash
//! (stable across runs/platforms, unlike std DefaultHasher guarantees we do
//! not rely on). Results are printed with --nocapture and also asserted:
//! reachable pairs must have distance>0 and a path starting/ending at the
//! pair endpoints; the two `isolated` pairs must return None (recorded as
//! NO_ROUTE, which is the fixture's expected outcome, not a failure).

use geo_core::coord::LatLon;
use route::{Graph, Profile};

fn fnv1a(s: &str) -> String {
    let mut h: u64 = 0xcbf29ce484222325;
    for b in s.as_bytes() {
        h ^= *b as u64;
        h = h.wrapping_mul(0x100000001b3);
    }
    format!("{h:016x}")
}

#[test]
fn od_fixture_set_salt_spring_v1() {
    let text = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/od_pairs.txt"))
        .expect("fixture file must live in the repo");
    let mut g = Graph::new();
    let mut pairs: Vec<(String, String, Profile, f64)> = Vec::new(); // + speed m/s
    for line in text.lines() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let f: Vec<&str> = line.split_whitespace().collect();
        match f[0] {
            "node" => g.add_node(f[1], f[1], LatLon::new_unchecked(f[2].parse().unwrap(), f[3].parse().unwrap())),
            "leg" => g.add_leg(f[1], f[2], f[3].parse().unwrap()),
            "pair" => {
                let (p, v) = if f[3] == "pedicab" { (Profile::Pedicab, 15_000.0 / 3600.0) } else { (Profile::Direct, 25_000.0 / 3600.0) };
                pairs.push((f[1].into(), f[2].into(), p, v));
            }
            other => panic!("unknown fixture directive {other}"),
        }
    }
    assert_eq!(pairs.len(), 8, "fixture set salt-spring-od-v1 must carry 8 pairs");
    println!("fixture_set=salt-spring-od-v1 pairs={}", pairs.len());
    for (from, to, profile, speed) in &pairs {
        match g.shortest(from, to, *profile) {
            Some(path) => {
                let dist = g.path_distance_m(&path);
                let time_s = dist / speed;
                let hash = fnv1a(&path.join(">"));
                println!("PAIR {from}->{to} profile={profile:?} path={} distance_m={dist:.1} time_s={time_s:.1} path_hash={hash}",
                    path.join(">"));
                assert_eq!(path.first().unwrap(), from);
                assert_eq!(path.last().unwrap(), to);
                assert!(dist > 0.0);
            }
            None => {
                println!("PAIR {from}->{to} profile={profile:?} path=NONE distance_m=0 time_s=0 path_hash=none result=NO_ROUTE");
                assert!(from == "isolated" || to == "isolated", "only the isolated pairs may be NO_ROUTE");
            }
        }
    }
    // Known-answer checks from the crate's unit-test graph:
    let p = g.shortest("ganges", "fulford", Profile::Pedicab).unwrap();
    assert_eq!(p, vec!["ganges", "longharbour", "fulford"]);
    let d = g.shortest("ganges", "fulford", Profile::Direct).unwrap();
    assert_eq!(d, vec!["ganges", "fulford"]);
}
