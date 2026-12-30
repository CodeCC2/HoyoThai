// ส่วนที่อัปเดตเองของทั้งสองเว็บ: อ่าน auto.json, auto-en.json และ ver/<id>.json ที่ tools/update.py สร้าง
(()=>{
const X=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
let A={};
const day=d=>{const [y,m,n]=d.split(/[- ]/).map(Number);return `${n} ${['ม.ค.','ก.พ.','มี.ค.','เม.ย.','พ.ค.','มิ.ย.','ก.ค.','ส.ค.','ก.ย.','ต.ค.','พ.ย.','ธ.ค.'][m-1]} ${y}`};
// ตัวคูณหลายท่ารวมเป็นคำเดียว ไม่ให้รายการยาว
const names=l=>{const o=l.filter(x=>!x.startsWith('ตัวคูณ '));if(o.length<l.length)o.push(`ตัวคูณ ${l.length-o.length} ท่า`);return X(o.join(', '))};
const HT=window.HT={
 load:()=>fetch('auto.json',{cache:'no-cache'}).then(r=>r.ok?r.json():{}).catch(()=>({})),
 // รวมตัวใหม่กับสถานะเข้ากับข้อมูลที่เขียนมือ
 merge(D,a){
  A=a||{};const u=A.u||{},o=A.o||{},have=new Set(D.map(c=>c.id)),add=(A.c||[]).filter(c=>!have.has(c.id));
  for(const c of [...D,...add]){if(o[c.id])Object.assign(c,o[c.id]);if(u[c.id]){c.u=u[c.id];if(c.u.rel)delete c.b}}
  if(add.length){D.push(...add);D.sort((x,y)=>!!x.b-!!y.b||!!y.pin-!!x.pin||x.n.toLowerCase().localeCompare(y.n.toLowerCase()))}
  return D;
 },
 tag:c=>c.auto?'<i class="bo">ยังไม่มีสรุปไทย</i>':c.u&&c.u.d&&c.u.d.length?'<i class="bo">สรุปไทยเก่ากว่าเกม</i>':'',
 top(c){
  const u=c.u||{},p=[];
  if(c.auto)p.push('ตัวนี้ยังไม่มีสรุปไทย โชว์ข้อความอังกฤษในเกมให้ก่อน');
  if(u.d||u.w)p.push(`ข้อความในเกมเปลี่ยนไปแล้วหลังเขียนสรุปไทย (${X(u.l)})${u.d.length?`<br>ตัวเลขหรือผลต่างไป: ${names(u.d)}`:''}${u.w.length?`<br>ต่างแค่คำ: ${names(u.w)}`:''}<br>ข้อความล่าสุดอยู่ใน ฉบับเต็ม (EN)`);
  if(u.nf&&c.nf&&u.nf.c&&u.nf.c.length)p.push(`เบต้า ${X(u.nf.p)} V${u.nf.v} แก้แบบใหม่อีกหลังเขียนสรุปไทย: ${names(u.nf.c)}`);
  if(u.nf&&!c.nf&&u.nf.d.length)p.push(`เบต้า ${X(u.nf.p)} V${u.nf.v} กำลังปรับตัวนี้: ${names(u.nf.d)}<br>เทียบเก่ากับใหม่ได้ในประวัติข้อความอังกฤษ`);
  return (p.length?`<section class="sec">${p.map(x=>`<p class="note">${x}</p>`).join('')}</section>`:'')+(u.h?`<section class="sec"><h3>ประวัติข้อความอังกฤษ</h3><p class="hint">เว็บเก็บเองทุกรอบเบต้าและทุกแพตช์</p><ht-ver src="ver/${X(c.id)}.json"></ht-ver></section>`:'');
 },
 foot:()=>A.at?`<div class="foot"><p>เช็กข้อมูลใหม่อัตโนมัติล่าสุด ${day(A.at)} จาก nanoka.cc (ตัวจริง ${X(A.live)} เบต้า ${X(String(A.beta).split('+')[0])})</p></div>`:''
};
// ไฮไลต์คำที่อีกฝั่งไม่มี
function diff(a,b){
 const tk=s=>s.split('\n').flatMap((l,i)=>[...(i?['\n']:[]),...l.split(' ').filter(Boolean)]),x=tk(a),y=tk(b),n=x.length,m=y.length,L=Array.from({length:n+1},()=>new Uint16Array(m+1));
 for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)L[i][j]=x[i]===y[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
 const P=[],Q=[];let i=0,j=0;
 while(i<n||j<m){if(i<n&&j<m&&x[i]===y[j]){P.push([x[i++],0]);Q.push([y[j++],0])}else if(j>=m||i<n&&L[i+1][j]>=L[i][j+1])P.push([x[i++],1]);else Q.push([y[j++],1])}
 return [P,Q].map(q=>{let h='<p>',on=0,st=1;for(const [w,d] of q){if(w==='\n'){h+=(on?'</mark>':'')+'</p><p>';on=0;st=1;continue}if(on&&!d){h+='</mark>';on=0}if(!st)h+=' ';st=0;if(d&&!on){h+='<mark>';on=1}h+=X(w)}return h+(on?'</mark>':'')+'</p>'});
}
const text=t=>t.split('\n').map(l=>`<p>${X(l)}</p>`).join('');
function step(a,b,A,B){
 const m=new Map(A),n=new Map(B),ks=[...new Set([...n.keys(),...m.keys()])].filter(k=>m.get(k)!==n.get(k)),none='<p class="hint">ไม่มีช่องนี้</p>';
 return `<details><summary>${X(a.l)} ไป ${X(b.l)}: ${ks.length?`เปลี่ยน ${ks.length} จุด`:'ไม่มีอะไรเปลี่ยน'}</summary><p class="hint">เก็บเมื่อ ${day(b.at)} (build ${X(b.b)})</p>${ks.map(k=>{const [x,y]=m.has(k)&&n.has(k)?diff(m.get(k),n.get(k)):[m.has(k)?text(m.get(k)):none,n.has(k)?text(n.get(k)):none];return `<div class="k en"><h4 lang="en">${X(k)}</h4><div class="on"><div><i>${X(a.l)}</i><div lang="en">${x}</div></div><div><i>${X(b.l)}</i><div lang="en">${y}</div></div></div></div>`}).join('')}</details>`;
}
customElements.define('ht-ver',class extends HTMLElement{
 connectedCallback(){this.innerHTML='<div class="pick ver av4"><button style="width:auto;padding:0 16px">ดูว่าแต่ละรอบเปลี่ยนอะไร</button></div>';this.onclick=e=>{const b=e.target.closest('button');if(b){e.stopPropagation();this.load()}}}
 load(){
  this.innerHTML='<p class="empty">กำลังโหลดประวัติ</p>';
  fetch(this.getAttribute('src'),{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(({v})=>{
   let s=null;const f=v.map(x=>s=x.s||s),h=[];
   for(let i=v.length-1;i>0;i--)h.push(step(v[i-1],v[i],f[i-1],f[i]));
   this.innerHTML=`<div class="old">${h.join('')||`<p class="hint">ตอนนี้มีรอบเดียว: ${X(v[0].l)} เก็บเมื่อ ${day(v[0].at)}</p>`}</div>`;
  }).catch(()=>{this.connectedCallback();this.insertAdjacentHTML('afterbegin','<p class="empty">โหลดประวัติไม่ขึ้น</p>')});
 }
});
})();
