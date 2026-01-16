import rpc as rpc


cbuf_addtext = 0x002b90e8
cbuf_addtext_r2 = 0x1c6fe40

cbuf_execute = 0x002b9bd8
cbuf_execute_r2 = 0x1c6fe40

host = "http://[::1]:12367/"

ctx = rpc.RPCContext(host)
while True:
    command = input()
    if (command == "_q"):
        break
    ctx.call_function(cbuf_addtext_r2, cbuf_addtext, rpc.CString(command + "\n"))
#ctx.call_function(cbuf_execute_r2, cbuf_execute)