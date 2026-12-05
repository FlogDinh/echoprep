"""Import the user-owned Vol 8 Reading DOCX tests (Reference/VOL 8 READING) without changing source files.

Question layout follows Vol 9 Reading (PASSAGE n, Questions a–b, TRUE/FALSE option lines), so the
Vol 9 helpers are reused. Differences handled here: "QUESTIONS" may be upper case, the key sits after
a "KEY" line in several formats (n / value lines, "Qn value", "n. value: quote", "n-m. A, B"), some keys
and word banks are screenshots (scripts/vol8-reading-manual.json), and Word line breaks inside a
paragraph are kept (Vol 8 Doc).
"""
import importlib.util,pathlib,re,json,html
ROOT=pathlib.Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
V9=load('vol9','import-vol9.py');V8=load('vol8','import-vol8.py')
NS,norm,gap,select,tokens,split_items,parse_bank,strip_labels=V9.NS,V9.norm,V9.gap,V9.select,V9.tokens,V9.split_items,V9.parse_bank,V9.strip_labels
SOURCE=ROOT/'Reference/VOL 8 READING'
MANUAL=json.loads((ROOT/'scripts/vol8-reading-manual.json').read_text())
BOOL={'TRUE':'TRUE','FALSE':'FALSE','NOT GIVEN':'NOT GIVEN','NG':'NOT GIVEN','YES':'YES','NO':'NO'}

class Doc(V8.Doc):
 def __init__(self,path):
  super().__init__(path);self.lines=[t.replace('​','').strip() for t in self.lines]

DUPLICATE_LABELS=[]
def blank_changes(p,ns):
 t=V8.raw(p);changes=[]
 for n in ns:
  m=re.search(r'(?<!\d)(?:\('+str(n)+r'\)|'+str(n)+r')\s*[_….·]{2,}(?:\s*[_….·]+)*',t)
  if m:changes.append((m.start(),m.end(),gap(n)));continue
  # Test 10: the source labels blank 9 "(8)" a second time; the second "(8)" is question 9.
  prev=list(re.finditer(r'\('+str(n-1)+r'\)\s*[_….·]{2,}',t))
  if len(prev)==2:changes.append((prev[1].start(),prev[1].end(),gap(n)));DUPLICATE_LABELS.append(n);continue
  # "19 Farmers was set up as a/an ……… business": number first, blank later in the sentence.
  lead=re.match(r'\s*'+str(n)+r'\s+',t);dots=re.search(r'(?:[_…]|\.\.)[_….·]*(?:\s+[_….·]{2,})*',t)
  if lead and dots and dots.start()>lead.end():changes+=[(lead.start(),lead.end(),''),(dots.start(),dots.end(),gap(n))]
 return sorted(changes)

def key_lines(doc,start):
 """Key paragraphs split at Word line breaks: (paragraph index, line)."""
 out=[]
 for i in range(start+1,len(doc.paras)):
  for ln in V8.raw(doc.paras[i]).replace('​','').split('\n'):
   ln=ln.replace('\xa0',' ').strip()
   if ln:out.append((i,ln))
 return out

def parse_keys(doc,start):
 """Raw answer text, explanation lines and quoted evidence per question number."""
 raw={};expl={};quotes={};current=[];last=0;lines=key_lines(doc,start);skip=set()
 for k,(i,ln) in enumerate(lines):
  if k in skip:continue
  if re.fullmatch(r'PASSAGE\s*\d',ln) or ln=='KEY':current=[];continue
  m=re.fullmatch(r'Q?\s*(\d+)\s*',ln)
  value=None
  if m and k+1<len(lines):ns=[int(m[1])];value=lines[k+1][1];skip.add(k+1)
  else:
   m=re.match(r'^Q?\s*(\d+(?:\s*[-–,]\s*\d+)*)\s*[.:\-–]?\s*(\S.*)$',ln)
   if m:
    nums=[int(x) for x in re.findall(r'\d+',m[1])];ns=list(range(nums[0],nums[-1]+1)) if len(nums)==2 and re.search(r'[-–]',m[1]) else nums;value=m[2]
  if value is not None and all(1<=n<=40 for n in ns) and ns[0]>last and all(str(n) not in raw for n in ns):
   for n in ns:raw[str(n)]=value
   current=ns;last=ns[-1]
   inline=re.match(r'^[^:]{1,40}:\s+(.{20,})',value)
   if inline:
    for n in ns:quotes.setdefault(str(n),re.sub(r'^(?:Passage|Paragraph)\s*[A-Za-z]{0,4}\s*:\s*','',inline[1]).strip(' ‘’\'"“”'))
   for n in ns:expl[str(n)]=[ln if value==lines[k+1][1] and k+1 in skip else ln]
   if k+1 in skip:
    for n in ns:expl[str(n)].append(value)
   continue
  if not current:continue
  for n in current:expl[str(n)].append(ln)
  q=re.sub(r'^(?:Passage|Paragraph|Location)\s*[A-Za-z]{0,4}\s*:\s*','',ln) if re.match(r'^(?:Passage|Paragraph|Location)\b[^:]{0,8}:',ln) else None
  if q is None and k>0 and lines[k-1][1].startswith('Đoạn chứa đáp án') and not re.match(r'^[A-Z]\.',ln):q=re.sub(r'^(?:Passage|Paragraph)\s*[A-Za-z]{0,4}\s*:\s*','',ln)
  if q:
   for n in current:quotes.setdefault(str(n),q.strip(' ‘’\'"“”'))
 return raw,expl,quotes

