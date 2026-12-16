//! Research-only test injected into the pinned bliss-mixer checkout by CI.
//! Uses its actual db and tree modules, not a second implementation of Kiddo.
use crate::{db, tree};
use rusqlite::{params_from_iter, types::Value, Connection};
use serde_json::Value as Json;
use std::{collections::BTreeSet, num::NonZero};

const D: usize = 23;
const COLS: [&str; D] = [
    "Tempo", "Zcr", "MeanSpectralCentroid", "StdDevSpectralCentroid",
    "MeanSpectralRolloff", "StdDevSpectralRolloff", "MeanSpectralFlatness",
    "StdDevSpectralFlatness", "MeanLoudness", "StdDevLoudness",
    "Chroma1", "Chroma2", "Chroma3", "Chroma4", "Chroma5", "Chroma6",
    "Chroma7", "Chroma8", "Chroma9", "Chroma10", "Chroma11", "Chroma12",
    "Chroma13",
];
type Vector = [f32; D];
struct Row {
    id: u64,
    x: Vector,
    ignore: Option<i64>,
}
fn eligible(r: &Row) -> bool { r.ignore != Some(1) }

fn fixture() -> (db::Db, Vec<Row>) {
    let conn = Connection::open_in_memory().unwrap();
    let defs = COLS.iter().map(|n| format!("{n} REAL NOT NULL")).collect::<Vec<_>>().join(",");
    conn.execute_batch(&format!("CREATE TABLE TracksV2 ({defs}, Ignore INTEGER);")).unwrap();
    let mut rows = Vec::new();
    let mut seed = 0x7d51a8c21f4b39u64;
    let mut random = || {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
        // Binary fractions, deterministic across platforms.
        ((seed >> 40) as f32 / 8388608.0) - 1.0
    };
    for i in 0..512 {
        let x = std::array::from_fn(|_| random());
        rows.push(Row { id: 7*(i+1), x, ignore: if i%17==0 {Some(1)} else if i%13==0 {None} else {Some(0)} });
    }
    // A query at the origin and a deliberately tied K=10 boundary.
    // Other random points are much farther away. No stable rowid tie order
    // is assumed. The near-tie is only one f32 ulp away.
    rows.push(Row {id: 5001, x: [0.; D], ignore: None});
    for i in 0..15 {
        let mut x = [0.; D];
        x[0] = if i==14 {f32::from_bits(0.125f32.to_bits()+1)} else {0.125};
        rows.push(Row {id: 5101+3*i, x, ignore: Some(0)});
    }
    rows.push(Row {id: 9001, x: [0.; D], ignore: Some(1)});
    let marks = std::iter::repeat("?").take(D+2).collect::<Vec<_>>().join(",");
    let sql = format!("INSERT INTO TracksV2(rowid,{},Ignore) VALUES({marks})", COLS.join(","));
    for r in &rows {
        let mut v = vec![Value::Integer(r.id as i64)];
        v.extend(r.x.iter().map(|&x| Value::Real(x as f64)));
        v.push(r.ignore.map(Value::Integer).unwrap_or(Value::Null));
        conn.execute(&sql, params_from_iter(v)).unwrap();
    }
    (db::Db {conn}, rows)
}

fn weights(profile: &Json, name: &str) -> [f64; D] {
    let a = profile[name].as_array().expect("weight array");
    assert_eq!(a.len(), D);
    std::array::from_fn(|i| {
        let v = a[i].as_f64().expect("numeric weight");
        assert!(v.is_finite() && v>0.0 && (v as f32).is_finite() && v as f32>0.0);
        v
    })
}
fn apply(w: &[f64; D]) {
    // Same comma-separated interface consumed by --weights.
    db::init_weights(&w.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(","));
}
fn adjusted(x: &Vector, w: &[f64; D]) -> Vector {
    std::array::from_fn(|i| x[i]*(w[i] as f32))
}
fn ideal(a: &Vector, b: &Vector, w: &[f64; D]) -> f64 {
    (0..D).map(|i| (w[i]*(a[i] as f64-b[i] as f64)).powi(2)).sum()
}
fn rounded(a: &Vector, b: &Vector, w: &[f64; D]) -> f64 {
    let a = adjusted(a,w);
    let b = adjusted(b,w);
    (0..D).map(|i| (a[i] as f64-b[i] as f64).powi(2)).sum()
}
fn tolerance(d: f64) -> f64 { 2e-5*d.max(1.0) }

