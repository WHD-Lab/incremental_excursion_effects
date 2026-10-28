"""Execute the remaining authorized full simulation families with saved receipts."""
from pathlib import Path
import csv, datetime, hashlib, json, os, subprocess, sys, time
ROOT=Path("/workspace/incremental_excursion_effects")
BUNDLE=ROOT/"simulation_study/output/refactor_20261027"
PY=str(ROOT/".venv/bin/python")
env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",NUMEXPR_NUM_THREADS="1",PYTHONUNBUFFERED="1",UV_CACHE_DIR="/tmp/codex-simulation-uv-cache")
jobs=[
("section71_future_path",[PY,"-u","aim1_simulation_example/simulate_future_path_motivation.py","--n","300","--t","100","--r","1000","--seed","20260630","--directions","common,personalized"]),
("appendix_utilities_tilts",[PY,"-u","-m","simulation_study.simulate_appendix_utilities_tilts","--fd-epsilon","1e-5","--value-epsilon","0.25"]),
("efficiency_ladder_exact",[PY,"-u",str(BUNDLE/"run_exact_ladder.py"),"--source-root",str(ROOT)]),
("historical_thompson",[PY,"-u","aim1_simulation_example/simulate_cee_vs_incremental.py","--n","300","--t","100","--r","1000","--seed","20260423"]),
]
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,value):
 temp=p.with_suffix(p.suffix+".tmp");temp.write_text(json.dumps(value,indent=2)+"\n");temp.replace(p)
frozen=json.loads((BUNDLE/"sources.json").read_text())
for family,command in jobs:
 for path,expected in frozen.items():
  if digest(ROOT/path)!=expected:raise RuntimeError("Source changed before run: "+path)
 out=BUNDLE/family
 if out.exists():raise RuntimeError("Refusing pre-existing family output: "+str(out))
 command=command+["--out",str(out)]
 receipt={"family":family,"status":"running","started_at":now(),"command_argv":command,"output_directory":str(out.relative_to(ROOT)),"source_snapshot_sha256":digest(BUNDLE/"source_snapshot.tar.gz")}
 if family=="historical_thompson":
  receipt["setting_provenance"]={"n_T_R":"n300,T100,R1000 supported by historical manuscript and saved replicate curves","seed":"20260423 chosen from historical source default; original run seed not independently verified"}
 receipt_path=BUNDLE/"receipts"/(family+".json")
 started=time.monotonic()
 with (BUNDLE/"logs"/(family+".log")).open("w") as log:
  process=subprocess.Popen(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
  receipt["pid"]=process.pid;save(receipt_path,receipt)
  print(f"START {family} pid={process.pid}",flush=True)
  result=process.wait()
 receipt.update(status="completed" if result==0 else "failed",exit_code=result,finished_at=now(),elapsed_seconds=time.monotonic()-started)
 if result==0:
  receipt["outputs"]={str(p.relative_to(out)):digest(p) for p in sorted(out.rglob("*")) if p.is_file()}
  if family=="historical_thompson":
   native={"script":"aim1_simulation_example/simulate_cee_vs_incremental.py","script_sha256":frozen["aim1_simulation_example/simulate_cee_vs_incremental.py"],"command_argv":command,"config":{"n":300,"horizon":100,"replicates":1000,"seed":20260423},"setting_provenance":receipt["setting_provenance"],"outputs":receipt["outputs"]}
   save(out/"run_manifest.json",native)
   receipt["outputs"]["run_manifest.json"]=digest(out/"run_manifest.json")
 save(receipt_path,receipt)
 print(f"END {family} exit={result} seconds={receipt['elapsed_seconds']:.1f}",flush=True)

