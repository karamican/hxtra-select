# HXtra Select

> [!WARNING]
> This fork is 100% vibe coded. The first three Global EQ shelf builds measured as a bell. The revised shelf (v6) still needs hardware verification. Use at your own risk.

A local firmware builder for the **standard Line 6 HX Stomp running 3.80.0**. Start with stock and choose from 23 switches. Leave everything off for a byte-for-byte copy of the input.

[Download the source ZIP](https://github.com/karamican/hxtra-select/archive/refs/heads/main.zip) · [Setup and testing](START-HERE.txt) · [Original HXtra documentation](README-upstream.md)

## Build in a browser

[Open HXtra Select](https://karamican.github.io/hxtra-select/) in desktop Chrome or Edge. You can also download the source ZIP, extract it and open `docs/index.html` directly. No Python installation or local server is needed.

1. Choose individual features or **GR + names + shelf**. Leave all switches off for an exact stock copy.
2. Select your unchanged [Line 6 HX Stomp 3.80.0 file](https://line6.com/software/readeula.html?rid=12906).
3. Click **Build firmware** and keep the tab open. The browser downloads Pyodide and NumPy from jsDelivr and processes the files locally. The output goes to Downloads. **Save build settings** exports a separate JSON record.

### Run from RAM

The browser can test the build you just made over USB. It does not install it permanently. Use a standard HX Stomp with stock 3.80.0 installed. Back up your settings, presets and IRs first. Shelf v6 is unverified on hardware. Test from RAM first.

1. In desktop Chrome or Edge, build with at least one feature enabled. Follow **Test over USB · Run from RAM** below the download status.
2. Close HX Edit and Line 6 Updater. Connect only the Stomp and disconnect any other devices in update mode.
3. Click **Run from RAM** and pick your Stomp. When prompted, click **Continue** to select the update device (LPC, 1FC9:000C), then again for the RAM loader (1209:0001).
4. Wait for verification and startup. Power cycle to return to the installed firmware. Preset and setting changes made during the test are temporary.

If Windows hides the Stomp, hold PAGE ► while powering it on and retry from update mode. The screen may stay dark. Some Windows drivers block WebUSB. If eMMC initialization or reading fails, note the hexadecimal status. Keep the pedal connected and click **Retry verification**. Select the update device and RAM loader again when prompted. This reuses the same build and starts it only after verification succeeds.
For status `0x10b`, try **Retry at lower speed**. This optional, experimental loader waits for storage readiness at 400 kHz before switching to 6 MHz for reads. It changes only the temporary loader. It has not been tested on hardware.

**Run without verification** appears only if storage initialization fails. It requires confirmation for this session and the same connected loader. Use it only with original 3.80.0 installed. The build still relies on the installed firmware, so the Stomp may hang or stay dark until power cycled. A detected mismatch or sector read error stops the run. The RAM integrity checks remain active.

To rebuild the optional loader, run `make -C src/ramboot slow` with Arm GNU GCC 14.2 and then regenerate the page as described below. Changing any selection clears the RAM plan. Rebuild to test again. See [RAM notes](RAM_RUN.md).

## Build on Windows with Python

1. Extract the entire ZIP into a writable folder.
2. Install 64-bit Python 3.11 or 3.12 if needed. Run **Start-Builder.cmd**. The first run downloads NumPy and Zig from PyPI into a local virtual environment.
3. Keep the console open. In the browser, choose the features and select your original `HX_Stomp_v3.80.0_0x103966115.hxf` file from [Line 6](https://line6.com/software/readeula.html?rid=12906).
4. Build and save the result. The builder runs on your computer and never connects to the pedal. Close the console when finished.

For Linux and macOS, follow [START-HERE.txt](START-HERE.txt). Open the selector through the launcher or `python selector.py`. The upstream web page in `web/` and root `build.py` have their own defaults.

## Choose a setup

**Shelf v6** sends Low Q unchanged. It also sends a private integer parameter on the dedicated Global EQ model. That parameter selects the native low shelf (5) at Q ≤ 0.15 and the native peak (7) above 0.15 on both channels. The switch leaves the stock DSP calculation table alone. No Q value is reserved and no preset block is needed. The screen graph may still draw a bell.

This is experimental. The emulated queue and parameter routing checks cannot establish whether the pedal loads the private model and applies the additional parameter. Rebuild from stock and test from RAM first. Turn Low Q up to 0.20 and back down to trigger the switch.

To compare with the original shelf, use an empty preset and the physical Main Out. Disable both cuts and flatten the other bands. For A, bypass Global EQ and use the Low and High Shelf block at 200 Hz, −12 dB with high gain and level at 0 dB. For B, bypass the block and enable Global EQ with the same low frequency and gain, Low Q set to Shelf. Look for an approximately flat difference, then turn Low Q to 0.20 and check for a bell. For an offline check, run `python check_shelf.py your-build.hxf` with Unicorn installed.

**My v5 setup** enables the gain reduction meter, dB labels in lit segments, real block names and the experimental Global EQ shelf. Set Low Q to 0.15 or below for **Shelf** and above 0.15 for a peak. The graph may still show a bell. Set Mtr Size on a supported compressor to see the meter.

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

To regenerate the standalone page, install the selector dependencies and run `python make_browser.py ORIGINAL.hxf` followed by `python browser_page.py`. The first step generates a temporary module cache for stock and NAM layouts. Keep that file local. The second packages the source tools and assembled modules in `docs/index.html`. The firmware itself is never packaged. To run the optional browser comparison test, install Playwright with Chromium, set `HX_TEST_WEB=1` and `HX_STOMP_HXF` and run `python -m unittest test_browser_select`.

The launcher copies the upstream source into a temporary directory, then applies the files in [select-src](select-src). Run `python -m unittest test_selector` with the selector dependencies installed. Set `HX_STOMP_HXF` to a local stock file for the optional firmware checks.

Forked from [wisemandenny/hxtra](https://github.com/wisemandenny/hxtra). See [LICENSE](LICENSE) and [NOTICE](NOTICE). No affiliation with Line 6 or Yamaha Guitar Group.