def answer_for(kind,value,n,bank_values):
 v=value.strip()
 if kind=='boolean':
  m=re.match(r'(?i)(NOT GIVEN|NG|TRUE|FALSE|YES|NO)\b',v);assert m,(n,v);return [BOOL[m[1].upper()]]
 if kind=='heading':
  m=re.match(r'([ivx]+)\b',v,re.I);assert m,(n,v);return [m[1].lower()]
 if kind in ['single','matching']:
  m=re.match(r'([A-K])\b',v);assert m,(n,v,kind)
  assert not bank_values or m[1] in bank_values,(n,v,bank_values);return [m[1]]
 if kind=='multi':
  letters=re.findall(r'(?<![A-Za-z])([A-K])(?![a-z])',v.split(':')[0] if ':' in v[:12] else v);assert letters,(n,v);return ['/'.join(dict.fromkeys(letters))]
 # Gap: "Inefficient: quote…" → the word before the colon; "Radiocarbon dating" stays as written.
 v=re.split(r'\s*:\s',v,maxsplit=1)[0].strip(' .:')
 return [v]

def import_test(test):
 source=SOURCE/f'[VOL 8] READ TEST {test}.docx';d=Doc(source)
 out=ROOT/'dist/Reading - Vol 8'/f'Test {test}';out.mkdir(parents=True,exist_ok=True);d.out=out
 limit=next(i for i,t in enumerate(d.lines) if t=='KEY')
 raw,expl_lines,quotes=parse_keys(d,limit)
 manual={k:v for k,v in MANUAL['answers'].get(str(test),{}).items() if not k.startswith('_')}
 filled=[];DUPLICATE_LABELS.clear();sections=[];passages=[];segments={};singles=[];multi=[];headings_by_section={};types={};warnings=[];all_controls=set();banks={}
 for sec in range(1,4):
  starts=[i for i,t in enumerate(d.lines[:limit]) if re.fullmatch(r'PASSAGE\s*'+str(sec),t)];assert starts,(test,sec,'no passage')
  lo=starts[0]+1;hi=next((i for i,t in enumerate(d.lines[lo:limit],lo) if re.fullmatch(r'PASSAGE\s*'+str(sec+1),t)),limit)
  groups=[]
  for i in range(lo,hi):
   m=re.match(r'^Questions?\s*(\d+)(?:\s*[-–]\s*(\d+))?',d.lines[i],re.I)
   if m:groups.append((i,int(m[1]),int(m[2] or m[1])))
  assert groups,(test,sec,'no question groups')
  body=[];pending=None;title='';subtitle=''
  for i in range(lo,groups[0][0]):
   t=d.lines[i]
   if not t:continue
   if not title:
    title,_,rest=t.partition('\n')
    if rest.strip():subtitle=html.escape(rest.strip())
    continue
   m=re.fullmatch(r'\(?(\d+)\)?\s*[_….]{2,}',t)
   if m:pending=int(m[1]);continue
   if len(t)<180 and not body and pending is None and not subtitle:subtitle=d.fmt(d.paras[i]);continue
   # Two passage paragraphs joined by a Word line break (Test 5's last two) become separate paragraphs.
   chunks=t.split('\n') if '\n' in t and all(len(c)>200 for c in t.split('\n')) else [t]
   for chunk in chunks:
    m=re.match(r'^([A-I])(?:\.\s*|\s+)',chunk)
    body.append({'id':f'r{sec}-p{len(body)+1}','text':chunk,'html':'<p>'+(d.fmt(d.paras[i]) if len(chunks)==1 else html.escape(chunk))+'</p>','letter':m[1] if m else None,'headingQuestion':pending});pending=None
  # Paragraph letters count only when the passage is lettered A, B, C… (not "A major improvement…").
  letters=[x['letter'] for x in body if x['letter']]
  if letters!=[chr(65+k) for k in range(len(letters))] or len(letters)<3:
   for x in body:x['letter']=None
  assert len(body)>=3,(test,sec,'short passage')
  passages.append({'number':sec,'title':title,'subtitle':subtitle});segments[str(sec)]=body
  content=[]
  for gi,(first,a,b) in enumerate(groups):
   last=groups[gi+1][0] if gi+1<len(groups) else hi;ns=list(range(a,b+1));indices=[i for i in range(first+1,last) if d.lines[i]];texts=[d.lines[i] for i in indices];instructions=' '.join([d.lines[first]]+texts[:5]);rep={};skip=set();kind='gap'
   if re.search(r'Choose\s+(?:TWO|THREE)\s+correct answers|Which\s+(?:TWO|THREE)',instructions,re.I):kind='multi'
   elif 'correct heading' in instructions.lower():kind='heading'
   elif re.search(r'Choose\s+(?:TRUE|YES)',instructions):kind='boolean'
   elif re.search(r'Choose the correct answer',instructions,re.I):kind='single'
   elif re.search(r'(?:Choose|Match |Label |Which paragraph|correct ending|list of words|list of.*phrases)',instructions,re.I) and not re.search(r'Write\s+(?:ONE|NO MORE)|Using NO MORE',instructions):kind='matching'
   for n in ns:types[str(n)]=kind
   if kind=='multi':
    pi=next((i for i in indices if re.match(r'^'+str(a)+r'\s*[-–]\s*'+str(b)+r'\b',d.lines[i])),None)
    if pi is None:pi=[i for i in indices if re.search(r'Which\s+(?:TWO|THREE)',d.lines[i])][-1]
    option_ids=[i for i in indices if i>pi];options=strip_labels([d.lines[i] for i in option_ids]);prompt=re.sub(r'^\d+\s*[-–]\s*\d+\s*','',d.lines[pi])
    assert 4<=len(options)<=7,(test,a,options)
    multi.append({'n':a,'size':len(ns),'prompt':prompt,'options':options});rep[pi]=f'<div data-render-pair="{a}"></div>';skip.update(option_ids);all_controls.update(ns)
    banks[a]=[chr(65+k) for k in range(len(options))]
   elif kind in ['single','boolean']:
    for n in ns:
     pi=next((i for i in indices if re.match(r'^'+str(n)+r'\s+',d.lines[i])),None);assert pi is not None,(test,kind,n,'missing prompt')
     if kind=='boolean':
      # Options come from the option lines: Test 7 Q27–30 says "Choose TRUE…" but lists YES/NO/NOT GIVEN (as does its key).
      opts=['YES','NO','NOT GIVEN'] if 'YES' in texts else ['TRUE','FALSE','NOT GIVEN']
      if n==a and ('YES' in texts)!=('Choose YES' in instructions):warnings.append(f'Câu {a}–{b}: hướng dẫn trong đề nguồn ghi {"TRUE/FALSE" if "YES" in texts else "YES/NO"} nhưng phương án và key là {"YES/NO" if "YES" in texts else "TRUE/FALSE"}; web dùng phương án theo key.')
      q={'n':n,'prompt':re.sub(r'^\d+\s+','',d.lines[pi]),'options':opts,'values':opts}
      skip.update(i for i in indices if d.lines[i] in opts)
     else:
      oi=[]
      for i in indices:
       if i<=pi:continue
       if any(re.match(r'^'+str(v)+r'\s+',d.lines[i]) for v in ns) or re.match(r'(?i)^questions',d.lines[i]):break
       oi.append(i)
       if len(oi)==4:break
      opts=strip_labels([d.lines[i] for i in oi]);assert len(opts)==4,(test,n,opts)
      q={'n':n,'prompt':re.sub(r'^\d+\s+','',d.lines[pi]),'options':opts};skip.update(oi);banks[n]=list('ABCD')
     singles.append(q);rep[pi]=f'<div data-render-choice="{n}"></div>';all_controls.add(n)
   elif kind=='heading':
    texts=[re.sub(r'^vill\b','viii',t) for t in texts]
    if any(t.startswith('vill') for t in d.lines[first:last]):warnings.append(f'Câu {a}–{b}: heading “vill” trong đề nguồn được hiển thị là “viii”.')
    # One heading per line in Vol 8 (lists run to xii, past the Vol 9 parser's range).
    bank=[{'value':m[1],'text':m[2].strip()} for m in (re.match(r'^([ivx]+)[.)]?\s+(\S.*)$',t) for t in texts) if m]
    assert len(bank)>=len(ns),(test,a,bank);headings_by_section[str(sec)]=bank
    targets=[x for x in segments[str(sec)] if x.get('headingQuestion')]
    if not targets:
     # Test 5 has no numbered heading blanks: eight paragraphs, the first is the introduction and 1–7 follow in order
     # (this matches the key, e.g. 5 "Not all would stay…" = "Not all of the settlers… desired to remain").
     paras=[x for x in segments[str(sec)] if len(x['text'])>200]
     assert len(paras)==len(ns)+1,(test,sec,'heading paragraphs',len(paras),ns)
     for n,x in zip(ns,paras[1:]):x['headingQuestion']=n
     warnings.append(f'Câu {a}–{b}: đề nguồn không đánh dấu vị trí heading; web gán câu {a}–{b} cho đoạn 2–{len(paras)} (đoạn 1 là mở bài), khớp với key.')
    assert sorted(x['headingQuestion'] for x in segments[str(sec)] if x.get('headingQuestion'))==ns,(test,sec,'heading alignment')
    intro=[]
    for i in indices:
     if re.match(r'^[ivx]+[.\s]',d.lines[i]) and len(d.lines[i])>2:break
     intro.append('<p class="instruction">'+d.fmt(d.paras[i])+'</p>')
    rows=[(x['headingQuestion'],f'Paragraph {k+1}') for k,x in enumerate(y for y in segments[str(sec)] if y.get('headingQuestion'))]
    content.append('<p class="subheading">'+d.fmt(d.paras[first])+'</p>'+''.join(intro)+tokens(bank)+''.join(f'<p class="matching-row" data-drop="{n}"><span class="qnum">{n}</span>{t} '+select(n,bank)+'</p>' for n,t in rows));all_controls.update(ns);banks.update({n:[h['value'] for h in bank] for n in ns});continue
   elif kind=='matching':
    questions=[]
    for i in indices:questions.extend(split_items(d.lines[i],ns))
    questions=[(n,t) for n,t in questions if not re.match(r'^(?:to |and |[-–])',t)];found={n:t for n,t in questions}
    bank_start=next((i for i in indices if re.match(r'^[A-K](?:\.|\s)',d.lines[i]) and len(d.lines[i])>2),None)
    bank=[]
    if bank_start is not None:
     end_bank=next((i for i in indices if i>bank_start and split_items(d.lines[i],ns)),last)
     bank=parse_bank([d.lines[i] for i in indices if bank_start<=i<end_bank])
    image_bank=MANUAL['banks'].get(str(test),{}).get(str(a))
    if image_bank:bank=[{'value':chr(65+k),'text':t} for k,t in enumerate(image_bank)]
    if not bank:
     values=list(dict.fromkeys(t for t in texts if re.fullmatch(r'[A-K]',t)))
     if not values:
      rm=re.search(r'([A-K])\s*[-–]\s*([A-K])',instructions);values=[chr(c) for c in range(ord(rm[1]),ord(rm[2])+1)] if rm else []
     bank=[{'value':v,'text':v} for v in values]
    assert bank,(test,a,'no bank')
    for n in ns:banks[n]=[h['value'] for h in bank]
    if any(blank_changes(d.paras[i],ns) for i in indices):
     for i in indices:
      changes=blank_changes(d.paras[i],ns)
      if changes:
       repl=[]
       for aa,bb,v in changes:
        if not v:repl.append((aa,bb,''));continue
        n=int(re.search(r'data-q="(\d+)"',v)[1]);all_controls.add(n);repl.append((aa,bb,f'<span class="inline-match" data-drop="{n}"><span class="qnum">{n}</span>'+select(n,bank)+'</span>'))
       rep[i]='<p>'+d.fmt(d.paras[i],repl)+'</p>'
     # Text banks stay as written in the source; image banks also get clickable tokens.
     content.append(d.render(first,last,rep,skip)+(tokens(bank) if image_bank else ''));continue
    assert all(n in found for n in ns),(test,a,b,'missing matching question',found)
    intro=[]
    for i in indices:
     t=d.lines[i]
     if any(re.match(str(n)+r'\s',t) for n in ns) or re.fullmatch(r'[A-K]',t) or (bank_start is not None and i>=bank_start):break
     intro.append('<p class="instruction">'+d.fmt(d.paras[i])+'</p>')
    content.append('<p class="subheading">'+d.fmt(d.paras[first])+'</p>'+''.join(intro)+tokens(bank)+''.join(f'<p class="matching-row" data-drop="{n}"><span class="qnum">{n}</span>{html.escape(found[n])} '+select(n,bank)+'</p>' for n in ns));all_controls.update(ns);continue
   else:
    for i in indices:
     changes=blank_changes(d.paras[i],ns)
     if changes:
      rep[i]='<p>'+d.fmt(d.paras[i],changes)+'</p>';all_controls.update(int(re.search(r'data-q="(\d+)"',v)[1]) for aa,bb,v in changes if v)
    for n in ns:
     if n in all_controls:continue
     pi=next((i for i in indices if re.match(r'^'+str(n)+r'\s+',d.lines[i])),None)
     if pi is not None:rep[pi]='<p>'+d.fmt(d.paras[pi])+' '+gap(n)+'</p>';all_controls.add(n)
    # Test 8 Questions 5–8: question lines are numbered 6–9 in the source (one ahead of the heading and key).
    if test==8 and a==5:
     for n in ns:
      pi=next(i for i in indices if d.lines[i].startswith(f'{n+1}. '));rep[pi]='<p>'+html.escape(d.lines[pi][len(f'{n+1}. '):])+' '+gap(n)+'</p>';all_controls.add(n)
     warnings.append('Câu 5–8: đề nguồn đánh số các câu hỏi là 6–9 (lệch một so với tiêu đề “Questions 5–8” và key). Web đánh số lại 5–8 theo key.')
    # Test 11 notes show the answer word where each blank should be (copied from a filled-in form): hide it.
    at=first
    for n in ns:
     if n in all_controls:continue
     word=(manual.get(str(n)) or raw.get(str(n)) or '').split(':')[0].strip().lower()
     pi=next((i for i in indices if i>at and word and d.lines[i].lower()==word),None)
     if pi is not None:rep[pi]='<p>'+gap(n)+'</p>';all_controls.add(n);at=pi;filled.append(n)
    # Diagram labelling (Test 8 Questions 1–4): the numbers are inside the source image; add one box per label.
    missing=[n for n in ns if n not in all_controls]
    if missing and re.search(r'Label the diagram',instructions):
     content.append(d.render(first,last,rep,skip)+''.join(f'<p class="diagram-label">{gap(n)}</p>' for n in missing));all_controls.update(missing);continue
   content.append(d.render(first,last,rep,skip))
  sections.append({'number':sec,'html':'\n'.join(content)})
 if filled:warnings.append(f'Câu {filled[0]}–{filled[-1]}: đề nguồn ghi sẵn đáp án vào chỗ trống; web thay bằng ô điền.')
 for n in DUPLICATE_LABELS:warnings.append(f'Câu {n}: đề nguồn ghi nhầm nhãn chỗ trống là ({n-1}) lần thứ hai; web hiển thị là câu {n} theo key.')
 assert all_controls==set(range(1,41)),(test,'controls missing',set(range(1,41))-all_controls,'extra',all_controls-set(range(1,41)))
 # Answers: text key first, screenshot/irregular keys from the manual file.
 answers={};source_key={}
 for n in range(1,41):
  value=manual.get(str(n),raw.get(str(n)))
  assert value is not None,(test,n,'no key')
  source_key[str(n)]=value;answers[str(n)]=answer_for(types[str(n)],value,n,banks.get(n))
 for q in multi:
  allowed=list(dict.fromkeys(x for n in range(q['n'],q['n']+q['size']) for v in answers[str(n)] for x in v.split('/')))
  assert len(allowed)==q['size'] and all(x in banks[q['n']] for x in allowed),(test,q['n'],allowed)
  for n in range(q['n'],q['n']+q['size']):answers[str(n)]=['/'.join(allowed)]
 for n,extra in EXTRA.get(test,{}).items():answers[str(n)]=list(dict.fromkeys(answers[str(n)]+extra[0]));warnings.append(extra[1])
 # A key line alone ("1" / "TRUE", "Q14 D") is not an explanation; keep those with source text or reasoning.
 expl={n:''.join('<p>'+html.escape(x)+'</p>' for x in v) for n,v in expl_lines.items() if len(' '.join(v))>60}
 # Evidence: heading paragraph, paragraph letter for "Which paragraph", else the quoted sentence.
 links={};unresolved=[]
 for n in range(1,41):
  sec=1 if n<=13 else 2 if n<=26 else 3;sec=next((s['number'] for s in sections if f'data-q="{n}"' in s['html'] or f'data-render-choice="{n}"' in s['html'] or f'data-render-pair="{n}"' in s['html']),sec)
  segs=segments[str(sec)];kind=types[str(n)];found=[]
  if kind=='heading':found=[x['id'] for x in segs if x.get('headingQuestion')==n]
  if not found and kind=='matching':
   qhtml=sections[sec-1]['html'];at=qhtml.find(f'data-q="{n}"');groupstart=max(qhtml.rfind('subheading',0,at),0)
   if 'Which paragraph' in qhtml[groupstart:at] or 'which paragraph' in qhtml[groupstart:at]:found=[x['id'] for x in segs if x.get('letter')==answers[str(n)][0]]
  q=quotes.get(str(n),'')
  if not found and q:
   qn=norm(q);found=[x['id'] for x in segs if len(qn)>20 and (qn in norm(x['text']) or qn[:80] in norm(x['text']))][:1]
   if not found:
    words=set(re.findall(r'[A-Za-z]{3,}',q.lower()));scores=[sum(w in x['text'].lower() for w in words)/max(1,len(words)) for x in segs];best=max(scores,default=0)
    if best>=.72:found=[segs[scores.index(best)]['id']]
  if not found and kind=='gap':
   c=[x['id'] for x in segs if any(len(norm(v))>=4 and re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',x['text'],re.I) for v in answers[str(n)])]
   if len(c)==1:found=c
  links[str(n)]=found
  if not found:unresolved.append(n)
 warnings+=NOTES.get(test,[])
 data={'id':test,'module':'reading','vol':8,'sections':sections,'passages':passages,'singles':singles,'pairs':multi,'answers':answers,'explanations':expl,'transcriptSegments':segments,
  'transcripts':{s:''.join(x['html'] for x in segs) for s,segs in segments.items()},'questionSegments':links,'headingsBySection':headings_by_section,
  'grading':{'pairs':[q['n'] for q in multi if q['size']==2],'sets':[{'n':q['n'],'size':q['size']} for q in multi]},'groups':[[1,13],[14,26],[27,40]],
  'questionTypes':types,'sourceAnswerKey':source_key,'sourceNotes':warnings,'hasAnswerKey':True}
 (out/'test.js').write_text(f'window.VOL8_READING_TESTS[{test}]='+json.dumps(data,ensure_ascii=False)+';\n')
 print('reading vol8',test,'OK',len(answers),'keys',len(expl),'explanations; unlinked evidence',unresolved)
 return {'module':'reading','vol':8,'test':test,'source':source.name,'questions':len(all_controls),'answers':len(answers),'explanations':len(expl),'images':len(list(out.glob('*.png'))),'unlinkedEvidence':unresolved,'warnings':warnings}

# Accepted spellings beside the source key (same word/meaning in the passage).
EXTRA={9:{7:(['radiocarbon'],'Câu 7: key ghi “Radiocarbon dating”, phần chữa ghi “radiocarbon”; đề cho tối đa hai từ nên chấp nhận cả hai.'),
 11:(['archaeologists','archaeologist'],'Câu 11: key ghi “ARCHAEOLOGISTS”, phần chữa ghi “archaeologist”; chấp nhận cả hai (bài đọc: “a team of archaeologists”).')}}
NOTES={}

if __name__=='__main__':
 import sys
 tests=[int(x) for x in sys.argv[1:]] or range(1,13)
 report=[import_test(n) for n in tests]
 if not sys.argv[1:]:(ROOT/'scripts/import-vol8-reading-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
