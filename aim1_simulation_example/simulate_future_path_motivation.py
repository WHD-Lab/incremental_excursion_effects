"""Generate the Section 7.1 long-run simulation table, figure, and manifest."""
import argparse, csv, hashlib, json, shlex, subprocess
from pathlib import Path
import numpy as np

CFG = dict(n=300, horizon=100, replicates=1000, seed=20260630, b0=.30, b1=.50,
           delta0=.05, delta1=.18, ti=-1.20, tz=1.60, ta=.55, tax=.20,
           policy0=.65, policy1=.35)
NAMES = ("common", "personalized")

def expit(x): return 1/(1+np.exp(-x))
def policy(z,c): return np.where(np.asarray(z)==0,c["policy0"],c["policy1"])
def reward(x,z,a,c):
    x,z,a=np.asarray(x),np.asarray(z),np.asarray(a)
    return np.clip(np.where(z==0,c["b0"],c["b1"])+a*np.where(z==0,c["delta0"],c["delta1"]*x),1e-8,1-1e-8)
def transition(x,z,a,c): return expit(c["ti"]+c["tz"]*np.asarray(z)+c["ta"]*np.asarray(a)+c["tax"]*np.asarray(a)*np.asarray(x))
def g(name,x):
    if name=="common": return 1.
    if name=="personalized": return float(x)
    raise ValueError(f"Unknown direction '{name}'.")

def exact(c,names):
    states=[(x,z) for x in (-1,1) for z in (0,1)]; idx={s:j for j,s in enumerate(states)}
    T=c["horizon"]; dist=np.zeros((T,4)); dist[0]=.25
    for u in range(T-1):
        for j,(x,z) in enumerate(states):
            p=float(policy(z,c))
            for a,pa in ((0,1-p),(1,p)):
                q=float(transition(x,z,a,c)); dist[u+1,idx[x,0]]+=dist[u,j]*pa*(1-q); dist[u+1,idx[x,1]]+=dist[u,j]*pa*q
    v=np.zeros((T+1,4)); d={name:np.zeros((T+1,4)) for name in names}
    for u in range(T-1,-1,-1):
        for j,(x,z) in enumerate(states):
            p=float(policy(z,c)); q=np.zeros(2); pd={name:np.zeros(2) for name in names}
            for a in (0,1):
                r=float(transition(x,z,a,c)); q[a]=float(reward(x,z,a,c))+(1-r)*v[u+1,idx[x,0]]+r*v[u+1,idx[x,1]]
                for name in names: pd[name][a]=(1-r)*d[name][u+1,idx[x,0]]+r*d[name][u+1,idx[x,1]]
            v[u,j]=(1-p)*q[0]+p*q[1]
            for name in names: d[name][u,j]=p*(1-p)*g(name,x)*(q[1]-q[0])+(1-p)*pd[name][0]+p*pd[name][1]
    truth={name:np.array([dist[u]@d[name][u]/(T-u) for u in range(T)]) for name in names}
    return dict(idx=idx,d=d,truth=truth)

def tilted_value(c,name,epsilon):
    states=[(x,z) for x in (-1,1) for z in (0,1)]; idx={s:j for j,s in enumerate(states)}
    dist=np.full(4,.25); value=0.
    for u in range(c["horizon"]):
        next_dist=np.zeros(4)
        for j,(x,z) in enumerate(states):
            p=float(policy(z,c)); q=expit(np.log(p/(1-p))+epsilon*g(name,x))
            for a,pa in ((0,1-q),(1,q)):
                value += dist[j]*pa*float(reward(x,z,a,c))/c["horizon"]
                r=float(transition(x,z,a,c)); next_dist[idx[x,0]]+=dist[j]*pa*(1-r); next_dist[idx[x,1]]+=dist[j]*pa*r
        dist=next_dist
    return value

def paths(rng,x,z,c,which):
    n,T=len(x),c["horizon"]; s=np.zeros((n,T),int); a=np.zeros((n,T),int); y=np.zeros((n,T),int); z=z.copy()
    for u in range(T):
        s[:,u]=z; p=policy(z,c) if which=="behavior" else np.full(n,.5); a[:,u]=rng.binomial(1,p)
        y[:,u]=rng.binomial(1,reward(x,z,a[:,u],c)); z=rng.binomial(1,transition(x,z,a[:,u],c))
    return dict(states=s,actions=a,outcomes=y)
