"""Embed a local VP9 clip for both browser sources without file-origin canvas taint."""
from pathlib import Path
from base64 import b64encode
import sys,shutil

def pack(folder):
    dest=folder/'Live'
    dest.mkdir(exist_ok=True)
    for name in ['Live.html','OBS.html','README.md']:
        shutil.copyfile(Path(__file__).with_name(name),dest/name)
    shutil.copyfile(folder/'camera.js',dest/'camera.js')
    with (dest/'film.js').open('wb') as output,(folder/'Easel.webm').open('rb') as film:
        output.write(b"const decodeFilm=s=>Uint8Array.fromBase64?Uint8Array.fromBase64(s):Uint8Array.from(atob(s),c=>c.charCodeAt(0));\nconst filmURL=URL.createObjectURL(new Blob([\n")
        while chunk:=film.read(384*1024):
            output.write(b"decodeFilm('"+b64encode(chunk)+b"'),\n")
        output.write(b"],{type:'video/webm'}));\n")

if __name__=='__main__':pack(Path(sys.argv[1]))
