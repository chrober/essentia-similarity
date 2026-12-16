import fs from 'node:fs';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const root = path.dirname(fileURLToPath(import.meta.url));
function render(d) {
  const arms=[["Conservative",d.conservative_shared_unknown_recording],["Observed recordings only",d.observed_recordings_only_optimistic_diagnostic]];
  const n=d.identity_counts.verified_artist_album;
  const pct=(v)=> (100*v/n).toFixed(2)+"%";
  const f=(v)=>String(v).replace(/\B(?=(\d{3})+(?!\d))/g,",");
  let s='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="420" viewBox="0 0 1000 420" role="img" aria-labelledby="title desc">\n';
  s+='<title id="title">FLR-01: connected component concentration</title>\n<desc id="desc">Two grouping policies compared across '+f(n)+' tracks with verified artist and album identities.</desc>\n';
  s+='<rect width="1000" height="420" fill="#ffffff"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n';
  s+='<text x="40" y="46" font-size="26" font-weight="bold">FLR-01: connected component concentration</text>\n';
  s+='<text x="40" y="76" font-size="15">'+f(d.matched_tracks)+' matched tracks; '+f(n)+' verified artist/album; '+f(d.identity_counts.recording_mbid_unavailable)+' missing recording MBIDs</text>\n';
  arms.forEach(([label,a],i)=>{
    const y=114+i*112;
    s+='<text x="40" y="'+y+'" font-size="18" font-weight="bold">'+label+' — '+f(a.components)+' components</text>\n';
    let x=40;
    const values=[a.largest_component_tracks,a.top_five_component_tracks-a.largest_component_tracks,n-a.top_five_component_tracks];
    values.forEach((v,j)=>{const w=920*v/n;s+='<rect x="'+x.toFixed(3)+'" y="'+(y+14)+'" width="'+w.toFixed(3)+'" height="36" fill="'+["#a55d22","#8c9fb4","#376a9b"][j]+'"/>\n';x+=w;});
    s+='<text x="50" y="'+(y+38)+'" font-size="15" font-weight="bold" fill="#ffffff">'+f(values[0])+' ('+pct(values[0])+')</text>\n';
    s+='<text x="40" y="'+(y+74)+'" font-size="14">Five largest: '+f(a.top_five_component_tracks)+' ('+pct(a.top_five_component_tracks)+'); components with at least 50 tracks: '+f(a.components_at_least_50_tracks)+'</text>\n';
  });
  [["#a55d22","Largest"],["#8c9fb4","Next four largest"],["#376a9b","All other components"]].forEach(([c,l],i)=>{const x=40+i*285;s+='<rect x="'+x+'" y="344" width="18" height="18" fill="'+c+'"/><text x="'+(x+26)+'" y="358" font-size="14">'+l+'</text>\n';});
  s+='<text x="40" y="393" font-size="13" fill="#536477">Descriptive identity audit only; neither grouping is a qualified split. Source: archived FLR-01 report.</text>\n</g>\n</svg>\n';
  return s;
}
const raw = fs.readFileSync(path.join(root,'data/flr-01.json'));
if (crypto.createHash('sha256').update(raw).digest('hex') !== 'b648da85a7ef9cface5ca971b610080fc294febf74d74ef14b8573bdefb6c13f') throw Error('FLR-01 original checksum mismatch');
const target = path.join(root,'figures/flr-01-components.svg');
const svg = render(JSON.parse(raw.toString('utf8')));
if (process.argv.includes('--check')) {
  if (!fs.readFileSync(target).equals(Buffer.from(svg,'utf8'))) throw Error('FLR-01 figure differs');
  console.log('FLR-01 checksum and exact figure regeneration: PASS');
} else {
  fs.mkdirSync(path.dirname(target),{recursive:true});
  fs.writeFileSync(target,svg,'utf8');
}

