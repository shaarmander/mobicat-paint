"""Append a five-second stacked comparison to the silent video stream."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess as sp

def probe(p):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams',
                                      '-of','json',p]))['streams']

def build(reference,output):
    source = Path('Studio.mp4')
    if output.resolve() in [source.resolve(),reference.resolve(),Path('Amberlight-6K.jpg').resolve()]:
        raise ValueError("Choose a separate output")
    stream=probe(source)[0]
    if (stream['width'],stream['height'],stream['r_frame_rate'])!=(1080,1920,'24/1'):
        raise ValueError('Expected a vertical studio reel at 24 fps')
    frames=int(stream['nb_frames'])
    if frames+120>2160: raise ValueError('Comparison would exceed 90 seconds')
    font=Path(__file__).resolve().parents[2]/'session/Inter_700Bold.ttf'
    ff=['ffmpeg','-v','error','-nostdin','-y']
    with TemporaryDirectory() as d:
        root=Path(d)
        # Keep the studio bitstream intact. Use the original supplied pixels for the icon.
        sp.run(ff+['-i',source,'-map','0:v:0','-c:v','copy','-an',root/'film.mp4'],check=True)
        (root/'Inter.ttf').symlink_to(font)
        filters = ('[0:v]scale=824:824:force_original_aspect_ratio=decrease:flags=lanczos,'
                   'pad=824:824:(ow-iw)/2:(oh-ih)/2:black,setsar=1,format=gbrp[top];'
                   '[1:v]scale=824:824:force_original_aspect_ratio=decrease:flags=lanczos,'
                   'pad=824:824:(ow-iw)/2:(oh-ih)/2:black,setsar=1,format=gbrp[bottom];'
                   '[top]pad=1080:1920:128:112:color=0x111011[mat];'
                   '[mat][bottom]overlay=x=128:y=1018:format=rgb,'
                   'drawtext=fontfile=Inter.ttf:text=Simulated oil painting:fontsize=40:fontcolor=0xF8F1E6:x=(w-tw)/2:y=49,'
                   'drawtext=fontfile=Inter.ttf:text=Original icon:fontsize=40:fontcolor=0xF8F1E6:x=(w-tw)/2:y=960,'
                   'scale=1080:1920:out_color_matrix=bt709,format=yuv420p,'
                   'tpad=stop_mode=clone:stop=119,setpts=N/(24*TB)[card]')
        sp.run(ff+['-filter_complex_threads','2','-framerate','24','-i',Path('Amberlight-6K.jpg').resolve(),
                   '-framerate','24','-i',reference.resolve(),'-filter_complex',filters,
                   '-map','[card]','-frames:v','120','-an','-c:v','libx264','-threads','4',
                   '-profile:v','high','-level:v','4.0','-colorspace','bt709','-crf','13',
                   '-r','24','tail.mp4'],cwd=root,check=True)
        (root/'list.txt').write_text("file film.mp4\nfile tail.mp4\n")
        sp.run(ff+['-f','concat','-i',root/'list.txt','-c:v','copy','-an',
                   '-movflags','+faststart',output],check=True)
    streams=probe(output)
    assert len(streams)==1 and int(streams[0]['nb_frames'])==frames+120
    sp.run(ff+['-xerror','-threads','4','-i',output,'-f','null','-'],check=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('reference',type=Path)
    ap.add_argument('output',type=Path,nargs='?',default=Path('Comparison.mp4'))
    args=ap.parse_args()
    build(args.reference,args.output)