def cee(data,z):
    keep=data["states"]==z; a=data["actions"]; y=data["outcomes"]
    return float(y[keep&(a==1)].mean()-y[keep&(a==0)].mean())
def replicate(rng,c,e,names):
    n,T=c["n"],c["horizon"]; x=np.where(rng.random(n)<.5,-1,1); z=rng.binomial(1,.5,n)
    mrt=paths(rng,x,z,c,"mrt"); obs=paths(rng,x,z,c,"behavior"); ref=paths(rng,x,z,c,"reference")
    m=dict(cee_state0=cee(mrt,0),cee_state1=cee(mrt,1),behavior_gain=float(obs["outcomes"].mean()-ref["outcomes"].mean())); curves={}
    for name in names:
        curve=np.zeros(T)
        for u in range(T):
            ix=np.fromiter((e["idx"][int(x[i]),int(obs["states"][i,u])] for i in range(n)),int,count=n)
            curve[u]=np.mean(e["d"][name][u,ix])/(T-u)
        curves[name]=curve; m[f"theta_{name}_t1"]=float(curve[0])
    return m,curves

ROWS=[("State 0 proximal excursion effect","cee_state0","Homogeneous proximal benefit"),("State 1 proximal excursion effect","cee_state1","Attenuated by mixing types"),("Long-run derivative at $t=1$, common $g=1$","theta_common_t1","Common upward tilt"),("Long-run derivative at $t=1$, personalized $g=X$","theta_personalized_t1","Type-adaptive tilt"),("Long-run value gain over the $0.5$ policy","behavior_gain","Behavior-policy contrast")]
def stats(x): x=np.asarray(x); return float(x.mean()),float(x.std(ddof=1))
def outputs(out,metrics,reps,curves,e,skip):
    fd,td=out/"figures",out/"tables"; fd.mkdir(parents=True,exist_ok=True); td.mkdir(parents=True,exist_ok=True)
    with (td/"sim_summary.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n"); w.writerow(["key","quantity","mean","mc_sd"])
        for label,key,_ in ROWS: mu,sd=stats(metrics[key]); w.writerow([key,label,f"{mu:.8f}",f"{sd:.8f}"])
    with (td/"sim_replicates.csv").open("w",newline="") as f: w=csv.DictWriter(f,fieldnames=list(reps[0]),lineterminator="\n"); w.writeheader(); w.writerows(reps)
    lines=["\\begin{tabular}{lrrl}","\\hline","Summary & Mean & MC s.d. & Interpretation \\\\","\\hline"]
    for label,key,note in ROWS: mu,sd=stats(metrics[key]); lines.append(f"{label} & {mu:.4f} & {sd:.4f} & {note} \\\\")
    lines += ["\\hline","\\end{tabular}"]; (td/"sim_summary.tex").write_text("\n".join(lines)+"\n")
    (td/"sim_table_caption.tex").write_text(
        "\\newcommand{\\SimMotivationTableCaption}{Monte Carlo summaries for the "
        "motivating personalized-policy example, "
        f"based on {len(reps)} Monte Carlo replicates.}}\n"
    )
    (td/"sim_figure_caption.tex").write_text(
        "\\newcommand{\\SimMotivationFigureCaption}{Time-varying derivatives of "
        "the remaining average utility under common "
        "and personalized future-path tilts. Solid lines are Monte Carlo means "
        "of replicate-specific averages, dashed lines are exact population "
        "derivatives from the finite-state recursion, and shaded regions are "
        "pointwise means plus or minus $1.96$ Monte Carlo standard deviations "
        "across replicates. They are variability bands, not standard errors for "
        "the Monte Carlo mean.}\n"
    )
    summaries={}; fields=["time"]
    for name,rs in curves.items():
        mat=np.vstack(rs); mu=mat.mean(0); sd=mat.std(0,ddof=1); summaries[name]=dict(mean=mu,sd=sd,lo=mu-1.96*sd,hi=mu+1.96*sd,truth=e["truth"][name]); fields += [f"{name}_{x}" for x in ("mean","mc_sd","lo","hi","truth")]
    with (td/"sim_time_series_summary.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n"); w.writeheader()
        for u in range(len(next(iter(summaries.values()))["mean"])):
            row={"time":u+1}
            for name,s in summaries.items(): row.update({f"{name}_mean":s["mean"][u],f"{name}_mc_sd":s["sd"][u],f"{name}_lo":s["lo"][u],f"{name}_hi":s["hi"][u],f"{name}_truth":s["truth"][u]})
            w.writerow(row)
    if not skip:
        from reportlab.lib.colors import HexColor
        from reportlab.pdfgen.canvas import Canvas
        width,height=590,346; left,right,bottom,top=62,20,52,44
        ymin=min(float(s["lo"].min()) for s in summaries.values()); ymax=max(float(s["hi"].max()) for s in summaries.values())
        span=ymax-ymin
        pad=.08*(span if span>0 else max(1.,abs(ymin))); ymin-=pad; ymax+=pad
        time_count=len(next(iter(summaries.values()))["mean"])
        sx=lambda u:left+(u-1)*(width-left-right)/(time_count-1) if time_count>1 else (left+width-right)/2
        sy=lambda y:bottom+(y-ymin)*(height-bottom-top)/(ymax-ymin)
        cv=Canvas(
            str(fd/"sim_future_path_effects.pdf"),
            pagesize=(width,height),
            invariant=1,
        )
        cv.setFillColor(HexColor("#FFFFFF")); cv.rect(0,0,width,height,stroke=0,fill=1)
        cv.setFillColor(HexColor("#333333"))
        cv.setFont("Helvetica-Bold",12); cv.drawCentredString(width/2,height-22,"Time-varying future-path incremental effects")
        cv.setFont("Helvetica",9); cv.drawCentredString((left+width-right)/2,16,"Starting decision time t")
        cv.saveState(); cv.translate(14,(bottom+height-top)/2); cv.rotate(90); cv.drawCentredString(0,0,"Derivative of future average utility"); cv.restoreState()
        cv.setStrokeColor(HexColor("#999999")); cv.rect(left,bottom,width-left-right,height-bottom-top,stroke=1,fill=0)
        cv.setFont("Helvetica",7); cv.setFillColor(HexColor("#333333"))
        for u in np.unique(np.rint(np.linspace(1,len(next(iter(summaries.values()))["mean"]),5)).astype(int)):
            cv.line(sx(u),bottom,sx(u),bottom-3); cv.drawCentredString(sx(u),bottom-12,str(u))
        for val in np.linspace(ymin,ymax,5):
            cv.line(left-3,sy(val),left,sy(val)); cv.drawRightString(left-6,sy(val)-2,f"{val:.3f}")
        if ymin<0<ymax: cv.setDash(2,2); cv.line(left,sy(0),width-right,sy(0)); cv.setDash()
        for name,color,label in (("common","#4d4d4d","Common direction g=1"),("personalized","#0072B2","Personalized direction g=X")):
            s=summaries[name]; path=cv.beginPath(); path.moveTo(sx(1),sy(s["lo"][0]))
            for u,y in enumerate(s["lo"],1): path.lineTo(sx(u),sy(y))
            for u,y in reversed(list(enumerate(s["hi"],1))): path.lineTo(sx(u),sy(y))
            path.close(); cv.saveState(); cv.setFillColor(HexColor(color)); cv.setFillAlpha(.13); cv.drawPath(path,stroke=0,fill=1); cv.restoreState()
            cv.setStrokeColor(HexColor(color)); cv.setLineWidth(1.8); p=cv.beginPath(); p.moveTo(sx(1),sy(s["mean"][0]))
            for u,y in enumerate(s["mean"],1): p.lineTo(sx(u),sy(y))
            cv.drawPath(p)
            if time_count==1:
                cv.line(sx(1),sy(s["lo"][0]),sx(1),sy(s["hi"][0]))
                cv.circle(sx(1),sy(s["mean"][0]),2,stroke=1,fill=0)
            cv.setDash(3,2); cv.setLineWidth(.8); p=cv.beginPath(); p.moveTo(sx(1),sy(s["truth"][0]))
            for u,y in enumerate(s["truth"],1): p.lineTo(sx(u),sy(y))
            cv.drawPath(p)
            if time_count==1: cv.line(sx(1)-4,sy(s["truth"][0]),sx(1)+4,sy(s["truth"][0]))
            cv.setDash()
        cv.setFont("Helvetica",8); cv.setFillColor(HexColor("#4d4d4d")); cv.drawString(left+8,height-top+10,"Common g=1")
        cv.setFillColor(HexColor("#0072B2")); cv.drawString(left+78,height-top+10,"Personalized g=X")
        cv.setFillColor(HexColor("#333333")); cv.drawRightString(width-right,height-top+10,"solid: MC mean; dashed: exact")
        cv.showPage(); cv.save()