function renderSplit(d) {
 const entries=Object.entries(d.partitions), total=d.matched_tracks-d.excluded_unverified_artist_album;
 const colors=["#4176a9","#8c9fb4","#188e83","#8065b0"];
 const fmt=n=>String(n).replace(/\B(?=(\d{3})+(?!\d))/g,",");
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="360" viewBox="0 0 1000 360" role="img" aria-labelledby="title">\n<title id="title">FLR-02: frozen group-disjoint partitions</title>\n<rect width="1000" height="360" fill="#ffffff"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="40" y="46" font-size="26" font-weight="bold">FLR-02: frozen group-disjoint partitions</text>\n<text x="40" y="76" font-size="15">'+fmt(total)+' tracks; '+fmt(d.conservative_graph_with_lms_id_and_stored_audio_sha.components)+' connected components; one excluded key</text>\n';
 let x=40;
 entries.forEach(([name,p],i)=>{let w=920*p.tracks/total;s+='<rect x="'+x.toFixed(3)+'" y="102" width="'+w.toFixed(3)+'" height="44" fill="'+colors[i]+'"/>\n';s+='<text x="'+(x+10).toFixed(3)+'" y="129" font-size="15" font-weight="bold" fill="#ffffff">'+p.target_percent+'%</text>\n';x+=w;});
 entries.forEach(([name,p],i)=>{let y=182+i*32;s+='<rect x="40" y="'+(y-14)+'" width="18" height="18" fill="'+colors[i]+'"/><text x="70" y="'+y+'" font-size="17">'+name+': '+fmt(p.tracks)+' tracks / '+p.groups+' groups</text>\n';});
 s+='<text x="40" y="332" font-size="14">Largest component: '+fmt(d.conservative_graph_with_lms_id_and_stored_audio_sha.largest_component_tracks)+' tracks, training only. Known identity edges disjoint.</text>\n</g>\n</svg>\n';return s;
}
const splitRaw=fs.readFileSync(path.join(root,'data/flr-02.json'));
if (crypto.createHash('sha256').update(splitRaw).digest('hex') !== '5691b532d14de7d390486379f26d17cca36ba498d3541e7c16c7b9a2728a9fb3') throw Error('FLR-02 original checksum mismatch');
const splitTarget=path.join(root,'figures/flr-02-partitions.svg');
const splitSvg=renderSplit(JSON.parse(splitRaw.toString('utf8')));
if (process.argv.includes('--check')) {
  if (!fs.readFileSync(splitTarget).equals(Buffer.from(splitSvg,'utf8'))) throw Error('FLR-02 figure differs');
  console.log('FLR-02 checksum and exact figure regeneration: PASS');
} else fs.writeFileSync(splitTarget,splitSvg,'utf8');

