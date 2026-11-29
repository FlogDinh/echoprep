// Library ("Danh sách đề") and history ("Lịch sử làm bài") screens in an admin-list style:
// page title + breadcrumb, filter bar with a search button, sortable table, status pills and pagination.
// Loaded before app.js; the functions read app.js globals (catalog, vols, getHistory, …) only when called.
const LIST_PAGE_SIZE=10,LIBRARY_PAGE_SIZE=20;
const listPageSize=view=>view==='library'?LIBRARY_PAGE_SIZE:LIST_PAGE_SIZE;
const listState={
 library:{q:'',draft:'',module:'',vol:'',status:'',sort:'code',dir:1,page:1},
 history:{q:'',draft:'',from:'',to:'',module:'',vol:'',grade:'',sort:'date',dir:-1,page:1}
};
let listHistoryPreset=null;
const LIST_TZ='Asia/Ho_Chi_Minh';
const listFmt={
 date:new Intl.DateTimeFormat('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',timeZone:LIST_TZ}),
 time:new Intl.DateTimeFormat('vi-VN',{hour:'2-digit',minute:'2-digit',hour12:false,timeZone:LIST_TZ}),
 day:new Intl.DateTimeFormat('en-CA',{timeZone:LIST_TZ})
};
const listModuleLabel=m=>m==='reading'?'Reading':'Listening';
const listTestCode=(m,v,id)=>`${m==='reading'?'R':'L'}${v}-T${String(id).padStart(2,'0')}`;
const listDate=iso=>{const d=new Date(iso);return isNaN(d)?'—':listFmt.date.format(d)};
const listDateTime=iso=>{const d=new Date(iso);return isNaN(d)?'—':`${listFmt.time.format(d)} ${listFmt.date.format(d)}`};
const listDay=iso=>{const d=new Date(iso);return isNaN(d)?'':listFmt.day.format(d)};
const listGraded=r=>r.result.gradedTotal!==0;
const listRecordKey=r=>`${r.module||'listening'}:${+(r.vol||9)}:${+(r.testId||1)}`;
const listMatches=(text,q)=>!q||text.toLowerCase().includes(q.trim().toLowerCase());
const LIST_ICON_SORT='<svg class="ep-sort-icon" viewBox="0 0 10 12" aria-hidden="true"><path class="up" d="M5 0 9 5H1z"/><path class="down" d="M5 12 1 7h8z"/></svg>';

// Reset filters when a screen is opened: follow the Listening/Reading · Vol chosen in the menu (teacher sees everything).
function resetListFilters(view){
 const s=listState[view];s.page=1;
 if(view==='history'&&listHistoryPreset){Object.assign(s,{from:'',to:'',grade:''},listHistoryPreset);s.draft=s.q;listHistoryPreset=null;return}
 s.module=teacherMode&&view==='history'?'':activeModule;
 // The list shows every Vol of the skill; the history follows the Vol being practised.
 s.vol=view==='library'||teacherMode?'':String(activeVol);
}
function openHistoryFor(module,vol,id){listHistoryPreset={module,vol:String(vol),q:listTestCode(module,vol,id)};showHistory();}

// One attempt number per test (oldest = 1), so a row can be named e.g. L9-T01 · #3.
function listAttemptNumbers(records){
 const seen=new Map(),numbers=new Map();
 records.slice().sort((a,b)=>new Date(a.submittedAt)-new Date(b.submittedAt)||String(a.id).localeCompare(String(b.id)))
  .forEach(r=>{const k=listRecordKey(r),n=(seen.get(k)||0)+1;seen.set(k,n);numbers.set(r.id,n)});
 return numbers;
}
function listStats(){
 const stats=new Map();
 for(const r of getHistory()){
  const k=listRecordKey(r),s=stats.get(k)||{count:0,latest:null,best:null};s.count++;
  if(!s.latest||Date.parse(r.submittedAt)>=Date.parse(s.latest.submittedAt))s.latest=r;
  if(listGraded(r)&&(!s.best||r.result.correct>s.best.result.correct))s.best=r;
  stats.set(k,s);
 }
 return stats;
}
function listScorePill(r){
 if(!r)return '<span class="ep-muted">—</span>';
 if(!listGraded(r))return '<span class="ep-pill ep-pill--warn">Chưa chấm</span>';
 const c=r.result.correct,tone=c>=30?'ok':c>=20?'info':'bad';
 return `<span class="ep-pill ep-pill--${tone}" title="${c>=30?'Từ 30 câu đúng':c>=20?'20–29 câu đúng':'Dưới 20 câu đúng'}">${c}/40</span>`;
}

