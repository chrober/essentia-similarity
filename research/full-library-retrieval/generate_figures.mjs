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
