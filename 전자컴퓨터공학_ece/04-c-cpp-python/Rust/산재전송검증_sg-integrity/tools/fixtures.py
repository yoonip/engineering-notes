"""Independent Python fixture and oracle for a 4 MiB host-side data check."""
import argparse
import hashlib
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    args=p.parse_args()
    args.directory.mkdir(exist_ok=False)
    data=bytes(range(256))*16384
    changed=bytearray(data)
    faults=[(65535,0x81),(65536,0x04),(len(data)-1,0xff)]
    for offset,mask in faults:
        changed[offset]^=mask
    (args.directory/"expected.bin").write_bytes(data)
    (args.directory/"actual.bin").write_bytes(changed)
    (args.directory/"short.bin").write_bytes(data[:-1])
    print("PYTHON_EXPECTED",len(data),hashlib.sha256(data).hexdigest())
    print("PYTHON_ORACLE",sum(a!=b for a,b in zip(data,changed)),sum((a^b).bit_count() for a,b in zip(data,changed)))
if __name__=="__main__":
    main()
