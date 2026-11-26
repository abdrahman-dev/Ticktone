# Sound Audition Pack

Local-only comparison set for the existing Ticktone renderers. No synthesis code, renderer, theme, mode, or public API was changed to make this pack.

All files use the same settings:

- Sample rate: `44,100 Hz`
- Format: mono, 16-bit PCM WAV
- Generation speed: `1.0`
- Audio config: `amplitude=0.42`, `peak_limit=0.90`, `seed=0`
- No spoken labels, background music, playback, or post-processing outside the renderer

Filenames follow:

```text
<renderer>__<case>.wav
```

## Renderers

| Filename prefix | Renderer |
| --- | --- |
| `natural_mechanical_keyboard` | Natural Mechanical Keyboard |
| `natural_membrane_keyboard` | Natural Membrane Keyboard |
| `natural_typewriter` | Natural Typewriter |
| `natural_terminal` | Natural Terminal |
| `retro_horror_intense` | RetroHorror Intense |

## Test cases

| Case suffix | Exact input | Intended to reveal |
| --- | --- | --- |
| `identity_tttt` | `TTTT` | Sharp-character identity and repeated-event consistency |
| `identity_aaaa` | `AAAA` | Vowel/body identity and repeated-event variation |
| `identity_ssss` | `SSSS` | Soft/noise-texture identity |
| `identity_mmmm` | `MMMM` | Muted/damped identity |
| `mixed_take_me_home` | `Take Me Home` | Mixed categories and word changes in a short phrase |
| `spacing_a_b_c` | `A B C` | Standard spaced letters |
| `spacing_abc` | `ABC` | Same letters with no spaces |
| `spacing_wide_gaps` | `A    B    C` | Wide spacing and rhythm tolerance |
| `punctuation_wait_ellipsis` | `Wait...` | Repeated punctuation pauses and endings |
| `punctuation_what_exclaim` | `What?!` | Mixed punctuation punctuation events |
| `punctuation_hello_world` | `Hello, world.` | Comma, period, and phrase rhythm |
| `long_pangram` | `The quick brown fox jumps over the lazy dog.` | Sustained natural typing across categories |

## Recommended comparisons

1. **Character identity**
   - For each renderer, compare `identity_tttt`, `identity_aaaa`, `identity_ssss`, and `identity_mmmm`.
   - Then compare the same suffix across all five renderers.

2. **Mixed characters**
   - Compare `mixed_take_me_home` across all five renderers.

3. **Spacing and rhythm**
   - Within one renderer, compare `spacing_abc`, `spacing_a_b_c`, and `spacing_wide_gaps`.
   - Repeat the same three files with the other renderers.

4. **Punctuation**
   - Within one renderer, compare `punctuation_wait_ellipsis`, `punctuation_what_exclaim`, and `punctuation_hello_world`.
   - Then compare each punctuation case across renderers.

5. **Longer typing**
   - Compare `long_pangram` across all five renderers. This is the same input used in the earlier sound-identity comparison pack.

## How to listen

- Use a local audio player and compare one case suffix at a time across the five renderer files.
- Keep player volume and normalization disabled or identical between files.
- Prefer A/B switching between files rather than judging from filenames.
- Renderer timing differs, so some files have different durations. Compare by character sequence rather than by sample index.

## Validation

- Generated WAV files: `60`
- Determinism: every file regenerated twice with identical samples.
- Format consistency: all files are 44,100 Hz, mono, 16-bit PCM.
- Finiteness: no non-finite samples.
- Clipping: no samples with absolute value >= `1.0`.
- Exact duplicate waveforms: none.
- Numerical waveform-correlation screen: no renderer pair reached `0.995` for any case. This is a duplicate check only, not proof of perceptual difference.

## Known limitations

- These are stylized device-like sounds, not physical hardware simulations.
- Numerical validation cannot establish sound quality or perceptual distinctness; manual listening is required.
- The files are raw rendered audio. They contain no labels, count-ins, or commentary.
- No playback was launched automatically.
