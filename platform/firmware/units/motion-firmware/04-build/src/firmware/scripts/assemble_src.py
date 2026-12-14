# FW-MOT (MCORE-52): point each PlatformIO env at its source tree without touching the vendored upstream copy.
#   pico          -> ../vendor/MotionControllerRP/src (verbatim upstream)
#   other envs    -> .pio/gen/src = upstream src + patches/*.patch (in name order) + links to mcore/, native_support/
# The generated tree is rebuilt only when the vendor tree or a patch changes (stamp = sha256 of the inputs).
# Warnings are promoted to errors for MCore code only (upstream keeps its own 23 -Wvolatile warnings).
import hashlib
import os
import shutil
import subprocess

Import("env")  # noqa: F821  (SCons)

PROJECT = env.subst("$PROJECT_DIR")  # noqa: F821
VENDOR_SRC = os.path.normpath(os.path.join(PROJECT, "..", "vendor", "MotionControllerRP", "src"))
PATCH_DIR = os.path.join(PROJECT, "patches")
GEN_ROOT = os.path.join(PROJECT, ".pio", "gen")
GEN_SRC = os.path.join(GEN_ROOT, "src")
LINKS = ("mcore", "native_support")


def _inputs_digest() -> str:
    h = hashlib.sha256()
    for base in (VENDOR_SRC, PATCH_DIR):
        for root, dirs, files in os.walk(base):
            dirs.sort()
            for name in sorted(files):
                path = os.path.join(root, name)
                h.update(os.path.relpath(path, PROJECT).encode())
                with open(path, "rb") as f:
                    h.update(f.read())
    return h.hexdigest()


def _assemble() -> None:
    digest = _inputs_digest()
    stamp = os.path.join(GEN_ROOT, "stamp")
    if os.path.exists(stamp) and open(stamp).read() == digest and os.path.isdir(GEN_SRC):
        return
    if os.path.exists(GEN_SRC):
        shutil.rmtree(GEN_SRC)
    shutil.copytree(VENDOR_SRC, GEN_SRC)
    for patch in sorted(p for p in os.listdir(PATCH_DIR) if p.endswith(".patch")):
        with open(os.path.join(PATCH_DIR, patch), "rb") as f:
            res = subprocess.run(["patch", "-p1", "--batch", "--forward", "-d", GEN_SRC], stdin=f,
                                 capture_output=True)
        if res.returncode != 0:
            raise SystemExit(f"assemble_src: {patch} does not apply:\n{res.stdout.decode()}{res.stderr.decode()}")
        print(f"assemble_src: applied {patch}")
    for name in LINKS:
        os.symlink(os.path.join(PROJECT, name), os.path.join(GEN_SRC, name))
    with open(stamp, "w") as f:
        f.write(digest)


if env["PIOENV"] != "native":  # noqa: F821
    # upstream build flag `-include include/usb_strings.h`, with the vendored path (sets the USB product strings)
    usb_strings = os.path.normpath(os.path.join(VENDOR_SRC, "..", "include", "usb_strings.h"))
    env.Append(CCFLAGS=["-include", usb_strings])  # noqa: F821

if env["PIOENV"] == "pico":  # noqa: F821
    env.Replace(PROJECT_SRC_DIR=VENDOR_SRC)  # noqa: F821
else:
    os.makedirs(GEN_ROOT, exist_ok=True)
    _assemble()
    env.Replace(PROJECT_SRC_DIR=GEN_SRC)  # noqa: F821

    def _strict_mcore(env, node):  # noqa: ANN001
        # upstream headers included by MCore code keep their own warnings (-Wreorder in frequency_counter.h,
        # -Wvolatile in ringbuffer.h) as warnings; everything else in mcore/ must be warning-free
        strict = ["-Wall", "-Wextra", "-Werror", "-Wno-error=reorder"]
        if env["PIOENV"] != "native":  # host clang has no -Wvolatile
            strict.append("-Wno-error=volatile")
        return env.Object(node, CCFLAGS=env["CCFLAGS"] + strict)

    env.AddBuildMiddleware(_strict_mcore, "*/mcore/*")  # noqa: F821

    # build id shown by M58: CI passes the commit SHA in FW_MOT_BUILD, local builds use `git describe`
    build_id = os.environ.get("FW_MOT_BUILD", "")[:12]
    if not build_id:
        res = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=PROJECT, capture_output=True, text=True)
        build_id = res.stdout.strip() or "local"
    env.Append(CPPDEFINES=[("MCORE_BUILD_ID", env.StringifyMacro(build_id))])  # noqa: F821
