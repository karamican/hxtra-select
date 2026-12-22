#!/usr/bin/env python3
"""HXtra Select. All modifications default off, including NAM and startup art.
Use selector.py or explicitly set HX_* variables. Input must be stock HX Stomp 3.80.0.
Usage: python build.py ORIGINAL.hxf -o RESULT.hxf
"""
import hashlib
import os
import subprocess
import sys

STOCK_MD5 = {
    "a2cd8f4ae56f49415380270ebc484bf1": "HX_Stomp",       # HX_Stomp_v3.80.0_0x103966115.hxf
}
# The kernel and the patch_amp.py steps (tests/test_web_build.py keeps web/firmware-worker.js's copies
# equal). Each step reads the previous one's output: patch_amp.py CMD IN OUT ARGS...
#
# NAM A2 Lite with ten knobs and a tone stack in Amp > NAM, on Xenomorph Fuzz Mono's preset ID 555 (that
# stock model is removed), the knobs type for type on its own so HX Edit keeps NAM blocks and their
# values, in live order: Input, Treble, Output | Polarity, Bass, Mid | Model, Mid Freq, Q | High Cut.
# Tone stack (the kernel's --mid-sweep): Bass a 150 Hz shelf, Mid a peak at Mid Freq (150..3000 Hz)
# with Q 0.7/1.4/2.8, Treble a 2.5 kHz peak, High Cut a low-pass (10.0 off); +-12 dB, flat at 5.0.
# Presets saved with an earlier NAM build (IDs 147/148, or 461) don't open as NAM in this one.
KERNEL = {"HX_Stomp": ["tools/sharc/nam_multi.py", "--mid-sweep"]}
NAM_EQ = [
    ["remove-model", "--preset-id", "555"],
    ["add-fx-model", "--knobs", "eq", "--name", "HD2_DistNAMLite", "--display-name", "NAM A2 Lite",
     "--category", "distortion", "--folder", "NAM", "--preset-id", "555", "--dsp-cost", "2275",
     "--sdram-words", "0x5000", "--dm-words", "0x303", "--pm-words", "0x147"],
    ["move-folder", "--name", "NAM", "--from", "2", "--to", "12"],
    ["ir-title", "--fx-preset-id", "555", "--knob", "6"],
]
# model-int: NAM's Model as a whole number.
STEPS = {"HX_Stomp": NAM_EQ + [["model-int"]]}
# The largest Entry 3 an HX Stomp is known to load amps from; at 0xf3888 it drops every amp and preamp [verified on unit]
E3_MAX = 0xf10f0
HERE = os.path.dirname(os.path.abspath(__file__))


def kernel(unit, slots=3):
    """KERNEL[unit] for `slots` NAM slots (1..3)."""
    return KERNEL[unit] + ([] if slots == 3 else ["--slots", str(slots)])


