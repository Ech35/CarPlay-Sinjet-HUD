"""Rebuild R3's worker, diagnostics and local page over pinned public R2c.
Local inputs only; never opens a Bluetooth/CAN connection or downloads firmware.
"""
from pathlib import Path
import argparse,os,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent
def run(*args):subprocess.run(list(map(str,args)),cwd=HERE,check=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--zig');p.add_argument('--sqfstar');p.add_argument('--test',action='store_true');a=p.parse_args()
    zig=a.zig or os.environ.get('ZIG') or shutil.which('zig')
    if not zig:raise SystemExit('Provide Zig 0.13.0 with --zig or ZIG')
    zig=str(Path(zig).resolve())
    if a.sqfstar:os.environ['SQFSTAR']=str(Path(a.sqfstar).resolve())
    flags=['cc','-target','arm-linux-musleabihf','-mcpu=cortex_a7-neon','-marm','-Oz','-fno-lto','-static','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-s']
    run(zig,*flags,'-o','u6hud_ble','u6hud_ble.c','core_adapter.c','core/vendor/rgd/rgd_tlv.c')
    run(zig,*flags,'-o','u6diag.cgi','u6diag.c')
    run(sys.executable,'prepare_ui.py');run(sys.executable,'pack.py')
    if a.test:
        native=['cc','-shared','-O2']
        if os.name=='nt':native+=['-target','x86_64-windows-gnu']
        else:native+=['-fPIC']
        run(zig,*native,'-o','adapter-test.dll','core_adapter.c','core/vendor/rgd/rgd_tlv.c')
        for test in ['test_core.py','test_text.py','test_bottom.py']:run(sys.executable,test)
if __name__=='__main__':main()
