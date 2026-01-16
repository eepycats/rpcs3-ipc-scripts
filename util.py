import keystone
def _asm(code : str) -> bytes:
    ks = keystone.Ks(keystone.KS_ARCH_PPC, keystone.KS_MODE_PPC32 + keystone.KS_MODE_BIG_ENDIAN)
    return bytes(ks.asm(code)[0])

def make_u32load(register : int, address : int) -> bytearray:
    a = hex(address)[2:].rjust(8,"0")
    p1 = a[:4]
    p2 = a[4:]
    ks = keystone.Ks(keystone.KS_ARCH_PPC, keystone.KS_MODE_PPC32 + keystone.KS_MODE_BIG_ENDIAN)
    lol = f"lis {register}, 0x{p1};ori {register},{register}, 0x{p2}"
    enc, c = ks.asm(lol)
    return bytearray(enc)

def _make_jump(register : int, address : int) -> bytes:
    code = bytearray()
    code += make_u32load(register, address)
    code += _asm(f"mtctr {register}")
    code += _asm("bctr")
    return bytes(code)

def _make_call(register : int, address : int) -> bytes:
    code = bytearray()
    code += make_u32load(register, address)
    code += _asm(f"mtctr {register}")
    code += _asm("bctrl")
    return bytes(code)