def run(*args):
    print("$ " + " ".join(args[1:] if args[0] == sys.executable else args), flush=True)
    r = subprocess.run(list(args), cwd=HERE, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr)
        sys.exit(f"build.py: step failed ({args[1]})")
    return r.stdout


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    stock = os.path.abspath(argv[0])
    md5 = hashlib.md5(open(stock, "rb").read()).hexdigest()
    if md5 not in STOCK_MD5:
        sys.exit(f"{stock}: MD5 {md5}, not the stock HX Stomp 3.80.0 firmware (HX_Stomp_v3.80.0_0x103966115.hxf). "
                 "HXtra is for the HX Stomp only.")
    unit = STOCK_MD5[md5]
    print(f"stock firmware: {unit.replace('_', ' ')} 3.80.0")
    splash = os.path.abspath(argv[argv.index("--splash") + 1]) if "--splash" in argv else None
    splash_text = argv[argv.index("--splash-text") + 1] if "--splash-text" in argv else None
    splash_fit = argv[argv.index("--splash-fit") + 1] if "--splash-fit" in argv else "fill"
    if splash:
        os.environ.update(HX_SPLASH=splash, HX_SPLASH_FIT=splash_fit)
    if splash_text:
        os.environ["HX_SPLASH_TEXT"] = splash_text
    glyphs = [argv[i + 1].split("=", 1) for i, a in enumerate(argv) if a == "--splash-glyph"]
    if any(len(g) != 2 for g in glyphs):
        sys.exit("build.py: --splash-glyph takes EMOJI=picture")
    if glyphs:
        os.environ["HX_SPLASH_GLYPHS"] = ",".join(f"{e}={os.path.abspath(path)}" for e, path in glyphs)
    out = os.path.abspath(argv[argv.index("-o") + 1]) if "-o" in argv else \
        os.path.join(HERE, "build", f"{unit}_v3.80.0_HXtra.hxf")
    build = os.getenv("HX_WORK") or os.path.join(HERE, "build")
    os.makedirs(build, exist_ok=True)
    asm = os.path.join(build, "nam_lite.asm")
    image = os.path.join(build, "nam_lite.l6ia")
    titled = os.path.join(build, "nam_lite_title.l6ia")
    py = sys.executable

    sys.path.insert(0, os.path.join(HERE, "tools"))
    import block3
    slots = block3.slots()
    print(f"NAM slots: {slots}")
    import features, shutil
    if os.environ.get('HX_NUMBERS') and not os.environ.get('HX_GR'):
        sys.exit('Meter numbers require the GR meter.')
    if not slots and not features.enabled(features.load()):
        if os.path.exists(out): sys.exit('Output exists')
        shutil.copyfile(stock,out)
        print('No modifications selected. Exact stock copy.')
        return
    if slots:
        run(py, *kernel(unit, slots), "-o", asm, *([] if "--no-check" in argv else ["--check"]))
    src = stock
    for k, step in enumerate(STEPS[unit] if slots else []):
        dst = os.path.join(build, f"nam_lite_{k}.l6ia")
        run(py, "tools/patch_amp.py", step[0], src, dst, *step[1:])
        if src != stock:
            os.remove(src)
        src = dst
    base = src
    run(py, "tools/patch_menu.py", base, titled, "--cwd", os.getcwd())
    if base == stock:
        base = os.path.join(build, "nam_lite_menu.l6ia")
    os.replace(titled, base)
    if slots:
        run(py, "tools/patch_amp.py", "patch", base, image, "--asm", asm)
    else:
        os.replace(base, image)
    if os.environ.get("HX_CLICK"):
        run(py, "tools/patch_click.py", image, titled)
        os.replace(titled, image)
    if os.environ.get("HX_FX_GATE"):
        run(py, "tools/patch_gate.py", image, titled)
        os.replace(titled, image)
    if os.environ.get("HX_GATE_SC"):
        run(py, "tools/patch_sidechain.py", image, titled)
        os.replace(titled, image)
    if os.environ.get("HX_USB_MONITOR"):
        run(py, "tools/patch_usbmon.py", image, titled)
        os.replace(titled, image)
    if os.environ.get("HX_GR"):
        # last: every step that adds a model rebuilds the Entry 3 and 4 tails the knobs live in
        run(py, "tools/patch_comp.py", image, titled)
        os.replace(titled, image)
    if os.environ.get('HX_SHELF'):
        run(py, 'tools/global_shelf.py', image, titled)
        os.replace(titled,image)
    report = run(py, "tools/l6ia_verify.py", image, "--e3-max", hex(E3_MAX))
    if "ALL OK" not in report:
        sys.exit("build.py: the image failed its check")
    run(py, "tools/hxf.py", "pack", image, out, "--donor", stock)
    if slots:
        os.remove(base)
    print(f"\nDone: {out}\nInstall it with Line 6 Updater (Choose File); see README.md first.")


if __name__ == "__main__":
    main()
