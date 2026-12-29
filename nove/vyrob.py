"""Makes one finished episode and runs its gate. Exit code 1 = something is wrong, nothing may go to the stock.

python nove/vyrob.py ring-004-xyz --out out      video, text, cover, contact sheet (this is what the cloud runs)
python nove/vyrob.py ring-004-xyz --sim          only check the plan of the flights and the sound, no picture
python nove/vyrob.py --vsetky                    check the plans and texts of all episodes (seconds)

The flights are already in nove/epizody/<slug>.json (made on a PC by lopticka/plan.py), so every machine makes the same episode.
"""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE / "epizody"
sys.path.insert(0, str(HERE / "lopticka"))
import kontrola, kresli, noty, zvuk            # noqa: E402

FPS = kresli.FPS
TARGET = -15.0                                  # LUFS
run = zvuk.run


def load(slug):
    f = EP / f"{slug}.json"
    if not f.exists():
        sys.exit(f"no episode {f}")
    ep = json.loads(f.read_text(encoding="utf-8"))
    if ep["slug"] != slug:
        sys.exit(f"{f.name} says it is {ep['slug']}")
    return ep


# ------------------------------------------------------------------ picture
_scene = None


def _init(ep):
    global _scene
    import cv2
    cv2.setNumThreads(1)
    _scene = kresli.Scene(ep, kontrola.score(ep).notes)


def _frame(i):
    return _scene.frame(i / FPS).tobytes()


def picture(ep, out, procs):
    n = int(round(ep["plan"]["C"] * FPS))
    _init(ep); _frame(0)                        # compile once here, the workers then only load
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{kresli.W}x{kresli.H}", "-r", str(FPS), "-i", "-",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-maxrate", "16M", "-bufsize", "20M", "-g", str(FPS), "-pix_fmt", "yuv420p", "-threads", str(max(procs, 2)),
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)], stdin=subprocess.PIPE)
    with mp.Pool(procs, initializer=_init, initargs=(ep,)) as pool:
        for buf in pool.imap(_frame, range(n), chunksize=2):
            enc.stdin.write(buf)
    enc.stdin.close()
    if enc.wait():
        sys.exit("the encoder failed")
    return n


# ------------------------------------------------------------------ last checks on the finished file
def limits(f, n):
    """the shared limits of all channels (stricter than check.py); n = how many frames were drawn"""
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                                   "stream=codec_type,codec_name,r_frame_rate,sample_rate,channels,nb_read_packets,duration:format=bit_rate,duration",
                                   "-of", "json", str(f)], capture_output=True, text=True).stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video"); a = next(s for s in d["streams"] if s["codec_type"] == "audio")
    mbit = int(d["format"]["bit_rate"]) / 1e6; I, tp = zvuk.loudness(f)
    head = open(f, "rb").read(4096)
    rows = [("fps", v["r_frame_rate"], v["r_frame_rate"] == f"{FPS}/1", f"{FPS}/1"),
            ("every drawn frame is in the file", int(v["nb_read_packets"]), int(v["nb_read_packets"]) == n, f"{n}, else the loop jumps"),
            ("sound as long as the picture", round(float(a["duration"]), 3), abs(float(a["duration"]) - n / FPS) < 0.003, f"{n / FPS:.3f} s"),
            ("Mbit/s", round(mbit, 2), mbit <= 20, "<= 20"),
            ("audio", f"{a['codec_name']} {a['sample_rate']} {a['channels']}", (a["codec_name"], a["sample_rate"], a["channels"]) == ("aac", "48000", 2), "aac 48000 2"),
            ("LUFS", I, -16.0 <= I <= -14.0, "-16 to -14"), ("true peak dB", tp, tp <= -1.5, "<= -1.5"),
            ("faststart", b"moov" in head, b"moov" in head, "yes")]
    return rows


