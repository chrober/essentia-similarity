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

function verifyFinal(d,b){
 const winner="blend_diagonal_track_weighted_a50",raw="bliss_static_unit",teacher="equal_head_cost";
 const check=(v)=>{if(!v)throw Error("FLR-07 archive contract");};
 check(d.schema==="wp3-flr07-frozen-test-v1"&&d.status==="PASS"&&d.selected_candidate===winner&&d.direct_hybrid_selected===null&&d.flr06_validation_replay_max_abs_error===0);
 check(d.flr06_report_sha256==="8732cb510447f88c54ba14c59913f03f683bcdf430f746915a947ddf067f55a5"&&d.split_report_sha256===b.split_report_sha256&&d.private_manifest_sha256===b.private_manifest_sha256&&JSON.stringify(d.snapshot_digests)===JSON.stringify(b.snapshot_digests)&&JSON.stringify(d.model_pins)===JSON.stringify(b.model_pins));
 check(d.test_tracks===9754&&d.test_groups===281&&d.test_feature_rows_read===9754&&d.common_geometry_valid===9754&&d.genre_geometry_valid===9754&&d.mood_geometry_valid===9754&&d.source_bytes_unchanged&&!d.test_used_for_selection&&!d.model_refitted&&!d.production_metric_selected&&!d.human_quality_evaluated&&!d.external_independent_test);
 check(JSON.stringify(d.methods)===JSON.stringify([...b.methods.slice(0,16),winner])&&JSON.stringify(d.top_k)==="[10,20,50]");
 for(const [name,s] of Object.entries(d.scopes)){
  check(s.queries===9754&&s.requested_queries===9754&&s.query_groups===281&&s.requested_groups===281&&Object.keys(s.overlap).length===136);
  for(let i=0;i<17;i++)for(let j=i+1;j<17;j++)for(const k of d.top_k){
   const o=s.overlap[d.methods[i]+"__"+d.methods[j]][k];
   check(["group_macro","query_macro"].every(n=>Number.isFinite(o[n])&&o[n]>=0&&o[n]<=1));
  }
  for(const n of d.methods)for(const k of d.top_k){const v=s.same_group_neighbor_fraction_query_macro[n][k];check(Number.isFinite(v)&&v>=0&&v<=1&&(name!=="other_identity_groups"||v===0));}
 }
 for(const [x,p] of [[b,d.validation_primary_endpoint],[d,d.test_primary_endpoint]]){
  const o=x.scopes.other_identity_groups.overlap;
  const a=o[raw+"__"+teacher]["20"].group_macro,c=o[teacher+"__"+winner]["20"].group_macro,r=o[raw+"__"+winner]["20"].group_macro;
  check(a===p.baseline_teacher_overlap&&c===p.winner_teacher_overlap&&r===p.bliss_retention&&c-a===p.teacher_gain&&p.preservation_floor===.7&&p.both_criteria_met===(r>=.7&&c>a));
 }
}
function exportProfile(b,d){
 const name="blend_diagonal_track_weighted_a50",t=b.blend_models[name].standardized_transform,sd=b.training_std,cols=b.feature_columns;
 if(b.flr07_provisional_shortlist.bliss_only!==name||t.length!==23||cols.length!==23||sd.length!==23||t.some((r,i)=>r.length!==23||r.some((v,j)=>!Number.isFinite(v)||(i===j?v<=0:v!==0)))||sd.some(v=>!Number.isFinite(v)||v<=0))throw Error("not positive diagonal");
 const w=t.map((r,i)=>r[i]/sd[i]),m=Math.max(...w),s=b.calibration_scales,prior=d.models.diagonal_track_weighted.standardized_squared_coordinate_weights;
 const err=Math.max(...w.map((v,i)=>Math.abs(v*v-(.5/s.bliss_static_unit+.5*prior[i]/(s.diagonal_track_weighted*sd[i]**2)))));
 if(err>1e-12||!w.every(v=>Number.isFinite(v)&&v>0))throw Error("blend formula mismatch");
 return {schema:"wp3-experimental-bliss-coordinate-profile-v1",status:"RESEARCH_ONLY",candidate:name,source_flr06_sha256:"8732cb510447f88c54ba14c59913f03f683bcdf430f746915a947ddf067f55a5",source_flr04_sha256:b.flr04_report_sha256,feature_order:cols,coordinate_multipliers:w,squared_distance_coefficients:w.map(v=>v*v),max_normalized_coordinate_multipliers:w.map(v=>v/m),normalization_divisor:m,normalization_preserves_rank_in_exact_arithmetic:true,requires_essentia_at_inference:false,requires_training_standardization_at_inference:false,reference_mixer_revision:"5f2430aae765521f71cb6cae47c90c7d3eff1fcc",native_retrieval_parity_verified:false,installed_configuration_verified:false,production_default:false,used_test_to_fit_or_select_weights:false};
}
function renderFinal(d){
 const raw="bliss_static_unit",t="equal_head_cost",w=d.selected_candidate;
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="555" viewBox="0 0 1040 555" role="img" aria-labelledby="title">\n<title id="title">FLR-07 frozen holdout: teacher agreement and retention</title>\n<rect width="1040" height="555" fill="white"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="32" y="38" font-size="24" font-weight="bold">FLR-07: frozen holdout confirms both primary criteria</text>\n<text x="32" y="65" font-size="14">9,754 held-out tracks, 281 components; no refit or test-based selection.</text>\n<text x="32" y="104" font-size="16" font-weight="bold">Primary endpoint: cross-group group-macro Top20</text>\n';
 for(const [i,p] of [d.validation_primary_endpoint,d.test_primary_endpoint].entries()){
  const y=125+i*90;
  s+=`<text x="32" y="${y+21}" font-size="15">${i?"Test":"Validation"}</text>\n`;
  for(const [j,v] of [p.baseline_teacher_overlap,p.winner_teacher_overlap].entries()){
   const z=y+j*28,b=v*12000;
   s+=`<rect x="155" y="${z}" width="${b.toFixed(3)}" height="20" fill="${j?"#188e83":"#829ab6"}"/><text x="${(164+b).toFixed(3)}" y="${z+15}" font-size="13">${(100*v).toFixed(4)}%</text>\n`;
  }
  s+=`<text x="570" y="${y+15}" font-size="14">Bliss retention ${(100*p.bliss_retention).toFixed(2)}%</text><rect x="570" y="${y+25}" width="390" height="20" fill="#edf1f5"/><rect x="570" y="${y+25}" width="${(390*p.bliss_retention).toFixed(3)}" height="20" fill="#188e83"/><line x1="843" x2="843" y1="${y+22}" y2="${y+48}" stroke="#17283c" stroke-dasharray="3 2"/>\n`;
 }
 s+='<text x="32" y="305" font-size="13">Grey: static Bliss; teal: frozen blend. Dashed line: 70% retention floor.</text>\n<text x="32" y="342" font-size="16" font-weight="bold">Test: other neighborhood depths (secondary)</text>\n<text x="32" y="373" font-size="14">K</text><text x="155" y="373" font-size="14">Static teacher overlap</text><text x="410" y="373" font-size="14">Blend teacher overlap</text><text x="680" y="373" font-size="14">Bliss retention</text>\n';
 const o=d.scopes.other_identity_groups.overlap;
 for(const [i,k] of d.top_k.entries()){
  const y=402+i*30;
  const v=[o[raw+"__"+t][k].group_macro,o[t+"__"+w][k].group_macro,o[raw+"__"+w][k].group_macro];
  s+=`<text x="32" y="${y}" font-size="14">${k}</text>${v.map((a,j)=>`<text x="${[155,410,680][j]}" y="${y}" font-size="14">${(100*a).toFixed(4)}%</text>`).join("")}\n`;
 }
 return s+'<text x="32" y="519" font-size="13">Teacher agreement is a proxy; no human quality, deployed-mixer or external validation claim.</text>\n</g>\n</svg>\n';
}
const finalRaw=fs.readFileSync(path.join(root,'data/flr-07.json'));
if (crypto.createHash('sha256').update(finalRaw).digest('hex') !== '7e2b15bb309031d44785ab2173b9abd8c140529e6bdd461fc3cb40d204241a80') throw Error('FLR-07 original checksum mismatch');
const finalReport=JSON.parse(finalRaw.toString('utf8')),blendReport=JSON.parse(blendRaw.toString('utf8'));
verifyFinal(finalReport,blendReport);
const frozenProfile=JSON.stringify(exportProfile(blendReport,JSON.parse(diagRaw.toString('utf8'))),null,2)+'\n';
for(const [target,content] of [['figures/flr-07-holdout.svg',renderFinal(finalReport)],['data/experimental-bliss-coordinate-profile.json',frozenProfile]]){
 const dest=path.join(root,target);
 if(process.argv.includes('--check')){if(!fs.readFileSync(dest).equals(Buffer.from(content,'utf8')))throw Error(target+' differs');}else fs.writeFileSync(dest,content,'utf8');
}
console.log('FLR-07 original checksum, endpoint and frozen profile regeneration: PASS');

