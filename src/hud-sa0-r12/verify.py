"""Run public R12 native checks without a HUD, Bluetooth, or a vehicle.

Checks execute the packaged Thumb instructions. Peripheral/GUI boundaries are
simulated. Font ink uses FreeType and is not a complete optical HUD rendering.
"""
from pathlib import Path
from hashlib import sha256
import subprocess,sys
from common import R12_SHA256
import stage_r12

def main():
    if not stage_r12.TARGET.is_file():raise SystemExit('Build first: python src/hud-sa0-r12/build.py --zig /path/to/zig')
    assert sha256(stage_r12.TARGET.read_bytes()).hexdigest()==R12_SHA256
    tests=Path(__file__).resolve().parent/'tests'
    for script in ('verify_controller.py','verify_layout.py'):
        subprocess.run([sys.executable,'-B',str(tests/script)],check=True)

if __name__=='__main__':main()
