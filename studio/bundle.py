import os
import subprocess as sp
import sys
from pathlib import Path


def build(folder, out):
    root = Path(__file__).resolve().parent
    roots = [root / "node_modules"]
    roots.extend(Path(p) for p in os.getenv("NODE_PATH", "").split(os.pathsep) if p)
    mods = next(
        (p.resolve() for p in roots if (p / ".bin/esbuild").is_file() and (p / "three/LICENSE").is_file()),
        None,
    )
    if mods is None:
        raise FileNotFoundError("Install Three.js and esbuild with npm install --prefix studio")
    code = sp.check_output(
        [mods / ".bin/esbuild", root / "room.js", "--bundle", "--minify", "--legal-comments=inline"],
        text=True,
        env=dict(os.environ, NODE_PATH=str(mods)),
    )
    license = (mods / "three/LICENSE").read_text()
    html = (
        (root / "view.html")
        .read_text()
        .replace("BUNDLE_HERE", "/*\n" + license + "*/\n" + code.replace("</script", "<\\/script"))
    )
    raw = (folder / "replay.json").read_text()
    out.write_text(html.replace("DATA_HERE", raw.replace("</", "<\\/")))


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
