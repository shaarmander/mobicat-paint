import asyncio, os, sys, tempfile, subprocess, base64
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from artist import Studio
from camera import packets,overlay
from PIL import Image
from io import BytesIO

tool=dict(op='tool',name='sun',width=86,head='round',material='sable')
dip=dict(op='dip',color='b53528',second='f4c837',dose=2)
stroke=dict(op='stroke',points=[[150,340,0],[400,499,.85],[740,390,0]],ms=560)
first=[tool,dip,stroke,dict(op='note',text='Keep the center warm')]
second=[dict(op='wait',ms=1000),dict(op='wipe',amount=.3),dip,
        dict(stroke,technique='scumble',points=[[230,190,0],[320,601,.9],[600,510,0]])]

def native(d):
    with Studio(240) as s:
        s.apply(*first)
        image=s.observe().tobytes()
        saved=s.inspect()
        try:s.apply(dip,dict(tool,width=45))
        except ValueError:pass
        else:raise AssertionError('Rack mutation accepted')
        assert s.inspect()==saved
        s.save(d/'a.json')
        with Studio.load(d/'a.json') as b:
            assert image==b.observe().tobytes()
            assert s.apply(*second)==b.apply(*second)
            assert s.observe().tobytes()==b.observe().tobytes()
        seen=set()
        for im,t,h,f in packets(s,1):
            seen.add(int(h[1]))
            if h[2]>0:
                assert len(f)>0 and overlay(im.copy(),t,h,f).tobytes()!=im.tobytes()
        assert seen=={0,1,2} and im.tobytes()==s.observe().tobytes()
        print('Session continuation, rejection, measured brush and clean last frame passed')
        return image

async def client(d,image):
    spec=StdioServerParameters(command=sys.executable,args=[str(Path('artist_server.py').resolve())],
                               env=dict(os.environ,MOBICAT_STUDIO=str(d)))
    async with stdio_client(spec) as (read,write):
        async with ClientSession(read,write) as c:
            await c.initialize()
            print([x.name for x in (await c.list_tools()).tools])
            async def invoke(method,bad=False,**args):
                result=await c.call_tool(method,args)
                assert bool(result.isError)==bad,repr(result)[:380]
                return result.content[0]
            await invoke('new_canvas',size=240)
            await invoke('paint',actions=first)
            a=await invoke('observe')
            assert Image.open(BytesIO(base64.b64decode(a.data))).tobytes()==image
            await invoke('checkpoint',name='../escape',bad=True)
            await invoke('checkpoint',name='copy')
            await invoke('checkpoint',name='copy',bad=True)
            await invoke('paint',actions=second)
            b=await invoke('observe')
            await invoke('resume',name='copy',replace_current=True)
            await invoke('paint',actions=second)
            assert (await invoke('observe')).data==b.data
            await invoke('inspect_studio')
            await invoke('export_png',name='still')
            await invoke('timelapse',name='proof',speed=2)
            subprocess.run(['ffmpeg','-v','error','-xerror','-i',d/'proof.mp4','-f','null','-'],check=True)
            print('MCP round trip, replay, PNG and video passed')

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    asyncio.run(client(d,native(d)))
