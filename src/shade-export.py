"""Writes the still scenery to a folder for shade.py. Needs Playwright and Chrome.

Usage: python3 src/shade-export.py <folder>
"""
import subprocess,base64,json,os,sys
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
b=open(R+'build.cjs').read().replace("path.join(__dirname, 'index.html')","'/tmp/dump.html'")
open(R+'bp.cjs','w').write(b);s=open(R+'src/scene.js').read()
try:
    open(R+'src/scene.js','w').write(s+'\nwindow.__s=scene;window.__stills=stills\n');subprocess.run(['node','bp.cjs'],cwd=R,check=True)
finally: open(R+'src/scene.js','w').write(s);os.remove(R+'bp.cjs')
hook="""(()=>{let q=[],now=1000;window.requestAnimationFrame=f=>{q.push(f);return q.length};
window.step=(n,ms=70)=>{for(let i=0;i<n;i++){now+=ms;const a=q;q=[];a.forEach(f=>f(now))}}})()"""
with sync_playwright() as p:
    br=p.chromium.launch(channel='chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox'])
    pg=br.new_page(viewport={'width':320,'height':180});pg.add_init_script(hook);pg.set_default_timeout(300000);pg.on('pageerror',lambda e:print('ERR',e))
    pg.goto('file:///tmp/dump.html#best');pg.wait_for_timeout(2500)
    meta=pg.evaluate("""()=>{const b64=a=>{const u=new Uint8Array(a.buffer,a.byteOffset,a.byteLength);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode(...u.subarray(i,i+32768));return btoa(s)};
     window.__b=b64;const snap=()=>__stills.map(o=>{o.updateWorldMatrix(true,false);return b64(new Float32Array(o.isInstancedMesh?o.instanceMatrix.array:o.matrixWorld.elements))+(o.geometry.attributes.position.version)});const A=snap();step(9,400);const B=snap();step(5,900);const D=snap();return __stills.map((o,i)=>{const g=o.geometry;return {i,name:o.name,moves:A[i]!==B[i]||A[i]!==D[i],inst:o.isInstancedMesh?o.count:0,verts:g.attributes.position.count,tris:(g.index?g.index.count:g.attributes.position.count)/3,wash:o.material.userData.wash||0,ground:!!o.material.customProgramCacheKey().startsWith('atoll'),cast:o.castShadow,solid:!o.material.transparent}})}""")
    json.dump(meta,open(OUT+'/meta.json','w'))
    for m in meta:
        d=pg.evaluate("""i=>{const o=__stills[i],g=o.geometry;o.updateWorldMatrix(true,false);const n=g.attributes.position.count;return [__b(new Float32Array(g.attributes.position.array)),__b(new Uint32Array(g.index?g.index.array:Array.from({length:n},(_,k)=>k))),__b(new Float32Array(o.isInstancedMesh?o.instanceMatrix.array:o.matrixWorld.elements))]}""",m['i'])
        for k,x in zip('pim',d):open(f"{OUT}/{m['i']}.{k}",'wb').write(base64.b64decode(x))
    br.close()