def text(ep):
    return ep["title"] + "\n\n" + ep["caption"].strip() + "\n" + ep["tags"] + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("slug", nargs="?"); ap.add_argument("--out", default="out")
    ap.add_argument("--procs", type=int, default=os.cpu_count() or 2); ap.add_argument("--sim", action="store_true"); ap.add_argument("--vsetky", action="store_true")
    a = ap.parse_args(); t0 = time.time()
    if a.vsetky or os.environ.get("GITHUB_REF_NAME") == "sklad":
        bad = kontrola.check_all(EP)
        if bad:
            sys.exit(f"{bad} problems in the episode files")
        if a.vsetky:
            return
    ep = load(a.slug); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); fails = []

    def row(name, val, good, want):
        print(("ok   " if good else "FAIL ") + f"{name}: {val}   (want {want})", flush=True)
        if not good:
            fails.append(name)

    # 1. the plan
    for r in kontrola.check(ep):
        row(*r)
    if fails:
        sys.exit("the plan is wrong: " + ", ".join(fails))
    # 2. the sound
    sc = kontrola.score(ep); wav = out / f"{a.slug}.wav"
    x, events = zvuk.mix(ep, sc)
    I, deep, share = zvuk.master(x, wav, TARGET)
    print(f"sound: {I} LUFS, limiter at most {deep:.1f} dB, {share * 100:.1f} % of the loud time, {time.time() - t0:.0f} s", flush=True)
    # 3. the picture
    mp4 = out / f"{a.slug}.mp4"; src = mp4
    if a.sim:
        src = out / f"{a.slug}.m4a"
        run("ffmpeg", "-v", "error", "-y", "-i", wav, "-c:a", "aac", "-b:a", "192k", src)
    else:
        t1 = time.time(); pic = out / f"{a.slug}-obraz.mp4"
        n = picture(ep, pic, a.procs)
        print(f"picture: {n} frames in {time.time() - t1:.0f} s with {a.procs} workers", flush=True)
        # no -shortest here: picture and sound are equally long, and with it older ffmpeg versions drop the last frames of the loop
        run("ffmpeg", "-v", "error", "-y", "-i", pic, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", mp4)
        pic.unlink()
    # 4. is the tune really in the finished file?
    share, miss = zvuk.heard(src, events, ep["plan"]["C"])
    row("notes of the tune found by ear", f"{share * 100:.0f} %", share >= 0.80, ">= 80 %, missed (s, note, heard): " + str(miss[:5]))
    wav.unlink()
    if not a.sim:
        (out / f"{a.slug}.txt").write_text(text(ep), encoding="utf-8", newline="\n")
        run("ffmpeg", "-v", "error", "-y", "-ss", str(ep.get("cover", 0)), "-i", mp4, "-frames:v", "1", "-update", "1", "-vf", "scale=out_color_matrix=bt601:out_range=pc",
            "-q:v", "2", out / f"{a.slug}.jpg")
        run("ffmpeg", "-v", "error", "-y", "-i", mp4, "-frames:v", "1", "-update", "1",
            "-vf", f"fps={32 / ep['plan']['C']:.6f},scale=240:-2:out_color_matrix=bt601:out_range=pc,tile=8x4:padding=4", "-q:v", "3", out / f"{a.slug}-prehlad.jpg")
        (out / f"{a.slug}-stopa.txt").write_text(kontrola.fingerprint(ep) + "\n", encoding="utf-8", newline="\n")
        for r in limits(mp4, n):
            row(*r)
        # 5. the gate of the format
        r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "lopticka" / "check.py"), str(mp4), "--kind", "trance", "--min", "24", "--max", "34",
                            "--loop", "4", "--still", "0.3"])
        if r.returncode:
            fails.append("check.py")
    print(f"{a.slug}: {'FAIL ' + ', '.join(fails) if fails else 'PASS'} in {time.time() - t0:.0f} s, stopa {kontrola.fingerprint(ep)}", flush=True)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
