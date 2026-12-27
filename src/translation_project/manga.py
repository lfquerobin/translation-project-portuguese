"""List live manga options, preview an unsaved request or inspect a projected sheet."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
LANG = "en" if HERE.name=="scripts" else "pt"


def changed(before, after):
    """Compare immutable sheet snapshots. Report region edits and page-wide impacts."""
    old,new = deepcopy(before),deepcopy(after)
    a,b = old.pop("pages"),new.pop("pages")
    changes={}
    for i in range(max(len(a),len(b))):
        p,q=(z[i] if i<len(z) else {} for z in (a,b))
        x,y=p.pop("regions",[]),q.pop("regions",[])
        if old!=new or p!=q or i>=min(len(a),len(b)):
            changes[str(i+1)]="all"
        elif x!=y:
            changes[str(i+1)]=[j+1 for j in range(max(len(x),len(y)))
                               if j>=min(len(x),len(y)) or x[j]!=y[j]]
    return changes


def preview(sheet, book, page, output):
    tool=HERE/"manga.mjs" if LANG=="en" else HERE.parents[1]/"tools/manga.mjs"
    if output.exists() or output.is_symlink() or not 1<=page<=len(book["pages"]):
        raise ValueError("new proof directory and valid page required")
    sample=deepcopy(book)
    sample["pages"]=[sample["pages"][page-1]]
    # The proof is intentionally separate from final delivery and approval receipts.
    sample["title"]=str(sample.get("title",""))+" · "+str(page)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=sheet.parent,suffix=".json",delete=False) as f:
            tmp=Path(f.name)
            f.write(json.dumps(sample,ensure_ascii=False).encode())
        subprocess.run(["node",str(tool),"build",str(tmp),str(output)],check=True,stdout=subprocess.DEVNULL)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def inspect(book, layout_path, evidence, quality):
    layout=json.loads(layout_path.read_bytes())
    report=dict(blockers=[],review=[],sha256=quality["digest"](layout))
    if book.get("delivery",{}).get("mode")=="original":
        book=deepcopy(book)
        for p in book["pages"]:
            p["regions"]=[{"text":r["text"],"keep":True} for r in p["regions"]]
    if "12.2" in book.get("mangaProof",{}):
        evidence=deepcopy(evidence)
        outputs=evidence["outputs"]={}
        for i in range(len(book["pages"])):
            pid=f"{i+1:04}"
            path=layout_path.with_name(pid+".png")
            with path.open("rb") as f:
                header=f.read(24)
            if header[:8]!=b"\x89PNG\r\n\x1a\n" or header[12:16]!=b"IHDR":
                raise ValueError(pid+" PNG")
            w,h=struct.unpack(">II",header[16:24])
            outputs[pid]=dict(width=w,height=h,format="png",bytes=path.stat().st_size)
    quality["inspect"](book,layout,evidence,report)
    if isinstance(layout,list):
        for i,(p,row) in enumerate(zip(book["pages"],layout),1):
            if not isinstance(row,dict) or not isinstance(row.get("report"),list):
                continue
            for j,(r,item) in enumerate(zip(p["regions"],row["report"]),1):
                if not isinstance(item,dict):
                    continue
                if "text" in item:
                    same=item["text"]==r.get("text")
                else:
                    rendered="".join(line["str"] for line in item.get("lines",[]))
                    same="".join(rendered.split()).casefold()=="".join(r.get("text","").split()).casefold()
                if not same:
                    report["blockers"].append(f"{i}.{j} stale translation")
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument("--menu",action="store_true")
    p.add_argument("--lang",choices=["pt","en"],default=LANG)
    p.add_argument("--mode",choices=["quick","guided","advanced"],default="advanced")
    p.add_argument("--preset",default="balanced")
    p.add_argument("--page",type=int,default=1)
    for name in ("sheet","project","request","preview","baseline","layout","evidence"):
        p.add_argument("--"+name,type=Path)
    a=p.parse_args(argv)
    try:
        m=runpy.run_path(str(HERE/"manga_setup.py"))
        cfg=runpy.run_path(str(HERE/"configure.py"))
        require=cfg["require"]
        if a.menu:
            require(not any((a.sheet,a.layout,a.preview,a.request,a.project,a.baseline,a.evidence)),"menu only")
            rows=m["menu"](a.lang,m["defaults"](a.preset),a.mode)
            result=dict(profiles=m["PRESETS"],preset=a.preset,questions=list(rows))
        else:
            require(a.sheet and (not a.evidence or a.layout),"--sheet / --layout")
            book=cfg["parse"](a.sheet.read_bytes())
            if a.layout:
                require(not (a.request or a.project or a.preview),"inspect projected sheet only")
                evidence=cfg["parse"](a.evidence.read_bytes()) if a.evidence else {}
                result=inspect(book,a.layout,evidence,m["MODULES"][2])
            else:
                require(a.project or a.request,"--project or --request")
                if a.project:
                    require((a.project/"projeto.json").is_file(),"structured project")
                with tempfile.TemporaryDirectory() as temp:
                    args=argparse.Namespace(project=a.project or Path(temp),request=a.request,
                        manual=False,resume=False,rollback=None,save_draft=False,apply=False,
                        sheet=None,output=None)
                    setup=cfg["run"](args)
                require("manga" in setup and not setup["pending"] and not setup["conflicts"],
                        str([setup["pending"],setup["conflicts"]])+" manga setup required")
                result={"summary":setup["summary"]}
                if "review_plan" in setup:
                    result["review_plan"]=setup["review_plan"]
                book=json.loads(cfg["project_sheet"](a.sheet,setup["settings"],result))
                if a.preview and not result["blockers"]:
                    preview(a.sheet,book,a.page,a.preview)
                    result["preview"]=str(a.preview/"compare.html")
            if a.baseline:
                result["recheck"]=changed(cfg["parse"](a.baseline.read_bytes()),book)
        print(cfg["dump"](result),end="")
        return int(bool(result.get("blockers")))
    except (OSError,TypeError,ValueError,IndexError,KeyError,AttributeError,subprocess.SubprocessError) as e:
        p.error(str(e))


if __name__=="__main__":
    import sys
    # Isolated Python ignores PYTHONUTF8 on redirected Windows streams.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    raise SystemExit(main())
