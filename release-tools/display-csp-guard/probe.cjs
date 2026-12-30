'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {renderer,bridge} = JSON.parse(fs.readFileSync(0,'utf8'));
let results={};
function check(name,callback){try{callback();results[name]=true}catch(e){results[name]=String(e.message)}}
const render = vm.runInNewContext('('+renderer+')',{rfWindows:[['30 s',30000]],St:x=>x,ee:x=>String(x)});
const base={active:true,trace_elapsed_ms:1000,view_window_ms:30000,rssi_points:[{ms:900,dbm:-95},{ms:980,dbm:-80}],buttons:[{name:'B1',count:1,color_index:0,recent_events:[{ms:950,detected:true}]},{name:'B2',count:1,color_index:1,recent_events:[{ms:970,detected:false}]}]};
function el(dataset){let map={};return {dataset,style:{setProperty:(name,val)=>{map[name]=val}},map}}
function fixture(html){let attrs=(name)=>[...html.matchAll(new RegExp('data-rf-'+name+'="([^"]*)"','g'))].map(m=>m[1]);let root=el({rfWidth:attrs('width')[0],rfHeight:attrs('height')[0]});let rows=attrs('color').map(x=>el({rfColor:x}));let ticks=attrs('top').map(x=>el({rfTop:x}));root.querySelectorAll=(sel)=>sel==='[data-rf-color]'?rows:sel==='[data-rf-top]'?ticks:[];return {root,rows,ticks}}
check('inactive_returns_empty',()=>assert.equal(render({...base,active:false},3840,2160),''));
for(const [w,h] of [[3840,2160],[1920,1080],[1366,768],[640,480]]){
 const html=render(base,w,h), f=fixture(html);
 check(`data_dimensions_${w}`,()=>{assert.equal(f.root.dataset.rfWidth,String(w));assert.equal(f.root.dataset.rfHeight,String(h));assert.doesNotMatch(html,/<main[^>]*\bstyle=/);});
 check(`data_ticks_${w}`,()=>{assert(f.ticks.length>=5);assert.equal(Number(f.ticks[0].dataset.rfTop),0);assert.equal(Number(f.ticks.at(-1).dataset.rfTop),100);assert(f.ticks.every((t,i)=>i===0||Number(t.dataset.rfTop)>Number(f.ticks[i-1].dataset.rfTop)));assert.doesNotMatch(html,/<span style="top:/);});
 check(`data_color_${w}`,()=>{assert.deepEqual(f.rows.map(r=>r.dataset.rfColor),['#54d4ee','#7fe6a9']);assert.doesNotMatch(html,/<article[^>]*style=/);});
 check(`entry_bridge_${w}`,()=>{assert(bridge,'missing entry style bridge');vm.runInNewContext(bridge,{f:{firstElementChild:f.root}});assert.equal(f.root.style.width,w+'px');assert.equal(f.root.style.height,h+'px');assert.equal(f.root.map['--rf-scale'],(h/1080).toFixed(4));assert.equal(f.root.map['--rf-h'],(h/100).toFixed(2)+'px');assert.equal(f.root.map['--rf-w'],(w/100).toFixed(2)+'px');assert.deepEqual(f.rows.map(r=>r.map['--rf-color']),['#54d4ee','#7fe6a9']);assert.deepEqual(f.ticks.map(t=>t.style.top),f.ticks.map(t=>Number(t.dataset.rfTop)+'%'));});
}
check('invalid_color_tick_not_applied',()=>{assert(bridge,'missing entry style bridge');let root=el({rfWidth:'3840',rfHeight:'2160'}), badColors=['red','url(x)','#fff','#z12345'].map(x=>el({rfColor:x})),badTicks=['NaN','-1','101','Infinity'].map(x=>el({rfTop:x}));root.querySelectorAll=(sel)=>sel==='[data-rf-color]'?badColors:badTicks;vm.runInNewContext(bridge,{f:{firstElementChild:root}});assert(badColors.every(x=>!('__rf-color' in x.map)&&!('--rf-color' in x.map)));assert(badTicks.every(x=>x.style.top===undefined));});
// Check actual axis and plotted extrema for both relative and fallback units.
// Both values are synthetic logged RSSI, not calibrated field measurements.
function numericChart(floor, expectedUnit, expectedLabels){
 const input={...base,rssi_noise_floor_dbm:floor,rssi_points:[{ms:900,dbm:-130},{ms:980,dbm:-20}]};
 const html=render(input,3840,2160);
 const axis=html.match(/<div class="rf-y-axis">(.*?)<\/div>/s);
 assert(axis,'missing axis');
 const labels=[...axis[1].matchAll(/<span[^>]*>(-?\d+)<\/span>/g)].map(m=>Number(m[1]));
 assert.deepEqual(labels,expectedLabels);
 assert(html.includes('CC1101 · '+expectedUnit+' · 50 ms Spitzenwert'));
 assert(html.includes('Pegel: CC1101 RSSI, nicht kalibriert'));
 assert(html.includes('<b class="rf-level-current">'+(floor===null?-20:90)+' '+expectedUnit+'</b>'));
 const line=html.match(/<polyline points="([^"]+)"/);assert(line,'missing two-point RSSI polyline');
 const coords=line[1].trim().split(/\s+/).map(pair=>pair.split(',').map(Number));
 assert.equal(coords.length,2);assert(coords.every(([x,y])=>Number.isFinite(x)&&Number.isFinite(y)&&x>=0&&x<=1000&&y>=0&&y<=100));
 assert.deepEqual(coords.map(v=>v[1]),[100,0]);assert(coords[0][0]<coords[1][0]);
}
check('numeric_relative_floor_extrema',()=>numericChart(-110,'dB rel.',Array.from({length:12},(_,i)=>90-i*10)));
check('numeric_no_floor_dbm_extrema',()=>numericChart(null,'dBm',Array.from({length:12},(_,i)=>-20-i*10)));
console.log(JSON.stringify(results));
