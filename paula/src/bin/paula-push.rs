//! paula-push: play a MOD and show its tracker on the Ableton Push 2 pads (ticket L-22).
//!
//!   paula-push song.mod [--device NAME]
//!
//! The 8 x 8 pads are the tracker: 8 columns = 4 channels x 2 fields, 8 rows = 8 tracker rows.
//! The top row is the row playing now; the 7 rows below are the next rows, so the song scrolls
//! up the pads like the tracker scrolls up the screen.
//!   left pad of a channel:  the note; colour = pitch class (12 colours), dark = no new note
//!   right pad of a channel: the sample; one colour per sample number, dark = no sample
//! The pads only light up (colour); the Push 2 display is not used. Ctrl-C quits and turns the
//! pads off. Quit Ableton Live first: Live takes over the pads.

use paula::modfile::{Cell, Module, NUM_CHANNELS, NUM_ROWS, PERIODS};
use paula::{output, Engine};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

/// Push 2 sysex header (Ableton, Push 2).
const SYSEX: [u8; 6] = [0xF0, 0x00, 0x21, 0x1D, 0x01, 0x01];
/// Palette slots we set for the pitch colours and the sample colours. play_along.py uses the
/// default colours 13, 21, 33, 41, 45, 49, 57, 122, 127, so these slots stay clear of them.
const PITCH_SLOT: u8 = 64; // 64..75
const SAMPLE_SLOT: u8 = 80; // 80..95

fn main() {
    if let Err(e) = run() {
        eprintln!("paula-push: {e}");
        std::process::exit(1);
    }
}

fn run() -> Result<(), String> {
    let mut args: Vec<String> = std::env::args().skip(1).collect();
    if output::take_device_args(&mut args)? {
        return Ok(());
    }
    let Some(path) = args.first() else {
        println!("usage: paula-push song.mod [--device NAME]");
        return Ok(());
    };
    let module = Module::parse(&std::fs::read(path).map_err(|e| format!("{path}: {e}"))?)
        .map_err(|e| format!("{path}: {e:?}"))?;

    let mut push = Push::open()?;
    push.palette()?;

    let rate = output::device_rate()?;
    let mut engine = Engine::new(rate).map_err(|e| format!("{e:?}"))?;
    engine.load(&module).map_err(|e| format!("{e:?}"))?;
    let engine = Arc::new(Mutex::new(engine));
    engine.lock().unwrap().play();
    let _stream = output::start(engine.clone())?;

    let stop = Arc::new(AtomicBool::new(false));
    {
        let stop = stop.clone();
        ctrlc_flag(stop);
    }
    eprintln!(
        "paula-push: playing \"{}\" on the Push 2 pads; Ctrl-C quits",
        module.title()
    );
    let mut shown = [[0u8; 8]; 8];
    let mut last = (u8::MAX, u8::MAX);
    while !stop.load(Ordering::Relaxed) {
        let (pos, row) = engine.lock().unwrap().position();
        if (pos, row) != last {
            if last.0 != u8::MAX && paula::engine::is_song_end(&module, last, (pos, row)) {
                break;
            }
            last = (pos, row);
            let grid = grid(&module, pos as usize, row as usize);
            push.show(&grid, &mut shown)?;
        }
        std::thread::sleep(Duration::from_millis(3));
    }
    push.clear()?;
    Ok(())
}

/// The colour (palette slot) of every pad: grid[r][c], r = 0 is the top row (now).
pub fn grid(m: &Module, pos: usize, row: usize) -> [[u8; 8]; 8] {
    let mut g = [[0u8; 8]; 8];
    for (r, line) in g.iter_mut().enumerate() {
        let Some(cells) = row_at(m, pos, row + r) else { continue };
        for ch in 0..NUM_CHANNELS {
            let c = cells[ch];
            line[2 * ch] = pitch_class(c.period).map(|pc| PITCH_SLOT + pc).unwrap_or(0);
            line[2 * ch + 1] = if c.sample == 0 {
                0
            } else {
                SAMPLE_SLOT + (c.sample - 1) % 16
            };
        }
    }
    g
}

/// The tracker row `ahead` rows after the start of position `pos`, crossing into the next
/// positions of the order list; None after the song's end.
fn row_at(m: &Module, mut pos: usize, mut row: usize) -> Option<[Cell; NUM_CHANNELS]> {
    while row >= NUM_ROWS {
        row -= NUM_ROWS;
        pos += 1;
    }
    if pos >= m.song_len as usize {
        return None;
    }
    let pat = *m.patterns.get(m.order[pos] as usize)?;
    Some(pat[row])
}

/// Pitch class 0..12 (C = 0) of an Amiga period, from the nearest ProTracker period; None = no note.
pub fn pitch_class(period: u16) -> Option<u8> {
    if period == 0 {
        return None;
    }
    let (i, _) = PERIODS
        .iter()
        .enumerate()
        .min_by_key(|(_, &p)| (p as i32 - period as i32).abs())?;
    Some((i % 12) as u8)
}

/// RGB of the 12 pitch colours (a colour wheel, C = red) and the 16 sample colours.
pub fn pitch_rgb(pc: u8) -> (u8, u8, u8) {
    hsv(pc as f32 / 12.0, 1.0, 1.0)
}

pub fn sample_rgb(i: u8) -> (u8, u8, u8) {
    // offset and less saturated than the notes, so the two fields of a channel look different
    hsv((i as f32 * 5.0 / 16.0 + 0.04) % 1.0, 0.55, 0.9)
}

