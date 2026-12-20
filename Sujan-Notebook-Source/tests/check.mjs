import assert from 'node:assert/strict';
import {readFile,stat} from 'node:fs/promises';
import {prepareDigit,infer,validateModel,stamp,drawSegment,pythonRound} from '../dist/model.js';

const root=new URL('../',import.meta.url);
const json=async path=>JSON.parse(await readFile(new URL(path,root),'utf8'));
const model=validateModel(await json('dist/assets/digit-model.json'));
const cases=await json('tests/reference-cases.json');
const tolerance=1e-10;
for(const c of cases){
  let ink=new Float64Array(112*112);
  if(c.kind==='full')ink.fill(1);
  if(c.kind==='pattern')for(let y=29;y<78;y++)for(let x=31;x<82;x++)ink[y*112+x]=((x*17+y*31)%101)/100;
  for(const points of c.strokes||[]){stamp(ink,...points[0]);for(let i=1;i<points.length;i++)drawSegment(ink,points[i-1],points[i])}
  const features=prepareDigit(ink);
  if(c.expected_features===null){assert.equal(features,null,c.name);continue}
  assert.equal(features.length,784);
  const maxFeatureError=Math.max(...features.map((v,i)=>Math.abs(v-c.expected_features[i])));
  assert.ok(maxFeatureError<tolerance,`${c.name}: preprocessing error ${maxFeatureError}`);
  const {probabilities}=infer(features,model);
  const maxOutputError=Math.max(...probabilities.map((v,i)=>Math.abs(v-c.expected_probabilities[i])));
  assert.ok(maxOutputError<tolerance,`${c.name}: model error ${maxOutputError}`);
  assert.ok(Math.abs(probabilities.reduce((s,v)=>s+v,0)-1)<tolerance);
  assert.ok(probabilities.every(p=>p>=0&&p<=1));
}
assert.deepEqual([.5,1.5,2.5,3.5,-.5,-1.5,-2.5].map(pythonRound),[0,2,2,4,0,-2,-2]);
assert.throws(()=>prepareDigit([0]));
assert.throws(()=>validateModel({...model,b1:[NaN]}));

const data=await json('dist/content/portfolio.json');
const ids=data.projects.map(p=>p.id);assert.equal(new Set(ids).size,ids.length);
assert.ok(data.projects.filter(p=>p.visible&&p.featured).length>=1);
for(const p of data.projects){assert.ok(p.title&&p.summary&&p.sections.length);assert.ok(p.links.length);for(const l of p.links)assert.ok(l.url.startsWith('https://github.com/sujansil/'))}
for(const n of data.notes){assert.ok(ids.includes(n.related));assert.ok(n.sections.length)}
for(const path of ['dist/index.html','dist/styles.css','dist/app.js','dist/model.js','dist/assets/SujanNotebook-Alphabet.woff','dist/assets/underline-single.svg','dist/assets/underline-double.svg','dist/assets/favicon.svg'])assert.ok((await stat(new URL(path,root))).size>0);
const css=await readFile(new URL('dist/styles.css',root),'utf8');
assert.ok(css.includes('font-synthesis:none'));
assert.ok(css.includes('.canvas-hint[hidden]{display:none}'));
assert.ok(css.includes('@media(max-width:640px)'));
console.log(`Passed: ${cases.length} Python/JavaScript parity cases, stable probabilities, rounding and input checks, ${data.projects.length} project records, ${data.notes.length} note relationships, and required assets.`);
