import io
from ipc import PageProtectFlag, callmethod
from util import _make_jump, _asm, make_u32load

host = "http://[::1]:12367/"
    
# alloc buf in guest
memory = callmethod(host, "alloc", {"size":4096}).get("ptr")

callmethod(host,"protect", {"ptr":memory, "size":4096, "set" : int(PageProtectFlag.page_readable | PageProtectFlag.page_writable | PageProtectFlag.page_executable)})

bytes_written = memory + (4096-4)

string_pos = memory + 1024
string = b"hiiiiiiii helloooo hiiiiiii"
callmethod(host,"write_bytes", {"ptr":string_pos, "data":string})

code = io.BytesIO()
code.write(_asm("li 11,403")) # sys_tty_write
code.write(_asm("li 3,3"))
code.write(make_u32load(4, string_pos))
code.write(_asm(f"li 5,{len(string)}"))
code.write(make_u32load(6, bytes_written))
code.write(_asm(f"sc"))
code.write(_asm("li 11,41")) # sys_ppu_thread_exit
code.write(_asm("li 3,0"))
code.write(_asm("sc"))

callmethod(host, "write_bytes", {"ptr":memory, "data":code.getvalue()})
callmethod(host, "ppu_register_range", {"ptr":memory, "size":code.tell()})
callmethod(host, "create_thread", {"entry" : memory, "r2" : 0, "priority" : 0, "r3" : 0, "r4" : 0})