function renderConfigured(d){
 const names=["configured_static_projection","configured_plus_frozen_a10","configured_plus_frozen_a25","configured_plus_frozen_a50","bliss_static_unit","blend_diagonal_track_weighted_a50"];
 const labels=["Configured static","10% frozen","25% frozen","50% frozen","Unit Bliss","Frozen FLR-06"];
 const groups=["tempo","timbre","loudness","chroma"],colors=["#4176a9","#188e83","#b58b50","#8065b0"];
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="590" viewBox="0 0 1040 590" role="img" aria-labelledby="title">\n<title id="title">NQ-03A configured static sensitivity</title>\n<rect width="1040" height="590" fill="white"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="30" y="37" font-size="24" font-weight="bold">NQ-03A: configured static metric sensitivity</text>\n<text x="30" y="64" font-size="14">Exploratory validation; no adaptive simulation, native execution or test access.</text>\n<text x="30" y="103" font-size="15" font-weight="bold">Method</text><text x="230" y="103" font-size="15" font-weight="bold">Teacher %</text><text x="345" y="103" font-size="15" font-weight="bold">Configured retention</text><text x="550" y="103" font-size="15" font-weight="bold">Calibration mean squared distance share</text>\n';
 names.forEach((n,i)=>{
 const y=125+i*60,p=d.primary_endpoints[n],v=d.group_contributions[n].calibration_mean_squared_distance_share;
 s+=`<text x="30" y="${y+21}" font-size="15">${labels[i]}</text><text x="230" y="${y+21}" font-size="15">${(100*p.teacher_overlap).toFixed(3)}</text><text x="345" y="${y+21}" font-size="15">${(100*p.configured_static_retention).toFixed(2)}%</text>\n`;
 let x=550;
 groups.forEach((k,j)=>{let w=450*v[k];s+=`<rect x="${x.toFixed(5)}" y="${y}" width="${w.toFixed(5)}" height="32" fill="${colors[j]}"/>\n`;if(v[k]>.12)s+=`<text x="${(x+w/2).toFixed(3)}" y="${y+21}" font-size="12" fill="white" text-anchor="middle">${(100*v[k]).toFixed(1)}%</text>\n`;x+=w;});
 });
 groups.forEach((k,j)=>{let x=550+112*j;s+=`<rect x="${x}" y="497" width="12" height="12" fill="${colors[j]}"/><text x="${x+17}" y="508" font-size="13">${k}</text>\n`;});
 return s+'<text x="30" y="544" font-size="13">Top20 cross-group group macro; 9,754 validation queries; 6,503 calibration tracks.</text>\n<text x="30" y="565" font-size="13">Distance shares are global pair averages, not local or adaptive behavior. Teacher overlap is a proxy.</text>\n</g>\n</svg>\n';
}
const configuredRaw=fs.readFileSync(path.join(root,'data/nq-03a-static.json'));
if (crypto.createHash('sha256').update(configuredRaw).digest('hex') !== 'b855c832e4e587bfb4c4630481473468cb390a744341311f59f1453fa63b1586') throw Error('NQ-03A original checksum mismatch');
const configuredReport=JSON.parse(configuredRaw.toString('utf8'));
if(configuredReport.status!=='PASS'||configuredReport.test_feature_rows_read!==0||configuredReport.flr06_shared_replay_max_abs_error!==0) throw Error('NQ-03A report contract');
const configuredTarget=path.join(root,'figures/nq-03a-static.svg');
const configuredSvg=renderConfigured(configuredReport);
if(process.argv.includes('--check')){if(!fs.readFileSync(configuredTarget).equals(Buffer.from(configuredSvg,'utf8'))) throw Error('NQ-03A figure differs');}else fs.writeFileSync(configuredTarget,configuredSvg,'utf8');
console.log('NQ-03A original checksum and figure regeneration: PASS');

