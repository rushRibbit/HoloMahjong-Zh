from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,os,re,struct

ROOT=Path(__file__).resolve().parent
MASTER_REV="c5fb5f1b6a133f67a36157149d991318"
TEXT_DIR="BepInEx/Translation/zh-CN/Text"
PLUGIN_DIR="BepInEx/plugins/HoloMahjong.PureZh.Atlas"
CONFIG="BepInEx/config/AutoTranslatorConfig.ini"
STATE="HoloMahjong-Zh-backup"
KEY_RE=re.compile(r"[A-F0-9]{10}")
HEX_RE=re.compile(r"[a-f0-9]{32}")
DIC_RE=re.compile(r"HoloMahjong-Zh-[A-Za-z0-9-]+\.txt")
SETTINGS={
    "Service":{"Endpoint":"","FallbackEndpoint":""},
    "General":{"Language":"zh-CN","FromLanguage":"ja"},
    "Files":{"Directory":r"Translation\{Lang}\Text"},
    "TextFrameworks":{"EnableUGUI":"True","EnableTextMeshPro":"True"},
    "Behaviour":{"FallbackFontTextMeshPro":"Microsoft YaHei"},
}

def digest(data):
    return sha256(data).hexdigest()
def read_json(p):
    return json.loads(p.read_bytes())
def esc(s):
    return s.replace("\\","\\\\").replace("//",r"\/\/").replace("=",r"\=").replace("\r",r"\r").replace("\n",r"\n")
def unesc(s):
    m={"n":"\n","r":"\r","=":"=","/":"/","\\":"\\"}
    return re.sub(r"\\([nr=/\\])",lambda x:m[x[1]],s)
def split_line(s):
    if not s.strip() or s.startswith(("//","#")):return None
    m=re.search(r"(?<!\\)(?:\\\\)*=",s)
    if m is None:return None
    i=m.end()-1
    return unesc(s[:i]),s[i+1:]
def walk(o):
    if isinstance(o,str):yield o
    elif isinstance(o,dict):
        for v in o.values():yield from walk(v)
    elif isinstance(o,list):
        for v in o:yield from walk(v)
def cache_dir():
    return Path(os.environ["USERPROFILE"])/"AppData"/"LocalLow"/"Unity"/"Aiming Inc__HoloMahjong"
def cache_pick(cache,rev):
    if not HEX_RE.fullmatch(rev):raise ValueError("invalid cache revision")
    return sorted(cache.glob(f"*/{rev}/__data"))
def load_master(cache):
    import UnityPy,msgpack,lz4.block
    def ext(code,data):
        if code!=99:return msgpack.ExtType(code,data)
        head=msgpack.Unpacker(raw=False);head.feed(data);n=next(head)
        if not isinstance(n,int) or not 0<=n<=64*1024*1024:raise ValueError("unexpected master size")
        return msgpack.unpackb(lz4.block.decompress(data[head.tell():],uncompressed_size=n),raw=False,strict_map_key=False,ext_hook=ext)
    for file in cache_pick(cache,MASTER_REV):
        for obj in UnityPy.load(str(file)).objects:
            if obj.type.name!="TextAsset" or obj.peek_name()!="MasterData_Aiming_ja_Production":continue
            raw=obj.read().m_Script
            if isinstance(raw,str):raw=raw.encode("utf-8","surrogateescape")
            stream=msgpack.Unpacker(raw=False,strict_map_key=False,ext_hook=ext);stream.feed(raw)
            toc=next(stream)
            return dict(zip(toc,list(stream),strict=True))
    raise FileNotFoundError("Japanese master v1.0.0 cache missing. Open the game lobby once, then close it.")
def atlas_sources(row,game,cache):
    if row["resource"]:
        return [game/"HoloMahjong_Data"/"resources.assets"]
    return cache_pick(cache,row["revision"])
def atlas_objects(file,names):
    import UnityPy
    result={}
    for o in UnityPy.load(str(file)).objects:
        if o.type.name=="Texture2D":
            n=o.peek_name()
            if n in names:
                if n in result:raise ValueError("ambiguous texture: "+n)
                tex=o.read()
                result[n]=(tex.m_Width,tex.m_Height,int(tex.m_TextureFormat),tex.m_MipCount,bytes(tex.get_image_data()))
    return result