// Shared building blocks
function listPageHead(title,crumbs){
 return `<div class="ep-page-head"><h1>${esc(title)}</h1><nav class="ep-crumbs" aria-label="Breadcrumb">${crumbs.map(esc).join('<span aria-hidden="true">/</span>')}</nav></div>`;
}
function listSelect(name,value,placeholder,options){
 return `<select class="ep-input ep-select" name="${name}" aria-label="${esc(placeholder.replace(/^-+|-+$/g,''))}"><option value="">${esc(placeholder)}</option>${options.map(([v,l])=>`<option value="${esc(v)}"${String(v)===String(value)?' selected':''}>${esc(l)}</option>`).join('')}</select>`;
}
function listModuleOptions(){return [['listening','Listening'],['reading','Reading']]}
function listVolOptions(module){
 const all=module?vols(module):[...new Set(['listening','reading'].flatMap(m=>vols(m)))].sort((a,b)=>b-a);
 return all.map(v=>[String(v),'Vol '+v]);
}
function listTh(view,key,label,cls=''){
 const s=listState[view],active=s.sort===key;
 return `<th scope="col" class="${cls}" aria-sort="${active?(s.dir>0?'ascending':'descending'):'none'}"><button type="button" class="ep-sort${active?(s.dir>0?' is-asc':' is-desc'):''}" data-sort="${key}">${label}${LIST_ICON_SORT}</button></th>`;
}
function listPlainTh(label,cls=''){return `<th scope="col" class="${cls}"><span class="ep-th">${label}</span></th>`}
function listSort(rows,view,getters){
 const s=listState[view],get=getters[s.sort]||getters[Object.keys(getters)[0]];
 return rows.slice().sort((a,b)=>{const x=get(a),y=get(b);if(x===y)return 0;if(x===null||x===undefined)return 1;if(y===null||y===undefined)return -1;return (x<y?-1:1)*s.dir;});
}
function listPage(rows,view){
 const s=listState[view],pages=Math.max(1,Math.ceil(rows.length/listPageSize(view)));s.page=Math.min(Math.max(1,s.page),pages);
 return rows.slice((s.page-1)*listPageSize(view),s.page*listPageSize(view));
}
function listPager(view,total){
 const s=listState[view],pages=Math.max(1,Math.ceil(total/listPageSize(view))),nums=[];
 for(let p=1;p<=pages;p++)if(p===1||p===pages||Math.abs(p-s.page)<=2)nums.push(p);else if(nums[nums.length-1]!=='…')nums.push('…');
 return `<div class="ep-pager"><nav class="ep-pages" aria-label="Phân trang">${nums.map(p=>p==='…'?'<span class="ep-gap">…</span>':`<button type="button" data-page="${p}"${p===s.page?' class="is-current" aria-current="page"':''} aria-label="Trang ${p}">${p}</button>`).join('')}${s.page<pages?'<button type="button" data-page="next" aria-label="Trang sau">»</button>':''}</nav><label class="ep-goto">Trang <input class="ep-input" type="number" min="1" max="${pages}" value="${s.page}" data-goto="${view}"></label><span class="ep-total">Tổng số: <strong>${total}</strong></span></div>`;
}
// Re-rendering (e.g. the 30-second history refresh) must not steal the cursor from the search box.
function listRerender(container,html){
 const focused=document.activeElement,name=container.contains(focused)?focused.getAttribute('name'):null,caret=name&&focused.selectionStart!=null?focused.selectionStart:null;
 container.innerHTML=html;
 if(name){const el=container.querySelector(`[name="${name}"]`);if(el){el.focus();if(caret!=null&&el.setSelectionRange)try{el.setSelectionRange(caret,caret)}catch{}}}
}
// Filter form, sorting and pagination share one set of listeners per screen.
function bindListControls(container,view,rerender){
 const s=listState[view];
 const form=container.querySelector('.ep-filters');
 if(form){
  form.onsubmit=e=>{e.preventDefault();const d=new FormData(form);for(const [k,v] of d)if(k in s)s[k]=v;s.q=s.draft=String(d.get('draft')||'');s.page=1;rerender();};
  form.onchange=e=>{if(e.target.name==='draft')return;const d=new FormData(form);for(const [k,v] of d)if(k in s&&k!=='draft')s[k]=v;if(e.target.name==='module')s.vol='';s.page=1;rerender();};
  form.oninput=e=>{if(e.target.name==='draft')s.draft=e.target.value;};
 }
 container.querySelectorAll('[data-sort]').forEach(b=>b.onclick=()=>{const k=b.dataset.sort;if(s.sort===k)s.dir=-s.dir;else{s.sort=k;s.dir=k==='date'||k==='last'||k==='count'||k==='latest'||k==='best'||k==='correct'?-1:1}s.page=1;rerender();});
 container.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>{s.page=b.dataset.page==='next'?s.page+1:+b.dataset.page;rerender();});
 const go=container.querySelector('[data-goto]');if(go)go.onchange=()=>{s.page=Math.max(1,+go.value||1);rerender();};
}

