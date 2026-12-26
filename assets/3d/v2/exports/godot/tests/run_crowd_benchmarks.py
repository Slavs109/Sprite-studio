#!/usr/bin/env python3
"""Run each crowd size in a separate process and add peak RSS from host OS."""
import argparse,json,os,resource,subprocess,tempfile
from pathlib import Path
here=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("glb",type=Path)
p.add_argument("--frames",type=int,default=60)
p.add_argument("--counts",type=int,nargs="+",default=[25,100,250,500])
p.add_argument("--output",type=Path)
a=p.parse_args()
results=[]
with tempfile.TemporaryDirectory(prefix="tiny-citizen-crowd-") as temp:
 env=os.environ.copy()
 for kind in ("DATA","CACHE","CONFIG"):
  home=Path(temp)/kind.lower();home.mkdir()
  env["XDG_"+kind+"_HOME"]=str(home)
 # Each helper Python subprocess obtains resource usage for precisely one Godot process.
 wrapper='''import subprocess,resource,sys,json
p=subprocess.run(sys.argv[1:],capture_output=True,text=True)
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({"status":p.returncode,"stdout":p.stdout,"stderr":p.stderr,"peak_rss_kib":r.ru_maxrss,"cpu_user_s":r.ru_utime,"cpu_system_s":r.ru_stime}))
'''
 for count in a.counts:
  raw=subprocess.run(["python", "-c",wrapper,"godot","--headless","--path",str(here),"--script","tests/crowd_runtime_benchmark.gd","--",str(a.glb.resolve()),str(count),str(a.frames)],env=env,text=True,capture_output=True,check=True)
  r=json.loads(raw.stdout)
  if r["status"]:
   raise RuntimeError(r["stdout"]+"\n"+r["stderr"])
  data=json.loads(r["stdout"][r["stdout"].index("{"):])
  data["peak_process_rss_kib"]=r["peak_rss_kib"]
  data["cpu_user_s"]=r["cpu_user_s"]
  data["cpu_system_s"]=r["cpu_system_s"]
  data["model"]=a.glb.name
  results.append(data)
  print(f'{count}: peak RSS {r["peak_rss_kib"]} KiB; close {data["reports"][0]["mean_ms"]:.3f} ms; mixed {data["reports"][1]["mean_ms"]:.3f} ms',flush=True)
if a.output:
 a.output.write_text(json.dumps({"results":results,"notes":"Host CPU-only, Godot headless, no rendering/Android claims. RSS from POSIX getrusage on Linux."},indent=2)+"\n")
