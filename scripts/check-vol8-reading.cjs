// Vol 8 Reading data: 12 tests, every question has a control and a key, the key grades 40/40, source fixes stay documented.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');const {grade}=require('../dist/grading.js');
const ctx={window:{VOL8_READING_TESTS:{}}};vm.createContext(ctx);
for(let n=1;n<=12;n++)vm.runInContext(fs.readFileSync(`dist/Reading - Vol 8/Test ${n}/test.js`,'utf8'),ctx);
const tests=ctx.window.VOL8_READING_TESTS;assert.equal(Object.keys(tests).length,12);
for(const [id,t] of Object.entries(tests)){
 assert.equal(t.vol,8);assert.equal(t.module,'reading');assert.equal(t.sections.length,3);assert.equal(t.hasAnswerKey,true);
 const html=t.sections.map(s=>s.html).join('');
 for(let n=1;n<=40;n++){
  assert.ok(t.answers[n]?.length,`Test ${id} key ${n}`);
  const pair=t.pairs.find(q=>n>=q.n&&n<q.n+q.size);
  assert.ok(html.includes(`data-q="${n}"`)||html.includes(`data-render-choice="${n}"`)||(pair&&html.includes(`data-render-pair="${pair.n}"`)),`Test ${id} control ${n}`);
 }
 // Answer the first variant (sets: each allowed letter once) and expect a full score.
 const answers={};for(let n=1;n<=40;n++){const pair=t.pairs.find(q=>n>=q.n&&n<q.n+q.size);answers[n]=pair?t.answers[pair.n][0].split('/')[n-pair.n]:t.answers[n][0]}
 assert.equal(grade(answers,t.answers,t.grading).correct,40,`Test ${id} grading`);
 // Source answers must never be shown inside the question paper.
 if(+id===11)for(const w of ['instruments','lifeboat','owners'])assert.ok(!new RegExp(`<p>${w}</p>`).test(html),w);
}
assert.ok(tests[5].transcriptSegments[1].filter(x=>x.headingQuestion).map(x=>x.headingQuestion).join()==='1,2,3,4,5,6,7');
assert.equal(tests[5].transcriptSegments[1][0].headingQuestion,null);
assert.equal(tests[7].singles.find(q=>q.n===28).options.join(),'YES,NO,NOT GIVEN');
assert.ok(tests[10].sections[0].html.includes('data-q="9"'));assert.ok(tests[8].sections[0].html.includes('data-q="1"'));
assert.ok(tests[9].answers[7].includes('radiocarbon'));
console.log('PASS Vol 8 Reading: 12 tests × 40 questions with controls, keys and full-score grading; source fixes documented.');
