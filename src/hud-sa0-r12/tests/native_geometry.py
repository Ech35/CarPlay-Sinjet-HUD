"""最终 SA0 PAK 的路线、消息、车道及主题原生分支回归。

GUI/分配/文本整形是观察边界；真实距离解析、颜色栅格化和隐藏定时执行。
车道/主题用同一输入比较 R3/R4 原始处理器状态，避免把模拟绘图冒充实屏。
"""
import struct
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS

BASE, CFG, NAV, GFX, PAGE = 0x08020200, 0x2000A00C, 0x2002C700, 0x2002DD38, 0x2002C668
INPUT, PIXELS, STOP, SP = 0x20031000, 0x20032000, 0x080FF000, 0x2003E000
REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)


class Native:
    def __init__(self, rom, ram, boot_config):
        self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        u = self.u
        u.mem_map(0x08020000, 0xE0000)
        u.mem_write(BASE, rom)
        u.mem_map(0x20000000, 0x40000)
        u.mem_write(0x20000000, ram)
        u.mem_write(CFG, boot_config)
        self.calls, self.shaped = [], []
        self.now, self.heap = 1000, 0x20036000
        assert self.word(CFG + 0x70) == self.word(CFG + 0x74) == 1
        self.put(CFG + 12, 0)
        u.mem_write(PAGE + 0x18, b"\7\7")
        self.put(NAV + 8, 0)
        self.put(NAV + 12, 0)
        targets = (0x080BC27C, 0x08022C4C, 0x08056A90, 0x0809F5E0, 0x080A3F20,
                   0x080A3E2C, 0x080A3218, 0x080A367C, 0x080A3588, 0x080A3090,
                   0x080A3A7C, 0x0809CF20, 0x08056AB0, 0x080B8540, 0x080A3D60,
                   0x0808BF98, 0x080A3154, 0x0808BE30)
        for target in targets:
            u.hook_add(UC_HOOK_CODE, self.stub, begin=target, end=target)

    def put(self, address, value):
        self.u.mem_write(address, struct.pack("<I", value))

    def word(self, address):
        return int.from_bytes(self.u.mem_read(address, 4), "little")

    def text(self, address):
        return bytes(self.u.mem_read(address, 256)).split(b"\0", 1)[0]

    def stub(self, u, pc, size, _):
        args = [u.reg_read(r) for r in REGS]
        self.calls.append((pc, args, self.word(u.reg_read(UC_ARM_REG_SP))))
        result = 0
        if pc == 0x080BC27C:
            result = self.now
        elif pc == 0x080A3F20:
            result = 0x20018000
        elif pc == 0x0809CF20:
            result = self.heap
            self.heap += args[0] + 16
        elif pc == 0x08056AB0:
            assert self.text(args[2]) == b"%s:%s"
            body = self.word(u.reg_read(UC_ARM_REG_SP))
            value = self.text(args[3]) + b":" + self.text(body)
            u.mem_write(args[0], value + b"\0")
            result = len(value)
        elif pc == 0x0808BF98:
            self.shaped.append(self.text(args[0]).decode())
            self.put(GFX + 0x2B0, 1)
        u.reg_write(UC_ARM_REG_R0, result)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    def call(self, entry, args=(), fifth=0):
        self.u.reg_write(UC_ARM_REG_SP, SP)
        self.u.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.put(SP, fifth)
        for reg, value in zip(REGS, args):
            self.u.reg_write(reg, value)
        self.u.emu_start(entry | 1, STOP, count=100000)
        assert self.u.reg_read(UC_ARM_REG_PC) == STOP

    def page(self):
        return bytes(self.u.mem_read(PAGE + 0x18, 2))

