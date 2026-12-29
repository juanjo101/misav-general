const fs=require('fs'), vm=require('vm'), assert=require('assert'), crypto=require('crypto');
const src=fs.readFileSync('Instrumentos_F0_F7_DEMO.html','utf8').match(/<script>([\s\S]+)<\/script>/)[1];
const ids=new Map(), downloads=[];let prints=0;
class Element {
 constructor(tag){this.tag=tag;this.value='';this.children=[];this.dataset={};this.textContent='';this.disabled=false;this.required=false;this.checked=false;this.listeners={};this.classList={s:new Set,add(x){this.s.add(x)},remove(x){this.s.delete(x)},toggle(x,state){if(state)this.s.add(x);else this.s.delete(x)}}}
 set id(v){this._id=v;ids.set(v,this)} get id(){return this._id}
 append(x){this.children.push(x)} replaceChildren(){this.children=[]} add(x){this.append(x);if(this.children.length===1)this.value=x.value}
 get lastElementChild(){return this.children.at(-1)} querySelectorAll(){return this.children.filter(x=>x.dataset.b==='yes')}
 addEventListener(n,f){this.listeners[n]=f} focus(){} scrollIntoView(){} click(){if(this.onclick)this.onclick();else if(this.tag==='a')downloads.push({href:this.href,name:this.download})}
 createTHead(){let x=new Element('thead');this.append(x);return x} createTBody(){let x=new Element('tbody');this.append(x);return x} insertRow(){let x=new Element('tr');this.append(x);return x} insertCell(){let x=new Element('td');this.append(x);return x}
}
for(const k of ['instrument','fields','review','reviewConfirm','error','instruction','form','clear','confirm','download','print','return']){const e=new Element(k);e.id=k}
let captured;
const ctx=vm.createContext({document:{getElementById:k=>ids.get(k),createElement:t=>new Element(t)},Option:class{constructor(text,value){this.textContent=text;this.value=value}},crypto:{getRandomValues:a=>crypto.webcrypto.getRandomValues(a)},Blob,URL:{createObjectURL:b=>{captured=b;return 'blob:mock'},revokeObjectURL:()=>{}},setTimeout:()=>0,confirm:()=>true,window:{print(){prints++}},console});
vm.runInContext(src+'\n;globalTest={SCHEMA,build,review,validate,invalidate,toggleB,getSnapshot:()=>snapshot}',Object.assign(ctx,{globalTest:null}));
const {SCHEMA,build,review,validate,invalidate,toggleB,getSnapshot}=ctx.globalTest, $=x=>ids.get(x);
(async()=>{
for(const [k,s] of Object.entries(SCHEMA)){
 $('instrument').value=k;build();if($('f_condicion')&&s.fields.some(f=>f.id==='condicion')){$('f_condicion').value='B';toggleB()}
 for(const x of s.fields){let e=$('f_'+x.id);if(e.disabled)continue;if(x.kind==='code'&&x.required)e.value='SIM-'+x.id.toUpperCase();if(x.kind==='select'&&x.required)e.value=x.id==='condicion'?'B':x.options[0];if(x.kind==='number'&&x.required)e.value='1';}
 if(k==='F3')$('f_T01_evidencia').value='1';
 review();assert.equal($('error').textContent,'',k);assert(getSnapshot());assert($('download').disabled);$('confirm').checked=true;$('confirm').onchange();$('download').onclick();$('print').onclick();
 let result=JSON.parse(await captured.text());assert.equal(result.instrumento,k);assert.equal(result.modo,'SINTETICO');assert.equal(result.envio_id.length,36);assert.equal(Object.keys(result.respuestas).length,s.fields.length);
 if(k==='F3'){assert.equal(result.metricas_calculadas.cobertura_pct,12.5);assert.equal(result.metricas_calculadas.calidad_pct,100)}
 invalidate();assert($('download').disabled);console.log(k+' vista previa, confirmación, JSON, llamada print OK (DOM simulado), campos '+s.fields.length)
}
$('instrument').value='F0';build();$('f_persona').value='REAL-123';$('f_contexto').value='IA';$('f_momento').value='ANTES_DE_FORMACION_Y_ASIGNACION';assert(validate().errs.some(x=>x.includes('SIM-')));
$('f_persona').value='SIM-TEST1';$('f_D01').value='demo@ejemplo.com';assert(validate().errs.some(x=>x.includes('identificable')));
$('instrument').value='F1';build();$('f_humano_total').value='-1';assert(validate().errs.some(x=>x.includes('no negativo')));
$('instrument').value='F3';build();$('f_condicion').value='B';toggleB();$('f_C09_estado').value='NO_APLICA';assert(validate().errs.some(x=>x.includes('C09 no admite')));
assert.equal(prints,8);assert.equal(downloads.length,8);assert(!/\b(fetch|XMLHttpRequest|sendBeacon|WebSocket|localStorage|sessionStorage)\s*\(/.test(src));console.log('4 negativas correctas; sin APIs de red/almacenamiento. No se verificó navegador real ni impresión física.')
})().catch(e=>{console.error(e);process.exit(1)})
