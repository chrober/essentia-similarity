#!/usr/bin/env node
// Historical evidence renderer: only archived aggregates and exact original R7 table.
import {readFileSync,writeFileSync,mkdirSync,readdirSync} from "node:fs";
import {createHash} from "node:crypto";
import {fileURLToPath} from "node:url";
import {join,dirname} from "node:path";
function render(reports, r7) {
  const h=reports["data/hybrid-retrieval.json"], p=reports["data/human-pilot-replay.json"], ab=reports["engineering-data/projection-ab-report.json"], io=reports["engineering-data/pi-io-profile-20261215-172640-8caaa120.json"], ph=reports["engineering-data/pi-phase-timing.json"], pr=reports["engineering-data/projection-report.json"];
  const out={}, entries=[];
  const e=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
  const num=(v,d=2)=>Number(v.toFixed(d)).toString();
  const text=(x,y,s,attr="")=>`<text x="${num(x,3)}" y="${num(y,3)}" ${attr}>${e(s)}</text>`;
  const rect=(x,y,w,ht,fill,attr="")=>`<rect x="${num(x,3)}" y="${num(y,3)}" width="${num(w,3)}" height="${num(ht,3)}" fill="${fill}" ${attr}/>`;
  const line=(x,y,x2,y2,stroke="#d4dce4",attr="")=>`<line x1="${num(x,3)}" y1="${num(y,3)}" x2="${num(x2,3)}" y2="${num(y2,3)}" stroke="${stroke}" ${attr}/>`;
  const circle=(x,y,r,fill)=>`<circle cx="${num(x,3)}" cy="${num(y,3)}" r="${r}" fill="${fill}"/>`;
  const check=(c,msg)=>{if(!c)throw Error(msg)};
  const color=["#426a9a","#087f8c","#b85f37","#7466a7","#64748b","#a1782d","#4b8666","#a84e78","#8b6a53","#516882"];
  const source=(file)=>file;
  const labels={
    bliss_static_squared_euclidean:"Bliss23", "genre:affine_cosine_v1":"Genre cosine", "genre:affine_centered_cosine_v1":"Genre CC", "genre:weighted_jaccard_v1":"Genre Jaccard",
    "moodtheme:affine_cosine_v1":"Mood cosine","moodtheme:affine_centered_cosine_v1":"Mood CC","moodtheme:weighted_jaccard_v1":"Mood Jaccard",
    genre_mood_midrank_mean_v1:"G+M midrank",genre_mood_minmax_mean_v1:"G+M minmax",bliss_genre_mood_midrank_mean_v1:"B+G+M midrank",bliss_genre_mood_minmax_mean_v1:"B+G+M minmax",
    bliss_only_v1:"Bliss only",genre_only_v1:"Genre only",mood_only_v1:"Mood only",essentia_interleave_v1:"Essentia union",hybrid_interleave_v1:"Hybrid union",
    genre_cosine:"Genre cosine",genre_centered_cosine:"Genre CC",mood_cosine:"Mood cosine",mood_centered_cosine:"Mood CC",embedding_cosine:"Embedding1280",
    global_genre_mood_equal:"Genre+Mood",global_genre_audio_equal:"Genre+Embedding",global_mood_audio_equal:"Mood+Embedding",global_genre_mood_audio_equal:"G+M+Embedding"
  };
  const names=x=>labels[x]??x;
  const humanObjectives=["genre_similarity_1to5","mood_energy_similarity_1to5","timbre_similarity_1to5","next_track_suitability_1to5"];
  const objectiveNames=["Genre/style","Mood/energy","Timbre","Next-track"];
  const humanMethods=["bliss_static_squared_euclidean",...Object.keys(p.music_11.matched_all_methods).filter(k=>k!=="bliss_static_squared_euclidean")];
  const retrieval="237 tracks · 10 seeds · 236 candidates per seed · exploratory, not human relevance";
  const human="One listener · selected pairs · exploratory, no independent validation";
  const tech="Engineering measurements · not musical quality or actual host deadline qualification";
  function svg(file,title,subtitle,w,ht,body,foot,src) {
    check(!out[file],"duplicate file");
    out[file]=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${ht}" viewBox="0 0 ${w} ${ht}" role="img" aria-labelledby="title description">\n<title id="title">${e(title)}</title><desc id="description">${e(subtitle+" — "+foot)}</desc>\n<style>text{font-family:Arial,Helvetica,sans-serif;font-size:12px;fill:#253247}.title{font-size:23px;font-weight:700}.sub{fill:#526477;font-size:13px}.tick{font-size:11px}.value{font-size:12px;font-variant-numeric:tabular-nums}</style>\n${rect(0,0,w,ht,"#fff")}\n${text(24,33,title,'class="title"')}\n${text(24,54,subtitle,'class="sub"')}\n${body.join("\n")}\n${text(24,ht-15,foot,'class="sub"')}\n</svg>\n`;
    entries.push({file,title,source:src});
  }
  function shade(v,min,max) {
    if(v===null)return "#d1d5db";
    check(Number.isFinite(v)&&v>=min-1e-8&&v<=max+1e-8,"out of range heat value");
    const a=[249,250,247], b=v<0?[42,91,157]:[187,77,43];
    const t=Math.max(0,Math.min(1,Math.abs(v)/(v<0?-min:max)));
    return "#"+a.map((x,i)=>Math.round(x+(b[i]-x)*t).toString(16).padStart(2,"0")).join("");
  }
  function heat(file,title,subtitle,rows,cols,m,{min=0,max=100,d=1,unit="",foot=retrieval,src="data/hybrid-retrieval.json"}={}) {
    check(m.length===rows.length&&m.every(r=>r.length===cols.length),"matrix shape");
    const left=Math.max(195,Math.max(...rows.map(s=>s.length))*7+20), top=140, cw=Math.max(86,Math.max(...cols.map(s=>s.length))*7+12), ch=29;
    const w=Math.max(820,left+cols.length*cw+32),ht=top+rows.length*ch+76,p=[];
    cols.forEach((s,j)=>p.push(text(left+(j+.5)*cw,top-12,s,'text-anchor="middle" class="tick"')));
    rows.forEach((s,i)=>{
      p.push(text(left-8,top+i*ch+19,s,'text-anchor="end"'));
      m[i].forEach((v,j)=>{
        const x=left+j*cw,y=top+i*ch;
        p.push(rect(x,y,cw-1,ch-1,shade(v,min,max)));
        p.push(text(x+cw/2,y+19,v===null?"n/a":v.toFixed(d)+unit,`text-anchor="middle" class="value" style="fill:${v!==null&&Math.abs(v)/(v<0?-min:max)>.67?"#fff":"#253247"}"`));
      });
    });
    const ly=top+rows.length*ch+11,lw=Math.min(300,w-left-90);
    for(let i=0;i<60;i++)p.push(rect(left+lw*i/60,ly,lw/60+.1,10,shade(min+(max-min)*i/59,min,max)));
    p.push(text(left,ly+24,num(min)+unit,'class="tick"'),text(left+lw,ly+24,num(max)+unit,'class="tick" text-anchor="end"'));
    svg(file,title,subtitle,w,ht,p,foot,src);
  }
  function ranges(file,title,subtitle,rows,{min=0,max=1,d=2,unit="",foot=retrieval,src="data/hybrid-retrieval.json",legend="Point = estimate; line = observed min–max",reference=null}={}) {
    const left=Math.max(245,Math.max(...rows.map(x=>x.label.length))*7+18),w=Math.max(900,left+625),top=98,ch=28,ht=top+rows.length*ch+66;
    const right=w-132, X=v=>left+(right-left)*(v-min)/(max-min),p=[];
    p.push(text(left,76,legend,'class="tick"'));
    for(let i=0;i<=5;i++){const v=min+(max-min)*i/5;p.push(line(X(v),top,X(v),ht-49,v===0?"#8795a5":"#e4e9ef"),text(X(v),ht-32,num(v,d)+unit,'class="tick" text-anchor="middle"'));}
    if(reference!==null)p.push(line(X(reference),top,X(reference),ht-49,"#b85f37",'stroke-dasharray="5 4" stroke-width="2"'));
    rows.forEach((r,i)=>{
      const y=top+i*ch+ch/2;
      p.push(text(left-10,y+4,r.label,'text-anchor="end"'));
      if(r.value===null){p.push(text(right+9,y+4,"n/a",'class="value"'));return;}
      check(Number.isFinite(r.value)&&r.value>=min-1e-8&&r.value<=max+1e-8,"invalid estimate");
      const col=color[r.group??0];
      if(r.lo!==undefined){check(r.lo<=r.hi&&r.lo>=min-1e-8&&r.hi<=max+1e-8,"invalid range");p.push(line(X(r.lo),y,X(r.hi),y,col,'stroke-width="2.5"'),line(X(r.lo),y-4,X(r.lo),y+4,col),line(X(r.hi),y-4,X(r.hi),y+4,col));}
      p.push(circle(X(r.value),y,4.5,col),text(right+9,y+4,r.value.toFixed(d)+unit,'class="value"'));
    });
    svg(file,title,subtitle,w,ht,p,foot,src);
  }
  function bars(file,title,subtitle,rows,{max=100,d=1,unit="",foot=retrieval,src="data/hybrid-retrieval.json",series=["Value"]}={}){
    const left=Math.max(210,Math.max(...rows.map(r=>r.label.length))*7+20),w=Math.max(920,left+650),right=w-90,top=100,ch=Math.max(28,series.length*17+10),ht=top+rows.length*ch+65,p=[],X=v=>left+(right-left)*v/max;
    series.forEach((s,i)=>p.push(rect(left+170*i,70,12,12,color[i]),text(left+170*i+17,80,s,'class="tick"')));
    for(let i=0;i<=5;i++){const v=max*i/5;p.push(line(X(v),top,X(v),ht-49),text(X(v),ht-32,num(v,d)+unit,'class="tick" text-anchor="middle"'));}
    rows.forEach((r,i)=>{const y=top+i*ch;p.push(text(left-8,y+ch*.55,r.label,'text-anchor="end"'));r.values.forEach((v,j)=>{if(v===null)return;check(Number.isFinite(v)&&v>=0&&v<=max+1e-8,"invalid bar");const yy=y+5+j*17;p.push(rect(left,yy,X(v)-left,12,color[j]),text(X(v)+5,yy+10,v.toFixed(d)+unit,'class="value"'));});});
    svg(file,title,subtitle,w,ht,p,foot,src);
  }
  const methods=Object.keys(h.methods);
  check(methods.length===7&&h.comparisons.length===21&&h.top_k===20,"retrieval contract");
  function symmetric(items,value,diag){
    return methods.map(a=>methods.map(b=>a===b?diag:value(items.find(x=>(x.left===a&&x.right===b)||(x.left===b&&x.right===a)))));
  }
  heat("retrieval-top20-overlap.svg","Independent retrieval — shared Top-20 tracks","Mean intersection count; diagonal = 20 by definition",methods.map(names),methods.map(names),symmetric(h.comparisons,x=>x.overlap_count.mean,20),{max:20});
  heat("retrieval-rank-agreement.svg","Complete-ranking agreement","Mean per-query tie-aware Spearman; diagonal = 1",methods.map(names),methods.map(names),symmetric(h.full_ranking_fusion.correlations,x=>x.spearman.mean,1),{min:-1,max:1,d:3});
  const poolSizes=[...new Set(h.candidate_pool_recall.map(x=>x.bliss_pool_size))].sort((a,b)=>a-b);
  for(const field of ["mean","min","max"])heat(`retrieval-pool-recall-${field}.svg`,`Bliss-prefix recall — ${field}`,"Share of independent Essentia Top-20 recovered by the Bliss prefix",methods.slice(1).map(names),poolSizes.map(String),methods.slice(1).map(k=>poolSizes.map(b=>100*h.candidate_pool_recall.find(x=>x.method===k&&x.bliss_pool_size===b).recall_fraction[field])),{unit:"%"});
  ranges("retrieval-rank-vs-bliss.svg","Agreement with static Bliss","Mean and observed query range of complete-ranking Spearman",h.full_ranking_fusion.correlations.filter(x=>x.left===methods[0]||x.right===methods[0]).map(x=>({label:names(x.left===methods[0]?x.right:x.left),value:x.spearman.mean,lo:x.spearman.min,hi:x.spearman.max})),{min:-1,max:1,d:3});
  heat("retrieval-fusion-overlap.svg","Fixed query-local fusion","Mean Top-20 intersection against each single-method reference",h.full_ranking_fusion.fusions.map(x=>names(x.method)),methods.map(names),h.full_ranking_fusion.fusions.map(x=>methods.map(k=>x.comparisons.find(y=>y.reference===k).overlap_count.mean)),{max:20});
  const budgets=h.hybrid_candidate_budgets.budgets.flatMap(b=>b.strategies.map(s=>({label:`D=${b.candidate_budget} · ${names(s.strategy)}`,s})));
  const targets=budgets[0].s.targets.map(x=>x.target);
  for(const field of ["mean","min"])heat(`retrieval-hybrid-budget-${field}.svg`,`Matched candidate budgets — ${field} recall`,"Four budgets × five strategies × seven reference targets; full-universe target recovery",budgets.map(x=>x.label),targets.map(names),budgets.map(x=>targets.map(k=>100*x.s.targets.find(t=>t.target===k).recall_fraction[field])),{unit:"%"});
  heat("retrieval-hybrid-budget-delta.svg","Candidate budget — change relative to Bliss-only","Mean recovered Top-20 count difference on matched queries",budgets.map(x=>x.label),targets.map(names),budgets.map(x=>targets.map(k=>x.s.targets.find(t=>t.target===k).paired_delta_vs_bliss_count.mean)),{min:-20,max:20});
  const strategyRows=budgets.map(x=>({label:x.label,values:[Object.values(x.s.source_draws).reduce((s,z)=>s+z.mean,0),x.s.duplicate_draws.mean]}));
  bars("retrieval-source-draws.svg","Candidate-admission source reads","Inspected ordered source entries and skipped duplicates; not measured CPU work",strategyRows,{max:500,series:["Total draws","Duplicate draws"]});
  ranges("retrieval-observed-timing.svg","Observed full-ranking retrieval timing","Internal geometry/retrieval vs fresh process wall time; different execution paths",methods.flatMap(k=>[["Internal",h.methods[k].geometry_or_retrieval_ms,0],["Fresh process",h.methods[k].fresh_process_wall_ms,1]].filter(x=>x[1]!==null).map(([label,v,group])=>({label:names(k)+" · "+label,value:v.median,lo:v.min,hi:v.max,group}))),{max:Math.ceil(Math.max(...methods.map(k=>h.methods[k].fresh_process_wall_ms?.max??0))/20)*20,unit:" ms",legend:"Point = median; line = observed min–max; no controlled cache comparison",foot:"Observed Windows runner timing; not a production performance comparison"});
  const hf="data/human-pilot-replay.json";
  for(const [key,title,n] of [["full_12","All 12 pairs",12],["music_11","Music-only 11 pairs",11]]){
    check(p[key].matched_all_methods_pairs===n,"human matched coverage");
    const m=p[key].matched_all_methods;
    heat(`human-${key}-correlations.svg`,title+" — rank agreement with ratings","Matched-all-methods Spearman; four distinct rating objectives",humanMethods.map(names),objectiveNames,humanMethods.map(k=>humanObjectives.map(o=>m[k][o].spearman)),{min:-1,max:1,d:3,foot:human,src:hf});
  }
  heat("human-nonmusic-exclusion-shift.svg","Sensitivity to the declared nonmusic pair","Music11 minus full12 Spearman; not a new experiment",humanMethods.map(names),objectiveNames,humanMethods.map(k=>humanObjectives.map(o=>p.music_11.matched_all_methods[k][o].spearman-p.full_12.matched_all_methods[k][o].spearman)),{min:-1,max:1,d:3,foot:human,src:hf});
  // The full-cohort estimate need not fall within deletion estimates; draw it independently.
  for(const [key,title] of [["full_12","Full 12"],["music_11","Music-only 11"]]){
    const m=p[key].matched_all_methods;
    humanObjectives.forEach((o,i)=>ranges(`human-${key}-loo-${i+1}.svg`,`${title} — ${objectiveNames[i]}`,"Full-scope estimate and range after deleting one pair",humanMethods.map((k,j)=>({label:names(k),value:m[k][o].spearman,lo:m[k][o].loo_spearman.min,hi:m[k][o].loo_spearman.max,group:j===0?0:1})),{min:-1,max:1,d:3,foot:human,src:hf,legend:"Point = full-scope rho; line = deletion extrema, NOT a confidence interval"}));
  }
  const rsrc="originals/bliss-mood-poc/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md";
  const rrows=r7.split("\n").filter(l=>l.startsWith("| ")).map(l=>l.split("|").slice(1,-1).map(s=>s.trim().replaceAll("**","")));
  const rtop=rrows.filter(r=>r.length===7&&r.slice(1).every(x=>/^\d+\.\d+%$/.test(x)));
  check(rtop.length===7,"R7 original table changed");
  const rn=rtop.map(r=>r[0].replace(" Euclidean",""));
  const rv=rtop.map(r=>r.slice(1).map(parseFloat));
  // One additional representation is published as prose rather than a table.
  const oldMood=r7.match(/Old-training-mean-centered Mood cosine scores ([\d.]+)%, ([\d.]+)%, ([\d.]+)% at Mood @5\/10\/20; ([\d.]+)%, ([\d.]+)%, ([\d.]+)% at Genre @5\/10\/20/);
  check(oldMood,"R7 prose values missing");
  rn.push("Old-fit centered Mood cosine");rv.push(oldMood.slice(1).map(Number));
  const rfoot="240 songs · 239 candidates/query · 30 Oct 2026 · rounded original documented results";
  const rcols=["Mood @5","Mood @10","Mood @20","Genre @5","Genre @10","Genre @20"];
  heat("r7-teacher-neighbors.svg","R7 — teacher-neighbor overlap","All documented representations; same-head teacher agreement is circular",rn,rcols,rv,{unit:"%",d:2,foot:rfoot,src:rsrc});
  heat("r7-student-neighbor-deltas.svg","R7 — changes relative to original Bliss","Percentage-point differences for the old-fit scaled, Ridge and PLS students",rn.slice(1,4),rcols,rv.slice(1,4).map(r=>r.map((v,i)=>v-rv[0][i])),{min:-5,max:5,d:2,unit:" pp",foot:rfoot,src:rsrc});
  const global=rrows.filter(r=>r.length===5&&/^[\d.]+$/.test(r[1])&&/^\[[+-]/.test(r[4]));
  check(global.length===3,"R7 bootstrap table changed");
  const diffs=global.map(r=>{const [lo,hi]=r[4].match(/[+-]?\d+\.\d+/g).map(Number);return {label:r[0],value:Number(r[3]),lo,hi};});
  ranges("r7-global-spearman-delta.svg","R7 — global teacher-distance change","Paired song-group bootstrap percentile intervals; exploratory post-hoc",diffs,{min:-.1,max:.1,d:4,foot:rfoot,src:rsrc,legend:"Point = reported delta; line = 95% exploratory bootstrap interval"});
  bars("r7-global-spearman.svg","R7 — global teacher-distance agreement","Pair-rank correlation can improve while local neighborhoods worsen",global.map(r=>({label:r[0],values:[Number(r[1]),Number(r[2])]})),{max:1,d:4,series:["Original Bliss","Frozen candidate"],foot:rfoot,src:rsrc});
  const ef="engineering-data/projection-ab-report.json";
  check(ab.native_signal_confidence_bitwise_equal===true&&!ab.host_deadlines_exercised,"AB contract");
  bars("engineering-projection-size.svg","Lossless consumer projection","Database bytes expressed in MiB; exact consumer row/type equality",[{label:"Original",values:[pr.source_bytes/1048576]},{label:"Projection",values:[pr.projection_bytes/1048576]}],{max:300,d:2,unit:" MiB",series:["Snapshot size"],foot:tech,src:"engineering-data/projection-report.json"});
  for(const key of ["prepare_ms","session_ms"]){
    const rows=ab.groups.flatMap(g=>Object.entries(g.variants).map(([name,v])=>({label:`${g.anchors} anchor(s) · ${name}`,value:v.median_ms[key],lo:Math.min(...v.samples.map(s=>s[key])),hi:Math.max(...v.samples.map(s=>s[key])),group:name==="original"?0:1})));
    ranges(`engineering-ab-${key}.svg`,key==="prepare_ms"?"Projection A/B — Prepare":"Projection A/B — full session","Three fresh paired repetitions per variant/group; SSH round trips",rows,{max:3500,d:1,unit:" ms",reference:key==="session_ms"?1500:null,foot:tech,src:ef,legend:key==="session_ms"?"Median and observed range; dashed line = 1500 ms reference, not tested host deadline":"Median and observed range"});
  }
  bars("engineering-ab-samples.svg","Projection A/B — individual sessions","All 12 physical observations, by anchor group and pair number",ab.groups.flatMap(g=>[0,1,2].map(i=>({label:`${g.anchors} anchor(s) · pair ${i+1}`,values:[g.variants.original.samples[i].session_ms,g.variants.projection.samples[i].session_ms]}))),{max:3500,d:1,unit:" ms",series:["Original","Projection"],foot:tech,src:ef});
  bars("engineering-baseline-phases.svg","Full-library baseline — phase timing","Phase medians shown separately; they are not an additive session median",["describe_ms","prepare_ms","close_ms","reap_ms","session_ms"].map(k=>({label:k,values:ph.groups.map(g=>g.median_ms[k])})).concat([0,1,2].map(i=>({label:`Score batch ${i+1}`,values:ph.groups.map(g=>g.median_score_batch_ms[i])}))),{max:3500,d:1,unit:" ms",series:["1 anchor","32 anchors"],foot:tech,src:"engineering-data/pi-phase-timing.json"});
  bars("engineering-io-hash.svg","Physical Pi — read vs SHA-256","Three remote samples; sha256sum is not the native Rust hashing backend",["read","sha256"].flatMap(op=>io.samples.filter(s=>s.operation===op).map(s=>({label:`${op} · repeat ${s.repeat}`,values:[s.pi_elapsed_ms,s.ssh_wall_ms]}))),{max:6000,d:1,unit:" ms",series:["Pi elapsed","SSH wall"],foot:"Warm or unspecified cache; /proc/uptime 10 ms resolution; not cold SD-card throughput",src:"engineering-data/pi-io-profile-20261215-172640-8caaa120.json"});
  const smokeNames=["guidance-real-sidecar-smoke.json","guidance-real-sidecar-smoke-pi.json"];
  bars("engineering-earlier-smoke.svg","Earlier native sidecar smoke sessions","2 anchors, 200 candidates; local session versus SSH session, not a speed comparison",smokeNames.map((file,i)=>{const a=reports["engineering-data/"+file];return {label:i===0?"Local native":"Pi via SSH",values:[1000*(i===0?a.native_session_seconds:a.ssh_session_seconds)]}}),{max:1000,d:1,unit:" ms",foot:tech,src:smokeNames.map(x=>"engineering-data/"+x).join(" + ")});
  return {out,entries};
}
const root=dirname(fileURLToPath(import.meta.url));
const args=process.argv.slice(2);
if(args.length&&(args.length!==1||args[0]!=="--check"))throw Error("usage: node generate_history_figures.mjs [--check]");
const checkOnly=args[0]==="--check";
const hash=(b,alg="sha256")=>createHash(alg).update(b).digest("hex");
const reports={};
for(const group of ["data","engineering-data"]){
 for(const row of readFileSync(join(root,group,"SHA256SUMS"),"utf8").trim().split(/\r?\n/)){
  const [digest,name]=row.split("  ");
  if(!/^[a-f0-9]{64}$/.test(digest)||!/^[-a-zA-Z0-9_.]+\.json$/.test(name))throw Error("invalid checksum row");
  const raw=readFileSync(join(root,group,name));
  if(hash(raw)!==digest)throw Error("source checksum mismatch: "+name);
  reports[group+"/"+name]=JSON.parse(raw.toString("utf8").replace(/^\uFEFF/,""));
 }
}
const rpath="originals/bliss-mood-poc/docs/wp3-r7-real-results-and-next-quality-gate-20261030.md";
const r7=readFileSync(join(root,rpath));
if(hash(Buffer.concat([Buffer.from("blob "+r7.length+"\0"),r7]),"sha1")!=="48c9627940e7e64b9cd7ea808b91f76a535848f0")throw Error("R7 original source drift");
const {out,entries}=render(reports,r7.toString("utf8"));
out["manifest.json"]=JSON.stringify({schema:"historical-figure-manifest-v1",figures:entries},null,2)+"\n";
const target=join(root,"figures");
if(!checkOnly)mkdirSync(target,{recursive:true});
for(const [name,content] of Object.entries(out)){
 const path=join(target,name);
 if(checkOnly){if(readFileSync(path,"utf8")!==content)throw Error("figure drift: "+name);}
 else writeFileSync(path,content,"utf8");
}
if(JSON.stringify(readdirSync(target).sort())!==JSON.stringify(Object.keys(out).sort()))throw Error("unexpected figure directory contents");
console.log((checkOnly?"Verified ":"Generated ")+entries.length+" historical SVG figures.");
