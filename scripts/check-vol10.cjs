// Vol 10: Listening 1–8 and Reading 1, 2, 7–10 (the tests with a full source key). Every question has a
// control and a key, the key grades 40/40, Listening 1–4 have hosted audio, source fixes stay documented.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');const {grade}=require('../dist/grading.js');
const ctx={window:{VOL10_TESTS:{},VOL10_READING_TESTS:{}}};vm.createContext(ctx);
const ids={listening:[1,2,3,4,5,6,7,8],reading:[1,2,7,8,9,10]};
for(const n of ids.listening)vm.runInContext(fs.readFileSync(`dist/Listening - Vol 10/Test ${n}/test.js`,'utf8'),ctx);
for(const n of ids.reading)vm.runInContext(fs.readFileSync(`dist/Reading - Vol 10/Test ${n}/test.js`,'utf8'),ctx);
for(const [module,tests] of [['listening',ctx.window.VOL10_TESTS],['reading',ctx.window.VOL10_READING_TESTS]]){
 assert.deepEqual(Object.keys(tests).map(Number).join(),ids[module].join());
 for(const [id,t] of Object.entries(tests)){
  assert.equal(t.vol,10);assert.equal(t.module,module);assert.equal(t.sections.length,module==='listening'?4:3);
  const html=t.sections.map(s=>s.html).join('');
  for(let n=1;n<=40;n++){
   assert.ok(t.answers[n]?.length,`${module} ${id} key ${n}`);const pair=t.pairs.find(q=>n>=q.n&&n<q.n+q.size);
   assert.ok(html.includes(`data-q="${n}"`)||html.includes(`data-render-choice="${n}"`)||(pair&&html.includes(`data-render-pair="${pair.n}"`)),`${module} ${id} control ${n}`);
  }
  const answers={};for(let n=1;n<=40;n++){const pair=t.pairs.find(q=>n>=q.n&&n<q.n+q.size);answers[n]=pair?t.answers[pair.n][0].split('/')[n-pair.n]:t.answers[n][0]}
  assert.equal(grade(answers,t.answers,t.grading).correct,40,`${module} ${id} grading`);
  if(module==='listening'){assert.equal(!!t.audio,+id<=4,`listening ${id} audio`);for(const src of Object.values(t.audio||{}))assert.ok(fs.statSync('dist/'+src).size>100000,src);assert.ok(Object.values(t.transcriptSegments).every(s=>s.length>=1))}
 }
}
const L=ctx.window.VOL10_TESTS;assert.equal(L[1].answers[39].join(),'0.1,nought point one');assert.ok(L[2].answers[23].includes('next seminar')&&L[2].answers[23].includes('at the next seminar'));assert.ok(L[3].answers[10].includes('529-723-8126'));
console.log('PASS Vol 10: Listening 1–8 (audio 1–4) and Reading 1, 2, 7–10 with controls, full keys and 40/40 grading.');
