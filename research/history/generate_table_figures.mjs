#!/usr/bin/env node
import {readFileSync,writeFileSync,mkdirSync,readdirSync} from "node:fs";
import {createHash} from "node:crypto";
import {fileURLToPath} from "node:url";
import {join,dirname} from "node:path";
function renderTables(documents) {
  const out={}, entries=[];
  const e=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
  const require=(v,msg)=>{if(!v)throw Error(msg)};
  const original=f=>"originals/bliss-mood-poc/docs/"+f;
  // Read only rows belonging to the explicitly identified original table.
  function table(s,header,n) {
    const lines=s.split("\n"), i=lines.findIndex(l=>l.startsWith("| "+header+" |"));
    require(i>=0,"missing table: "+header);
    let j=i+2, result=[];
    while(j<lines.length&&lines[j].startsWith("| ")){
      const row=lines[j++].split("|").slice(1,-1).map(x=>x.trim().replaceAll("**",""));
      require(row.length===n,"table width: "+header);result.push(row);
      // The excerpt preserves adjacent table headers; stop at the next separator.
      if(j+1<lines.length&&/^\| *---/.test(lines[j+1]))break;
    }
    return result;
  }
  function figure(file,title,subtitle,rs,cs,m,{min=0,max=1,decimals=4,suffix="",foot,source}) {
    require(rs.length===m.length&&m.every(r=>r.length===cs.length),"matrix shape");
    const l=Math.max(200,rs.reduce((n,s)=>Math.max(n,s.length),0)*7+25),cw=Math.max(100,cs.reduce((n,s)=>Math.max(n,s.length),0)*7+15),top=98,ch=32,w=Math.max(920,l+cs.length*cw+40),h=top+rs.length*ch+94;
    const tx=(x,y,s,a="")=>`<text x="${x}" y="${y}" ${a}>${e(s)}</text>`;
    const box=(x,y,width,height,fill)=>`<rect x="${x}" y="${y}" width="${width}" height="${height}" fill="${fill}"/>`;
    function shade(v){
      require(Number.isFinite(v)&&v>=min&&v<=max,"cell outside declared domain: "+v);
      const t=Math.abs(v)/(v<0?-min:max);
      const n=[249,250,247],c=v<0?[42,91,157]:[187,77,43];
      return "#"+n.map((a,i)=>Math.round(a+(c[i]-a)*t).toString(16).padStart(2,"0")).join("");
    }
    const p=[box(0,0,w,h,"#fff"),tx(24,33,title,'class="title"'),tx(24,54,subtitle,'class="sub"')];
    cs.forEach((s,j)=>p.push(tx(l+(j+.5)*cw,top-12,s,'text-anchor="middle" class="tick"')));
    rs.forEach((s,i)=>{
      p.push(tx(l-8,top+i*ch+20,s,'text-anchor="end"'));
      m[i].forEach((v,j)=>{const x=l+j*cw,y=top+i*ch,t=Math.abs(v)/(v<0?-min:max);p.push(box(x,y,cw-1,ch-1,shade(v)),tx(x+cw/2,y+20,v.toFixed(decimals)+suffix,`text-anchor="middle" style="fill:${t>.67?"#fff":"#253247"}"`))});
    });
    const ly=top+rs.length*ch+13,lg=240;
    for(let i=0;i<60;i++)p.push(box(l+i*4,ly,4,10,shade(min+(max-min)*i/59)));
    p.push(tx(l,ly+24,String(min)+suffix,'class="tick"'),tx(l+lg,ly+24,String(max)+suffix,'text-anchor="end" class="tick"'),tx(24,h-15,foot,'class="sub"'));
    out[file]=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="title description">\n<title id="title">${e(title)}</title><desc id="description">${e(subtitle+" — "+foot)}</desc>\n<style>text{font-family:Arial,Helvetica,sans-serif;font-size:12px;fill:#253247;font-variant-numeric:tabular-nums}.title{font-size:23px;font-weight:700}.sub{fill:#526477;font-size:13px}.tick{font-size:11px}</style>\n${p.join("\n")}\n</svg>\n`;
    entries.push({file,title,source});
  }
  // Match a full header prefix so tables with identical widths cannot be confused.
  const e1="wp1-e1-verified-public-benchmark-evidence-20261030.md",ext=documents[e1],foot="October documented benchmark results; original workflow JSON unavailable; distinct tasks";
  const mtt=table(ext,"Method | Correct / 293",4);
  require(mtt.length===8,"MTT table mismatch");
  figure("mtt-majority.svg","MTT — majority agreement and coverage","293 decisive human triplets; triplet-local fusion is not global fusion",mtt.map(r=>r[0]),["Correct / 293","Method coverage"],mtt.map(r=>[100*Number(r[1])/293,parseFloat(r[3])]),{max:100,decimals:2,suffix:"%",foot,source:original(e1)});
  const fma=table(ext,"Method | P@5",4);
  require(fma.length===5,"FMA table mismatch");
  figure("fma-validation.svg","FMA — screened genre retrieval","80 distinct-artist VALIDATION tracks; official TEST untouched",fma.map(r=>r[0]),["P@5","mAP@10","nDCG@10"],fma.map(r=>r.slice(1).map(Number)),{max:1,decimals:6,foot,source:original(e1)});
  const deam=table(ext,"Mood56 metric | VA Spearman",3);
  require(deam.length===7,"DEAM table mismatch");
  figure("deam-va.svg","DEAM — mood and valence/arousal agreement","240 screened queries; historical cutoff Jaccard has 216 valid queries",deam.map(r=>r[0]+" (n="+r[2]+")"),["VA Spearman"],deam.map(r=>[Number(r[1])]),{max:1,decimals:6,foot,source:original(e1)});
  const cc="wp1-e7-ccmsim-published-baselines-20261030.md",ca=table(documents[cc],"Published third-party model",4),cs=table(documents[cc],"Published method and target",3);
  require(ca.length===5&&cs.length===7,"CCMSim table mismatch");
  figure("ccmsim-published-models.svg","CCMSim — third-party published model excerpt","Five documented leaders of eleven original models; 1,130 human-rated pairs",ca.map(r=>r[0]),["Overall","Cultural","Recommendation"],ca.map(r=>r.slice(1).map(Number)),{min:-1,max:1,decimals:6,foot:"Published third-party scores only; not Bliss, Essentia or Lyrion model results",source:original(cc)});
  figure("ccmsim-strata.svg","CCMSim — published within/cross-source excerpt","Original documented method/objective subset; no inference on our models",cs.map(r=>r[0]),["Within (112)","Cross (1018)"],cs.map(r=>r.slice(1).map(Number)),{min:-1,max:1,decimals:6,foot:"Repeated clips and predominantly one annotator; not independent sample size",source:original(cc)});
  const w3="wp3-100-table-excerpt.md",s100=documents[w3],ass=table(s100,"Head | Bliss feature",5),mae=table(s100,"Teacher head | Train-mean baseline MAE",5),geom=table(s100,"Teacher head | Original Bliss Euclidean",5);
  require(ass.length===10&&mae.length===2&&geom.length===2,"100-song table mismatch");
  const f100="Previously explored 100 songs; 75 train /25 group-holdout; teacher proxy, not human truth";
  figure("wp3-100-associations.svg","WP3 — selected training associations and holdout","Ten train-selected relationships; class indices preserved, no guessed label mapping",ass.map(r=>r[0]+" / "+r[1]+" / class "+r[2]),["Train Spearman","Holdout Spearman"],ass.map(r=>r.slice(3).map(Number)),{min:-1,max:1,decimals:6,foot:f100,source:w3});
  figure("wp3-100-mae.svg","WP3 — held-out teacher output prediction","Lower MAE is better for teacher reconstruction; train-only preprocessing",mae.map(r=>r[0]),["Train mean","Ridge","PLS"],mae.map(r=>r.slice(1,4).map(Number)),{max:.025,decimals:9,foot:f100,source:w3});
  figure("wp3-100-geometry.svg","WP3 — held-out teacher distance agreement","300 dependent pairs; standardization alone degraded both comparisons",geom.map(r=>r[0]),["Raw Bliss","Scaled Bliss","Ridge student"],geom.map(r=>r.slice(1,4).map(Number)),{max:1,decimals:6,foot:f100,source:w3});
  const p3="wp2-p3-fictional-grouped-metric-learning-20261030.md",p4="wp2-p4-fictional-calibration-validation-20261030.md",t3=table(documents[p3],"Synthetic target | Method",7),t4=table(documents[p4],"Fictional target | Model used for calibrated Personal",7),cal=table(documents[p4],"Fictional target | Frozen raw General score",4);
  require(t3.length===6&&t4.length===4&&cal.length===2,"fictional table mismatch");
  const fictional="Synthetic features and judgments only; no real user model or musical quality claim";
  figure("wp2-p3-learning.svg","WP2-P3 — fictional learning curves","Held-out accuracy at fixed training label counts; two synthetic targets",t3.map(r=>r[0]+" / "+r[1]),["0","10","25","50","100"],t3.map(r=>r.slice(2).map(parseFloat)),{max:100,decimals:2,suffix:"%",foot:fictional,source:original(p3)});
  figure("wp2-p4-blend.svg","WP2-P4 — fictional calibrated blend","Sealed synthetic test accuracy; fixed General/Personal influence levels",t4.map(r=>r[0]+" / "+r[1]),["0%","25%","50%","75%","100%"],t4.map(r=>r.slice(2).map(parseFloat)),{max:100,decimals:2,suffix:"%",foot:fictional,source:original(p4)});
  figure("wp2-p4-brier.svg","WP2-P4 — fictional sealed-test Brier scores","180 sealed synthetic pairs; lower Brier score is better; no real calibration result",cal.map(r=>r[0]),["Frozen General","Diagonal","Diagonal+rank2"],cal.map(r=>r.slice(1).map(Number)),{max:.3,decimals:8,foot:fictional,source:original(p4)});
  return {out,entries};
}
const sources=[
  {
    "name": "wp1-e1-verified-public-benchmark-evidence-20261030.md",
    "path": "originals/bliss-mood-poc/docs/wp1-e1-verified-public-benchmark-evidence-20261030.md",
    "git_blob_sha": "df2cd8cd6a1bb323df86011735abf7ae74084181"
  },
  {
    "name": "wp1-e7-ccmsim-published-baselines-20261030.md",
    "path": "originals/bliss-mood-poc/docs/wp1-e7-ccmsim-published-baselines-20261030.md",
    "git_blob_sha": "2bfd00ea2dab2fd2eee689303a7a54acd7b9b3ac"
  },
  {
    "name": "wp2-p3-fictional-grouped-metric-learning-20261030.md",
    "path": "originals/bliss-mood-poc/docs/wp2-p3-fictional-grouped-metric-learning-20261030.md",
    "git_blob_sha": "e71334cc893f206f475ab95691a33683cb6b0710"
  },
  {
    "name": "wp2-p4-fictional-calibration-validation-20261030.md",
    "path": "originals/bliss-mood-poc/docs/wp2-p4-fictional-calibration-validation-20261030.md",
    "git_blob_sha": "f4e4cfb3ca560d6556222527a18b601e8d4c4dff"
  },
  {
    "name": "wp3-100-table-excerpt.md",
    "path": "wp3-100-table-excerpt.md",
    "git_blob_sha": "672b259ae814e4b0813bd625fe4f88f3bd28e4a5",
    "original_document_git_blob": "b8f07a495e131fdce2f6d7bc42c0c74a28194693"
  }
];
const root=dirname(fileURLToPath(import.meta.url));
const args=process.argv.slice(2);
if(args.length&&(args.length!==1||args[0]!=="--check"))throw Error("usage: node generate_table_figures.mjs [--check]");
const check=args[0]==="--check",docs={};
for(const s of sources){
 const raw=readFileSync(join(root,s.path));
 const hash=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
 if(hash!==s.git_blob_sha)throw Error("original table source drift: "+s.path);
 docs[s.name]=raw.toString("utf8");
}
const {out,entries}=renderTables(docs);
out["manifest.json"]=JSON.stringify({schema:"historical-documented-table-figures-v1",sources,figures:entries},null,2)+"\n";
const target=join(root,"table-figures");
if(!check)mkdirSync(target,{recursive:true});
for(const [name,content] of Object.entries(out)){
 const path=join(target,name);
 if(check){if(readFileSync(path,"utf8")!==content)throw Error("figure drift: "+name);}
 else writeFileSync(path,content,"utf8");
}
if(JSON.stringify(readdirSync(target).sort())!==JSON.stringify(Object.keys(out).sort()))throw Error("unexpected table figure directory contents");
console.log((check?"Verified ":"Generated ")+entries.length+" documented-table SVG figures.");