function renderDH(d){
 const raw="bliss_static_unit",cfg="configured_static_projection",teacher="equal_head_cost";
 const scope=d.scopes.other_identity_groups.overlap;
 const overlap=(a,b,k)=>a===b?1:(scope[a+"__"+b]||scope[b+"__"+a])[String(k)].group_macro;
 const colors=["#315f96","#16877c"], bases=[raw,cfg];
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="680" viewBox="0 0 1060 680" role="img" aria-labelledby="title">\n<title id="title">DH-01 direct hybrid sensitivity</title>\n<rect width="1060" height="680" fill="white"/>\n<g font-family="Arial,sans-serif" fill="#17283c">\n<text x="30" y="34" font-size="24" font-weight="bold">DH-01: small-alpha direct hybrid sensitivity</text>\n<text x="30" y="57" font-size="14">Validation: 9,754 queries / 280 identity groups. Cross-group group macro.</text>\n';
 const rows=bases.map(base=>[{alpha:0,base_retention:1,teacher_overlap:overlap(base,teacher,20)},...Object.values(d.primary_endpoints).filter(v=>v.base===base&&!v.replay_control).sort((a,b)=>a.alpha-b.alpha)]);
 for(let panel=0;panel<2;panel++){
  const x=75+panel*520,y=105,w=425,h=245,max=panel===0?100:7;
  const px=a=>x+w*a/.1,py=v=>y+h*(1-v/max);
  const title=panel===0?"Base retention (%)":"Combined teacher overlap (%)";
  s+=`<text x="${x}" y="${y-15}" font-size="16" font-weight="bold">${title}</text>\n`;
  for(const v of panel===0?[0,20,40,60,80,100]:[0,1,2,3,4,5,6,7])s+=`<path d="M${x} ${py(v)}h${w}" stroke="#dbe2e9"/><text x="${x-9}" y="${py(v)+4}" font-size="12" text-anchor="end">${v}</text>\n`;
  if(panel===0)s+=`<path d="M${x} ${py(70)}h${w}" stroke="#b07940" stroke-dasharray="5 4"/><text x="${x+w-4}" y="${py(70)-5}" font-size="11" text-anchor="end">historical 70% reference</text>\n`;
  for(const a of [0,.01,.025,.05,.1])s+=`<text x="${px(a)}" y="${y+h+18}" text-anchor="middle" font-size="12">${a*100}%</text>\n`;
  rows.forEach((r,j)=>{
   const key=panel===0?"base_retention":"teacher_overlap";
   s+=`<polyline fill="none" stroke="${colors[j]}" stroke-width="2.5" points="${r.map(v=>px(v.alpha).toFixed(3)+","+py(100*v[key]).toFixed(3)).join(" ")}"/>\n`;
   for(const v of r)s+=`<circle cx="${px(v.alpha).toFixed(3)}" cy="${py(100*v[key]).toFixed(3)}" r="3.5" fill="${colors[j]}"/>\n`;
  });
 }
 s+='<text x="75" y="391" font-size="13" fill="#315f96">● Unit Bliss base</text><text x="250" y="391" font-size="13" fill="#16877c">● Configured static base</text>\n<text x="30" y="423" font-size="16" font-weight="bold">Retention across retrieval depths (%)</text>\n';
 const xx=[30,270,450,630,810],yy=449;
 ["Base / depth","1%","2.5%","5%","10%"].forEach((v,i)=>{s+=`<text x="${xx[i]}" y="${yy}" font-size="13" font-weight="bold">${v}</text>\n`;});
 bases.forEach((base,j)=>{[10,20,50].forEach((k,i)=>{
  const y=471+(j*3+i)*24;
  s+=`<text x="30" y="${y}" font-size="13">${j?"Configured":"Unit"} K${k}</text>\n`;
  Object.entries(d.primary_endpoints).filter(([,r])=>r.base===base&&!r.replay_control).sort((a,b)=>a[1].alpha-b[1].alpha).forEach(([n],l)=>{s+=`<text x="${xx[l+1]}" y="${y}" font-size="13">${(100*overlap(base,n,k)).toFixed(2)}</text>\n`;});
 });});
 return s+'<text x="30" y="630" font-size="13">Alpha mixes globally calibrated squared costs, not feature counts or local influence.</text>\n<text x="30" y="651" font-size="13">Teacher is part of the hybrid. No independent musical-quality or adaptive-runtime claim.</text>\n</g>\n</svg>\n';
}
const dhRaw=fs.readFileSync(path.join(root,'data/dh-01.json'));
if(crypto.createHash('sha256').update(dhRaw).digest('hex')!=='176408cb5b3642e96ca39c6cee5840745163fd88d3a4af28e0564989437048f9') throw Error('DH-01 original checksum mismatch');
const dhReport=JSON.parse(dhRaw.toString('utf8'));
if(dhReport.status!=='PASS'||dhReport.test_feature_rows_read!==0||dhReport.nq03a_replay_max_abs_error!==0||dhReport.flr06_shared_replay_max_abs_error!==0||dhReport.methods.length!==23||Object.values(dhReport.scopes).some(s=>Object.keys(s.overlap).length!==253)) throw Error('DH-01 report contract');
const dhTarget=path.join(root,'figures/dh-01-small-alpha.svg');
const dhSvg=renderDH(dhReport);
if(process.argv.includes('--check')){if(!fs.readFileSync(dhTarget).equals(Buffer.from(dhSvg,'utf8'))) throw Error('DH-01 figure differs');}else fs.writeFileSync(dhTarget,dhSvg,'utf8');
console.log('DH-01 original checksum and figure regeneration: PASS');