// ---------- Danh sách đề ----------
function libraryRowsAll(){
 const stats=listStats(),rows=[];
 for(const m of ['listening','reading'])for(const v of vols(m))for(const id of Object.keys(catalog[m][v]).map(Number).sort((a,b)=>a-b)){
  const st=stats.get(`${m}:${v}:${id}`)||{count:0,latest:null,best:null};
  rows.push({module:m,vol:v,id,code:listTestCode(m,v,id),name:`${listModuleLabel(m)} Test ${id}`,count:st.count,latest:st.latest,best:st.best,
   status:!st.count?'new':listGraded(st.latest)?'done':'ungraded',noKey:catalog[m][v][id].hasAnswerKey===false});
 }
 return rows;
}
const LIBRARY_STATUS={new:['Chưa làm','muted'],done:['Đã làm','ok'],ungraded:['Chưa chấm','warn']};
function renderLibrary(){
 const el=$('library');if(!el)return;
 const s=listState.library;
 const all=libraryRowsAll();
 const rows=listSort(all.filter(r=>(!s.module||r.module===s.module)&&(!s.vol||String(r.vol)===s.vol)&&(!s.status||r.status===s.status)&&(listMatches(r.name,s.q)||listMatches(r.code,s.q))),'library',{
  code:r=>`${r.module}:${String(99-r.vol).padStart(2,'0')}:${String(r.id).padStart(3,'0')}`,name:r=>r.name,count:r=>r.count,
  latest:r=>r.latest&&listGraded(r.latest)?r.latest.result.correct:null,best:r=>r.best?r.best.result.correct:null,last:r=>r.latest?Date.parse(r.latest.submittedAt):null});
 const page=listPage(rows,'library');
 const next=rows.find(r=>r.status==='new');
 const scope=[s.module?listModuleLabel(s.module):'Tất cả kỹ năng',s.vol?'Vol '+s.vol:''].filter(Boolean).join(' · ');
 listRerender(el,`<div class="ep-page">${listPageHead('Danh sách đề luyện',['Trang chủ','Thư viện đề',scope])}<div class="ep-body">
  <form class="ep-filters" role="search" aria-label="Lọc danh sách đề">
   <div class="ep-filter-row"><input class="ep-input ep-grow" name="draft" value="${esc(s.draft)}" placeholder="Tên bài hoặc mã bài (vd. L9-T03)" aria-label="Tên bài hoặc mã bài"><button type="submit" class="ep-btn ep-btn--search">Tìm kiếm</button></div>
   <div class="ep-filter-row">${listSelect('module',s.module,'Tất cả kỹ năng',listModuleOptions())}${listSelect('vol',s.vol,'Tất cả Vol',listVolOptions(s.module))}${listSelect('status',s.status,'Trạng thái',Object.entries(LIBRARY_STATUS).map(([k,[l]])=>[k,l]))}</div>
  </form>
  <div class="ep-caption"><p>Danh sách đề ${esc(scope)}</p><div class="ep-caption-actions"><button type="button" class="ep-btn ep-btn--outline" data-collocations-open>Ôn Collocations</button>${next?`<button type="button" class="ep-btn ep-btn--success" data-module="${next.module}" data-vol="${next.vol}" data-start-test="${next.id}">Làm bài chưa làm: ${esc(next.code)}</button>`:''}</div></div>
  ${rows.length?`<div class="ep-table-wrap"><table class="ep-table library-table"><caption class="sr-only">Danh sách đề ${esc(scope)}</caption><thead><tr>
   ${listTh('library','code','Mã bài')}${listTh('library','name','Tên bài')}${listPlainTh('Kỹ năng')}${listPlainTh('Vol')}${listPlainTh('Số câu','ep-num')}${listTh('library','count','Số lần làm','ep-num')}${listTh('library','latest','Gần nhất')}${listTh('library','best','Tốt nhất')}${listTh('library','last','Ngày làm gần nhất')}${listPlainTh('Trạng thái')}${listPlainTh('Thao tác')}
  </tr></thead><tbody>${page.map(r=>`<tr data-library-row="${r.module}:${r.vol}:${r.id}">
   <td><button type="button" class="ep-link" data-library-history="${r.module}:${r.vol}:${r.id}" aria-label="Lịch sử ${esc(r.code)}">${esc(r.code)}</button></td>
   <td>${esc(r.name)}${r.noKey?' <span class="ep-note">chưa có đáp án</span>':''}</td><td>${listModuleLabel(r.module)}</td><td>Vol ${r.vol}</td><td class="ep-num">40</td>
   <td class="ep-num library-count">${r.count}</td><td class="library-latest">${listScorePill(r.latest)}</td><td>${listScorePill(r.best)}</td>
   <td>${r.latest?listDate(r.latest.submittedAt):'<span class="ep-muted">—</span>'}</td>
   <td><span class="ep-pill ep-pill--${LIBRARY_STATUS[r.status][1]}">${LIBRARY_STATUS[r.status][0]}</span></td>
   <td><div class="ep-row-actions"><button type="button" class="ep-btn ep-btn--sm ep-btn--primary" data-module="${r.module}" data-vol="${r.vol}" data-start-test="${r.id}">Làm bài</button>${r.count?`<button type="button" class="ep-btn ep-btn--sm ep-btn--outline" data-library-history="${r.module}:${r.vol}:${r.id}">Lịch sử</button>`:''}</div></td>
  </tr>`).join('')}</tbody></table></div>${listPager('library',rows.length)}`:`<div class="ep-empty"><strong>Không có đề nào khớp bộ lọc.</strong><p>Thử xoá ô tìm kiếm hoặc chọn “Tất cả”.</p></div>`}
 </div></div>`);
 bindListControls(el,'library',renderLibrary);
 el.querySelectorAll('[data-library-history]').forEach(b=>b.onclick=()=>{const [m,v,id]=b.dataset.libraryHistory.split(':');openHistoryDrawer(m,+v,+id);});
 refreshHistoryDrawer();
 el.querySelector('[data-collocations-open]').onclick=()=>requestLeave({view:'collocations'});
}

