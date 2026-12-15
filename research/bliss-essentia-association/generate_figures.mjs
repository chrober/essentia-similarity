#!/usr/bin/env node
// Deterministic, dependency-free SVG renderer for archived aggregate reports.
import {readFileSync,writeFileSync,mkdirSync,readdirSync} from "node:fs";
import {createHash} from "node:crypto";
import {fileURLToPath} from "node:url";
import {join,dirname} from "node:path";

function generateFigures(a,c) {
  "use strict";
  const out={};
  const heads=["genre","moodtheme"], names={genre:"Genre",moodtheme:"Moodtheme",essentia_combined:"Combined",bliss:"Bliss"};
  const n=a.matched_track_count, bliss=a.bliss_columns, cross=a.pearson_rows_bliss_columns_essentia_labels;
  const labels=Object.fromEntries(heads.map(h=>[h,a.models[h].labels]));
  const palette=["#38619c","#087e84","#bd623d","#7562a7"];
  const f=(v,d=4)=>Number(v.toFixed(d)).toString();
  const esc=x=>String(x).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&apos;");
  const tx=(x,y,s,opts="")=>`<text x="${f(x)}" y="${f(y)}" ${opts}>${esc(s)}</text>`;
  const rect=(x,y,w,h,fill,opts="")=>`<rect x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}" fill="${fill}" ${opts}/>`;
  const line=(x1,y1,x2,y2,stroke="#d3dae2",opts="")=>`<line x1="${f(x1)}" y1="${f(y1)}" x2="${f(x2)}" y2="${f(y2)}" stroke="${stroke}" ${opts}/>`;
  const avg=x=>x.reduce((s,v)=>s+v,0)/x.length;
  const sum=x=>x.reduce((s,v)=>s+v,0);
  const tr=x=>x[0].map((_,j)=>x.map(r=>r[j]));
  const dot=(x,y)=>sum(x.map((v,i)=>v*y[i]));
  const maxabs=x=>Math.max(...x.map(Math.abs));
  const finite=x=>typeof x==="number"&&Number.isFinite(x);
  const check=(v,msg)=>{if(!v)throw Error(msg)};
  function validateMatrix(m,rows,cols,bound) {
    check(m.length===rows && m.every(r=>r.length===cols&&r.every(v=>v===null||(finite(v)&&Math.abs(v)<=bound))),"invalid matrix");
  }
  check(a.schema==="bliss-essentia-label-association-v1"&&c.schema==="bliss-essentia-covariance-cca-v1"&&a.status==="PASS"&&c.status==="PASS","expected PASS reports");
  for(const key of ["matched_track_count","snapshot_digests","bliss_columns","models","matched_coverage","head_coverage"])check(JSON.stringify(a[key])===JSON.stringify(c[key]),"report binding mismatch: "+key);
  for(const h of heads)validateMatrix(cross[h],23,labels[h].length,1.000000001);
  for(const [key,b] of Object.entries(c.internal)){
    validateMatrix(b.pearson,b.labels.length,b.labels.length,1.000000001);
    validateMatrix(b.sample_covariance,b.labels.length,b.labels.length,Infinity);
  }
  function svg(file,title,subtitle,w,h,body,footer="Aggregate library evidence • "+n.toLocaleString("en-US")+" matched tracks • 2026-12-15") {
    check(!out[file],"duplicate figure");
    out[file]=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="title description">\n<title id="title">${esc(title)}</title><desc id="description">${esc(subtitle+". "+footer)}</desc>\n<style>text{font-family:Arial,Helvetica,sans-serif;fill:#253247;font-size:12px}.title{font-size:23px;font-weight:700}.sub{fill:#526477;font-size:13px}.tick{font-size:10px}.value{font-size:11px;font-variant-numeric:tabular-nums}.section{font-size:15px;font-weight:700}</style>\n${rect(0,0,w,h,"#ffffff")}\n${tx(24,33,title,'class="title"')}\n${tx(24,54,subtitle,'class="sub"')}\n${body.join("\n")}\n${tx(24,h-15,footer,'class="sub"')}\n</svg>\n`;
  }
  function diverge(t) {
    if(t===null)return "#aab2bd";
    const k=Math.round(Math.max(-1,Math.min(1,t))*100)/100;
    const dest=k<0?[42,91,157]:[187,77,43], neutral=[249,249,247];
    return "#"+neutral.map((v,i)=>Math.round(v+(dest[i]-v)*Math.abs(k)).toString(16).padStart(2,"0")).join("");
  }
  function heat(file,title,m,yl,xl,scale=1,unit="Pearson r") {
    const cell=xl.length>100?10:xl.length>65?13:xl.length>40?16:21;
    const labelSize=xl.length>100?9:10;
    const left=Math.max(175,Math.ceil(Math.max(...yl.map(x=>x.length))*labelSize*.59)+22);
    const top=Math.max(170,Math.ceil(Math.max(...xl.map(x=>x.length))*labelSize*.57)+83);
    const w=Math.max(650,left+cell*xl.length+30), h=top+cell*yl.length+100;
    const p=[],paths={};
    for(let i=0;i<yl.length;i++){
      p.push(tx(left-7,top+cell*(i+.73),yl[i],`text-anchor="end" style="font-size:${labelSize}px"`));
      for(let j=0;j<xl.length;j++){
        const color=diverge(m[i][j]===null?null:m[i][j]/scale);
        (paths[color]??=[]).push(`M${left+j*cell} ${top+i*cell}h${cell-.35}v${cell-.35}h-${cell-.35}Z`);
      }
    }
    for(let j=0;j<xl.length;j++){
      const x=left+cell*(j+.65),y=top-7;
      p.push(tx(x,y,xl[j],`transform="rotate(-90 ${f(x)} ${f(y)})" style="font-size:${labelSize}px"`));
    }
    for(const [color,d] of Object.entries(paths))p.push(`<path fill="${color}" d="${d.join("")}"/>`);
    const ly=top+cell*yl.length+22, lx=left, lw=Math.min(300,w-left-90);
    for(let k=0;k<100;k++)p.push(rect(lx+lw*k/100,ly,lw/100+.2,12,diverge(-1+2*k/99)));
    p.push(tx(lx,ly+28,f(-scale,6),'class="tick"'),tx(lx+lw/2,ly+28,"0",'class="tick" text-anchor="middle"'),tx(lx+lw,ly+28,f(scale,6),'class="tick" text-anchor="end"'),tx(lx+lw+8,ly+10,unit,'class="tick"'));
    svg(file,title,`${yl.length} × ${xl.length} • ${unit} • fixed symmetric scale; gray = undefined`,w,h,p);
  }
  function bars(file,title,subtitle,rows,{max=1,signed=false,series=["Value"],unit="",width=860}={}) {
    const left=Math.max(190,Math.ceil(Math.max(...rows.map(r=>r.label.length))*7)+15), right=65, top=94;
    const rowh=Math.max(21,series.length*13+7), w=Math.max(width,left+360+right), h=top+rows.length*rowh+65;
    const p=[], span=w-left-right, pos=v=>left+span*(signed?(v/max+1)/2:v/max), zero=pos(0);
    series.forEach((s,i)=>{const x=left+i*135;p.push(rect(x,68,11,11,palette[i]),tx(x+16,78,s,'class="tick"'))});
    const ticks=signed?[-max,-max/2,0,max/2,max]:[0,max/4,max/2,max*3/4,max];
    for(const v of ticks){p.push(line(pos(v),top,pos(v),h-48,v===0?"#8795a5":"#e6eaf0"),tx(pos(v),h-33,f(v,3)+unit,'text-anchor="middle" class="tick"'));}
    rows.forEach((row,i)=>{
      const y=top+i*rowh;
      p.push(tx(left-8,y+rowh*.62,row.label,'text-anchor="end"'));
      row.values.forEach((v,j)=>{
        if(v===null)return;
        const yy=y+j*13+4,x=pos(v);
        p.push(rect(Math.min(x,zero),yy,Math.abs(x-zero),10,palette[j]));
        const neg=v<0;
        p.push(tx(x+(neg?-4:4),yy+9,f(v,3)+unit,`class="value" text-anchor="${neg?"end":"start"}"`));
      });
    });
    svg(file,title,subtitle,w,h,p);
  }
  function plot(file,title,subtitle,series,{ymax=1,ymin=0,xlabel="Component",ylabel="",xticks=null,w=850,h=490}={}){
    const left=65,right=26,top=90,bottom=h-70,p=[];
    const count=Math.max(...series.map(s=>s.values.length));
    const X=i=>left+(w-left-right)*(count===1?.5:i/(count-1));
    const Y=v=>bottom-(bottom-top)*(v-ymin)/(ymax-ymin);
    for(let i=0;i<=5;i++){const v=ymin+(ymax-ymin)*i/5;p.push(line(left,Y(v),w-right,Y(v)),tx(left-8,Y(v)+4,f(v,3),'class="tick" text-anchor="end"'));}
    p.push(line(left,top,left,bottom,"#8997a5"),line(left,bottom,w-right,bottom,"#8997a5"));
    const step=count>100?20:count>50?10:count>25?5:count>12?2:1;
    for(let i=0;i<count;i++)if(xticks||i%step===0||i===count-1)p.push(tx(X(i),bottom+18,xticks?xticks[i]:i+1,'class="tick" text-anchor="middle"'));
    p.push(tx((w+left-right)/2,bottom+37,xlabel,'text-anchor="middle" class="sub"'),tx(left,top-10,ylabel,'class="tick"'));
    series.forEach((s,i)=>{
      const col=palette[i%palette.length],dash=i>=palette.length?'stroke-dasharray="6 3"':"";
      let path="",pen=false;
      s.values.forEach((v,j)=>{if(v===null){pen=false;return;}path+=(pen?"L":"M")+f(X(j))+" "+f(Y(v))+" ";pen=true;});
      p.push(`<path d="${path}" fill="none" stroke="${col}" stroke-width="2.2" ${dash}/>`);
      if(count<=23)s.values.forEach((v,j)=>{if(v!==null)p.push(`<circle cx="${f(X(j))}" cy="${f(Y(v))}" r="2.4" fill="${col}"/>`)});
      const lx=left+i*(w-left-right)/series.length;
      p.push(line(lx,69,lx+19,69,col,'stroke-width="3"'),tx(lx+24,73,s.label,'class="tick"'));
    });
    svg(file,title,subtitle,w,h,p);
  }
  function pearson(x,y) {
    const xm=avg(x),ym=avg(y),xx=x.map(v=>v-xm),yy=y.map(v=>v-ym),d=Math.sqrt(dot(xx,xx)*dot(yy,yy));
    return d===0?null:Math.max(-1,Math.min(1,dot(xx,yy)/d));
  }
  // Symmetric Jacobi eigensolver on small Gram/covariance matrices.
  function eigen(matrix) {
    const A=matrix.map(r=>r.slice()),N=A.length;
    const scale=Math.max(1,...A.map(r=>maxabs(r)));
    for(let sweep=0;sweep<100;sweep++){
      let m=0;
      for(let p=0;p<N;p++)for(let q=p+1;q<N;q++){
        const x=A[p][q];m=Math.max(m,Math.abs(x));
        if(Math.abs(x)<1e-14*scale)continue;
        const tau=(A[q][q]-A[p][p])/(2*x);
        const t=(tau>=0?1:-1)/(Math.abs(tau)+Math.sqrt(1+tau*tau));
        const co=1/Math.sqrt(1+t*t),si=t*co;
        const pp=A[p][p],qq=A[q][q];
        A[p][p]=pp-t*x;A[q][q]=qq+t*x;A[p][q]=A[q][p]=0;
        for(let k=0;k<N;k++)if(k!==p&&k!==q){
          const kp=A[k][p],kq=A[k][q];
          A[k][p]=A[p][k]=co*kp-si*kq;
          A[k][q]=A[q][k]=si*kp+co*kq;
        }
      }
      if(m<1e-12*scale){
        const e=A.map((r,i)=>r[i]).sort((x,y)=>y-x);
        check(e[N-1]>=-1e-9*scale,"non-PSD covariance/Gram");
        return e.map(v=>Math.max(0,v));
      }
    }
    throw Error("Jacobi eigensolver failed to converge");
  }
  const combined=cross.genre.map((r,i)=>r.concat(cross.moodtheme[i]));
  const defined=combined.every(r=>r.every(finite));
  check(defined,"this archived study requires complete cross correlation matrices");
  const sv2=eigen(combined.map(r=>combined.map(s=>dot(r,s))));
  const shares=sv2.map(v=>100*v/sum(sv2));
  check(Math.abs(shares[0]-90.01905)<0.0001,"SVD cross-check against independently documented result");
  function cumulative(e) {let s=0;const total=sum(e);return e.map(v=>100*(s+=v)/total)}
  const rank=bliss.map((label,i)=>({label,values:heads.map(h=>avg(cross[h][i].map(Math.abs)))}));
  const order=rank.slice().sort((x,y)=>(87*y.values[0]+56*y.values[1])-(87*x.values[0]+56*x.values[1]));
  bars("feature-ranking.svg","Bliss feature association ranking","Mean absolute marginal Pearson r; combined order weighted by label count",order,{max:.45,series:["Genre","Moodtheme"]});
  const thresholds=[.2,.3,.4,.5,.6];
  bars("label-coverage.svg","Label association coverage","Share of labels with at least one absolute Bliss correlation at or above threshold",thresholds.map(v=>({label:"|r| ≥ "+v.toFixed(1),values:heads.map(h=>100*tr(cross[h]).filter(r=>maxabs(r)>=v).length/labels[h].length)})),{max:100,series:["Genre","Moodtheme"],unit:"%"});
  for(const h of heads){
    heat(`${h}-correlation.svg`,`Bliss × ${names[h]} correlations`,cross[h],bliss,labels[h]);
    const rows=tr(cross[h]).map((r,j)=>{
      const i=r.reduce((b,v,k)=>Math.abs(v)>Math.abs(r[b])?k:b,0);
      return {label:labels[h][j]+" / "+bliss[i],values:[r[i]]};
    }).sort((x,y)=>Math.abs(y.values[0])-Math.abs(x.values[0]));
    bars(`${h}-strongest-label-associations.svg`,`${names[h]} — strongest Bliss association per label`,"Signed marginal Pearson r; all labels, ranked by absolute magnitude",rows,{signed:true,series:["Pearson r"]});
  }
  const subset=["romantic","soft","relaxing","calm","sad","happy","party","heavy","fast","energetic","powerful"];
  const subfeat=["Chroma11","Chroma6","Chroma12","MeanSpectralFlatness","MeanSpectralCentroid","Tempo"];
  heat("mood-selected-heatmap.svg","Selected Moodtheme associations",subset.map(l=>subfeat.map(b=>cross.moodtheme[bliss.indexOf(b)][labels.moodtheme.indexOf(l)])),subset,subfeat);
  heat("cross-profile-correlation.svg","Bliss correlation-profile redundancy",combined.map(r=>combined.map(s=>pearson(r,s))),bliss,bliss);
  plot("cross-svd.svg","Cross-correlation singular spectrum","Squared singular-value shares; not variance explained in the original feature spaces",[{label:"Individual share",values:shares},{label:"Cumulative share",values:cumulative(sv2)}],{ymax:100,ylabel:"Percent"});
  for(const [key,b] of Object.entries(c.internal)){
    heat(`${key}-internal-correlation.svg`,`${names[key]} — internal correlation`,b.pearson,b.labels,b.labels);
    const mx=Math.max(...b.sample_covariance.map(maxabs));
    heat(`${key}-covariance.svg`,`${names[key]} — sample covariance`,b.sample_covariance,b.labels,b.labels,mx,"Covariance");
  }
  const blocks=Object.entries(c.internal);
  plot("pca-cumulative.svg","Standardized feature-space PCA","Cumulative share of correlation-matrix eigenvalues",blocks.map(([key,b])=>({label:names[key],values:cumulative(b.correlation_eigenvalues)})),{ymax:100,ylabel:"Percent"});
  plot("bliss-pca.svg","Bliss PCA: raw and standardized geometry","Cumulative explained variance in covariance vs correlation space",[{label:"Raw covariance",values:cumulative(eigen(c.internal.bliss.sample_covariance))},{label:"Standardized",values:cumulative(c.internal.bliss.correlation_eigenvalues)}],{ymax:100,ylabel:"Percent"});
  const variances=c.internal.bliss.sample_covariance.map((r,i)=>r[i]),total=sum(variances);
  bars("distance-contributions.svg","Unweighted squared Euclidean distance contributions","Expected shares for independent draws from the matched library; not actual configured mixer weights",bliss.map((label,i)=>({label,values:[100*variances[i]/total]})).sort((x,y)=>y.values[0]-x.values[0]),{max:25,unit:"%",series:["Expected share"]});
  const tempo=c.tempo.stored_coordinate_quantiles,ps=Object.keys(tempo).map(Number).sort((x,y)=>x-y);
  bars("tempo-quantiles.svg","Tempo — stored coordinate quantiles","Recorded f32 coordinate, not interpreted as BPM; not a histogram",ps.map(p=>({label:`P${p}`,values:[tempo[p]]})),{signed:true,series:["Stored value"]});
  const ccaKeys=["genre","moodtheme","essentia_combined"], ridges=c.cca_ridges;
  const arm=(key,ridge)=>c.cca[key].find(x=>x.ridge===ridge);
  for(const metric of ["regularized_singular_values","in_sample_canonical_variate_pearson"]){
    const short=metric.startsWith("regularized")?"singular":"pearson";
    const metricName=short==="singular"?"Regularized singular values":"In-sample canonical-variate Pearson";
    for(const key of ccaKeys)plot(`cca-${key}-${short}.svg`,`${names[key]} CCA — ${metricName}`,"Fixed ridge arms, all 23 axes; no held-out evaluation",ridges.map(r=>({label:"λ = "+r,values:arm(key,r)[metric]})),{ymax:1,ylabel:short==="singular"?"Singular value":"Pearson r"});
    plot(`cca-head-comparison-${short}.svg`,`${metricName} — teacher comparison`,"Middle fixed ridge λ = 0.1; all axes",ccaKeys.map(key=>({label:names[key],values:arm(key,.1)[metric]})),{ymax:1});
  }
  function loadingFigure(key,ridge){
    const a=arm(key,ridge),w=1120,p=[],top=82,blockh=200,h=top+blockh*a.first_five_structure_loadings.length+45;
    a.first_five_structure_loadings.forEach((comp,i)=>{
      const base=top+i*blockh;
      p.push(tx(25,base+12,`Component ${comp.component}   •   Pearson r = ${f(a.in_sample_canonical_variate_pearson[comp.component-1],4)}   •   regularized s = ${f(a.regularized_singular_values[comp.component-1],4)}`,'class="section"'));
      [["Bliss",comp.bliss_structure_loadings],["Essentia",comp.essentia_structure_loadings]].forEach(([name,ls],k)=>{
        const x0=25+k*550,l=x0+190,r=x0+506,z=(l+r)/2;
        p.push(tx(x0,base+31,name+' — top stored loadings','class="sub"'),line(z,base+40,z,base+174,"#8a98a6"));
        ls.forEach((v,j)=>{
          const y=base+44+16*j,x=z+v.loading*(r-l)/2;
          p.push(tx(l-6,y+10,v.label,'class="tick" text-anchor="end"'),rect(Math.min(x,z),y,Math.abs(x-z),10,v.loading<0?"#38619c":"#bd623d"),tx(x+(v.loading<0?-4:4),y+9,f(v.loading,3),`class="value" text-anchor="${v.loading<0?"end":"start"}"`));
        });
        p.push(tx(l,base+184,"−1",'class="tick" text-anchor="middle"'),tx(z,base+184,"0",'class="tick" text-anchor="middle"'),tx(r,base+184,"+1",'class="tick" text-anchor="middle"'));
      });
    });
    svg(`cca-${key}-loadings-${String(ridge).replace(".","p")}.svg`,`${names[key]} CCA — structure loadings (λ = ${ridge})`,"Top eight stored loadings per side; first five components; not projection weights",w,h,p);
  }
  for(const k of ccaKeys)for(const r of ridges)loadingFigure(k,r);
  const summary={
    matched_tracks:n,
    mean_absolute_pearson:Object.fromEntries(heads.map(h=>[h,avg(cross[h].flat().map(Math.abs))])),
    cross_svd_squared_share_percent:shares.map(v=>+v.toFixed(8)),
    pca:Object.fromEntries(blocks.map(([k,b])=>[k,{first_pc_variance_fraction:b.first_pc_variance_fraction,participation_ratio:b.participation_ratio,components_for_90_percent:cumulative(b.correlation_eigenvalues).findIndex(v=>v>=90)+1}])),
    expected_distance_contributions:bliss.map((label,i)=>({label,percent:+(100*variances[i]/total).toFixed(8)})),
    limitations:["descriptive same-library data, not independent holdout","no human relevance judgments","CCA in-sample, no exported weights or full loading arrays","tempo histogram unavailable","raw values and track identities not included"]
  };
  out["summary.json"]=JSON.stringify(summary,null,2)+"\n";
  return out;
}

const root=dirname(fileURLToPath(import.meta.url));
const args=process.argv.slice(2);
if(args.length && (args.length!==1||args[0]!=="--check"))throw Error("usage: node generate_figures.mjs [--check]");
const checkOnly=args[0]==="--check";
const hash=b=>createHash("sha256").update(b).digest("hex");
const read=name=>readFileSync(join(root,"data",name));
const a=read("association.json"), c=read("covariance-cca.json");
const expected="1d1dc3463ebbf0d83f44cd7bbd46afb5deb51f8ae6356384acb27c7fe25073b8  association.json\n086bfef3ed40b740f2e2f431f558a4b9a6e13afb1ac4ecd20ce95ab551b4857f  covariance-cca.json\n";
if(read("SHA256SUMS").toString("utf8")!==expected||hash(a)!==expected.split(" ")[0]||hash(c)!==expected.split("\n")[1].split(" ")[0])throw Error("archived source checksum mismatch");
const parsedC=JSON.parse(c.toString("utf8"));
if(parsedC.reference_report_sha256!==hash(a))throw Error("CCA report reference binding mismatch");
const figures=generateFigures(JSON.parse(a.toString("utf8")),parsedC);
const target=join(root,"figures");
if(!checkOnly)mkdirSync(target,{recursive:true});
for(const [name,content] of Object.entries(figures)){
 const path=join(target,name);
 if(checkOnly){if(readFileSync(path,"utf8")!==content)throw Error("figure drift: "+name);}
 else writeFileSync(path,content,"utf8");
}
const actual=readdirSync(target).sort(),wanted=Object.keys(figures).sort();
if(JSON.stringify(actual)!==JSON.stringify(wanted))throw Error("unexpected figure directory contents");
console.log((checkOnly?"Verified ":"Generated ")+(wanted.length-1)+" SVG figures and derived summary; both original SHA-256 digests verified.");