function verifyHQFeasibility(d){
 const check=(v)=>{if(!v)throw Error("HQ-01C report contract");};
 check(d.schema==="hq01c-local-pilot-feasibility-v1"&&d.status==="OBSERVED"&&d.scope==="known_validation_new_label_pilot_feasibility_only");
 check(d.dh01_sha256==="176408cb5b3642e96ca39c6cee5840745163fd88d3a4af28e0564989437048f9"&&d.nq03a_sha256==="b855c832e4e587bfb4c4630481473468cb390a744341311f59f1453fa63b1586");
 check(d.seed===20261216&&d.top_k===20&&d.validation_tracks===9754&&d.unique_groups===280&&d.reserved_anchor_groups===64&&d.requested_unique_trials===64);
 check(d.proposed_repeats_not_generated===8&&d.all_requested_trials_feasible===false&&d.test_feature_rows_read===0&&d.source_bytes_unchanged===true&&d.strict_group_disjoint===true&&d.greedy_assignment_not_maximal===true);
 for(const k of ["audio_opened","private_trial_manifest_written","human_judgments_collected","model_fitted"])check(d[k]===false);
 check(d.contrast_counts.map(r=>r.contrast).join(",")==="U/H25,T/H50,C/CH,CT/CH");
 for(const r of d.contrast_counts){
  check(r.requested===16&&[r.feasible,r.identical_top_k,r.no_group_disjoint_pair].every(x=>Number.isInteger(x)&&x>=0)&&r.feasible+r.identical_top_k+r.no_group_disjoint_pair===r.requested);
  check(r.mean_shared_top_k_fraction>=0&&r.mean_shared_top_k_fraction<=1&&Math.abs(r.mean_shared_top_k_fraction*r.requested*d.top_k-Math.round(r.mean_shared_top_k_fraction*r.requested*d.top_k))<1e-10);
 }
 check(d.selected_trials===d.contrast_counts.reduce((s,r)=>s+r.feasible,0)&&d.selected_groups===3*d.selected_trials&&d.selected_groups<=d.unique_groups);
}
function renderHQFeasibility(d){
 const colors=["#16877c","#b07940","#9ca8b6"];
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="960" height="400" viewBox="0 0 960 400" role="img" aria-labelledby="title">\n<title id="title">HQ-01C local pilot feasibility</title>\n<rect width="960" height="400" fill="white"/>\n<g font-family="Arial, sans-serif" fill="#17283c">\n<text x="30" y="35" font-size="24" font-weight="bold">HQ-01C: local blinded pilot feasibility</text>\n';
 s+=`<text x="30" y="62" font-size="14">${d.selected_trials} of ${d.requested_unique_trials} feasible trials; ${d.selected_groups} distinct identity groups; no judgments.</text>\n`;
 s+='<text x="30" y="106" font-size="14" font-weight="bold">Contrast</text><text x="190" y="106" font-size="14" font-weight="bold">Trial accounting</text><text x="720" y="106" font-size="14" font-weight="bold">Shared top-20</text>\n';
 for(const [i,r] of d.contrast_counts.entries()){
  const y=122+i*45;
  s+=`<text x="30" y="${y+21}" font-size="15">${r.contrast}</text>\n`;
  let x=190;
  [r.feasible,r.no_group_disjoint_pair,r.identical_top_k].forEach((v,j)=>{if(v===0)return;const w=v/r.requested*480;s+=`<rect x="${x}" y="${y}" width="${w}" height="30" fill="${colors[j]}"/><text x="${x+w/2}" y="${y+20}" text-anchor="middle" fill="${j===2?"#17283c":"white"}" font-size="13">${v}</text>\n`;x+=w;});
  s+=`<text x="720" y="${y+21}" font-size="15">${(100*r.mean_shared_top_k_fraction).toFixed(2)}%</text>\n`;
 }
 ["Feasible","No disjoint pair found","Identical top-K"].forEach((v,i)=>{const x=[30,225,510][i];s+=`<rect x="${x}" y="320" width="13" height="13" fill="${colors[i]}"/><text x="${x+19}" y="331" font-size="13">${v}</text>\n`;});
 return s+'<text x="30" y="367" font-size="13">Fixed seed and greedy assignment; not a maximum matching or a musical-quality result.</text>\n</g>\n</svg>\n';
}
const hqRaw=fs.readFileSync(path.join(root,'data/hq-01c-feasibility.json'));
if(crypto.createHash('sha256').update(hqRaw).digest('hex')!=='995f52c0f3377c0cec34d0011d2ca9e9a1c9e86d0c5fc56ecee60749f8ad7dc3')throw Error('HQ-01C original checksum mismatch');
const hqReport=JSON.parse(hqRaw.toString('utf8'));
verifyHQFeasibility(hqReport);
const hqTarget=path.join(root,'figures/hq-01c-feasibility.svg');
const hqSvg=renderHQFeasibility(hqReport);
if(process.argv.includes('--check')){if(!fs.readFileSync(hqTarget).equals(Buffer.from(hqSvg,'utf8')))throw Error('HQ-01C figure differs');}else fs.writeFileSync(hqTarget,hqSvg,'utf8');
console.log('HQ-01C original checksum, accounting and figure regeneration: PASS');

