#!/usr/bin/env python3
"""Regenerates the README screenshots from the real output of LinuxMole.

    python3 tools/shots.py DIR      (DIR: what tools/demo.sh wrote)

Needs Google Chrome and the packages of LinuxMole. All the data is made up.
"""
import asyncio, html, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CW, CH = 9, 19  # cell size in px
THEMES = {"dark": ("#14121f", "#e5e7eb", "#3f4657")}
SGR = re.compile(r"\x1b\[([\d;:]*)m|\x1b\][^\a\x1b]*(?:\a|\x1b\\)|\x1b\[[\d;?]*[A-Za-z]")
BASIC = ["#1f2330", "#f87171", "#4ade80", "#fbbf24", "#60a5fa", "#a78bfa", "#22d3ee", "#e5e7eb"]


def spans(text):
    """ANSI text -> HTML, with every non-ASCII character pinned to its cell."""
    fg = bg = None
    bold = dim = False
    out = []
    pos = 0

    def put(s):
        if not s:
            return
        css = "".join([f"color:{fg};" if fg else "", f"background:{bg};" if bg else "",
                       "font-weight:700;" if bold else "", "opacity:.62;" if dim else ""])
        body = "".join(html.escape(c) if ord(c) < 127 or c == "\n" else f"<i>{c}</i>" for c in s)
        out.append(f'<span style="{css}">{body}</span>' if css else body)

    for m in SGR.finditer(text):
        put(text[pos:m.start()])
        pos = m.end()
        if m.group(1) is None:
            continue
        p = [int(x or 0) for x in re.split("[;:]", m.group(1))]
        i = 0
        while i < len(p):
            c = p[i]
            if c == 0:
                fg = bg = None
                bold = dim = False
            elif c == 1:
                bold = True
            elif c == 2:
                dim = True
            elif c in (38, 48) and p[i + 1:i + 2] == [2]:
                color = "#%02x%02x%02x" % tuple(p[i + 2:i + 5])
                if c == 38:
                    fg = color
                else:
                    bg = color
                i += 4
            elif 30 <= c <= 37:
                fg = BASIC[c - 30]
            i += 1
    put(text[pos:])
    return "".join(out)


def page(text, theme, title):
    back, ink, edge = THEMES[theme]
    lines = text.split("\n")
    cols = max(len(SGR.sub("", l)) for l in lines)
    w, h = cols * CW + 36, len(lines) * CH + 36 + 34
    return f"""<!doctype html><meta charset=utf-8><style>
*{{margin:0;box-sizing:border-box}} body{{background:transparent;width:{w}px;height:{h}px}}
.win{{width:{w}px;height:{h}px;background:{back};border:1px solid {edge};border-radius:12px;overflow:hidden}}
.bar{{height:34px;display:flex;align-items:center;gap:8px;padding:0 14px;font:12px -apple-system,Helvetica;color:{edge}}}
.bar b{{width:12px;height:12px;border-radius:50%}} .bar span{{flex:1;text-align:center;margin-right:52px;color:{ink};opacity:.55}}
pre{{padding:8px 18px;font:15px/{CH}px Menlo;color:{ink};white-space:pre}} pre,pre *{{letter-spacing:0}}
pre{{font-size:{CW / 0.60205:.4f}px}} i{{display:inline-block;width:{CW}px;height:{CH}px;vertical-align:top;font-style:normal;overflow:visible;white-space:nowrap}}
</style><div class=win><div class=bar><b style="background:#ff5f57"></b><b style="background:#febc2e"></b><b style="background:#28c840"></b><span>{title}</span></div><pre>{spans(text)}</pre></div>""", w, h


SPINNER = re.compile("[\u2801-\u28ff]")  # one line per frame when the output is not a terminal


def snap(doc, w, h, dst, scale=2):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "p.html"
        f.write_text(doc)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/c",
                        "--default-background-color=00000000", f"--force-device-scale-factor={scale}",
                        f"--window-size={w},{h}", f"--screenshot={dst}", f.as_uri()],
                       check=True, capture_output=True, timeout=60)


def shoot(src, dst, theme, title):
    lines = [x for x in Path(src).read_text().split("\n") if not SPINNER.search(x)]
    snap(*page("\n".join(lines).strip("\n"), theme, title), dst)


def tui():
    """The disk browser over a made-up folder. Textual draws its own window."""
    sys.path.insert(0, str(ROOT))
    import linuxmole.commands.analyze as analyze
    sizes = {"docker": 41.8, "postgresql": 23.4, "backups [old]": 12.1, "cache": 3.7, "log": 2.9, "snapd": 1.6, "apt": .8, "mail": .1}
    with tempfile.TemporaryDirectory() as tmp:
        for name in sizes:
            (Path(tmp) / name).mkdir()
        analyze.du_bytes = lambda p: int(sizes[Path(p).name] * 1024 ** 3)

        async def go():
            app = analyze.NcduApp(tmp)
            async with app.run_test(size=(94, 18)) as pilot:
                app.query_one("#header").current_path = "/var/lib"
                await pilot.press("down", "down")
                await pilot.pause()
                return app.export_screenshot(title="lm analyze /var/lib --tui")
        svg = asyncio.run(go())
    w, h = (round(float(x)) for x in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    snap(f"<!doctype html><meta charset=utf-8><style>html,body{{margin:0;background:transparent}}svg{{display:block}}</style>{svg}", w, h, OUT / "analyze.png")


def main():
    """shots.py DIR: the folder that tools/demo.sh wrote."""
    OUT.mkdir(exist_ok=True)
    titles = {"menu": "lm", "status": "lm status system", "docker": "lm status docker",
              "clean": "lm clean docker --dry-run", "purge": "lm purge --dry-run"}
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda n: shoot(Path(sys.argv[1]) / f"{n}.ans", OUT / f"{n}.png", "dark", titles[n]), titles))
    tui()


if __name__ == "__main__":
    main()
