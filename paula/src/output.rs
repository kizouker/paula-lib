//! Play an `Engine` on the default sound output with cpal. The engine stays headless:
//! cpal's callback pulls frames from `Engine::render` (NFR-006, the library owns no device).

use crate::Engine;
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use cpal::{FromSample, SizedSample};
use std::sync::{Arc, Mutex, RwLock};

/// Output chosen with `set_device` (or the PAULA_AUDIO_DEVICE environment variable): part of a
/// device name, matched without case. `None` = the system default output.
static CHOSEN: RwLock<Option<String>> = RwLock::new(None);

/// Play on the first output whose name contains `name` (case does not matter); `None` = default.
pub fn set_device(name: Option<String>) {
    *CHOSEN.write().unwrap() = name.filter(|n| !n.trim().is_empty());
}

/// Names of all sound outputs, in the order the system lists them.
pub fn list_devices() -> Result<Vec<String>, String> {
    let devs = cpal::default_host().output_devices().map_err(|e| format!("I/O failure: {e}"))?;
    Ok(devs.filter_map(|d| d.name().ok()).collect())
}

/// The output that `name` selects: `None` = the default output, else the first output whose name
/// contains `name` without case. An unknown name is an error that lists the outputs.
pub fn pick(name: Option<&str>, outputs: &[String]) -> Result<Option<usize>, String> {
    let Some(want) = name else { return Ok(None) };
    let want = want.to_lowercase();
    outputs
        .iter()
        .position(|o| o.to_lowercase().contains(&want))
        .map(Some)
        .ok_or_else(|| format!("I/O failure: no sound output matches {want:?}; outputs: {}", outputs.join(", ")))
}

/// Take `--device <name>` and `--list-devices` out of a program's arguments (the rest is left for
/// the program). `--device` selects the output; `--list-devices` prints the outputs and returns
/// `Ok(true)`, so the caller can exit.
pub fn take_device_args(args: &mut Vec<String>) -> Result<bool, String> {
    if let Some(i) = args.iter().position(|a| a == "--device") {
        if i + 1 >= args.len() {
            return Err("usage: --device needs part of an output name, e.g. --device argon".to_string());
        }
        let name = args.remove(i + 1);
        args.remove(i);
        set_device(Some(name));
    }
    if let Some(i) = args.iter().position(|a| a == "--list-devices") {
        args.remove(i);
        let default = cpal::default_host().default_output_device().and_then(|d| d.name().ok());
        for name in list_devices()? {
            let mark = if Some(&name) == default.as_ref() { "  (default)" } else { "" };
            println!("{name}{mark}");
        }
        return Ok(true);
    }
    Ok(false)
}

/// The output chosen with `set_device` / PAULA_AUDIO_DEVICE, or the default output.
pub fn chosen_device() -> Result<cpal::Device, String> {
    device()
}

fn device() -> Result<cpal::Device, String> {
    let host = cpal::default_host();
    let chosen = CHOSEN.read().unwrap().clone().or_else(|| std::env::var("PAULA_AUDIO_DEVICE").ok());
    let chosen = chosen.filter(|n| !n.trim().is_empty());
    if chosen.is_none() {
        return host.default_output_device().ok_or_else(|| "I/O failure: no default sound output device".to_string());
    }
    let devs: Vec<cpal::Device> = host.output_devices().map_err(|e| format!("I/O failure: {e}"))?.collect();
    let names: Vec<String> = devs.iter().map(|d| d.name().unwrap_or_default()).collect();
    let i = pick(chosen.as_deref(), &names)?.expect("a name was given");
    Ok(devs.into_iter().nth(i).expect("index from the same list"))
}

/// Sample rate of the default output, clamped to what the engine accepts.
pub fn device_rate() -> Result<u32, String> {
    let cfg = device()?.default_output_config().map_err(|e| format!("I/O failure: {e}"))?;
    Ok(cfg.sample_rate().0.clamp(crate::engine::MIN_RATE, crate::engine::MAX_RATE))
}

/// Start playback. Keep the returned stream alive for as long as audio should play.
pub fn start(engine: Arc<Mutex<Engine>>) -> Result<cpal::Stream, String> {
    let dev = device()?;
    let supported = dev.default_output_config().map_err(|e| format!("I/O failure: {e}"))?;
    let rate = engine.lock().unwrap().rate();
    let mut cfg: cpal::StreamConfig = supported.config();
    cfg.sample_rate = cpal::SampleRate(rate);
    let stream = match supported.sample_format() {
        cpal::SampleFormat::F32 => build::<f32>(&dev, &cfg, engine),
        cpal::SampleFormat::I16 => build::<i16>(&dev, &cfg, engine),
        cpal::SampleFormat::U16 => build::<u16>(&dev, &cfg, engine),
        f => return Err(format!("unsupported format: sound output sample format {f:?}")),
    }?;
    stream.play().map_err(|e| format!("I/O failure: {e}"))?;
    Ok(stream)
}

fn build<T>(dev: &cpal::Device, cfg: &cpal::StreamConfig, engine: Arc<Mutex<Engine>>) -> Result<cpal::Stream, String>
where
    T: SizedSample + FromSample<f32>,
{
    let channels = cfg.channels as usize;
    let mut scratch: Vec<i16> = Vec::new();
    dev.build_output_stream(
        cfg,
        move |out: &mut [T], _| {
            let frames = out.len() / channels;
            scratch.resize(frames * 2, 0);
            if let Ok(mut e) = engine.lock() {
                let _ = e.render(&mut scratch);
            } else {
                scratch.fill(0);
            }
            for (f, frame) in out.chunks_mut(channels).enumerate() {
                let l = scratch[f * 2] as f32 / 32768.0;
                let r = scratch[f * 2 + 1] as f32 / 32768.0;
                for (c, s) in frame.iter_mut().enumerate() {
                    let v = match (channels, c) {
                        (1, _) => (l + r) * 0.5,
                        (_, 0) => l,
                        (_, 1) => r,
                        _ => 0.0,
                    };
                    *s = T::from_sample(v);
                }
            }
        },
        |err| eprintln!("paula: audio stream error: {err}"),
        None,
    )
    .map_err(|e| format!("I/O failure: {e}"))
}

#[cfg(test)]
mod tests {
    use super::pick;

    fn outs() -> Vec<String> {
        ["Högtalare i MacBook Pro", "ARGON ALTO", "Externa hörlurar"].map(String::from).to_vec()
    }

    #[test]
    fn no_name_means_the_default_output() {
        assert_eq!(pick(None, &outs()), Ok(None));
    }

    #[test]
    fn part_of_a_name_matches_without_case() {
        assert_eq!(pick(Some("argon"), &outs()), Ok(Some(1)));
        assert_eq!(pick(Some("hörlurar"), &outs()), Ok(Some(2)));
    }

    #[test]
    fn an_unknown_name_lists_the_outputs() {
        let err = pick(Some("sonos"), &outs()).unwrap_err();
        assert!(err.contains("\"sonos\"") && err.contains("ARGON ALTO"), "{err}");
    }
}