fn hsv(h: f32, s: f32, v: f32) -> (u8, u8, u8) {
    let i = (h * 6.0).floor();
    let f = h * 6.0 - i;
    let (p, q, t) = (v * (1.0 - s), v * (1.0 - f * s), v * (1.0 - (1.0 - f) * s));
    let (r, g, b) = match i as i32 % 6 {
        0 => (v, t, p),
        1 => (q, v, p),
        2 => (p, v, t),
        3 => (p, q, v),
        4 => (t, p, v),
        _ => (v, p, q),
    };
    ((r * 255.0) as u8, (g * 255.0) as u8, (b * 255.0) as u8)
}

/// The pad's MIDI note: 36 is the bottom-left pad, 8 per row; `r` counts from the top.
pub fn pad_note(r: usize, c: usize) -> u8 {
    (36 + (7 - r) * 8 + c) as u8
}

struct Push {
    out: midir::MidiOutputConnection,
}

impl Push {
    fn open() -> Result<Push, String> {
        let midi = midir::MidiOutput::new("paula-push").map_err(|e| e.to_string())?;
        let ports = midi.ports();
        let names: Vec<String> = ports.iter().map(|p| midi.port_name(p).unwrap_or_default()).collect();
        // macOS: "Ableton Push 2 User Port"; Linux (ALSA): "Ableton Push 2:Ableton Push 2 MIDI 2 ..."
        let i = names
            .iter()
            .position(|n| n.contains("Push 2") && n.contains("User"))
            .or_else(|| names.iter().position(|n| n.contains("Push 2") && n.contains("MIDI 2")))
            .ok_or_else(|| {
                format!(
                    "Push 2 not found: check cable and power, and quit Ableton Live. MIDI outputs: {}",
                    names.join(", ")
                )
            })?;
        let out = midi.connect(&ports[i], "paula-push").map_err(|e| e.to_string())?;
        let mut p = Push { out };
        p.sysex(&[0x0A, 0x01])?; // MIDI mode: User (the pads are ours)
        Ok(p)
    }

    fn sysex(&mut self, body: &[u8]) -> Result<(), String> {
        let mut msg = SYSEX.to_vec();
        msg.extend_from_slice(body);
        msg.push(0xF7);
        self.out.send(&msg).map_err(|e| e.to_string())
    }

    /// Set our palette slots (pitch and sample colours), then make the Push use them.
    fn palette(&mut self) -> Result<(), String> {
        let mut set = |slot: u8, (r, g, b): (u8, u8, u8)| {
            let w = r.max(g).max(b) / 2; // the white LED, only used by some buttons
            self.sysex(&[
                0x03,
                slot,
                r & 0x7F,
                r >> 7,
                g & 0x7F,
                g >> 7,
                b & 0x7F,
                b >> 7,
                w & 0x7F,
                w >> 7,
            ])
        };
        for pc in 0..12 {
            set(PITCH_SLOT + pc, pitch_rgb(pc))?;
        }
        for i in 0..16 {
            set(SAMPLE_SLOT + i, sample_rgb(i))?;
        }
        self.sysex(&[0x05]) // reapply the palette
    }

    /// Light the pads; only the pads that changed are sent.
    fn show(&mut self, grid: &[[u8; 8]; 8], shown: &mut [[u8; 8]; 8]) -> Result<(), String> {
        for r in 0..8 {
            for c in 0..8 {
                if grid[r][c] != shown[r][c] {
                    self.out
                        .send(&[0x90, pad_note(r, c), grid[r][c]])
                        .map_err(|e| e.to_string())?;
                    shown[r][c] = grid[r][c];
                }
            }
        }
        Ok(())
    }

    fn clear(&mut self) -> Result<(), String> {
        for r in 0..8 {
            for c in 0..8 {
                self.out.send(&[0x90, pad_note(r, c), 0]).map_err(|e| e.to_string())?;
            }
        }
        Ok(())
    }
}

/// Set `flag` on Ctrl-C (SIGINT), so the pads are turned off before quitting.
fn ctrlc_flag(flag: Arc<AtomicBool>) {
    static FLAG: std::sync::OnceLock<Arc<AtomicBool>> = std::sync::OnceLock::new();
    let _ = FLAG.set(flag);
    extern "C" fn on_sigint(_: i32) {
        if let Some(f) = FLAG.get() {
            f.store(true, Ordering::Relaxed);
        }
    }
    extern "C" {
        fn signal(sig: i32, handler: extern "C" fn(i32)) -> usize;
    }
    unsafe {
        signal(2, on_sigint); // Ctrl-C
        signal(15, on_sigint); // kill / timeout: the pads are still turned off
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn top_row_is_now_and_rows_below_come_next() {
        let mut m = Module::empty();
        m.patterns[0][5][0] = Cell {
            period: 428,
            sample: 2,
            cmd: 0,
            param: 0,
        }; // C-2, sample 2
        m.patterns[0][7][3] = Cell {
            period: 240,
            sample: 4,
            cmd: 0,
            param: 0,
        }; // A#2 (Bb)
        let g = grid(&m, 0, 5);
        assert_eq!(g[0][0], PITCH_SLOT, "row 5 is now: C on channel 1, left pad");
        assert_eq!(g[0][1], SAMPLE_SLOT + 1, "sample 2 on channel 1, right pad");
        assert_eq!(g[2][6], PITCH_SLOT + 10, "two rows later: Bb on channel 4");
        assert_eq!(g[1], [0; 8], "an empty row is dark");
    }

    #[test]
    fn past_the_song_end_the_pads_are_dark() {
        let m = Module::empty(); // one pattern, song length 1
        assert_eq!(grid(&m, 0, 60)[5], [0; 8], "row 65 is after the end");
    }

    #[test]
    fn pads_count_from_the_bottom_left() {
        assert_eq!(pad_note(7, 0), 36);
        assert_eq!(pad_note(0, 0), 92);
        assert_eq!(pad_note(0, 7), 99);
    }
}