// ---------- Lịch sử làm bài ----------
function renderHistoryList(){
 const el=$('history'),s=listState.history,all=getHistory(),numbers=listAttemptNumbers(all);
 const rows=listSort(all.filter(r=>{
  const m=r.module||'listening',v=String(+(r.vol||9)),code=listTestCode(m,v,+(r.testId||1)),day=listDay(r.submittedAt);
  return (!s.module||m===s.module)&&(!s.vol||v===s.vol)&&(!s.grade||(s.grade==='graded')===listGraded(r))&&(!s.from||day>=s.from)&&(!s.to||day<=s.to)&&(listMatches(r.test||'',s.q)||listMatches(code,s.q)||listMatches(`${listModuleLabel(m)} Test ${r.testId||1}`,s.q));
 }),'history',{date:r=>Date.parse(r.submittedAt),code:r=>listTestCode(r.module||'listening',+(r.vol||9),+(r.testId||1))+String(numbers.get(r.id)).padStart(4,'0'),elapsed:r=>r.elapsed||0,correct:r=>listGraded(r)?r.result.correct:null});
 const page=listPage(rows,'history');
 const status=cloudStatusText();
 const back=reviewBackup?'Trở về lượt hiện tại':inLibrary?'Về danh sách đề':'Trở về bài làm';
 listRerender(el,`<div class="ep-page">${listPageHead(teacherMode?'Lịch sử làm bài của học viên':'Lịch sử làm bài',[teacherMode?'Giáo viên':'Trang chủ','Lịch sử làm bài'])}<div class="ep-body">
  <form class="ep-filters" role="search" aria-label="Lọc lịch sử làm bài">
   <div class="ep-filter-row"><input class="ep-input ep-grow" name="draft" value="${esc(s.draft)}" placeholder="Tên bài hoặc mã bài (vd. L9-T03)" aria-label="Tên bài hoặc mã bài"><button type="submit" class="ep-btn ep-btn--search">Tìm kiếm</button></div>
   <div class="ep-filter-row"><span class="ep-label">Ngày nộp</span><input class="ep-input ep-date" type="date" name="from" value="${esc(s.from)}" aria-label="Từ ngày"><span class="ep-label">đến</span><input class="ep-input ep-date" type="date" name="to" value="${esc(s.to)}" aria-label="Đến ngày">${listSelect('module',s.module,'Tất cả kỹ năng',listModuleOptions())}${listSelect('vol',s.vol,'Tất cả Vol',listVolOptions(s.module))}${listSelect('grade',s.grade,'Kết quả',[['graded','Đã chấm'],['ungraded','Chưa chấm']])}</div>
  </form>
  ${status?`<p class="cloud-status${historyStore.status().syncError?' cloud-error':''}" role="status">${esc(status)}</p>`:''}
  <div class="ep-caption"><p>${teacherMode?'Mỗi dòng là một lần nộp bài, mới nhất trước.':'Mỗi lần nộp là một lượt riêng. Bấm mã lượt để xem lại bài chữa.'}</p><div class="ep-caption-actions"><button type="button" id="history-refresh" class="ep-btn ep-btn--outline">Làm mới</button><button type="button" id="history-back" class="ep-btn ep-btn--success">${back}</button></div></div>
  ${rows.length?`<div class="ep-table-wrap"><table class="ep-table history-table"><caption class="sr-only">Các lượt đã nộp</caption><thead><tr>
   ${listTh('history','code','Mã lượt')}${listPlainTh('Tên bài')}${listPlainTh('Kỹ năng')}${listPlainTh('Vol')}${listTh('history','date','Thời gian nộp')}${listTh('history','elapsed','Thời gian làm')}${listTh('history','correct','Đúng','ep-num')}${listPlainTh('Sai','ep-num')}${listPlainTh('Bỏ qua','ep-num')}${listPlainTh('Tỉ lệ đúng')}${listPlainTh('Kết quả')}${listPlainTh('Thao tác')}
  </tr></thead><tbody>${page.map(r=>{const m=r.module||'listening',v=+(r.vol||9),id=+(r.testId||1),code=`${listTestCode(m,v,id)} · #${numbers.get(r.id)}`,g=listGraded(r),pct=g?Math.round(r.result.correct/40*1000)/10:null;return `<tr>
   <td><button type="button" class="ep-link" data-history-link="${esc(r.id)}" aria-label="Xem lại ${esc(code)}">${esc(code)}</button></td>
   <td>${esc(r.test||`${listModuleLabel(m)} Test ${id}`)}</td><td>${listModuleLabel(m)}</td><td>Vol ${v}</td>
   <td><time datetime="${esc(r.submittedAt)}">${esc(listDateTime(r.submittedAt))}</time></td><td class="ep-mono">${duration(r.elapsed)}</td>
   <td class="ep-num score-correct">${g?r.result.correct:'—'}</td><td class="ep-num score-wrong">${g?r.result.wrong:'—'}</td><td class="ep-num">${r.result.blank}</td>
   <td>${g?`<div class="ep-meter"><span>${pct}%</span><i><b style="width:${pct}%"></b></i></div>`:'<span class="ep-muted">—</span>'}</td>
   <td>${listScorePill(r)}</td>
   <td><div class="ep-row-actions"><button type="button" class="ep-btn ep-btn--sm ep-btn--outline" data-history-view="${esc(r.id)}">Xem lại</button><button type="button" class="ep-btn ep-btn--sm ep-btn--outline" data-history-retry="${esc(r.id)}">Làm lại</button></div></td>
  </tr>`}).join('')}</tbody></table></div>${listPager('history',rows.length)}`:`<div class="ep-empty history-empty"><strong>${all.length?'Không có lượt nào khớp bộ lọc.':'Chưa có lượt làm nào'}</strong><p>${all.length?'Thử đổi khoảng ngày, kỹ năng hoặc Vol.':teacherMode?'Học viên chưa nộp bài nào. Bấm Làm mới để tải lại.':'Nộp một bài để lưu kết quả đầu tiên.'}</p></div>`}
 </div></div>`);
 bindListControls(el,'history',renderHistoryList);
 el.querySelectorAll('[data-history-link]').forEach(b=>b.onclick=()=>openAttemptReview(b.dataset.historyLink));
}

