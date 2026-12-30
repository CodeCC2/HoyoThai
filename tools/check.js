// node tools/check.js : วาดทุกหน้าของทั้งสองเว็บจากไฟล์ในรีโป (ไม่ต้องใช้เบราว์เซอร์) เจออะไรผิดจบด้วย error และจะไม่มีการ commit
const fs=require('fs'),path=require('path'),R=path.resolve(__dirname,'..');
const read=f=>JSON.parse(fs.readFileSync(path.join(R,f),'utf8'));
const MIN={hsr:99,zzz:67},HAND={hsr:'chars.json',zzz:'agents.json'};let bad=0;
const B=(...a)=>{if(bad++<30)console.log('ผิด',...a)};
const bal=(x,w)=>{const st=[];for(const m of x.matchAll(/<(\/?)([a-z0-9-]+)[^>]*?>/g)){if(['img','input','br'].includes(m[2]))continue;if(!m[1])st.push(m[2]);else if(st.pop()!==m[2]){B('แท็กไม่ครบ',w,m[0]);return}}if(st.length)B('แท็กค้าง',w,st)};
const tick=()=>new Promise(r=>setTimeout(r,30));
async function site(g){
 const els={},ls={};let hc;const mk=()=>({value:'',innerHTML:'',textContent:'',setAttribute(){},classList:{toggle(){}},scrollTop:0});
 const reg={};
 const w={document:{getElementById:i=>els[i]??=mk(),body:mk()},location:{hash:''},addEventListener:(k,f)=>{if(k==='hashchange')hc=f},matchMedia:()=>({matches:true}),scrollTo(){},history:{replaceState(){}},
  localStorage:{getItem:k=>ls[k]??null,setItem(k,v){ls[k]=v}},HTMLElement:class{},customElements:{define:(n,c)=>{reg[n]=c}},window:{},
  fetch:async f=>{const p=path.join(R,g,f);return fs.existsSync(p)?{ok:true,json:async()=>JSON.parse(fs.readFileSync(p,'utf8'))}:{ok:false}}};
 const h=fs.readFileSync(path.join(R,g,'index.html'),'utf8'),run=(s,x)=>new Function(...Object.keys(x),s)(...Object.values(x));
 run(fs.readFileSync(path.join(R,'auto.js'),'utf8'),w);w.HT=w.window.HT;
 run([...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n'),w);await tick();
 const hand=read(`${g}/${HAND[g]}`).filter(c=>!c.todo),a=read(`${g}/auto.json`),en=read(`${g}/auto-en.json`),ids=[...new Set([...hand,...a.c].map(c=>c.id))];
 if(ids.length<MIN[g])B(g,'เหลือ',ids.length,'ตัว');
 for(const c of a.c)if(!en.c[c.id])B(g,c.id,'ตัวใหม่ไม่มีข้อความอังกฤษ');
 const click=ds=>els.main.onclick({target:{closest:()=>({dataset:ds})}}),view=async i=>{w.location.hash='#'+i;hc();if(/กำลังโหลด/.test(els.main.innerHTML))await tick();return els.main.innerHTML};
 for(const tx of ['th','en']){
  click({tx});await tick();
  for(const i of ids){const x=await view(i);bal(x,`${g} ${i} ${tx}`);if(/undefined|NaN|\[object/.test(x)||x.length<1500)B(g,i,tx,'หน้าไม่สมบูรณ์')}
  els.t2.onclick();for(const lv of ['1','2','4','6']){click({lv});await tick();bal(els.main.innerHTML,`${g} เทียบ ${lv} ${tx}`);if(/undefined/.test(els.main.innerHTML))B(g,'หน้าเทียบ',lv,tx)}
  els.t1.onclick();
 }
 bal(els.list.innerHTML,g+' รายชื่อ');
 let n=0;for(const f of fs.existsSync(path.join(R,g,'ver'))?fs.readdirSync(path.join(R,g,'ver')):[]){
  const v=read(`${g}/ver/${f}`).v,e=new reg['ht-ver']();e.getAttribute=()=>'ver/'+f;e.insertAdjacentHTML=()=>B(g,f,'ประวัติโหลดไม่ขึ้น');if(!v.length||!v[0].s)B(g,f,'ประวัติว่าง');
  e.load();await tick();bal(e.innerHTML,`${g} ประวัติ ${f}`);if(!/class="old"/.test(e.innerHTML)||/undefined|NaN/.test(e.innerHTML))B(g,f,'ประวัติไม่สมบูรณ์');n++}
 console.log(`${g}: ${ids.length} ตัว (ตัวใหม่ที่ยังไม่มีสรุปไทย ${a.c.length}) ประวัติ ${n} ไฟล์`);
}
(async()=>{for(const g of ['hsr','zzz'])try{await site(g)}catch(e){B(g,e.stack.split('\n').slice(0,3).join(' | '))}
 for(const f of ['data/hsr.json','data/zzz.json','tools/ids.json'])read(f);
 console.log(bad?`เจอ ${bad} จุด`:'ผ่านทั้งหมด');process.exit(bad?1:0)})();