const dsRaw=fs.readFileSync(path.join(root,'data/ds-02b-native.json'));
if(crypto.createHash('sha256').update(dsRaw).digest('hex')!=='bdf78fe5237d789b04d7a2eb1df97240e50d13b290461733fd1e7bd7a2dafec6')throw Error('DS-02B checksum mismatch');
const dsReport=JSON.parse(dsRaw.toString('utf8'));
if(dsReport.status!=='OBSERVED'||dsReport.catalogue_tracks!==9754||dsReport.test_feature_rows_read!==0||dsReport.all_targets_reached!==true||dsReport.all_exact_queue_replays!==true||dsReport.source_bytes_unchanged!==true||dsReport.temporary_processes_reaped!==true||Object.keys(dsReport.arms).length!==4)throw Error('DS-02B contract');
for(const [name,arm] of Object.entries(dsReport.arms)){
 if(!arm.exact_queue_replay||!arm.same_playlist_order||arm.runs.length!==2)throw Error('DS-02B replay');
 for(const r of arm.runs)if(r.playlist_tracks!==50||r.refill_requests!==10||r.returned_candidates!==50||r.discarded_duplicates!==0||r.appended_tracks!==47||r.native_algorithm_counts[name==='configured_adaptive_no_matrix'?'variance-based':'no_adaptive_debug']!==10)throw Error('DS-02B accounting');
}
console.log('DS-02B original checksum and trajectory accounting: PASS');

