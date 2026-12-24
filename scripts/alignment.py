"""Export WindScore v1 timing from final monophonic MusicXML and time-aligned audio."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from score import read, check

TPQ = 6720


def onsets(path):
    # 10 ms spectral flux, normalized against the surrounding second.
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                   '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'])
    x = np.frombuffer(raw, '<f4')
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 160), 320)[::80]
    spectrum = np.log1p(10 * np.abs(np.fft.rfft(frames * np.hanning(320))))
    flux = np.maximum(0, np.diff(spectrum, axis=0)).sum(axis=1)
    if len(flux) < 101:
        raise ValueError('Recording too short for onset analysis')
    baseline = np.convolve(flux, np.ones(101) / 101, 'same')
    return len(x) / 8000, flux / (baseline + 0.02 * flux.max() + 1e-6)


def locate(flux, expected, radius):
    lo = max(1, round((expected - radius) * 100))
    hi = min(len(flux) - 1, round((expected + radius) * 100) + 1)
    peaks = [i for i in range(lo, hi) if flux[i] > 1.6 and flux[i-1] < flux[i] >= flux[i+1]]
    if not peaks:
        return expected, 'interpolated', 0
    i = max(peaks, key=lambda j: min(5, flux[j]) - abs(j / 100 - expected) / radius)
    return i / 100, 'onset', round(min(1, float(flux[i]) / 5), 3)


def generate(xml, audio, offset, observations):
    bars, events, tempi = check(read(xml))
    starts = [0]
    for length, _, _ in bars:
        starts.append(starts[-1] + length)
    total = float(starts[-1])
    if tempi[0][0] != 0 or any(b <= 0 for _, b in tempi):
        raise ValueError('Missing initial tempo or invalid BPM')
    positions, bpms = zip(*tempi)
    seconds = [offset]
    for i in range(1, len(positions)):
        seconds.append(seconds[-1] + float(positions[i] - positions[i-1]) * 60 / bpms[i-1])

    def nominal(beat):
        i = np.searchsorted(positions, beat, side='right') - 1
        return seconds[i] + float(beat - positions[i]) * 60 / bpms[i]

    files = []
    for path in audio:
        duration, flux = onsets(path)
        if files and abs(duration - files[0]['durationSec']) > .1:
            raise ValueError('Tracks must share the same timeline')
        files.append(dict(name=path.name, durationSec=duration, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        if len(files) == 1:
            rhythm = flux
    if not -3 <= offset < duration or nominal(total) > duration + 2:
        raise ValueError('Check first beat offset and tempo map')
    beats = []
    for b in range(int(np.ceil(total)) + 1):
        t, source, strength = locate(rhythm, nominal(b), min(.075, (nominal(b+1)-nominal(b)) * .2))
        if b == 0:
            t, source, strength = offset, 'anchor', 1
        beats.append(dict(beat=b, timeSec=round(t, 6), source=source, confidence=strength))

    notes = []
    for measure, pos, length, midi, _, ties in events:
        start = starts[measure-1] + pos
        end_tick = round((start + length) * TPQ)
        if 'stop' in ties and notes and notes[-1]['midi'] == midi and notes[-1]['endTick'] == round(start * TPQ):
            notes[-1]['endTick'] = end_tick
            continue
        notes.append(dict(scoreTick=round(start * TPQ), endTick=end_tick, midi=midi, measure=measure))
    times = [p['timeSec'] for p in beats]
    for note in notes:
        b = note['scoreTick'] / TPQ
        t = float(np.interp(b, range(len(times)), times))
        end = float(np.interp(note['endTick'] / TPQ, range(len(times)), times))
        gap = min(b % 1 or 1, 1 - b % 1, (note['endTick'] - note['scoreTick']) / TPQ)
        radius = min(.09, gap * (times[int(b)+1] - times[int(b)]) * .35)
        onset, source, strength = locate(flux, t, radius)
        obs = observations.get(str(note['scoreTick']))
        if obs is not None:
            onset, source, strength = float(obs), 'observed', 1
        if abs(onset - t) > radius + .006 or b == 0 or onset >= end:
            if obs is not None and onset != t:
                raise ValueError(f'Check observation at {b} against beat grid')
            onset, source, strength = t, 'interpolated', 0
        note.update(startSec=round(onset, 6), endSec=round(end, 6), source=source, confidence=strength)
    if any(b['timeSec'] <= a['timeSec'] for a, b in zip(beats, beats[1:])):
        raise ValueError('Non-monotonic beat grid')
    if set(observations) - {str(n['scoreTick']) for n in notes}:
        raise ValueError('Observation does not match a final score onset')
    for a, b in zip(notes, notes[1:]):
        a['endSec'] = min(a['endSec'], b['startSec'])
        if a['startSec'] >= a['endSec']:
            raise ValueError('Overlapping observations')
    return dict(format='windscore-alignment', version=1, generator='ewi-score', audio=files,
                score=dict(ticksPerQuarter=TPQ, totalTicks=round(total * TPQ), totalMeasures=len(bars)),
                beats=beats, notes=notes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('xml', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('audio', nargs='+', type=Path, help='rhythm first, melody last, or one recording')
    parser.add_argument('--offset', required=True, type=float)
    parser.add_argument('--observations', type=Path, help='JSON object: final score tick to measured onset seconds')
    args = parser.parse_args()
    obs = json.loads(args.observations.read_text('utf8')) if args.observations else {}
    result = generate(args.xml, args.audio, args.offset, obs)
    if args.output.suffix.lower() != '.json' or any(args.output.resolve() == p.resolve() for p in [args.xml, args.observations, *args.audio] if p):
        parser.error('Choose a separate output JSON')
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), 'utf8')
    for key in ('beats', 'notes'):
        print(key, len(result[key]), 'onset candidates', sum(p['source'] == 'onset' for p in result[key]))
