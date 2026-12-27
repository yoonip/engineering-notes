#!/usr/bin/env python3
"""Host and link-only cross-build exercises. No board/device access or installs."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
SOURCES = ('CMakeLists.txt','queue_test.c','core_probe.c','startup_m7.c','vectors_m7.S','synthetic_m7.ld','run_workbench.py')
TOOLS = ('gcc','clang','cmake','ctest','ninja','make','gcov','llvm-profdata','llvm-cov','ld.lld','readelf','objdump','llvm-objdump','nm','size','addr2line','git')


def inspect_elf(path):
    b=path.read_bytes()
    if len(b)<20 or b[:4]!=b'\x7fELF' or b[5]!=1 or b[4] not in (1,2):
        raise ValueError('expected little-endian ELF32/64')
    cls=b[4]
    # These are locally produced artifacts; validate the fixed header length first.
    if len(b)<(52 if cls==1 else 64): raise ValueError('truncated ELF header')
    et,machine=struct.unpack_from('<HH',b,16)
    return {'class':32 if cls==1 else 64,'type':et,'machine':machine,
            'entry':struct.unpack_from('<I' if cls==1 else '<Q',b,24)[0]}


def inspect_m7(path):
    b=path.read_bytes(); h=inspect_elf(path)
    if (h['class'],h['type'],h['machine'])!=(32,2,40): raise ValueError('not ARM ELF32 executable')
    phoff,shoff=struct.unpack_from('<II',b,28)
    phsize,phnum,shsize,shnum,stridx=struct.unpack_from('<HHHHH',b,42)
    if phsize!=32 or shsize!=40 or not shnum or stridx>=shnum or phoff+phsize*phnum>len(b) or shoff+shsize*shnum>len(b):
        raise ValueError('invalid table bounds')
    sections=[struct.unpack_from('<10I',b,shoff+i*shsize) for i in range(shnum)]
    st=sections[stridx]; names=b[st[4]:st[4]+st[5]]
    sec={}
    for s in sections:
        end=names.find(b'\0',s[0]);
        if end<0: raise ValueError('invalid section name')
        sec[names[s[0]:end].decode('ascii')]=s
    vector,data,bss=(sec[n] for n in ('.isr_vector','.data','.bss'))
    if vector[4]+vector[5]>len(b) or vector[5]!=64: raise ValueError('bad vector extent')
    sp,reset=struct.unpack_from('<II',b,vector[4])
    segments=[struct.unpack_from('<8I',b,phoff+i*phsize) for i in range(phnum)]
    loads=[s for s in segments if s[0]==1 and s[2]==data[3] and s[4]>=data[5]]
    if len(loads)!=1: raise ValueError('missing unique data load segment')
    lma=loads[0][3]
    good=(vector[3]==0x10000000 and sp==0x30004000 and reset==h['entry'] and reset&1
          and 0x10000000<=reset<0x10010000 and data[3]==0x30000000
          and 0x10000000<=lma<0x10010000 and data[5]==4 and bss[1]==8
          and bss[3]==data[3]+data[5] and bss[5]==4)
    if not good: raise ValueError('synthetic image contract mismatch')
    return dict(h,vector_address=hex(vector[3]),initial_sp=hex(sp),reset_vector=hex(reset),
                data_vma=hex(data[3]),data_lma=hex(lma),data_bytes=data[5],bss_bytes=bss[5])


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('out',type=Path); a=p.parse_args()
    out=a.out.resolve(); out.mkdir(parents=True,exist_ok=False)
    source=out/'source'; source.mkdir(); logs=out/'logs'; logs.mkdir()
    for f in SOURCES: shutil.copyfile(ROOT/f,source/f)
    steps=[]; summary={}; missing=[t for t in TOOLS if not shutil.which(t)]
    def cmd(name,argv,cwd=out,env=None,expected=0):
        start=time.monotonic(); rc=None; stdout=stderr=b''; reason=None
        try:
            proc=subprocess.run([str(x) for x in argv],cwd=cwd,env=env,capture_output=True,timeout=90)
            rc,stdout,stderr=proc.returncode,proc.stdout,proc.stderr
            status='PASS' if (rc==expected if isinstance(expected,int) else rc in expected) else 'FAIL'
        except subprocess.TimeoutExpired as e:
            stdout,stderr=e.stdout or b'',e.stderr or b''; status='FAIL'; reason='timeout'
        except OSError as e:
            status='BLOCKED'; reason=str(e)
        (logs/(name+'.stdout')).write_bytes(stdout); (logs/(name+'.stderr')).write_bytes(stderr)
        steps.append(dict(id=name,argv=[str(x) for x in argv],rc=rc,status=status,reason=reason,elapsed_s=time.monotonic()-start))
        if status!='PASS': raise RuntimeError(name+': '+status)
        return stdout
    def check(name,fn):
        try:
            result=fn(); steps.append(dict(id=name,status='PASS',result=result)); return result
        except Exception as e:
            steps.append(dict(id=name,status='FAIL',reason=str(e))); raise
    def junit(path):
        r=ET.parse(path).getroot(); cases=r.findall('.//testcase')
        if {c.get('name') for c in cases}!={'unit','negative','threaded'} or len(cases)!=3 or any(c.find('failure') is not None or c.find('error') is not None or c.find('skipped') is not None for c in cases):
            raise ValueError('unexpected or unsuccessful CTest cases')
        return len(cases)
    def elf_contract(path,cls,machine):
        r=inspect_elf(path)
        if (r['class'],r['machine'],r['type'])!=(cls,machine,1): raise ValueError('wrong relocatable object architecture')
        return r
    try:
        if missing:
            steps.append(dict(id='preflight',status='BLOCKED',missing=missing)); raise RuntimeError('missing tools: '+', '.join(missing))
        for t in TOOLS: cmd('version-'+t,[t,'--version'])
        configs=(('gcc-ninja','gcc','Ninja','gcccov'),('clang-make','clang','Unix Makefiles','llvmcov'),('clang-sanitize','clang','Ninja','sanitize'))
        for name,cc,generator,instrument in configs:
            build=out/name
            cmd(name+'-configure',['cmake','-S',source,'-B',build,'-G',generator,'-DCMAKE_C_COMPILER='+cc,'-DCMAKE_BUILD_TYPE=Debug','-DLAB_INSTRUMENT='+instrument,'-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'])
            cmd(name+'-build',['cmake','--build',build,'--parallel','2'])
            env=os.environ.copy()
            if instrument=='llvmcov': env['LLVM_PROFILE_FILE']=str(build/'%p.profraw')
            cmd(name+'-ctest',['ctest','--test-dir',build,'--output-on-failure','--output-junit',build/'junit.xml'],env=env)
            summary[name+'-cases']=check(name+'-junit',lambda:junit(build/'junit.xml'))
            exe=build/'queue_test'
            cmd(name+'-readelf',['readelf','-h','-l','-S',exe]); cmd(name+'-nm',['nm','-n',exe]); cmd(name+'-size',['size',exe]); cmd(name+'-objdump',['objdump','-d',exe])
            if instrument=='gcccov':
                cmd('gcov',['gcov','-b','-c','-j','-o',build/'CMakeFiles/queue_test.dir/queue_test.c.o',source/'queue_test.c'],cwd=build)
                def gcc_coverage():
                    files=list(build.glob('*.gcov.json.gz'))
                    if len(files)!=1: raise ValueError('missing gcov JSON')
                    with gzip.open(files[0],'rt') as f: report=json.load(f)
                    lines=[line for item in report['files'] if Path(item['file']).name=='queue_test.c' for line in item['lines']]
                    if not lines: raise ValueError('no coverage lines')
                    return {'lines':len(lines),'executed':sum(x['count']>0 for x in lines)}
                summary['gcc_coverage']=check('gcov-contract',gcc_coverage)
            if instrument=='llvmcov':
                profiles=sorted(build.glob('*.profraw'))
                if not profiles: raise RuntimeError('no LLVM profiles')
                merged=build/'merged.profdata'
                cmd('llvm-profdata',['llvm-profdata','merge','-sparse',*profiles,'-o',merged]); cmd('llvm-cov-report',['llvm-cov','report',exe,'-instr-profile='+str(merged)])
                raw=cmd('llvm-cov-export',['llvm-cov','export',exe,'-instr-profile='+str(merged)])
                def llvm_coverage():
                    d=json.loads(raw)['data'][0]['totals']['lines']
                    if d['count']<=0: raise ValueError('no coverage lines')
                    return {'lines':d['count'],'executed':d['covered']}
                summary['llvm_coverage']=check('llvm-cov-contract',llvm_coverage)
        exe=out/'gcc-ninja/queue_test'
        symbols=cmd('host-symbols',['nm','-n',exe]).decode()
        address=re.search(r'^([0-9a-f]+) [tT] queue_push$',symbols,re.M)
        if not address: raise RuntimeError('queue_push symbol absent')
        cmd('addr2line',['addr2line','-f','-e',exe,address.group(1)])
        cmd('clang-analyze',['clang','--analyze','-std=c11','-pthread',source/'queue_test.c','-o',out/'queue-analysis.plist'])
        cross=out/'cross'; cross.mkdir()
        targets=(('m7','arm-none-eabi','-mcpu=cortex-m7','-mthumb',32,40),('a9','arm-none-eabi','-mcpu=cortex-a9','-marm',32,40),('a53','aarch64-none-elf','-mcpu=cortex-a53',None,64,183),('rv32','riscv32-none-elf','-march=rv32imac','-mabi=ilp32',32,243),('rv64','riscv64-none-elf','-march=rv64imac','-mabi=lp64',64,243))
        for name,triple,arch,extra,cls,machine in targets:
            obj=cross/(name+'.o')
            flags=['clang','--target='+triple,arch]+([extra] if extra else [])
            cmd(name+'-cross',flags+['-ffreestanding','-O2','-g','-Wall','-Wextra','-Werror','-c',source/'core_probe.c','-o',obj]); summary[name+'-elf']=check(name+'-contract',lambda:elf_contract(obj,cls,machine))
            cmd(name+'-readelf',['readelf','-h','-A','-r',obj]); cmd(name+'-disasm',['llvm-objdump','-dr',obj])
        flags=['clang','--target=arm-none-eabi','-mcpu=cortex-m7','-mthumb']
        cmd('startup-cross',flags+['-ffreestanding','-fno-builtin','-O2','-g','-Wall','-Wextra','-Werror','-c',source/'startup_m7.c','-o',cross/'startup.o'])
        cmd('vector-cross',flags+['-c',source/'vectors_m7.S','-o',cross/'vectors.o'])
        elf=cross/'synthetic.elf'
        cmd('lld-link',['ld.lld','-T',source/'synthetic_m7.ld','-Map='+str(cross/'synthetic.map'),'-o',elf,cross/'vectors.o',cross/'startup.o'])
        summary['m7_link']=check('m7-image-contract',lambda:inspect_m7(elf))
        cmd('m7-image-readelf',['readelf','-h','-l','-S','-s',elf]); cmd('m7-image-disasm',['llvm-objdump','-d','-s','-j','.isr_vector','-j','.text',elf]); cmd('m7-image-size',['size',elf])
        # A deliberately impossible stack reservation must be rejected by the linker.
        bad=cross/'negative.ld'; bad.write_text((source/'synthetic_m7.ld').read_text().replace('__stack_top - 1024','__stack_top - 16384'))
        cmd('lld-negative',['ld.lld','-T',bad,'-o',cross/'rejected.elf',cross/'vectors.o',cross/'startup.o'],expected=1)
        def rejected():
            if b'insufficient synthetic stack reserve' not in (logs/'lld-negative.stderr').read_bytes(): raise ValueError('wrong rejection reason')
            return 'expected linker ASSERT rejected'
        check('lld-negative-contract',rejected)
        status='PASS'
    except Exception as e:
        status='BLOCKED' if missing or any(s['status']=='BLOCKED' for s in steps) else 'FAIL'
        summary['stop_reason']=str(e)
    report=dict(evidence_level='HOST_AND_LINK_ONLY',status=status,steps=steps,summary=summary)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    hashes={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob('*')) if f.is_file() and not f.is_symlink()}
    (out/'sha256.json').write_text(json.dumps(hashes,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=status,steps=len(steps),artifacts=len(hashes),summary=summary),indent=2))
    return {'PASS':0,'FAIL':1,'BLOCKED':2}[status]

if __name__=='__main__': sys.exit(main())