fn qualify(label: &str, db: &db::Db, rows: &[Row], w: &[f64;D]) {
    let details = db.load();
    let allowed: BTreeSet<_> = rows.iter().filter(|r| eligible(r)).map(|r| r.id).collect();
    assert_eq!(details.ids.len(), allowed.len());
    assert_eq!(details.values.len(), allowed.len());
    assert_eq!(details.ids.iter().copied().collect::<BTreeSet<_>>(), allowed);
    for (id, x) in details.ids.iter().zip(&details.values) {
        let row = rows.iter().find(|r| r.id==*id).unwrap();
        assert_eq!(x.map(f32::to_bits), adjusted(&row.x,w).map(f32::to_bits));
        assert_eq!(db.get_raw_metrics(*id).unwrap().map(f32::to_bits), row.x.map(f32::to_bits));
    }
    let tree = tree::Tree::new(&details);
    let mut strict=0;
    let mut ambiguous=0;
    let mut max_ideal=0.0f64;
    let mut max_rounded=0.0f64;
    let mut max_scaled_ideal=0.0f64;
    let mut comparisons=0;
    for q in rows.iter().filter(|r| eligible(r)).step_by(7)
        .chain(rows.iter().filter(|r| r.id==5001)) {
        let seed=db.get_metrics(q.id).unwrap();
        assert_eq!(seed.map(f32::to_bits), adjusted(&q.x,w).map(f32::to_bits));
        let mut oracle: Vec<_> = rows.iter().filter(|r| eligible(r))
            .map(|r| (r.id, ideal(&q.x,&r.x,w))).collect();
        oracle.sort_by(|a,b| a.1.total_cmp(&b.1).then(a.0.cmp(&b.0)));
        for k in [10usize,20,50] {
            let hits=tree.get_similars(&seed,NonZero::new(k).unwrap());
            assert_eq!(hits.len(),k);
            let got: BTreeSet<_>=hits.iter().map(|h|h.id).collect();
            assert_eq!(got.len(),k);
            assert!(got.is_subset(&allowed));
            let bound=oracle[k-1].1;
            let tol=tolerance(bound);
            // Any omission outside the roundoff ambiguity band is a failure.
            for &(id,cost) in &oracle {
                if cost<bound-tol {assert!(got.contains(&id),"missing strict neighbor");}
                if cost>bound+tol {assert!(!got.contains(&id),"unexpected distant neighbor");}
            }
            if oracle[k].1-bound>2.0*tol {
                let expected=oracle[..k].iter().map(|v|v.0).collect::<BTreeSet<_>>();
                assert_eq!(got,expected,"separated top-K membership");
                strict+=1;
            } else {ambiguous+=1;}
            let mut last=-1.0f64;
            for h in hits {
                let row=rows.iter().find(|r|r.id==h.id).unwrap();
                let a=ideal(&q.x,&row.x,w);
                let b=rounded(&q.x,&row.x,w);
                let native=h.sim as f64;
                assert!(native.is_finite() && native>=0.0);
                assert!(native>=last-tolerance(native),"nonmonotone native distance");
                last=native;
                let ea=(native-a).abs();
                let eb=(native-b).abs();
                assert!(ea<=tolerance(a),"ideal f64 distance mismatch");
                assert!(eb<=tolerance(b),"rounded-coordinate distance mismatch");
                max_ideal=max_ideal.max(ea);
                max_rounded=max_rounded.max(eb);
                max_scaled_ideal=max_scaled_ideal.max(ea/a.max(1.0));
                comparisons+=1;
            }
        }
    }
    assert!(strict>0 && ambiguous>0);
    println!("NATIVE_PROFILE {label} eligible={} strict_top_k={strict} ambiguous_top_k={ambiguous} distances={comparisons} max_ideal_abs={max_ideal:.9e} max_rounded_abs={max_rounded:.9e} max_ideal_scaled={max_scaled_ideal:.9e}", allowed.len());
}

#[test]
fn frozen_profile_native_parity() {
    assert_eq!(tree::DIMENSIONS,D);
    let path=std::env::var("FLR_PROFILE").expect("FLR_PROFILE");
    let p: Json=serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
    assert_eq!(p["schema"],"wp3-experimental-bliss-coordinate-profile-v1");
    assert_eq!(p["status"],"RESEARCH_ONLY");
    assert_eq!(p["candidate"],"blend_diagonal_track_weighted_a50");
    assert_eq!(p["reference_mixer_revision"],"5f2430aae765521f71cb6cae47c90c7d3eff1fcc");
    assert_eq!(p["feature_order"],serde_json::json!(COLS));
    assert_eq!(p["production_default"],false);
    assert_eq!(p["used_test_to_fit_or_select_weights"],false);
    let raw=weights(&p,"coordinate_multipliers");
    let norm=weights(&p,"max_normalized_coordinate_multipliers");
    let sq=weights(&p,"squared_distance_coefficients");
    let divisor=p["normalization_divisor"].as_f64().unwrap();
    assert!(divisor.is_finite() && divisor>0.0);
    for i in 0..D {
        assert!((raw[i]*raw[i]-sq[i]).abs()<1e-12);
        assert!((raw[i]/divisor-norm[i]).abs()<1e-12);
    }
    let (db,rows)=fixture();
    // Only this test is run in a fresh process, so the real static defaults
    // are tested before changing the test-process-global WEIGHTS.
    qualify("default",&db,&rows,&[1.;D]);
    apply(&raw);
    qualify("raw",&db,&rows,&raw);
    apply(&norm);
    qualify("max_normalized",&db,&rows,&norm);
    apply(&[1.;D]);
    qualify("restored_default",&db,&rows,&[1.;D]);
}
