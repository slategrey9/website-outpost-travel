() => {
 const s=document.querySelector('script[data-dc-script]');
 class DCLogic{constructor(){this.props={};this.state={};} setState(){} }
 const C=new Function('DCLogic', s.textContent+'; return Component;')(DCLogic);
 const vals=new C().renderVals();
 const look=(p,sc)=>{p=p.trim(); if(p==='true')return true; if(p==='false')return false; if(/^-?\d+(\.\d+)?$/.test(p))return +p;
   let v=sc; for(const k of p.split('.')){ if(v==null)return ''; v=v[k]; } return v==null?'':v; };
 const sub=(str,sc)=>str.replace(/\{\{([^}]*)\}\}/g,(m,p)=>look(p,sc));
 const whole=(str,sc)=>{const m=str.match(/^\{\{([^}]*)\}\}$/); return m?look(m[1],sc):sub(str,sc);};
 function ex(node,sc){
  for(const ch of [...node.childNodes]){
   if(ch.nodeType===3){ if(ch.data.includes('{{')) ch.data=sub(ch.data,sc); continue; }
   if(ch.nodeType!==1) continue;
   const tag=ch.tagName.toLowerCase();
   if(tag==='sc-for'){ const list=whole(ch.getAttribute('list'),sc)||[]; const as=ch.getAttribute('as')||'item';
     list.forEach((it,i)=>{ const frag=document.createElement('div'); frag.innerHTML=ch.innerHTML; ex(frag,Object.assign(Object.create(sc),{[as]:it,$index:i})); while(frag.firstChild) ch.parentNode.insertBefore(frag.firstChild,ch); });
     ch.remove(); continue; }
   if(tag==='sc-if'){ const v=whole(ch.getAttribute('value'),sc); if(v){ ex(ch,sc); while(ch.firstChild) ch.parentNode.insertBefore(ch.firstChild,ch);} ch.remove(); continue; }
   for(const a of [...ch.attributes]) if(a.value.includes('{{')) ch.setAttribute(a.name,String(whole(a.value,sc)));
   ex(ch,sc);
  }
 }
 const x=document.querySelector('x-dc'); const h=x.querySelector('helmet');
 const css=[...h.querySelectorAll('style')].map(s=>s.textContent).join('\n'); h.remove();
 ex(x,vals);
 x.querySelectorAll('script').forEach(s=>s.remove());
 const r=[...x.children].find(e=>e.tagName==='DIV'||e.tagName==='SECTION');
 const links=[...r.querySelectorAll('a')].map(a=>[a.textContent.replace(/\s+/g,' ').trim().slice(0,80),a.getAttribute('href')]);
 return {css, html:r.outerHTML, links, rootStyle:r.getAttribute('style')};
}
