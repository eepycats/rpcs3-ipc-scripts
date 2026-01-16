import requests, base64
from enum import IntFlag

class PageProtectFlag(IntFlag):
    page_readable           = (1 << 0),
    page_writable           = (1 << 1),
    page_executable         = (1 << 2),
    
    page_fault_notification = (1 << 3),
    page_no_reservations    = (1 << 4),
    page_64k_size           = (1 << 5),
    page_1m_size            = (1 << 6),
    
    page_allocated          = (1 << 7),

def callmethod(host : str, name : str, params : dict) -> dict:
    keys_ = list(params.keys())
    for k in keys_:
        if type(params[k]) == bytes:
            params[k] = base64.b64encode(params[k])
    
    r = requests.get(f"{host}/{name}", params=params)
    res = r.json()
    if not res["ok"]:
        raise Exception(f"not ok {name} {params}")
    
    if name == "read_bytes":
        decoded = base64.b64decode(res["data"])
        res["data"] = decoded

    return res