function renderBaseline(d) {
 const arms=[["All other tracks",d.scopes.all_other_tracks],["Other identity groups",d.scopes.other_identity_groups]];
 const names=["bliss_static_unit","bliss_train_standardized"];
 const colors=["#829ab6","#168b80"];
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="620" viewBox="0 0 1000 620" role="img" aria-labelledby="title">\n<title id="title">FLR-03: baseline overlap with combined teacher</title>\n<rect width="1000" height="620" fill="#ffffff"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="40" y="46" font-size="26" font-weight="bold">FLR-03: baseline overlap with combined teacher</text>\n<text x="40" y="76" font-size="15">9,754 validation queries; 280 components; common coverage 100%; test not evaluated.</text>\n';
 arms.forEach(([label,a],i)=>{
  let ox=40+i*480;
  s+='<text x="'+ox+'" y="122" font-size="19" font-weight="bold">'+label+'</text>\n';
  for(let j=0;j<=7;j++){let y=460-40*j;s+='<line x1="'+(ox+36)+'" x2="'+(ox+420)+'" y1="'+y+'" y2="'+y+'" stroke="#e1e6eb"/><text x="'+(ox+28)+'" y="'+(y+4)+'" text-anchor="end" font-size="12">'+j+'%</text>\n';}
  [10,20,50].forEach((k,j)=>{
   names.forEach((name,m)=>{
    const v=a.overlap[name+"__equal_head_cost"][String(k)].query_macro*100;
    const x=ox+57+j*125+m*49,h=v*40;
    s+='<rect x="'+x+'" y="'+(460-h).toFixed(3)+'" width="46" height="'+h.toFixed(3)+'" fill="'+colors[m]+'"/>\n<text x="'+(x+23)+'" y="'+(454-h).toFixed(3)+'" text-anchor="middle" font-size="12">'+v.toFixed(2)+'</text>\n';
   });
   s+='<text x="'+(ox+105+j*125)+'" y="484" text-anchor="middle" font-size="14">Top '+k+'</text>\n';
  });
 });
 s+='<rect x="40" y="520" width="18" height="18" fill="#829ab6"/><text x="66" y="534" font-size="15">Static unit Bliss</text>\n<rect x="290" y="520" width="18" height="18" fill="#168b80"/><text x="316" y="534" font-size="15">Train-standardized Bliss</text>\n<text x="40" y="582" font-size="14">Query-macro overlap (%) with equal Genre/Mood cost; proxy agreement, not human musical quality.</text>\n</g>\n</svg>\n';return s;
}
const baselineRaw=fs.readFileSync(path.join(root,'data/flr-03.json'));
if (crypto.createHash('sha256').update(baselineRaw).digest('hex') !== '6cd3ccd7b1efd74d72ce075c54d5f1b74c3a073e0db3b1e2be5a6f4abed72142') throw Error('FLR-03 original checksum mismatch');
const baselineTarget=path.join(root,'figures/flr-03-baseline-overlap.svg');
const baselineSvg=renderBaseline(JSON.parse(baselineRaw.toString('utf8')));
if (process.argv.includes('--check')) {
  if (!fs.readFileSync(baselineTarget).equals(Buffer.from(baselineSvg,'utf8'))) throw Error('FLR-03 figure differs');
  console.log('FLR-03 checksum and exact figure regeneration: PASS');
} else fs.writeFileSync(baselineTarget,baselineSvg,'utf8');

function renderDiagonal(d) {
 const methods=["diagonal_track_weighted","diagonal_group_weighted"], colors=["#188e83","#8065b0"];
 const scope=d.scopes.other_identity_groups.overlap;
 const values=["bliss_static_unit__equal_head_cost","bliss_train_standardized__equal_head_cost","equal_head_cost__diagonal_track_weighted","equal_head_cost__diagonal_group_weighted"];
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" viewBox="0 0 1000 1000" role="img" aria-labelledby="title">\n<title id="title">FLR-04: learned diagonal weights and cross-group retrieval</title>\n<rect width="1000" height="1000" fill="#ffffff"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="40" y="46" font-size="26" font-weight="bold">FLR-04: learned diagonal weights and cross-group retrieval</text>\n<text x="40" y="76" font-size="15">148,080 training triplets; 9,754 validation queries; 280 validation components; test unscored.</text>\n<text x="40" y="112" font-size="18" font-weight="bold">Primary endpoint: group-macro Top20 overlap (%) with combined teacher</text>\n';
 values.forEach((v,i)=>{const a=scope[v]["20"].group_macro*100,y=132+i*35; s+='<text x="40" y="'+(y+18)+'" font-size="14">'+["Static Bliss","Standardized Bliss","Track-weighted","Group-weighted"][i]+'</text><rect x="235" y="'+y+'" width="'+(a*200).toFixed(3)+'" height="24" fill="'+["#9ca8b6","#6583a6",...colors][i]+'"/><text x="'+(245+a*200).toFixed(3)+'" y="'+(y+18)+'" font-size="14">'+a.toFixed(3)+'%</text>\n';});
 s+='<text x="40" y="304" font-size="18" font-weight="bold">Standardized squared coordinate weights (%)</text>\n';
 const w=methods.map(n=>d.models[n].standardized_squared_coordinate_weights);
 const order=d.feature_columns.map((_,i)=>i).sort((a,b)=>w[0][b]-w[0][a]||a-b);
 order.forEach((i,j)=>{const y=328+j*25;s+='<text x="40" y="'+(y+14)+'" font-size="13">'+d.feature_columns[i]+'</text>\n';w.forEach((a,m)=>{const v=100*a[i],h=y+m*10;s+='<rect x="235" y="'+h+'" width="'+(v*45).toFixed(3)+'" height="9" fill="'+colors[m]+'"/><text x="'+(241+v*45).toFixed(3)+'" y="'+(h+8)+'" font-size="10">'+v.toFixed(2)+'</text>\n';});});
 s+='<line x1="'+(235+100/23*45).toFixed(3)+'" x2="'+(235+100/23*45).toFixed(3)+'" y1="322" y2="902" stroke="#667788" stroke-dasharray="4 3"/>\n<text x="40" y="935" font-size="13">Dashed line: uniform reference (4.348%); lower bound 0.5%. Teal: track; purple: group.</text>\n<text x="40" y="963" font-size="13">Teacher agreement is a proxy, not human musical quality. No deployed mixer configuration evaluated.</text>\n</g>\n</svg>\n';return s;
}
const diagRaw=fs.readFileSync(path.join(root,'data/flr-04.json'));
if (crypto.createHash('sha256').update(diagRaw).digest('hex') !== '184ad29513f8cbd9deeb88ed26294f280a0fd3b9456ac3c5307326f7cc58a268') throw Error('FLR-04 original checksum mismatch');
const diagTarget=path.join(root,'figures/flr-04-diagonal.svg');
const diagSvg=renderDiagonal(JSON.parse(diagRaw.toString('utf8')));
if (process.argv.includes('--check')) {
  if (!fs.readFileSync(diagTarget).equals(Buffer.from(diagSvg,'utf8'))) throw Error('FLR-04 figure differs');
  console.log('FLR-04 checksum and exact figure regeneration: PASS');
} else fs.writeFileSync(diagTarget,diagSvg,'utf8');