function verifyDS04(d){
 if(d.schema!=="ds04a-native-playlist-diagnostics-v1"||d.status!=="OBSERVED"||d.unique_playlist_tracks!==160||d.initial_tracks!==3||d.generated_tracks_per_arm!==47||d.native_report_sha256!=="bdf78fe5237d789b04d7a2eb1df97240e50d13b290461733fd1e7bd7a2dafec6"||d.test_feature_rows_read!==0||d.human_quality_evaluated!==false||d.private_playlist_origin_cryptographically_bound_to_original_run!==false||!d.source_bytes_unchanged||Object.keys(d.arms).length!==4||Object.keys(d.pairwise).length!==6)throw Error("DS04 report contract");
 for(const a of Object.values(d.arms)){
  if(a.generated_tracks!==47||a.blocks.map(b=>b.tracks).join(",")!=="10,10,10,10,7")throw Error("DS04 block count");
  for(const [k,f] of [["adjacent","adjacent_mean"],["initial_seed_distance","initial_seed_mean"]])
   for(const [m,v] of Object.entries(a[k]))if(Math.abs(a.blocks.reduce((s,b)=>s+b.tracks*b[f][m],0)/47-v.mean)>1e-12||!Number.isFinite(v.mean)||v.mean<0||v.mean>v.max)throw Error("DS04 block replay");
  for(const k of ["artist_credit","album_credit","conservative_identity_group"])if(a[k].known_generated+a[k].missing_generated!==47||a[k].unique_generated>a[k].known_generated||a[k].repeat_within_previous_8>47)throw Error("DS04 identity accounting");
 }
 for(const v of Object.values(d.pairwise))if(Math.abs(v.generated_overlap-v.shared_generated_tracks/47)>1e-12||Math.abs(v.generated_jaccard-v.shared_generated_tracks/(94-v.shared_generated_tracks))>1e-12)throw Error("DS04 pair accounting");
}
function renderDS04(d){
 const arms=["unit_static","frozen_transfer_static","configured_static","configured_adaptive_no_matrix"],labels=["Unit","Learned","Configured","Adaptive"],colors=["#496c9b","#16877c","#8065b0","#b07940"];
 const metrics=["bliss_unit_squared","genre_centered_cost","mood_centered_cost","tempo_coordinate_absolute"],names=["Bliss squared","Genre cost","Mood cost","Tempo coordinate"];
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="700" viewBox="0 0 1040 700" role="img" aria-labelledby="title">\n<title id="title">DS-04A native playlist diagnostics</title>\n<rect width="1040" height="700" fill="white"/>\n<g font-family="Arial,sans-serif" fill="#17283c">\n<text x="30" y="34" font-size="24" font-weight="bold">DS-04A: native playlist diagnostics</text>\n<text x="30" y="57" font-size="14">One scenario, 47 generated tracks per arm. Common reference distances; not human quality.</text>\n';
 metrics.forEach((m,j)=>{
 const x=75+(j%2)*500,y=110+Math.floor(j/2)*250,w=405,h=165;
 const max=[.8,.4,.4,.24][j];
 s+=`<text x="${x}" y="${y-15}" font-size="15" font-weight="bold">${names[j]}: initial seed distance</text>\n`;
 for(let i=0;i<=4;i++){const v=max*i/4,yy=y+h*(1-i/4);s+=`<path d="M${x} ${yy}h${w}" stroke="#dce3e9"/><text x="${x-9}" y="${yy+4}" text-anchor="end" font-size="12">${v.toFixed(2)}</text>\n`;}
 arms.forEach((a,i)=>{const pts=d.arms[a].blocks.map((b,k)=>[x+20+k*90,y+h*(1-b.initial_seed_mean[m]/max)]);s+=`<polyline points="${pts.map(p=>p.map(v=>v.toFixed(3)).join(",")).join(" ")}" fill="none" stroke="${colors[i]}" stroke-width="2.5"/>\n`;pts.forEach(([cx,cy])=>s+=`<circle cx="${cx}" cy="${cy.toFixed(3)}" r="3" fill="${colors[i]}"/>\n`);});
 ["1-10","11-20","21-30","31-40","41-47"].forEach((v,k)=>s+=`<text x="${x+20+k*90}" y="${y+h+18}" text-anchor="middle" font-size="12">${v}</text>\n`);
 });
 labels.forEach((v,i)=>{const x=75+i*235;s+=`<rect x="${x}" y="596" width="12" height="12" fill="${colors[i]}"/><text x="${x+18}" y="607" font-size="13">${v}</text>\n`;});
 s+='<text x="30" y="644" font-size="13">Blocks contain 10/10/10/10/7 tracks. The same three initial seeds are used for each arm.</text>\n<text x="30" y="665" font-size="13">Native static and adaptive selectors differ; no production or population-level claim.</text>\n</g>\n</svg>\n';return s;
}
const ds04Raw=fs.readFileSync(path.join(root,'data/ds-04a-diagnostics.json'));
if(crypto.createHash('sha256').update(ds04Raw).digest('hex')!=='edeec28f97ced2a9aebe8f32b1e1eabc70ed0c4eb6add75956d53959750de89e')throw Error('DS04 checksum');
const ds04=JSON.parse(ds04Raw.toString('utf8'));verifyDS04(ds04);
const ds04target=path.join(root,'figures/ds-04a-seed-drift.svg');const ds04svg=renderDS04(ds04);
if(process.argv.includes('--check')){if(!fs.readFileSync(ds04target).equals(Buffer.from(ds04svg,'utf8')))throw Error('DS04 figure differs');}else fs.writeFileSync(ds04target,ds04svg,'utf8');
console.log('DS04 original checksum, accounting and figure: PASS');

