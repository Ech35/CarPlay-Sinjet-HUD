"""Shared portable build settings. Inputs/output paths never use an author's PC.

Set ZIG or pass --zig to build.py. The exact compiler version and input hashes
are pinned because this is a binary patch at known Thumb addresses.
"""
from pathlib import Path
import os,shutil,subprocess

ROOT=Path(__file__).resolve().parents[2]
R7_SHA256='bb519e85707aa52cdfd3eb5846359b348f06031f406d1e08bcbb037be62649e9'
R11_SHA256='e5230506bb3464427dd6b5de51a0d2d3614a41815a15e089e8c732019689e008'
R12_SHA256='d35a9f9c27a7af3118286dab0a78883f1b705aa27c5d0390a15a86d2658de9f6'

def zig_path():
    value=os.environ.get('ZIG') or shutil.which('zig')
    if not value:raise RuntimeError('Zig 0.13.0 is required. Pass --zig or set ZIG.')
    version=subprocess.check_output([str(value),'version'],text=True).strip()
    if version!='0.13.0':raise RuntimeError('Expected Zig 0.13.0; found '+version)
    return Path(value)
