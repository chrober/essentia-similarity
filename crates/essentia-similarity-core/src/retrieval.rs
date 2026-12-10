//! Exact streaming top-K selection for offline research.
//! The caller owns identity, eligibility and score semantics.
use std::cmp::Ordering;
use std::collections::BinaryHeap;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Neighbor {
    pub ordinal: usize,
    pub score: f64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
struct Entry(Neighbor);

impl Eq for Entry {}

impl Ord for Entry {
    fn cmp(&self, other: &Self) -> Ordering {
        // Worst neighbor first: lower score, then larger ordinal.
        other
            .0
            .score
            .total_cmp(&self.0.score)
            .then(self.0.ordinal.cmp(&other.0.ordinal))
    }
}

impl PartialOrd for Entry {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

/// Retains O(K) scored neighbors, independent of input order.
/// The caller supplies each unique ordinal at most once.
pub struct ExactTopK {
    k: usize,
    heap: BinaryHeap<Entry>,
}

impl ExactTopK {
    pub fn new(k: usize) -> Result<Self, &'static str> {
        if !(1..=1000).contains(&k) {
            return Err("unsupported_top_k");
        }
        Ok(Self {
            k,
            heap: BinaryHeap::with_capacity(k),
        })
    }

    pub fn offer(&mut self, ordinal: usize, score: f64) -> Result<(), &'static str> {
        if !score.is_finite() || !(0.0..=1.0).contains(&score) {
            return Err("invalid_retrieval_score");
        }
        // Normalize signed zero to keep equality consistent with total_cmp.
        let score = if score == 0.0 { 0.0 } else { score };
        let entry = Entry(Neighbor { ordinal, score });
        if self.heap.len() < self.k {
            self.heap.push(entry);
        } else if self.heap.peek().is_some_and(|worst| entry < *worst) {
            self.heap.pop();
            self.heap.push(entry);
        }
        Ok(())
    }

    pub fn finish(self) -> Vec<Neighbor> {
        self.heap
            .into_sorted_vec()
            .into_iter()
            .map(|entry| entry.0)
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_top_k_matches_full_sort_on_65000_synthetic_scores() {
        let mut top = ExactTopK::new(50).unwrap();
        let mut full = Vec::new();
        for ordinal in (0..65_000).rev() {
            let score = ((ordinal * 17) % 103) as f64 / 102.0;
            top.offer(ordinal, score).unwrap();
            full.push(Neighbor { ordinal, score });
        }
        full.sort_by(|a, b| {
            b.score
                .total_cmp(&a.score)
                .then(a.ordinal.cmp(&b.ordinal))
        });
        full.truncate(50);
        assert_eq!(top.finish(), full);
    }

    #[test]
    fn rejects_invalid_and_handles_short_or_empty_results() {
        assert!(ExactTopK::new(0).is_err());
        assert!(ExactTopK::new(1001).is_err());
        let mut top = ExactTopK::new(3).unwrap();
        for invalid in [f64::NAN, f64::INFINITY, -0.1, 1.1] {
            assert!(top.offer(0, invalid).is_err());
        }
        top.offer(2, -0.0).unwrap();
        top.offer(1, 0.0).unwrap();
        assert_eq!(
            top.finish().iter().map(|n| n.ordinal).collect::<Vec<_>>(),
            vec![1, 2]
        );
        assert!(ExactTopK::new(3).unwrap().finish().is_empty());
    }
}
