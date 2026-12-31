import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import { DatabaseSync } from 'node:sqlite';
import { pathToFileURL } from 'node:url';
const db=new DatabaseSync(':memory:');for(const f of fs.readdirSync('drizzle').sort())db.exec(fs.readFileSync('drizzle/'+f,'utf8'));
const DB={prepare(sql){let args=[];return {bind(...values){args=values;return this},async all(){return {results:db.prepare(sql).all(...args)}},async first(){return db.prepare(sql).get(...args)},async run(){return db.prepare(sql).run(...args)}}},async batch(queries){db.exec('BEGIN');try{for(const q of queries)await q.run();db.exec('COMMIT')}catch(e){db.exec('ROLLBACK');throw e}}};
const src=fs.readFileSync('dist/server/index.js','utf8');const {default:worker}=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
let testCount=0;function check(actual,expected,label){assert.equal(actual,expected,label);testCount++;console.log('PASS',label)}
function call(path,method='GET',body,auth=true,origin='https://staging.test'){return worker.fetch(new Request('https://staging.test'+path,{method,headers:{...(auth?{'oai-authenticated-user-id':'synthetic-owner'}:{}),...(method==='POST'?{'content-type':'application/json',origin}: {})},...(body!==undefined?{body:JSON.stringify(body)}:{})}),{DB})}
check((await call('/', 'GET',undefined,false)).status,401,'owner authentication required');
check((await call('/api/summary','GET',undefined,false)).status,401,'private records require authorization');
const html=await (await call('/')).text(); const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];new vm.Script(script);check(html.includes('Formulario electrónico F0–F7'),true,'rendered page and JS syntax');
check((await call('/api/codes','POST',{mode:'PRODUCCION',confirm:true})).status,400,'real mode rejected');
check((await call('/api/codes','POST',{mode:'SINTETICO',confirm:true},true,'https://other.test')).status,403,'cross-origin write rejected');
const c=await call('/api/codes','POST',{mode:'SINTETICO',confirm:true});check(c.status,201,'random codes issued');
const codes=(await c.json()).codes;check(new Set(codes.map(x=>x.code)).size,codes.length,'unique issued codes');
const sc=(await (await call('/api/schema')).json()).schema;check(Object.keys(sc).length,8,'original eight instruments exposed');
const samples={};
for(const [instrument,record] of Object.entries(sc)){
 const payload={};for(const f of record.fields){if(f.conditionB){payload[f.id]=null;continue}payload[f.id]=f.kind==='code'?codes.find(x=>x.field===f.id).code:f.kind==='select'?(f.id==='consentimiento_declarado'?'SI':f.options[0]):f.kind==='number'?1:f.kind==='datetime-local'?'2026-12-31T10:00':'SIM: ejemplo';}
 const body={mode:'SINTETICO',confirm:true,instrument,payload};samples[instrument]=body;const response=await call('/api/responses','POST',body);const reply=await response.json();check(response.status,201,instrument+' saved: '+(reply.error||'OK'));
}
const summary=await (await call('/api/summary')).json();check(summary.records.length,8,'eight durable records');
check((await call('/api/responses','POST',samples.F0)).status,409,'duplicate not overwritten');
let bad=structuredClone(samples.F1);bad.payload.equipo=codes.find(x=>x.field==='persona').code;check((await call('/api/responses','POST',bad)).status,400,'incorrect code role rejected');
bad=structuredClone(samples.F1);bad.payload.humano_total=-1;check((await call('/api/responses','POST',bad)).status,400,'negative number rejected');
bad=structuredClone(samples.F1);bad.payload.riesgo='R9';check((await call('/api/responses','POST',bad)).status,400,'unrecognized response rejected');
bad=structuredClone(samples.F1);bad.payload.equipo='SIM-EQUIPO-'+'0'.repeat(32);check((await call('/api/responses','POST',bad)).status,400,'unknown code rejected');
bad=structuredClone(samples.F5);bad.payload.consentimiento_declarado='NO';check((await call('/api/responses','POST',bad)).status,400,'no consent rejected');
bad=structuredClone(samples.F0);bad.payload.D01='SIM: foo@example.com';check((await call('/api/responses','POST',bad)).status,400,'email-like text rejected');
bad=structuredClone(samples.F0);bad.payload.persona=null;check((await call('/api/responses','POST',bad)).status,400,'missing required field rejected');
bad=structuredClone(samples.F3);const bfield=sc.F3.fields.find(x=>x.conditionB);bad.payload[bfield.id]='SIM: unexpected';check((await call('/api/responses','POST',bad)).status,400,'condition A excludes B-only fields');
const output=await (await call('/api/export.json')).json();check(output.records.length,8,'JSON exports eight persisted responses');
for(const id of Object.keys(sc)){const csv=await call('/api/export.csv?instrument='+id);check(csv.status,200,id+' CSV exported');assert((await csv.text()).includes('SINTETICO'))}
check((await call('/api/summary','GET',undefined,false)).status,401,'no anonymous data access');
console.log('Total assertions:',testCount);
