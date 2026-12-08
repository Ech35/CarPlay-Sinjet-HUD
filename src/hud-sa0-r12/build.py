"""Rebuild the released SA0 R12 from the pinned public R7 package.

Stage 1 reconstructs R11 byte-for-byte; stage 2 retains its controller and adds
only the R12 cruise-text wrapper. Firmware inputs remain external to Git.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,os,shutil,subprocess,sys
from common import ROOT,R7_SHA256,R11_SHA256,R12_SHA256,zig_path
import stage_r11,stage_r12

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'inputs/sa0-r7.pak',help='Exact public SA0 231002 R7 PAK')
    p.add_argument('--zig',help='Path to Zig 0.13.0; otherwise ZIG/PATH')
    p.add_argument('--output',type=Path,help='Optional extra copy of the final R12 PAK')
    p.add_argument('--verify',action='store_true',help='Also run the native CPU/layout checks')
    args=p.parse_args()
    if args.zig:os.environ['ZIG']=args.zig
    zig_path()
    if not args.input.is_file():p.error('Missing R7 input. See docs/build.md; the script never downloads firmware.')
    if sha256(args.input.read_bytes()).hexdigest()!=R7_SHA256:p.error('R7 input hash mismatch. Do not bypass the input pin.')
    stage_r11.SOURCE=args.input.resolve()
    r11=stage_r11.build()
    assert r11['sha256']==R11_SHA256,'Rebuilt R11 differs; stop before applying fixed-address R12.'
    r12=stage_r12.build()
    assert r12['sha256']==R12_SHA256,'R12 differs from the published firmware.'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(stage_r12.TARGET,args.output)
    out=ROOT/'dist/sa0-r12'
    (out/'SHA256SUMS.txt').write_text(R12_SHA256+'  '+stage_r12.TARGET.name+'\n',encoding='utf-8')
    report={'input':'SA0 231002 R7','input_sha256':R7_SHA256,'compiler':'Zig 0.13.0',
            'r11_byte_exact':True,'r11_sha256':R11_SHA256,'r12_byte_exact':True,'r12_sha256':R12_SHA256,
            'r12_version':20231010,'physical_hud_or_vehicle_accessed':False}
    (out/'reproducibility.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if args.verify:subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('verify.py'))],check=True)
    print('R12 output: '+str(stage_r12.TARGET))

if __name__=='__main__':main()
