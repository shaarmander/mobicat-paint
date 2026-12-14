"""Local browser front end. The native process owns the painting."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from subprocess import Popen, PIPE
import os, webbrowser, sys

os.chdir(Path(__file__).parent)
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8219
host = f'127.0.0.1:{port}'
size = 900
class Desk:
    def __init__(self):
        self.process = None
        self.recipe = ''
    def close(self):
        if self.process:
            self.process.kill()
            self.process.wait()
            self.process = None
    def paint(self, recipe):
        if not self.process or not recipe.startswith(self.recipe):
            self.close()
            self.process = Popen(['./mobicat-paint',str(size),os.devnull,'pipe'],stdin=PIPE,stdout=PIPE)
            self.recipe = ''
        pipe = self.process
        pipe.stdin.write((recipe[len(self.recipe):]+'snapshot\n').encode())
        pipe.stdin.flush()
        data = pipe.stdout.read(3*size*size)
        if len(data)!=3*size*size:
            raise ValueError()
        self.recipe = recipe
        return data

desk = Desk()
class Handler(BaseHTTPRequestHandler):
    def send(self, data, mime):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers['Host']!=host or self.path not in ('/','/cat','/sample','/paper'):
            return self.send_error(404)
        if self.path=='/':
            return self.send(Path('desk.html').read_bytes(),'text/html; charset=utf-8')
        path = 'Paper.paint' if self.path=='/paper' else 'Drowsy.paint' if self.path=='/cat' else 'Swatches.paint'
        self.send(Path(path).read_bytes(),'text/plain')
    def do_POST(self):
        if (self.path!='/paint' or self.headers['Host']!=host or
            self.headers.get('Origin')!='http://'+host or self.headers.get('X-Mobicat-Paint')!='1'):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length',0))
            if not 0<=n<=1000000:
                return self.send_error(413)
            recipe = self.rfile.read(n).decode('ascii')
            if 'snapshot' in recipe or any(len(row)>60000 for row in recipe.splitlines()):
                raise ValueError()
            self.send(desk.paint(recipe),'application/octet-stream')
        except (OSError,ValueError):
            desk.close()
            self.send_error(400)
with HTTPServer(('127.0.0.1',port),Handler) as server:
    print('Open http://'+host+' in a local browser. Ctrl+C stops the studio.',flush=True)
    if '--open' in sys.argv:
        webbrowser.open('http://'+host)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        desk.close()
