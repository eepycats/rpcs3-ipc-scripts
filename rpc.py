from typing import NewType
import io
#from ctypes import c_int8, c_int16, c_int32, c_int64, c_uint8, c_uint16, c_uint32, c_uint64
from ipc import callmethod,PageProtectFlag
from util import make_u32load, _make_call, _asm
#U8 = NewType("U8", c_uint8)
#U16 = NewType("U16", c_uint16)
#U32 = NewType("U32", c_uint32)
#U64 = NewType("U64", c_uint64)

#I8 = NewType("I8", c_int8)
#I16 = NewType("I16", c_int16)
#I32 = NewType("I32", c_int32)
#I64 = NewType("I64", c_int64)
#print(isinstance(I32(1), I32))
#class MemoryBuffer

class U64(int):
    def __init__(self, number):
        if number < 0 or number > 0xffffffffffffffff:
            raise Exception("outside of range for u32")
        super(int, number)

class U32(int):
    def __init__(self, number):
        if number < 0 or number > 0xffffffff:
            raise Exception("outside of range for u32")
        super(int, number)

class U16(int):
    def __init__(self, number):
        if number < 0 or number > 0xffff:
            raise Exception("outside of range for u16")
        super(int, number)

class U8(int):
    def __init__(self, number):
        if number < 0 or number > 0xff:
            raise Exception("outside of range for u16")
        super(int, number)

# signed

class I64(int):
    def __init__(self, number):
        if number < 0 or number > 0x7fffffffffffffff:
            raise Exception("outside of range for u32")
        super(int, number)

class I32(int):
    def __init__(self, number):
        if number < 0 or number > 0x7fffffff:
            raise Exception("outside of range for u32")
        super(int, number)

class I16(int):
    def __init__(self, number):
        if number < 0 or number > 0x7fff:
            raise Exception("outside of range for u16")
        super(int, number)

class I8(int):
    def __init__(self, number):
        if number < 0 or number > 0x7f:
            raise Exception("outside of range for u16")
        super(int, number)

class CString:
    def __init__(self, string):
        if (type(string) == str):
            self.buffer = string.encode("utf-8") + b"\x00"
        if (type(string) == bytes):
            self.buffer = string
            if self.buffer[-1] != 0:
                self.buffer = self.buffer + b"\x00"

def _check_type(x):
    #supported_types = [U8, U16, U32, U64, bool, CString]
    supported_types = [U32, CString, U16, I16, bool, I32, U8,I8]
    if not any(isinstance(x, t) for t in supported_types):
        raise Exception("unsupported type passed to rpc")

class RPCContext:
    def __init__(self, host):
        self.host = host
        self.executable_page = callmethod(host, "alloc", {"size" : 4096}).get("ptr")
        callmethod(host,"protect", {"ptr":self.executable_page, "size":4096, "set" : int(PageProtectFlag.page_readable | PageProtectFlag.page_writable | PageProtectFlag.page_executable)})
        nops = b"\x60\x00\x00\x00"*1024
        callmethod(host, "write_bytes", {"ptr" : self.executable_page, "data": nops})
        callmethod(host, "ppu_register_range", {"ptr":self.executable_page, "size":4096})
    def call_function(self, r2, func, *args):
        current_gpr = 3
        current_fpr = 1
        to_free = []
        code = io.BytesIO()
        code.write(make_u32load(2,r2)) # load r2
        for arg in args:
            _check_type(arg)
            if type(arg) is U32:
                code.write(make_u32load(current_gpr, int(arg)))
                current_gpr += 1
            elif type(arg) is CString:
                buf = callmethod(self.host, "alloc", {"size" : 4096}).get("ptr")
                callmethod(self.host,"protect", {"ptr":buf, "size":4096, "set" : int(PageProtectFlag.page_readable | PageProtectFlag.page_writable)})
                callmethod(self.host, "write_bytes", {"ptr" : buf, "data" : arg.buffer})
                code.write(make_u32load(current_gpr, buf))
                to_free.append(buf)
                current_gpr += 1
            elif type(arg) is I16 or type(arg) is I8 or type(arg) is bool or type(arg) is U8:
                code.write(_asm(f"li {current_gpr}, {int(arg)}"))
                current_gpr += 1
            elif type(arg) is U16:
                code.write(_asm(f"li {current_gpr},0"))
                code.write(_asm(f"ori {current_gpr}, {current_gpr}, {arg}"))
                current_gpr += 1
            elif type(arg) is I32:
                code.write(make_u32load(current_gpr, arg & 0xffffffff))
                current_gpr += 1
            
        code.write(_make_call(12, func))
        code.write(_asm("li 11,41")) # sys_ppu_thread_exit
        #code.write(_asm("li 3,0")) # we send the return value over, dont clear r3!!
        code.write(_asm("sc"))        
        callmethod(self.host, "ppu_patch", {"ptr":self.executable_page, "data":code.getvalue()})
        #print(hex(self.executable_page))
        #input()
        res = callmethod(self.host, "create_thread", {"entry" : self.executable_page, "r2" : 0, "priority" : 0, "r3" : 0, "r4" : 0})
        for i in to_free:
            callmethod(self.host, "dealloc", {"ptr" : i})
        if "ret" in res:
            return res["ret"]
        else:
            return None    
    def __del__(self):
        callmethod(self.host,"protect", {"ptr":self.executable_page, "size":4096, "clear" : int(PageProtectFlag.page_executable)})
        callmethod(self.host,"dealloc", {"ptr":self.executable_page})