def make_delta(original,modified):
    if len(original)!=len(modified) or len(original)%16:raise ValueError("invalid input sizes")
    out=bytearray(b"HZ1\0")
    for i in range(0,len(original),16):
        a,b=original[i:i+16],modified[i:i+16]
        if a!=b:out+=struct.pack("<I",i//16)+bytes(x^y for x,y in zip(a,b))
    return bytes(out)
def patch(original,delta):
    if delta[:4]!=b"HZ1\0" or (len(delta)-4)%20:raise ValueError("invalid delta")
    out=bytearray(original);prev=-1
    for i in range(4,len(delta),20):
        index=struct.unpack_from("<I",delta,i)[0];pos=index*16
        if index<=prev or pos+16>len(out):raise ValueError("invalid delta position")
        out[pos:pos+16]=bytes(a^b for a,b in zip(out[pos:pos+16],delta[i+4:i+20]))
        prev=index
    return bytes(out)
def render(game,cache):
    manifest=read_json(ROOT/"data"/"atlas.json"); docs=read_json(ROOT/"data"/"text.json")
    master=load_master(cache)
    originals={digest(s.encode("utf8")):s for s in walk(master)}
    outputs={}; pending=[]
    for name,rec in docs.items():
        if not DIC_RE.fullmatch(name):raise ValueError("invalid dictionary name")
        lines=list(rec["direct"])
        for key,encoded in rec["master"].items():
            if key not in originals:raise ValueError("master revision differs from release")
            lines.append(esc(originals[key])+"="+encoded)
        outputs[f"{TEXT_DIR}/{name}"]=("// HoloMahjong zh-CN v0.5.3\n"+"\n".join(lines)+"\n").encode("utf-8-sig")
    grouped=defaultdict(set)
    for row in manifest:
        if not KEY_RE.fullmatch(row["key"]):raise ValueError("invalid texture key")
        for file in atlas_sources(row,game,cache):
            grouped[file].add(row["name"])
    atlases={file:atlas_objects(file,names) for file,names in grouped.items()}
    for row in manifest:
        original=None
        for file in atlas_sources(row,game,cache):
            t=atlases.get(file,{}).get(row["name"])
            if t and list(t[:4])==[row["width"],row["height"],row["format"],1] and digest(t[4])==row["before"]:
                original=t[4];break
        if original is None:
            if row["required"]:raise ValueError("Baseline texture missing or changed: "+row["name"])
            pending.append(row["name"]);continue
        key=row["key"]
        delta=(ROOT/"data"/(key+".hzd")).read_bytes()
        raw=patch(original,delta)
        if digest(raw)!=row["after"]:raise ValueError("texture checksum mismatch: "+key)
        outputs[f"{PLUGIN_DIR}/assets/{key}.bin"]=raw
    outputs[f"{PLUGIN_DIR}/HoloMahjong.PureZh.Atlas.dll"]=(ROOT/"plugin"/"HoloMahjong.PureZh.Atlas.dll").read_bytes()
    return outputs,pending
def config_text(raw):
    lines=raw.decode("utf-8-sig").splitlines() if raw else []
    for section,opts in SETTINGS.items():
        header=re.compile(r"^\s*\["+re.escape(section)+r"\]\s*$",re.I)
        positions=[i for i,line in enumerate(lines) if header.fullmatch(line)]
        if len(positions)>1:raise ValueError("duplicate XUnity config section")
        if not positions:
            lines.extend(["","["+section+"]"]+[k+"="+v for k,v in opts.items()]);continue
        a=positions[0]+1
        b=next((j for j in range(a,len(lines)) if re.match(r"^\s*\[.+\]\s*$",lines[j])),len(lines))
        remaining=dict(opts)
        for j in range(a,b):
            k=lines[j].split("=",1)[0].strip()
            if "=" in lines[j] and k in opts:
                if k not in remaining:raise ValueError("duplicate XUnity config option: "+k)
                lines[j]=k+"="+remaining.pop(k)
        lines[b:b]=[k+"="+v for k,v in remaining.items()]
    return ("\r\n".join(lines)+"\r\n").encode("utf-8")
def safe_path(root,key):
    p=(root/key).resolve()
    if not p.is_relative_to(root) or key=="":raise ValueError("invalid local path")
    return p
def put(target,data):
    target.parent.mkdir(parents=True,exist_ok=True)
    tmp=target.with_name(target.name+".holozh-tmp")
    with tmp.open("xb") as f:f.write(data)
    os.replace(tmp,target)
def state_load(game):
    p=safe_path(game,STATE+"/state.json")
    return (p,read_json(p)) if p.exists() else (p,{})
def install(game,outputs):
    file,state=state_load(game)
    settings=safe_path(game,CONFIG)
    outputs[CONFIG]=config_text(settings.read_bytes() if settings.exists() else b"")
    changes=[]
    for key,body in outputs.items():
        p=safe_path(game,key)
        old=p.read_bytes() if p.exists() else None
        if key in state and old is not None and digest(old)!=state[key]["installed"] and key!=CONFIG:
            raise ValueError("Existing patched file was modified: "+key)
        changes.append((key,p,old,body))
    for key,p,old,body in changes:
        if key not in state:
            bk=digest(key.encode("utf8"))+".bak" if old is not None else ""
            if bk:put(safe_path(game,STATE+"/"+bk),old)
            state[key]={"backup":bk}
        state[key]["installed"]=digest(body)
    done=[]
    try:
        for key,p,old,body in changes:
            put(p,body);done.append((p,old))
        put(file,json.dumps(state,indent=2).encode("utf8"))
    except Exception:
        for p,old in reversed(done):
            if old is None:p.unlink(missing_ok=True)
            else:put(p,old)
        raise
def rollback(game):
    file,state=state_load(game)
    if not state:raise ValueError("No release installation to undo.")
    for key,rec in state.items():
        p=safe_path(game,key)
        if p.exists() and digest(p.read_bytes())!=rec["installed"]:
            raise ValueError("File changed after install; review manually: "+key)
    for key,rec in state.items():
        p=safe_path(game,key)
        if rec["backup"]:put(p,safe_path(game,STATE+"/"+rec["backup"]).read_bytes())
        else:p.unlink(missing_ok=True)
    file.unlink()
def main():
    a=ArgumentParser()
    a.add_argument("game",type=Path)
    a.add_argument("--cache",type=Path)
    modes=a.add_mutually_exclusive_group()
    modes.add_argument("--verify",action="store_true")
    modes.add_argument("--uninstall",action="store_true")
    args=a.parse_args()
    game=args.game.resolve()
    if not (game/"HoloMahjong.exe").is_file() or not (game/"HoloMahjong_Data"/"resources.assets").is_file():
        raise ValueError("Choose the Windows game folder, not the launcher download folder.")
    if not args.verify:
        import subprocess
        check=subprocess.run(["tasklist.exe","/FI","IMAGENAME eq HoloMahjong.exe","/NH","/FO","CSV"],capture_output=True,check=True)
        if b'"HoloMahjong.exe"' in check.stdout:raise ValueError("Close HoloMahjong first.")
    if args.uninstall:
        rollback(game);print("Rolled back.");return
    if not args.verify:
        if not any((game/"BepInEx"/"plugins").rglob("XUnity.AutoTranslator.Plugin.BepInEx-IL2CPP.dll")):
            raise ValueError("Install BepInEx 6 IL2CPP x64 and XUnity.AutoTranslator IL2CPP first.")
    outputs,pending=render(game,args.cache or cache_dir())
    print(f"Validated {len(outputs)} files. Optional textures not cached: {len(pending)}")
    if pending:
        print(", ".join(pending));print("Open the relevant activity/achievement pages once and re-run if needed.")
    if not args.verify:
        install(game,outputs);print("Installed. Launch the game normally.")
if __name__=="__main__":
    try:main()
    except Exception as exc:raise SystemExit(str(exc))