function verifyDS03(d){
 const check=(v)=>{if(!v)throw Error("DS03 contract");};
 check(d.schema==="ds03a-common-exact-trajectories-v1"&&d.status==="OBSERVED"&&d.catalogue_tracks===9754&&d.native_diagnostic_replay_max_abs_error===0&&d.complete_arms.join(",")==="U,T,C,CT,H25,H50,CH,E"&&d.test_feature_rows_read===0&&d.source_bytes_unchanged===true&&d.player_commands_sent===false&&d.human_quality_evaluated===false&&Object.keys(d.pairwise).length===66);
 for(const a of Object.values(d.arms)){
 check(a.exact_queue_replay===true&&a.runs.length===2);
 for(const r of a.runs)check(r.status==="TARGET_REACHED"&&r.playlist_tracks===50&&r.refill_requests===10&&r.appended_tracks===47&&r.discarded_duplicates===0);
 const q=a.diagnostics;check(q.generated_tracks===47&&q.blocks.map(b=>b.tracks).join(",")==="10,10,10,10,7");
 for(const [k,f] of [["adjacent","adjacent_mean"],["initial_seed_distance","initial_seed_mean"]])
 for(const [m,v] of Object.entries(q[k]))check(Number.isFinite(v.mean)&&Math.abs(q.blocks.reduce((s,b)=>s+b.tracks*b[f][m],0)/47-v.mean)<1e-12);
 for(const k of ["artist_credit","album_credit"])check(q[k].known_generated+q[k].missing_generated===47&&q[k].repeat_within_previous_8===0);
 }
 for(const v of Object.values(d.pairwise))check(Math.abs(v.generated_overlap-v.shared_generated_tracks/47)<1e-12&&Math.abs(v.generated_jaccard-v.shared_generated_tracks/(94-v.shared_generated_tracks))<1e-12);
}
function renderDS03(d){
 const methods=d.methods, metrics=["bliss_unit_squared","genre_centered_cost","mood_centered_cost","tempo_coordinate_absolute"],names=["Bliss","Genre","Mood","Tempo"];
 let s='<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="520" viewBox="0 0 1040 520" role="img" aria-labelledby="title">\n<title id="title">DS-03A common-selector playlist diagnostics</title>\n<rect width="1040" height="520" fill="white"/>\n<g font-family="Arial,sans-serif" fill="#17283c">\n<text x="30" y="34" font-size="24" font-weight="bold">DS-03A: common-selector playlist diagnostics</text>\n<text x="30" y="60" font-size="14">Adjacent mean costs; one scenario, 47 generated tracks per method. Lower is more similar, not better.</text>\n';
 metrics.forEach((m,j)=>{const x=120+j*225,max=Math.max(...methods.map(n=>d.arms[n].diagnostics.adjacent[m].mean));s+=`<text x="${x}" y="95" font-size="15" font-weight="bold">${names[j]}</text>\n`;methods.forEach((n,i)=>{const v=d.arms[n].diagnostics.adjacent[m].mean,y=110+i*43; if(j===0)s+=`<text x="30" y="${y+20}" font-size="15">${n}</text>\n`;s+=`<rect x="${x}" y="${y}" width="${(v/max*135).toFixed(3)}" height="26" fill="${n==="E"?"#b07940":n.startsWith("H")||n==="CH"?"#16877c":"#496c9b"}"/><text x="${x+143}" y="${y+18}" font-size="12">${v.toFixed(4)}</text>\n`;});});
 return s+'<text x="30" y="482" font-size="13">Separate scales per column. Exact replay of all eight trajectories; native selection is a separate control.</text>\n</g>\n</svg>\n';
}
const ds03raw=fs.readFileSync(path.join(root,'data/ds-03a-hybrid.json'));
if(crypto.createHash('sha256').update(ds03raw).digest('hex')!=='e884680408ad391b80a450729c68d2f8f01da6a7c5485e5adf3f211f90402886')throw Error('DS03 checksum');
const ds03=JSON.parse(ds03raw.toString('utf8'));verifyDS03(ds03);
const ds03target=path.join(root,'figures/ds-03a-adjacent.svg');const ds03svg=renderDS03(ds03);
if(process.argv.includes('--check')){if(!fs.readFileSync(ds03target).equals(Buffer.from(ds03svg,'utf8')))throw Error('DS03 figure differs');}else fs.writeFileSync(ds03target,ds03svg,'utf8');
console.log('DS03 original checksum, accounting and figure: PASS');
