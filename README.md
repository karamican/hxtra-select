# HXtra Select

> [!WARNING]
> This fork is 100% vibe coded. The Global EQ low shelf hasn't been tested on hardware. Use at your own risk.

A local firmware builder for the **standard Line 6 HX Stomp running 3.80.0**. Start with stock and choose from 23 switches. Leave everything off for a byte-for-byte copy of the input.

[Download the source ZIP](https://github.com/karamican/hxtra_lessfeatures_grvalue/archive/refs/heads/main.zip) · [Setup and testing](START-HERE.txt) · [Original HXtra documentation](README-upstream.md)

## Build on Windows

1. Extract the entire ZIP into a writable folder.
2. Install 64-bit Python 3.11 or 3.12 if needed. Run **Start-Builder.cmd**. The first run downloads NumPy and Zig from PyPI into a local virtual environment.
3. Keep the console open. In the browser, choose the features and select your original `HX_Stomp_v3.80.0_0x103966115.hxf` file from [Line 6](https://line6.com/software/readeula.html?rid=12906).
4. Build and save the result. The builder runs on your computer and never connects to the pedal. Close the console when finished.

For Linux and macOS, follow [START-HERE.txt](START-HERE.txt). Open the selector through the launcher or `python selector.py`. The upstream web page and root `build.py` have their own defaults.

## Choose a setup

**My v5 setup** enables the gain reduction meter, dB labels in lit segments, real block names and the experimental Global EQ shelf. Turn Low Q fully down for **Shelf** and back up for a peak. The graph may still show a bell. Set Mtr Size on a supported compressor to see the meter.

| Group | Options |
| --- | --- |
| Metering and EQ | Gain reduction, numeric labels, real block names, Global EQ shelf, DSP usage |
| Startup and screen | Boot picture, boot text, tempo display |
| Colors | Tap LED, preset LEDs, teal labels, animated divider |
| Controls | Six snapshots, long press, Command Center tap, tuner controls |
| Audio | NAM A2 Lite, metronome, FX return gate, gate sidechain, USB monitoring |
| Developer tools | Screen mirror and USB remote control |

**Select all** enables the developer commands too. NAM replaces Xenomorph Fuzz Mono. The selector checks available extension memory and flags incompatible slot counts.

## Before testing

This is unofficial firmware. File checks and offline tests cannot confirm hardware behavior. Back up presets, settings and IRs. [Test from RAM](docs/building.md#try-it-first-from-ram) with official 3.80.0 installed before considering a permanent install. Keep original and generated firmware private.

## Development

The launcher copies the upstream source into a temporary directory, then applies the files in [select-src](select-src). Run `python -m unittest test_selector` with the selector dependencies installed. Set `HX_STOMP_HXF` to a local stock file for the optional firmware checks.

Forked from [wisemandenny/hxtra](https://github.com/wisemandenny/hxtra). See [LICENSE](LICENSE) and [NOTICE](NOTICE). No affiliation with Line 6 or Yamaha Guitar Group.