def parse_names(raw):
    names=[x.strip() for x in raw.split(",") if x.strip()]; bad=sorted(set(names)-set(NAMES))
    if bad: raise argparse.ArgumentTypeError(f"Unknown direction(s): {', '.join(bad)}; choose from {', '.join(NAMES)}")
    if not names or len(names)!=len(set(names)):
        raise argparse.ArgumentTypeError("Directions must be nonempty and must not contain duplicates")
    return names
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def reproduction_argv(args):
    """Record normalized arguments without losing output paths or plot options."""
    argv = [
        "python3", "aim1_simulation_example/simulate_future_path_motivation.py",
        "--n", str(args.n), "--t", str(args.horizon),
        "--r", str(args.replicates), "--seed", str(args.seed),
        "--directions", ",".join(args.directions), "--out", str(args.out),
    ]
    if args.skip_plots:
        argv.append("--skip-plots")
    return argv


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--n",type=int,default=CFG["n"]); p.add_argument("--t",type=int,dest="horizon",default=CFG["horizon"]); p.add_argument("--r",type=int,dest="replicates",default=CFG["replicates"]); p.add_argument("--seed",type=int,default=CFG["seed"]); p.add_argument("--directions",type=parse_names,default=list(NAMES)); p.add_argument("--out",type=Path,default=Path("aim1_simulation_example/paper_run/future_path")); p.add_argument("--skip-plots",action="store_true"); a=p.parse_args()
    if a.n<1 or a.horizon<1 or a.replicates<2:
        p.error("Require --n >= 1, --t >= 1, and --r >= 2 for Monte Carlo standard deviations")
    if set(a.directions)!=set(NAMES): p.error("Paper-facing outputs require common and personalized directions")
    out=a.out.resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        p.error("Output directory must be new or empty; choose a fresh path to preserve previous results")
    c=dict(CFG,n=a.n,horizon=a.horizon,replicates=a.replicates,seed=a.seed); e=exact(c,a.directions)
    eps=1e-5; checks={name:(tilted_value(c,name,eps)-tilted_value(c,name,-eps))/(2*eps) for name in a.directions}
    for name in a.directions:
        if not np.isclose(checks[name],e["truth"][name][0],rtol=2e-7,atol=2e-9): raise RuntimeError(f"Finite-difference check failed for {name}")
    metrics={}; curves={name:[] for name in a.directions}; reps=[]; master=np.random.default_rng(a.seed)
    for r in range(a.replicates):
        m,cs=replicate(np.random.default_rng(master.integers(1,2**63-1)),c,e,a.directions)
        if not all(np.all(np.isfinite(value)) for value in (*m.values(),*cs.values())):
            raise RuntimeError(f"Replicate {r+1} has nonfinite summaries; increase --n or --t to populate proximal comparison groups")
        reps.append(dict(replicate=r+1,**m))
        for key,val in m.items(): metrics.setdefault(key,[]).append(val)
        for name in a.directions: curves[name].append(cs[name])
        if (r+1)%100==0: print(f"Completed {r+1}/{a.replicates} replicates")
    outputs(out,metrics,reps,curves,e,a.skip_plots)
    files=[out/"tables"/name for name in ("sim_summary.csv","sim_summary.tex","sim_table_caption.tex","sim_figure_caption.tex","sim_replicates.csv","sim_time_series_summary.csv")]
    if not a.skip_plots: files.append(out/"figures"/"sim_future_path_effects.pdf")
    try: commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True,stderr=subprocess.DEVNULL).strip()
    except Exception: commit=None
    command_argv = reproduction_argv(a)
    cmd = shlex.join(command_argv)
    manifest=dict(script="aim1_simulation_example/simulate_future_path_motivation.py",script_sha256=digest(Path(__file__).resolve()),command=cmd,command_argv=command_argv,git_commit_at_generation=commit,config=c,utility="U_t=(T-t+1)^{-1} sum_{v=t}^T Y_{v+1}",directions=dict(common="g_u(X,Z_u)=1",personalized="g_u(X,Z_u)=X"),finite_difference_check=dict(epsilon=eps,central_differences=checks,recursion_derivatives={name:float(e["truth"][name][0]) for name in a.directions}),band_definition="pointwise mean plus/minus 1.96 Monte Carlo standard deviations",outputs={str(x.relative_to(out)):digest(x) for x in files}); (out/"run_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({k:stats(v) for k,v in metrics.items()},indent=2))
if __name__=="__main__": main()
