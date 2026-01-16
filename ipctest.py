import io
from ipc import PageProtectFlag, callmethod
from util import _make_jump, _asm, make_u32load

host = "http://[::1]:12367/"
    
# alloc buf in guest
memory = callmethod(host, "alloc", {"size":4096}).get("ptr")

# make a piece of code that will jump to our allocated memory address
jmpcode = _make_jump(3,memory)

callmethod(host,"protect", {"ptr":memory, "size":4096, "set" : int(PageProtectFlag.page_readable | PageProtectFlag.page_writable | PageProtectFlag.page_executable)})

bytes_written = memory + (4096-4)

string_pos = memory + 1024
string = b"hiiiiiiii helloooo hiiiiiii"
callmethod(host,"write_bytes", {"ptr":string_pos, "data":string})

#todo wrap this into a stack helper or something like that
stack_size = 0x100
used = 0
stk_offsets = []
def _stk(cnt):
    global used
    res = stack_size - used - cnt
    used += cnt
    if res < 0:
        raise Exception("stack overflow")
    stk_offsets.append(res)
    return res
def _rstk():
    for v in stk_offsets:
        yield v

portal_host_frame = 0x00310180

code = io.BytesIO()
#alloc stack
code.write(_asm(f"stdu 1, -{hex(stack_size)}(1)"))

# need to save 3,4,5,6,11
#code.write(_asm(f"std 3, {_stk(8)}(1)"))  # dont need to restore r3 its getting trashed anyways
code.write(_asm(f"std 4, {_stk(8)}(1)"))
code.write(_asm(f"std 5, {_stk(8)}(1)"))
code.write(_asm(f"std 6, {_stk(8)}(1)"))
code.write(_asm(f"std 11, {_stk(8)}(1)"))

#hook code
code.write(_asm("li 11,403")) # sys_tty_write
code.write(_asm("li 3,3"))
code.write(make_u32load(4, string_pos))
code.write(_asm(f"li 5,{len(string)}"))
code.write(make_u32load(6, bytes_written))
code.write(_asm(f"sc"))

# restore args from stack
r = _rstk()
#code.write(_asm(f"ld 3, {next(r)}(1)")) # dont need to restore r3 its getting trashed anyways
code.write(_asm(f"ld 4, {next(r)}(1)"))
code.write(_asm(f"ld 5, {next(r)}(1)"))
code.write(_asm(f"ld 6, {next(r)}(1)"))
code.write(_asm(f"ld 11, {next(r)}(1)"))

# restore stack pointer
code.write(_asm(f"addi 1, 1, {stack_size}"))

#save og code
ogdata = callmethod(host, "read_bytes", {"ptr":portal_host_frame, "size":len(jmpcode)}).get("data")
code.write(ogdata)

# jump back to unmodified code
code.write(_make_jump(3, portal_host_frame + len(jmpcode)))


callmethod(host, "write_bytes", {"ptr":memory, "data":code.getvalue()})
callmethod(host, "ppu_register_range", {"ptr":memory, "size":code.tell()})

print(hex(memory))
callmethod(host, "ppu_patch", {"ptr":portal_host_frame, "data":jmpcode}) # this is called on frame