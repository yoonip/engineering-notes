"""Compile and run the full UVM environment. No simulator output is trusted alone."""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path

def check(directory, tag, reason):
    log=(directory/(tag+".log")).read_text(encoding="utf-8",errors="replace")
    def count(severity):
        # 여러 실행이 섞였거나 요약이 잘린 로그는 승인하지 않습니다.
        found=re.findall(r"(?m)^UVM_"+severity+r"\s*:\s*(\d+)\s*$",log)
        if len(found)!=1:
            raise ValueError(f"{tag}: missing or duplicate {severity} summary")
        return int(found[0])
    if "SOC_UVM_TIMEOUT" in log or "%Error" in log or count("ERROR"):
        raise ValueError(f"{tag}: simulator error")
    hits=re.findall(r"(?m)^SOC_UVM_PASS checked=39 rejected=6 waited=(\d+) goals=ff\s*$",log)
    if reason is None:
        if count("FATAL") or len(hits)!=1 or int(hits[0])<1:
            raise ValueError("incomplete success evidence")
        print("PASS UVM checked=39 rejected=6 waited="+hits[0]+" goals=ff warnings="+str(count("WARNING")))
    else:
        fatals=re.findall(r"(?m)^UVM_FATAL [^\n]*?\[([^\]]+)\]",log)
        if "SOC_UVM_PASS" in log or count("FATAL")!=1 or fatals!=[reason]:
            raise ValueError(f"{tag}: expected {reason}, got {fatals}")
        print("DETECTED",tag,reason)

def run(binary, work):
    for tag,reason in [("normal",None),("DATA","RD_DATA"),("ERROR","ERR_FLAG"),("DROP","PENDING")]:
        extra=[] if not reason else ["+MUTATE_"+tag]
        with (work/(tag+".log")).open("wb") as f:
            # UVM의 $finish는 실패해도 종료 상태 0인 경우가 있습니다.
            proc=subprocess.run([str(binary),*extra],cwd=work,stdout=f,
                stderr=subprocess.STDOUT,timeout=90)
        if proc.returncode!=0: raise RuntimeError(f"{tag}: abnormal exit {proc.returncode}")
        check(work,tag,reason)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--jobs",type=int,default=4)
    ap.add_argument("--work",default="build")
    a=ap.parse_args()
    if not 1<=a.jobs<=32: raise SystemExit("choose 1..32 jobs")
    src=Path(os.environ.get("UVM_SRC","")).resolve()
    if not (src/"uvm_pkg.sv").is_file(): raise SystemExit("UVM_SRC must point to the Accellera 2020.3.2 src/ folder")
    win=os.name=="nt"
    exe=os.environ.get("VERILATOR","verilator_bin.exe" if win else "verilator")
    if not shutil.which(exe): raise SystemExit("Missing "+exe)
    # Windows 빌드는 UCRT64 g++와 MSYS GNU Make를 함께 사용합니다.
    parent=Path(a.work).resolve()
    parent.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix="uvm-",dir=parent))
    print("WORK",work,flush=True)
    if win and (not str(work).isascii() or " " in str(work)):
        raise SystemExit("Pass --work with an ASCII path without spaces on Windows")
    shutil.copytree(src,work/"uvm")
    files=Path("build/design.f").read_text().split()
    manifest={}
    for i,f in enumerate(files+["dv/soc_uvm.sv"]):
        dest=f"v{i+1}.sv" if i<len(files) else "soc_uvm.sv"
        payload=Path(f).read_bytes()
        (work/dest).write_bytes(payload)
        manifest[dest]=[f,hashlib.sha256(payload).hexdigest()]
    (work/"sources.json").write_text(json.dumps(manifest,indent=2))
    (work/"design.f").write_text("".join(f"v{i+1}.sv\n" for i in range(len(files))))
    def execute(argv,name):
        print(" ".join(argv),flush=True)
        with (work/name).open("wb") as fp:
            subprocess.run(argv,cwd=work,stdout=fp,stderr=subprocess.STDOUT,check=True,timeout=1800)
    execute([exe,"--version"],"version.log")
    execute([exe,"--cc","--exe","--main","--timing","--output-groups","24",
        "--output-split","40000","-Wno-fatal","-Wno-TIMESCALEMOD","-Wno-WIDTHTRUNC",
        "-Wno-WIDTHEXPAND","-DUVM_NO_DPI","+incdir+uvm","uvm/uvm_pkg.sv","-f","design.f",
        "soc_uvm.sv","--top-module","soc_uvm_top","--prefix","Vsoc","--Mdir","full"],"compile.log")
    extra=[]
    if win:
        vr=Path(os.environ["VERILATOR_ROOT"])
        if not (vr/"include/verilated.mk").exists(): raise SystemExit("Check VERILATOR_ROOT")
        # GNU Make의 규칙 구분 문자와 Windows 드라이브 이름이 충돌하지 않게 합니다.
        shutil.copytree(vr/"include",work/"kit/include")
        shutil.copytree(vr/"bin",work/"kit/bin",ignore=shutil.ignore_patterns("*.exe"))
        extra=["VERILATOR_ROOT=../kit"]
    execute(["make","-j"+str(a.jobs),*extra,"OPT_FAST=-O0","OPT_SLOW=-O0","OPT_GLOBAL=-O0",
             "-C","full","-f","Vsoc.mk"],"cxx.log")
    run(work/"full"/("Vsoc.exe" if win else "Vsoc"),work)
if __name__=="__main__": main()
