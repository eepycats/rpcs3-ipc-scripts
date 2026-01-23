import rpc as rpc

#1.00 US
cbuf_addtext_r2 = 0xbb1090
cbuf_addtext = 0x0081fc98

host = "http://[::1]:12367/"

ctx = rpc.RPCContext(host)
while True:
    command = input()
    if (command == "_q"):
        break
    ctx.call_function(cbuf_addtext_r2, cbuf_addtext, rpc.U32(0), rpc.CString(command + "\n"), rpc.U32(0))