function renderScatter(d) {
 const names=d.methods.filter(n=>!["genre_centered_cosine","mood_centered_cosine","equal_head_cost"].includes(n));
 const o=d.scopes.other_identity_groups.overlap;
 const score=(a,b)=>a===b?100:100*(o[a+"__"+b]||o[b+"__"+a])["20"].group_macro;
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="700" viewBox="0 0 1000 700" role="img" aria-labelledby="title">\n<title id="title">FLR-05: cross-group teacher overlap and Bliss retention</title>\n<rect width="1000" height="700" fill="#ffffff"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="30" y="40" font-size="24" font-weight="bold">FLR-05: cross-group teacher overlap and Bliss retention</text>\n<text x="30" y="68" font-size="14">Top20 group macro; 9,754 validation queries; 280 components; test unscored.</text>\n<text x="285" y="106" font-size="15" font-weight="bold">Combined teacher overlap (%)</text>\n<text x="665" y="106" font-size="15" font-weight="bold">Static Bliss retention (%)</text>\n';
 names.forEach((name,i)=>{let y=126+i*38,a=score(name,"equal_head_cost"),b=score(name,"bliss_static_unit");let color=name==="scatter_group_r8"?"#188e83":"#6583a6";s+='<text x="30" y="'+(y+17)+'" font-size="13">'+name+'</text><rect x="285" y="'+y+'" width="'+(a*125).toFixed(3)+'" height="22" fill="'+color+'"/><text x="'+(291+a*125).toFixed(3)+'" y="'+(y+16)+'" font-size="12">'+a.toFixed(3)+'</text><rect x="665" y="'+y+'" width="'+(b*2.7).toFixed(3)+'" height="22" fill="#829ab6"/><text x="'+(671+b*2.7).toFixed(3)+'" y="'+(y+16)+'" font-size="12">'+b.toFixed(1)+'</text>\n';});
 s+='<text x="30" y="650" font-size="13">Teacher agreement is a proxy. Axis-only controls use individual axis normalization, not joint N-orthogonality.</text>\n<text x="30" y="673" font-size="13">The strongest pure scatter arm preserves only 9.05% of original Bliss neighbors.</text>\n</g>\n</svg>\n';return s;
}
const scatterRaw=fs.readFileSync(path.join(root,'data/flr-05.json'));
if (crypto.createHash('sha256').update(scatterRaw).digest('hex') !== 'f5711397092c70b424c0ee045459170f90b73c7de883d596fe2931dfdca271aa') throw Error('FLR-05 original checksum mismatch');
const scatterTarget=path.join(root,'figures/flr-05-retrieval-retention.svg');
const scatterSvg=renderScatter(JSON.parse(scatterRaw.toString('utf8')));
if (process.argv.includes('--check')) {
  if (!fs.readFileSync(scatterTarget).equals(Buffer.from(scatterSvg,'utf8'))) throw Error('FLR-05 figure differs');
  console.log('FLR-05 checksum and exact figure regeneration: PASS');
} else fs.writeFileSync(scatterTarget,scatterSvg,'utf8');