// ---------- Lịch sử một bài: khung trượt bên phải, giữ nguyên màn danh sách ----------
let historyDrawerTest=null;
function historyDrawerEl(){
 let d=$('history-drawer');
 if(!d){
  d=document.createElement('dialog');d.id='history-drawer';d.className='ep-drawer';d.setAttribute('aria-labelledby','history-drawer-title');
  d.addEventListener('click',e=>{if(e.target===d){d.close();return}const view=e.target.closest('[data-drawer-view]');if(view){d.close();openAttemptReview(view.dataset.drawerView);return}if(e.target.closest('[data-drawer-close]'))d.close();if(e.target.closest('[data-start-test]'))d.close();});
  d.addEventListener('close',()=>{historyDrawerTest=null;});
  document.body.appendChild(d);
 }
 return d;
}
function openHistoryDrawer(module,vol,id){historyDrawerTest={module,vol,id};const d=historyDrawerEl();renderHistoryDrawer();if(!d.open)d.showModal();d.querySelector('.ep-drawer-close').focus();}
function refreshHistoryDrawer(){if(historyDrawerTest&&$('history-drawer')?.open)renderHistoryDrawer();}
function renderHistoryDrawer(){
 const {module:m,vol:v,id}=historyDrawerTest,d=historyDrawerEl(),test=catalog[m][v][id],ranges=test.groups||[[1,10],[11,20],[21,30],[31,40]],part=m==='reading'?'Passage':'Section';
 const all=getHistory().filter(r=>listRecordKey(r)===`${m}:${v}:${id}`).sort((a,b)=>new Date(b.submittedAt)-new Date(a.submittedAt)||String(b.id).localeCompare(String(a.id)));
 const graded=all.filter(listGraded),best=graded.reduce((x,r)=>!x||r.result.correct>x.result.correct?r:x,null);
 const part_=(r,a,b)=>{if(!listGraded(r))return '<span class="ep-muted">—</span>';const rows=r.result.rows.filter(x=>x.n>=a&&x.n<=b);return `<strong>${rows.filter(x=>x.status==='correct').length}</strong><span class="ep-muted">/${b-a+1}</span>`};
 d.innerHTML=`<div class="ep-drawer-head"><div><div class="ep-drawer-code">${esc(listTestCode(m,v,id))}</div><h2 id="history-drawer-title">Lịch sử · ${listModuleLabel(m)} Test ${id} <span>Vol ${v}</span></h2></div><button type="button" class="ep-drawer-close" data-drawer-close aria-label="Đóng">×</button></div>
 <div class="ep-drawer-stats"><div><span>Số lần làm</span><strong>${all.length}</strong></div><div><span>Gần nhất</span><strong>${all.length?listScorePill(all[0]):'—'}</strong></div><div><span>Tốt nhất</span><strong>${best?listScorePill(best):'—'}</strong></div></div>
 <div class="ep-drawer-body">${all.length?`<div class="ep-table-wrap"><table class="ep-table ep-table--compact"><thead><tr><th scope="col"><span class="ep-th">Lượt</span></th><th scope="col"><span class="ep-th">Thời gian nộp</span></th><th scope="col"><span class="ep-th">Làm trong</span></th><th scope="col"><span class="ep-th">Kết quả</span></th>${ranges.map((_,i)=>`<th scope="col" class="ep-num"><span class="ep-th">${part[0]}${i+1}</span></th>`).join('')}<th scope="col"></th></tr></thead><tbody>${all.map((r,i)=>`<tr><td><button type="button" class="ep-link" data-drawer-view="${esc(r.id)}">#${all.length-i}</button></td><td>${esc(listDateTime(r.submittedAt))}</td><td class="ep-mono">${duration(r.elapsed)}</td><td>${listScorePill(r)}</td>${ranges.map(([a,b])=>`<td class="ep-num">${part_(r,a,b)}</td>`).join('')}<td><button type="button" class="ep-btn ep-btn--sm ep-btn--outline" data-drawer-view="${esc(r.id)}">Xem lại</button></td></tr>`).join('')}</tbody></table></div><p class="ep-drawer-note">${part[0]}1–${part[0]}${ranges.length}: số câu đúng từng ${part}. Bấm Xem lại để mở bài chữa của lượt đó.</p>`:`<div class="ep-empty"><strong>Chưa có lượt làm nào</strong><p>Bấm Làm bài để bắt đầu lượt đầu tiên.</p></div>`}</div>
 <div class="ep-drawer-foot"><button type="button" class="ep-btn ep-btn--outline" data-drawer-close>Đóng</button><button type="button" class="ep-btn ep-btn--primary" data-module="${m}" data-vol="${v}" data-start-test="${id}">Làm bài này</button></div>`;
}
