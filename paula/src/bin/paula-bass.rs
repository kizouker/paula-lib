//! paula-bass: the scrolling bass roll (ticket L-13), the Rust version of tools/bass_scroll.py.
//!
//!   paula-bass --song any-song.m4a [--bpm 96] [--device argon]
//!   paula-bass songs/zouk-love-8-bits-was-enough/zouk-love.mod --channel 3
//!   paula-bass notes.json
//!
//! The note analysis (Demucs bass stem, pitch tracking) stays in Python: paula-bass runs
//! `tools/bass_scroll.py ... --export notes.json` once (for --song it is cached in .paula-stems/
//! next to the song), then plays and draws in Rust. space = pause, q = quit.

use cpal::traits::{DeviceTrait, StreamTrait};
use cpal::{FromSample, SizedSample};
use paula::output;
use ratatui::crossterm::event::{self, Event, KeyCode, KeyEventKind, KeyModifiers};
use ratatui::style::{Color, Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;
use serde::Deserialize;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::Arc;
use std::time::Duration;

const PINK: Color = Color::Indexed(213);
const GOLD: Color = Color::Indexed(227);
const DIM: Color = Color::Indexed(240);
const LIGHT: Color = Color::Indexed(252);
const DARK_RED: Color = Color::Indexed(88); // the bass (Rickard 2026-12-05)

#[derive(Deserialize)]
struct Roll {
    wav: String,
    step: f64,
    origin: f64,
    notes: Vec<(f64, u8, f64)>,
    names: BTreeMap<String, String>,
}

fn main() {
    if let Err(e) = run() {
        eprintln!("paula-bass: {e}");
        std::process::exit(1);
    }
}

fn run() -> Result<(), String> {
    let mut args: Vec<String> = std::env::args().skip(1).collect();
    if output::take_device_args(&mut args)? {
        return Ok(());
    }
    if args.is_empty() || args.iter().any(|a| a == "-h" || a == "--help") {
        println!(
            "usage: paula-bass --song <any song> [--bpm N] [--device NAME] | <file.mod> [--channel 3] | <notes.json>"
        );
        return Ok(());
    }
    // --follow FILE: play nothing, follow the song position another player writes there (play_along, L-14)
    let follow = match args.iter().position(|a| a == "--follow") {
        Some(i) if i + 1 < args.len() => {
            let f = args.remove(i + 1);
            args.remove(i);
            Some(PathBuf::from(f))
        }
        Some(_) => return Err("--follow needs a file, e.g. --follow play_along.pos".into()),
        None => None,
    };
    let json = notes_json(&args)?;
    let roll: Roll = serde_json::from_str(&std::fs::read_to_string(&json).map_err(|e| format!("{json:?}: {e}"))?)
        .map_err(|e| format!("{json:?}: {e}"))?;
    if roll.notes.is_empty() {
        return Err("no bass notes found".into());
    }

    if let Some(file) = follow {
        let mut last = 0.0;
        let mut clock = move || {
            let read = std::fs::read_to_string(&file)
                .ok()
                .and_then(|s| s.trim().parse::<f64>().ok());
            if let Some(t) = read {
                last = t;
            }
            Some((
                last,
                if read.is_some() {
                    "   following play_along"
                } else {
                    "   waiting for play_along"
                },
            ))
        };
        let mut terminal = ratatui::init();
        let r = ui(&mut terminal, &roll, &mut clock, None);
        ratatui::restore();
        return r;
    }

    let (audio, rate) = read_wav(Path::new(&roll.wav))?;
    let pos = Arc::new(AtomicUsize::new(0));
    let paused = Arc::new(AtomicBool::new(false));
    let (_stream, total, rate) = play(Arc::new(audio), rate, pos.clone(), paused.clone())?;
    let mut clock = || {
        let p = pos.load(Ordering::Relaxed);
        let state = if paused.load(Ordering::Relaxed) {
            "   PAUSED"
        } else {
            ""
        };
        (p < total).then(|| (p as f64 / rate as f64, state))
    };
    let mut terminal = ratatui::init();
    let r = ui(&mut terminal, &roll, &mut clock, Some(&paused));
    ratatui::restore();
    r
}

/// The notes as JSON: the file itself, the --song cache, or a fresh export from bass_scroll.py.
fn notes_json(args: &[String]) -> Result<PathBuf, String> {
    if args.len() == 1 && args[0].ends_with(".json") {
        return Ok(PathBuf::from(&args[0]));
    }
    let out = match args.iter().position(|a| a == "--song").and_then(|i| args.get(i + 1)) {
        Some(song) => {
            let song = Path::new(song);
            let dir = song
                .parent()
                .filter(|p| !p.as_os_str().is_empty())
                .unwrap_or(Path::new("."))
                .join(".paula-stems");
            std::fs::create_dir_all(&dir).map_err(|e| format!("{dir:?}: {e}"))?;
            let stem = song
                .file_stem()
                .map(|s| s.to_string_lossy().into_owned())
                .unwrap_or_default();
            // the tempo is part of the analysis, so a different --bpm gets its own cache
            let bpm = args.iter().position(|a| a == "--bpm").and_then(|i| args.get(i + 1));
            dir.join(format!(
                "{stem}{}.bass.json",
                bpm.map(|b| format!(".{b}bpm")).unwrap_or_default()
            ))
        }
        None => std::env::temp_dir().join(format!("paula-bass-{}.json", std::process::id())),
    };
    if out.exists() {
        return Ok(out);
    }
    let tools = Path::new(env!("CARGO_MANIFEST_DIR")).join("../tools/bass_scroll.py");
    eprintln!("analysing the bass (first time only for --song)...");
    let status = std::process::Command::new("uv")
        .args([
            "run",
            "--with",
            "numpy",
            "--with",
            "sounddevice",
            "--with",
            "soundfile",
            "--with",
            "librosa",
            "--with",
            "scipy",
        ])
        .arg(&tools)
        .args(args)
        .arg("--export")
        .arg(&out)
        .status()
        .map_err(|e| format!("could not run uv (needed for the analysis): {e}"))?;
    if !status.success() || !out.exists() {
        return Err("the bass analysis (tools/bass_scroll.py) failed".into());
    }
    Ok(out)
}

/// Read a WAV file (16/24/32-bit integer or 32-bit float) as interleaved stereo f32.
fn read_wav(path: &Path) -> Result<(Vec<f32>, u32), String> {
    let b = std::fs::read(path).map_err(|e| format!("{path:?}: {e}"))?;
    if b.len() < 12 || &b[0..4] != b"RIFF" || &b[8..12] != b"WAVE" {
        return Err(format!("{path:?}: not a WAV file"));
    }
    let (mut fmt, mut data) = (None, None);
    let mut i = 12;
    while i + 8 <= b.len() {
        let id = &b[i..i + 4];
        let len = u32::from_le_bytes(b[i + 4..i + 8].try_into().unwrap()) as usize;
        let body = &b[i + 8..(i + 8 + len).min(b.len())];
        match id {
            b"fmt " => fmt = Some(body),
            b"data" => data = Some(body),
            _ => {}
        }
        i += 8 + len + (len & 1);
    }
    let (fmt, data) = (
        fmt.ok_or("WAV without fmt chunk")?,
        data.ok_or("WAV without data chunk")?,
    );
    if fmt.len() < 16 {
        return Err("WAV fmt chunk too short".into());
    }
    let le16 = |o: usize| u16::from_le_bytes([fmt[o], fmt[o + 1]]);
    let mut tag = le16(0);
    if tag == 0xFFFE && fmt.len() >= 26 {
        tag = le16(24); // WAVE_FORMAT_EXTENSIBLE: the real format is the subformat GUID's first two bytes
    }
    let ch = le16(2).max(1) as usize;
    let rate = u32::from_le_bytes(fmt[4..8].try_into().unwrap());
    let bits = le16(14);
    let width = (bits as usize).div_ceil(8);
    let sample = |s: &[u8]| -> f32 {
        match (tag, bits) {
            (3, 32) => f32::from_le_bytes(s.try_into().unwrap()),
            (1, 16) => i16::from_le_bytes([s[0], s[1]]) as f32 / 32768.0,
            (1, 24) => (i32::from_le_bytes([0, s[0], s[1], s[2]]) >> 8) as f32 / 8_388_608.0,
            (1, 32) => i32::from_le_bytes(s.try_into().unwrap()) as f32 / 2_147_483_648.0,
            _ => 0.0,
        }
    };
    if !matches!((tag, bits), (3, 32) | (1, 16) | (1, 24) | (1, 32)) {
        return Err(format!("{path:?}: unsupported WAV format {tag}/{bits} bit"));
    }
    let mut out = Vec::with_capacity(data.len() / width / ch * 2);
    for frame in data.chunks_exact(width * ch) {
        let l = sample(&frame[..width]);
        let r = if ch > 1 { sample(&frame[width..2 * width]) } else { l };
        out.push(l);
        out.push(r);
    }
    Ok((out, rate))
}

/// Play the stereo buffer on the chosen output. `pos` counts frames played.
fn play(
    audio: Arc<Vec<f32>>,
    rate: u32,
    pos: Arc<AtomicUsize>,
    paused: Arc<AtomicBool>,
) -> Result<(cpal::Stream, usize, u32), String> {
    let dev = output::chosen_device()?;
    let supported = dev.default_output_config().map_err(|e| format!("I/O failure: {e}"))?;
    let cfg: cpal::StreamConfig = supported.config();
    // Outputs often refuse rates like 22050 without an error (the stream just stays silent), so
    // play at the output's own rate and resample the file to it.
    let out_rate = cfg.sample_rate.0;
    let audio = if out_rate == rate {
        audio
    } else {
        Arc::new(resample(&audio, rate, out_rate))
    };
    let total = audio.len() / 2;
    let stream = match supported.sample_format() {
        cpal::SampleFormat::F32 => build::<f32>(&dev, &cfg, audio, pos, paused),
        cpal::SampleFormat::I16 => build::<i16>(&dev, &cfg, audio, pos, paused),
        cpal::SampleFormat::U16 => build::<u16>(&dev, &cfg, audio, pos, paused),
        f => return Err(format!("unsupported sound output sample format {f:?}")),
    }?;
    stream.play().map_err(|e| format!("I/O failure: {e}"))?;
    Ok((stream, total, out_rate))
}

/// Linear resampling of interleaved stereo (good enough for listening along).
fn resample(audio: &[f32], from: u32, to: u32) -> Vec<f32> {
    let frames = audio.len() / 2;
    let n = (frames as u64 * to as u64 / from as u64) as usize;
    let mut out = Vec::with_capacity(n * 2);
    for i in 0..n {
        let x = i as f64 * from as f64 / to as f64;
        let j = (x as usize).min(frames.saturating_sub(1));
        let k = (j + 1).min(frames - 1);
        let f = (x - j as f64) as f32;
        for c in 0..2 {
            out.push(audio[2 * j + c] * (1.0 - f) + audio[2 * k + c] * f);
        }
    }
    out
}

fn build<T: SizedSample + FromSample<f32>>(
    dev: &cpal::Device,
    cfg: &cpal::StreamConfig,
    audio: Arc<Vec<f32>>,
    pos: Arc<AtomicUsize>,
    paused: Arc<AtomicBool>,
) -> Result<cpal::Stream, String> {
    let channels = cfg.channels as usize;
    let total = audio.len() / 2;
    dev.build_output_stream(
        cfg,
        move |out: &mut [T], _| {
            let mut p = pos.load(Ordering::Relaxed);
            let run = !paused.load(Ordering::Relaxed);
            for frame in out.chunks_mut(channels) {
                let (l, r) = if run && p < total {
                    (audio[2 * p], audio[2 * p + 1])
                } else {
                    (0.0, 0.0)
                };
                if run && p < total {
                    p += 1;
                }
                for (c, s) in frame.iter_mut().enumerate() {
                    *s = T::from_sample(match (channels, c) {
                        (1, _) => (l + r) * 0.5,
                        (_, 0) => l,
                        (_, 1) => r,
                        _ => 0.0,
                    });
                }
            }
            pos.store(p, Ordering::Relaxed);
        },
        |err| eprintln!("paula-bass: audio stream error: {err}"),
        None,
    )
    .map_err(|e| format!("I/O failure: {e}"))
}

fn ui(
    terminal: &mut ratatui::DefaultTerminal,
    roll: &Roll,
    clock: &mut dyn FnMut() -> Option<(f64, &'static str)>,
    paused: Option<&AtomicBool>,
) -> Result<(), String> {
    let mut used: Vec<u8> = roll.notes.iter().map(|n| n.1).collect();
    used.sort_unstable();
    used.dedup();
    let name = |m: u8| roll.names.get(&m.to_string()).cloned().unwrap_or_else(|| m.to_string());
    // Each note covers the 16th steps whose middle falls inside it (as in bass_scroll.py).
    let spans: Vec<(i64, i64, usize)> = roll
        .notes
        .iter()
        .map(|&(s, m, len)| {
            let k = |t: f64| ((t - roll.origin) / roll.step - 0.5).ceil() as i64;
            (k(s), k(s + len), used.iter().position(|&u| u == m).unwrap())
        })
        .collect();
    loop {
        let Some((t, status)) = clock() else { return Ok(()) };
        let now = roll
            .notes
            .iter()
            .find(|&&(s, _, len)| s <= t && t < s + len)
            .map(|n| n.1);
        terminal
            .draw(|f| {
                let area = f.area();
                let cols = (area.width as i64 - 7).max(20);
                let half = cols / 2;
                let k_now = ((t - roll.origin) / roll.step).floor() as i64;
                let left = k_now - half;
                let mut grid = vec![vec![false; cols as usize]; used.len()];
                for &(a, b, row) in &spans {
                    for k in a.max(left)..b.min(left + cols) {
                        grid[row][(k - left) as usize] = true;
                    }
                }
                let keys = if paused.is_some() {
                    "space pause  q quit"
                } else {
                    "q quit"
                };
                let mut lines = vec![Line::from(vec![
                    Span::styled(
                        format!("  NOW  {:6}", now.map(name).unwrap_or_else(|| "-".into())),
                        Style::new().fg(PINK).add_modifier(Modifier::BOLD),
                    ),
                    Span::styled(
                        format!(
                            "   bar {:3}  step {:2}   {t:6.1} s   {keys}{status}",
                            k_now.div_euclid(16) + 1,
                            k_now.rem_euclid(16) + 1
                        ),
                        Style::new().fg(DIM),
                    ),
                ])];
                for (row, &midi) in used.iter().enumerate().rev() {
                    let bold = Style::new().add_modifier(Modifier::BOLD);
                    let mut s = vec![Span::styled(
                        format!("{:>5} ", name(midi)),
                        bold.fg(if Some(midi) == now { PINK } else { LIGHT }),
                    )];
                    for c in 0..cols {
                        let k = left + c;
                        let on = grid[row][c as usize];
                        let (ch, st) = if c == half {
                            if on {
                                ("█", Style::new().fg(PINK))
                            } else {
                                ("┃", Style::new().fg(GOLD))
                            }
                        } else if on {
                            ("█", Style::new().fg(if c > half { DARK_RED } else { DIM }))
                        } else if k.rem_euclid(16) == 0 {
                            ("|", Style::new().fg(DIM))
                        } else if k.rem_euclid(4) == 0 {
                            ("·", Style::new().fg(DIM))
                        } else {
                            (" ", Style::new())
                        };
                        s.push(Span::styled(ch, st));
                    }
                    lines.push(Line::from(s));
                }
                f.render_widget(Paragraph::new(lines), area);
            })
            .map_err(|e| e.to_string())?;
        if event::poll(Duration::from_millis(16)).map_err(|e| e.to_string())? {
            if let Event::Key(k) = event::read().map_err(|e| e.to_string())? {
                if k.kind != KeyEventKind::Press {
                    continue;
                }
                match k.code {
                    KeyCode::Char('q') | KeyCode::Esc => return Ok(()),
                    KeyCode::Char('c') if k.modifiers.contains(KeyModifiers::CONTROL) => return Ok(()),
                    KeyCode::Char(' ') => {
                        if let Some(p) = paused {
                            p.fetch_xor(true, Ordering::Relaxed);
                        }
                    }
                    _ => {}
                }
            }
        }
    }
}
