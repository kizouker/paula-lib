use crate::circle::{hit_to_key, CircleHit, Ring};
use paula::modfile::{period_of, Cell, Module, Sample, NUM_CHANNELS, NUM_ROWS, ORDER_LEN};
use paula::session::{Proposal, Session, SessionError};
use paula::theory::{Chord, Quality};

/// Build a temporary 1-pattern looping Module from `proposal` and the samples/title of `base`.
/// `Session::module()` is never mutated.
pub fn build_audition_module(base: &Module, proposal: &Proposal) -> Module {
    let mut order = [0u8; ORDER_LEN];
    order[0] = 0;
    Module {
        name: base.name,
        samples: base.samples.clone(),
        song_len: 1,
        restart: base.restart,
        order,
        magic: base.magic,
        patterns: vec![proposal.pattern],
        trailing: Vec::new(),
    }
}

/// Build a temporary 1-pattern Module that plays the triad for a clicked Circle of Fifths sector.
/// `Session::module()` is never mutated.
pub fn build_chord_audition_module(base: &Module, hit: CircleHit) -> Module {
    let key = hit_to_key(hit);
    let quality = match hit.ring {
        Ring::Major => Quality::Major,
        Ring::Minor => Quality::Minor,
    };
    let chord = Chord::triad(key.tonic, quality);
    let tones = chord.tones();

    // The song's own samples can be chords (zouk-love's sample 4 is a recorded Bb minor chord),
    // and three of those stacked sound out of tune. So the triad is played on a synthetic
    // single-note tone placed in the last sample slot of this temporary module (ticket L-18).
    let mut samples = base.samples.clone();
    if samples.is_empty() {
        samples.push(Sample::default());
    }
    let slot = samples.len() - 1;
    samples[slot] = chord_tone();
    let sample_idx = (slot + 1) as u8;

    let mut pattern = [[Cell::default(); NUM_CHANNELS]; NUM_ROWS];
    for (ch, pc) in tones.iter().take(NUM_CHANNELS).enumerate() {
        let note_name = format!("{}-2", pc.name());
        let period = period_of(&note_name).unwrap_or(428);
        pattern[0][ch] = Cell {
            period,
            sample: sample_idx,
            cmd: 0xC,
            param: 0x38,
        };
    }

    let mut order = [0u8; ORDER_LEN];
    order[0] = 0;
    Module {
        name: base.name,
        samples,
        song_len: 1,
        restart: base.restart,
        order,
        magic: base.magic,
        patterns: vec![pattern],
        trailing: Vec::new(),
    }
}

/// One cycle of a triangle wave, 32 bytes, looped: a single clean note. At period 428 (C-2) the
/// Amiga reads 3546895 / 428 ≈ 8287 bytes a second, so a 32-byte cycle sounds at ≈ 259 Hz,
/// a C (middle C is 261.6 Hz): the chord's note names stay in tune.
pub const CHORD_TONE_CYCLE: usize = 32;

pub fn chord_tone() -> Sample {
    let n = CHORD_TONE_CYCLE;
    let data: Vec<i8> = (0..n)
        .map(|i| {
            let x = i as f32 / n as f32; // 0..1
            let tri = if x < 0.5 { 4.0 * x - 1.0 } else { 3.0 - 4.0 * x };
            (tri * 90.0).round() as i8 // below full scale: three tones add up without clipping
        })
        .collect();
    let mut name = [0u8; 22];
    name[..10].copy_from_slice(b"chord tone");
    Sample { name, data, finetune: 0, volume: 64, loop_start: 0, loop_len: n }
}

/// Accept `session.proposal()`, returning the new song position for playback.
pub fn accept_and_target_pos(session: &mut Session) -> Result<usize, SessionError> {
    session.accept()
}

#[cfg(test)]
mod tests {
    use super::*;
    use paula::modfile::Cell;
    use paula::rules::Placed;

    #[test]
    fn chord_audition_uses_a_single_note_tone_not_the_songs_samples() {
        // A song whose samples 1-4 are all "chords" (any data): none of them may be used.
        let mut base = Module::empty();
        for s in base.samples.iter_mut().take(4) {
            s.data = vec![50; 1000];
        }
        let hit = CircleHit { sector: 1, ring: Ring::Major, label: "G" };
        let m = build_chord_audition_module(&base, hit);
        let notes: Vec<Cell> = m.patterns[0][0].iter().copied().filter(|c| c.period != 0).collect();
        assert_eq!(notes.len(), 3, "one note per channel for a triad");
        let slot = base.samples.len() as u8; // the last slot, 1-based
        assert!(notes.iter().all(|c| c.sample == slot), "{notes:?}");
        let tone = &m.samples[slot as usize - 1];
        assert_eq!(tone.data.len(), CHORD_TONE_CYCLE);
        assert_eq!(tone.loop_len, CHORD_TONE_CYCLE, "the tone loops, so the chord sustains");
        assert_eq!(&m.samples[..4], &base.samples[..4], "the song's own samples are untouched");
    }

    #[test]
    fn audition_module_is_single_pattern_loop_and_non_mutating() {
        let base = Module::empty();
        let session = Session::new(base.clone());
        let cell = Cell { period: 428, sample: 1, cmd: 0xE, param: 0xD2 };
        let proposal = Proposal::new("laid-back chick", vec![Placed { row: 4, ch: 1, cell }]);

        let audition = build_audition_module(session.module(), &proposal);
        assert_eq!(audition.song_len, 1);
        assert_eq!(audition.order[0], 0);
        assert_eq!(audition.patterns.len(), 1);
        assert_eq!(audition.patterns[0], proposal.pattern);
        assert_eq!(session.module(), &base);
    }

    #[test]
    fn accept_returns_new_song_position_for_playback() {
        let mut session = Session::new(Module::empty());
        let old_len = session.module().song_len as usize;
        let cell = Cell { period: 428, sample: 1, cmd: 0, param: 0 };
        session.propose(Proposal::new("zouk bass", vec![Placed { row: 0, ch: 2, cell }]));

        let pos = accept_and_target_pos(&mut session).unwrap();
        assert_eq!(pos, old_len);
        assert_eq!(session.module().song_len as usize, old_len + 1);

        assert!(session.undo());
        assert_eq!(session.module().song_len as usize, old_len);
    }
}