function renderBlends(d){
 const rows=Object.entries(d.primary_endpoints);
 const h=190+rows.length*32;
 let s=`<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="${h}" viewBox="0 0 1160 ${h}" role="img" aria-labelledby="title">\n<title id="title">FLR-06 calibrated blends: teacher agreement and Bliss retention</title>\n<rect width="1160" height="${h}" fill="white"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="30" y="36" font-size="24" font-weight="bold">FLR-06 calibrated blends: teacher agreement and Bliss retention</text>\n<text x="30" y="63" font-size="14">Cross-group group-macro Top20; static teacher overlap 1.935%; threshold 70%; test unscored.</text>\n<text x="30" y="103" font-size="14" font-weight="bold">Method</text><text x="445" y="103" font-size="14" font-weight="bold">Teacher %</text><text x="560" y="103" font-size="14" font-weight="bold">Gain (pp)</text><text x="665" y="103" font-size="14" font-weight="bold">Bliss retention (0-100%)</text>\n`;
 rows.forEach(([n,v],i)=>{
 const y=120+i*32,c=v.eligible?"#188e83":"#829ab6";
 if(n===d.flr07_provisional_shortlist.bliss_only)s+=`<rect x="20" y="${y-3}" width="1120" height="28" fill="#e1f3ee"/>\n`;
 s+=`<text x="30" y="${y+15}" font-size="13">${n}</text><text x="445" y="${y+15}" font-size="13">${(100*v.teacher_overlap).toFixed(3)}</text><text x="560" y="${y+15}" font-size="13">${(100*v.teacher_gain).toFixed(3)}</text><rect x="665" y="${y}" width="${(320*v.bliss_retention).toFixed(3)}" height="20" fill="${c}"/><text x="995" y="${y+15}" font-size="13">${(100*v.bliss_retention).toFixed(2)}%</text>${v.eligible?`<text x="1065" y="${y+15}" font-size="12" fill="#18756c">eligible</text>`:""}\n`;
 });
 s+=`<line x1="889" x2="889" y1="116" y2="${120+rows.length*32}" stroke="#516477" stroke-dasharray="5 4"/>\n<text x="30" y="${h-24}" font-size="13">Teal = eligible; shaded row = frozen winner. Direct hybrid includes the reference teacher itself.</text>\n</g>\n</svg>\n`;return s;
}
const blendRaw=fs.readFileSync(path.join(root,'data/flr-06.json'));
if (crypto.createHash('sha256').update(blendRaw).digest('hex') !== '8732cb510447f88c54ba14c59913f03f683bcdf430f746915a947ddf067f55a5') throw Error('FLR-06 original checksum mismatch');
const blendTarget=path.join(root,'figures/flr-06-blend-tradeoff.svg');
const blendSvg=renderBlends(JSON.parse(blendRaw.toString('utf8')));
if (process.argv.includes('--check')) {
 if (!fs.readFileSync(blendTarget).equals(Buffer.from(blendSvg,'utf8'))) throw Error('FLR-06 figure differs');
 console.log('FLR-06 checksum and exact figure regeneration: PASS');
} else fs.writeFileSync(blendTarget,blendSvg,'utf8');
