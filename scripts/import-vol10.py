"""Import the user-owned Vol 10 Listening and Reading DOCX tests without changing source files.

Only tests whose source has a full 40-question key are imported: Listening 1–8 (Tests 9–10 are empty
templates) and the Reading files marked "done" (1, 2, 7, 8, 9, 10; Tests 3–6 have empty keys).

Layout: the questions for SECTION/PASSAGE 1–n come first, then per section "SECTION n / KEY / number,value
lines / SCRIPT (Listening) / EXPLANATION". Question parsing follows the Vol 8 Reading importer.
Listening audio for Tests 1–4 (Reference/Vol 10 Listening/AUDIO) is hosted on the site like Vol 8.
"""
import importlib.util,pathlib,re,json,html,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
V9=load('vol9','import-vol9.py');V8=load('vol8','import-vol8.py');R8=load('vol8reading','import-vol8-reading.py')
NS,norm,gap,select,tokens,split_items,parse_bank,strip_labels=V9.NS,V9.norm,V9.gap,V9.select,V9.tokens,V9.split_items,V9.parse_bank,V9.strip_labels
Doc=R8.Doc
LISTENING=ROOT/'Reference/Vol 10 Listening '
READING=ROOT/'Reference/Vol 10 Reading '
BOOL={'TRUE':'TRUE','FALSE':'FALSE','NOT GIVEN':'NOT GIVEN','NG':'NOT GIVEN','YES':'YES','NO':'NO'}

def blank_changes(p,ns):
 t=V8.raw(p);changes=[]
 for n in ns:
  m=re.search(r'(?<!\d)(?:\('+str(n)+r'\)|'+str(n)+r')\s*[_….·]{2,}(?:\s*[_….·]+)*',t)
  if m:changes.append((m.start(),m.end(),gap(n)));continue
  # "24 Aristotle saw _________ as …": the number starts the line, the blank comes later.
  m=re.search(r'(?m)^(\s*'+str(n)+r'\s+)[^\n]*?([_…]{2,}[_….·]*)',t)
  if m:changes+=[(m.start(1),m.end(1),''),(m.start(2),m.end(2),gap(n))]
 return sorted(changes)

def expand(value):
 """'(at the) next seminar' → both spellings; '(in any order)' notes are dropped."""
 value=re.sub(r'\s*\(in any order\)','',value,flags=re.I).strip()
 opt=re.search(r'\(([^)]*)\)',value)
 if not opt:return [re.sub(r'\s+',' ',value).strip()]
 out=[]
 for v in (value[:opt.start()]+opt[1]+value[opt.end():],value[:opt.start()]+value[opt.end():]):out+=expand(v)
 # Shortest form first: it is what the key shows as the main answer.
 return sorted(dict.fromkeys(x for x in out if x),key=len)

def key_sections(doc,label):
 """Per section: (key start, script start or None, explanation start, end)."""
 starts=[i for i,t in enumerate(doc.lines) if re.fullmatch(label+r'\s*\d',t) and i+2<len(doc.lines) and any(doc.lines[j] in ('KEY','Key') for j in range(i+1,i+3))]
 out=[]
 for k,s in enumerate(starts):
  end=starts[k+1] if k+1<len(starts) else len(doc.lines)
  key=next(j for j in range(s,end) if doc.lines[j] in ('KEY','Key'))
  script=next((j for j in range(key,end) if doc.lines[j]=='SCRIPT'),None)
  ex=next((j for j in range(key,end) if doc.lines[j].upper()=='EXPLANATION'),end)
  out.append((key,script,ex,end))
 return out,starts[0]

def parse_keys(doc,sections):
 raw={}
 for key,script,ex,end in sections:
  stop=min(x for x in (script,ex,end) if x is not None);vals=[t for t in doc.lines[key+1:stop] if t]
  used=set()
  for k,t in enumerate(vals[:-1]):
   m=re.fullmatch(r'(\d+)(?:\s*[-–]\s*(\d+))?',t)
   if k in used or not m or not 1<=int(m[1])<=40:continue
   # The value is the next line, even when it is a number (e.g. "9" / "275" / "10").
   for n in range(int(m[1]),int(m[2] or m[1])+1):raw.setdefault(str(n),vals[k+1])
   used.add(k+1)
 return raw

def parse_explanations(doc,sections):
 expl={};quotes={}
 for key,script,ex,end in sections:
  current=[];last=0
  for i in range(ex+1,end):
   lines=[l.strip() for l in V8.raw(doc.paras[i]).replace('​','').split('\n')]
   first=lines[0] if lines else ''
   m=re.match(r'^(\d+)(?:\s*[-–&,]\s*(\d+))?\s*[.:)]?\s+(?=\S)',first)
   if m and 1<=int(m[1])<=40 and int(m[1])>last and not re.match(r'^\d+\s*(?:%|years?|people|minutes?)\b',first):
    current=list(range(int(m[1]),int(m[2] or m[1])+1));last=current[-1]
    for n in current:expl[str(n)]='';quotes[str(n)]=[]
   if not current or not doc.lines[i]:continue
   for n in current:expl[str(n)]+='<p>'+doc.fmt(doc.paras[i])+'</p>'
   for n in current:quotes[str(n)]+=[l for l in lines if l]
 # Evidence lines: after "Location:" / "Đoạn chứa đáp án:" until the keywords or explanation.
 ev={}
 for n,ls in quotes.items():
  out=[];on=False
  for l in ls:
   if re.match(r'^(Location|Đoạn chứa đáp án|Đoạn thông tin|Vị trí)\s*:?',l):on=True;rest=re.sub(r'^(Location|Đoạn chứa đáp án|Đoạn thông tin|Vị trí)\s*:?\s*','',l);l=rest
   elif re.match(r'^(Keywords?|Giải thích|=>|→|Câu hỏi|Dịch)',l) or l.startswith('('):on=False;continue
   if on and l:out.append(re.sub(r'^[^:]{1,30}:\s*','',l).strip(' .…‘’\'"“”'))
  ev[n]=[x for x in out if len(x)>15]
 return expl,ev

def answer_for(kind,value,n,bank_values):
 v=value.strip()
 if kind=='boolean':
  m=re.match(r'(?i)(NOT GIVEN|NG|TRUE|FALSE|YES|NO)\b',v);assert m,(n,v);return [BOOL[m[1].upper()]]
 if kind=='heading':
  m=re.match(r'([ivx]+)\b',v,re.I);assert m,(n,v);return [m[1].lower()]
 if kind in ['single','matching']:
  m=re.match(r'([A-K])\b',v);assert m,(n,v,kind);assert not bank_values or m[1] in bank_values,(n,v,bank_values);return [m[1]]
 if kind=='multi':
  letters=re.findall(r'(?<![A-Za-z])([A-K])(?![a-z])',re.sub(r'\(.*?\)','',v));assert letters,(n,v);return ['/'.join(dict.fromkeys(letters))]
 out=[]
 for part in re.split(r'\s*[,/]\s*',v):out+=expand(part)
 return list(dict.fromkeys(out))

def evidence(segs,quotes,answers):
 """Segment whose text best matches the quoted evidence, preferring the line that holds the answer."""
 lines=sorted(quotes,key=lambda q:not any(len(a)>=3 and a.lower() in q.lower() for a in answers))
 for q in lines:
  qn=norm(q);hit=[x['id'] for x in segs if len(qn)>20 and qn[:120] in norm(x['text'])]
  if hit:return hit[:1]
  words=set(re.findall(r'[A-Za-z]{3,}',q.lower()))
  if len(words)<4:continue
  scores=[sum(w in x['text'].lower() for w in words)/len(words) for x in segs];best=max(scores,default=0)
  if best>=.7:return [segs[scores.index(best)]['id']]
 return []

def hosted_audio(test,out):
 folder=LISTENING/'AUDIO'/f'Test {test}'
 if not folder.exists():return None
 (out/'audio').mkdir(exist_ok=True);paths={}
 for sec in range(1,5):
  src=next(folder.glob(f'P{sec}-{test}.*'));dest=out/'audio'/f'part-{sec}.mp3'
  if not dest.exists():subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-i',str(src),'-map','0:a','-ac','1','-ar','44100','-b:a','64k','-map_metadata','-1',str(dest)],check=True)
  paths[str(sec)]=f'Listening - Vol 10/Test {test}/audio/part-{sec}.mp3'
 return paths

# Source corrections, each shown on the test.
EXTRA={('listening',3):{'10':['529-723-8126','529 723 8126']}}
FIXES={('listening',1):{'39':(['0.1','nought point one'],'Câu 39: bảng key ghi “0.8, nought point one”; transcript (“Quarry tiles have a reflectance of about 0.1”) và phần chữa ghi 0.1. Web chấm 0.1.')}}

def import_test(module,test):
 folder=LISTENING if module=='listening' else READING
 source=next(p for p in folder.glob('*.docx') if re.search(rf'\bTest {test}(?!\d)',p.stem))
 d=Doc(source);label='SECTION' if module=='listening' else 'PASSAGE';count=4 if module=='listening' else 3
 out=ROOT/'dist'/f'{"Listening" if module=="listening" else "Reading"} - Vol 10'/f'Test {test}';out.mkdir(parents=True,exist_ok=True);d.out=out
 for old in out.glob('*.png'):old.unlink()
 ksecs,limit=key_sections(d,label);assert len(ksecs)==count,(module,test,'key sections',len(ksecs))
 raw=parse_keys(d,ksecs);assert sorted(map(int,raw))==list(range(1,41)),(module,test,'keys missing',sorted(set(range(1,41))-set(map(int,raw))))
 expl,ev=parse_explanations(d,ksecs)
 sections=[];passages=[];segments={};singles=[];multi=[];headings_by_section={};types={};warnings=[];all_controls=set();banks={}
 for sec in range(1,count+1):
  lo=next(i for i,t in enumerate(d.lines[:limit]) if re.fullmatch(label+r'\s*'+str(sec),t))+1
  hi=next((i for i,t in enumerate(d.lines[lo:limit],lo) if re.fullmatch(label+r'\s*'+str(sec+1),t)),limit)
  groups=[]
  for i in range(lo,hi):
   m=re.match(r'^Questions?\s*(\d+)(?:\s*[-–]\s*(\d+))?',d.lines[i],re.I)
   if m:groups.append((i,int(m[1]),int(m[2] or m[1])))
  assert groups,(module,test,sec,'no question groups')
  if module=='reading':
   body=[];pending=None;title='';subtitle=''
   for i in range(lo,groups[0][0]):
    t=d.lines[i]
    if not t or re.match(r'^(Read the text|You should spend)',t):continue
    if not title:
     title,_,rest=t.partition('\n')
     if rest.strip():subtitle=html.escape(rest.strip())
     continue
    m=re.fullmatch(r'\(?(\d+)\)?\s*[_….]{2,}',t)
    if m:pending=int(m[1]);continue
    if len(t)<180 and not body and pending is None and not subtitle:subtitle=d.fmt(d.paras[i]);continue
    m=re.match(r'^([A-I])(?:\.\s*|\s+)',t)
    body.append({'id':f'r{sec}-p{len(body)+1}','text':t,'html':'<p>'+d.fmt(d.paras[i])+'</p>','letter':m[1] if m else None,'headingQuestion':pending});pending=None
   letters=[x['letter'] for x in body if x['letter']]
   if letters!=[chr(65+k) for k in range(len(letters))] or len(letters)<3:
    for x in body:x['letter']=None
   assert len(body)>=3,(test,sec,'short passage')
   passages.append({'number':sec,'title':title,'subtitle':subtitle});segments[str(sec)]=body
  content=[]
  for gi,(first,a,b) in enumerate(groups):
   last=groups[gi+1][0] if gi+1<len(groups) else hi;ns=list(range(a,b+1));indices=[i for i in range(first+1,last) if d.lines[i]];texts=[d.lines[i] for i in indices];instructions=' '.join([d.lines[first]]+texts[:5]);rep={};skip=set();kind='gap'
   if re.search(r'Choose\s+(?:TWO|THREE)\s+(?:correct answers|letters)|Which\s+(?:TWO|THREE)',instructions,re.I):kind='multi'
   elif 'correct heading' in instructions.lower():kind='heading'
   elif re.search(r'Choose\s+(?:TRUE|YES)',instructions):kind='boolean'
   elif re.search(r'Choose the correct (?:answer|letter, A, B,? or C)',instructions,re.I) and not re.search(r'next to|boxes|Match|for each',instructions):kind='single'
   elif re.search(r'(?:Choose|Match |Label |Which paragraph|correct ending|list of words|list of.*phrases)',instructions,re.I) and not re.search(r'Write\s+(?:ONE|NO MORE)|Using NO MORE',instructions):kind='matching'
   for n in ns:types[str(n)]=kind
   if kind=='multi':
    pi=next((i for i in indices if re.match(r'^'+str(a)+r'\s*[-–]\s*'+str(b)+r'\b',d.lines[i])),None)
    if pi is None:pi=[i for i in indices if re.search(r'Which\s+(?:TWO|THREE)',d.lines[i])][-1]
    option_ids=[i for i in indices if i>pi];options=strip_labels([d.lines[i] for i in option_ids]);prompt=re.sub(r'^\d+\s*[-–]\s*\d+\s*','',d.lines[pi])
    assert 4<=len(options)<=8,(module,test,a,options)
    multi.append({'n':a,'size':len(ns),'prompt':prompt,'options':options});rep[pi]=f'<div data-render-pair="{a}"></div>';skip.update(option_ids);all_controls.update(ns)
    banks[a]=[chr(65+k) for k in range(len(options))]
   elif kind in ['single','boolean']:
    size=3 if module=='listening' else 4
    for n in ns:
     pi=next((i for i in indices if re.match(r'^'+str(n)+r'\s+',d.lines[i])),None);assert pi is not None,(module,test,kind,n,'missing prompt')
     if kind=='boolean':
      opts=['YES','NO','NOT GIVEN'] if 'YES' in texts else ['TRUE','FALSE','NOT GIVEN']
      q={'n':n,'prompt':re.sub(r'^\d+\s+','',d.lines[pi]),'options':opts,'values':opts};skip.update(i for i in indices if d.lines[i] in opts)
     else:
      oi=[]
      for i in indices:
       if i<=pi:continue
       if any(re.match(r'^'+str(v)+r'\s+',d.lines[i]) for v in ns) or re.match(r'(?i)^questions',d.lines[i]):break
       oi.append(i)
       if len(oi)==size:break
      opts=strip_labels([d.lines[i] for i in oi]);assert len(opts)==size,(module,test,n,opts)
      q={'n':n,'prompt':re.sub(r'^\d+\s+','',d.lines[pi]),'options':opts};skip.update(oi);banks[n]=[chr(65+k) for k in range(size)]
     singles.append(q);rep[pi]=f'<div data-render-choice="{n}"></div>';all_controls.add(n)
   elif kind=='heading':
    bank=[{'value':m[1],'text':m[2].strip()} for m in (re.match(r'^([ivx]+)[.)]?\s+(\S.*)$',t) for t in texts) if m]
    assert len(bank)>=len(ns),(test,a,bank);headings_by_section[str(sec)]=bank
    assert sorted(x['headingQuestion'] for x in segments[str(sec)] if x.get('headingQuestion'))==ns,(test,sec,'heading alignment',[x['headingQuestion'] for x in segments[str(sec)]])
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
     end_bank=next((i for i in indices if i>bank_start and (split_items(d.lines[i],ns) or blank_changes(d.paras[i],ns))),last)
     bank=parse_bank([d.lines[i] for i in indices if bank_start<=i<end_bank and re.match(r'^[A-K](?:\.|\s)',d.lines[i])])
    if not bank:
     values=list(dict.fromkeys(t for t in texts if re.fullmatch(r'[A-K]',t)))
     if not values:
      rm=re.search(r'([A-K])\s*[-–]\s*([A-K])',instructions);values=[chr(c) for c in range(ord(rm[1]),ord(rm[2])+1)] if rm else []
     bank=[{'value':v,'text':v} for v in values]
    assert bank,(module,test,a,'no bank')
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
     content.append(d.render(first,last,rep,skip));continue
    if not found and re.search(r'Label the (?:diagram|plan|map)',instructions):found={n:'' for n in ns}
    assert all(n in found for n in ns),(module,test,a,b,'missing matching question',found)
    intro=[]
    for i in indices:
     t=d.lines[i]
     if any(re.match(str(n)+r'\s',t) for n in ns) or re.fullmatch(r'[A-K]',t) or (bank_start is not None and i>=bank_start):break
     intro.append('<p class="instruction">'+d.fmt(d.paras[i])+'</p>')
    images=''.join(d.fmt(d.paras[i]) for i in range(first,last) if d.paras[i].find('.//a:blip',NS) is not None or d.paras[i].find('.//v:imagedata',NS) is not None)
    content.append('<p class="subheading">'+d.fmt(d.paras[first])+'</p>'+''.join(intro)+images+tokens(bank)+''.join(f'<p class="matching-row" data-drop="{n}"><span class="qnum">{n}</span>{html.escape(found[n])} '+select(n,bank)+'</p>' for n in ns));all_controls.update(ns);continue
   else:
    for i in indices:
     changes=blank_changes(d.paras[i],ns)
     if changes:rep[i]='<p>'+d.fmt(d.paras[i],changes)+'</p>';all_controls.update(int(re.search(r'data-q="(\d+)"',v)[1]) for aa,bb,v in changes if v)
    for n in ns:
     if n in all_controls:continue
     pi=next((i for i in indices if re.match(r'^'+str(n)+r'\s+',d.lines[i])),None)
     if pi is not None:rep[pi]='<p>'+d.fmt(d.paras[pi])+' '+gap(n)+'</p>';all_controls.add(n)
    # Diagram labelling whose numbers are only inside the source image: one box per label under it.
    missing=[n for n in ns if n not in all_controls]
    if missing and re.search(r'Label the (?:diagram|plan|map)',instructions):
     content.append(d.render(first,last,rep,skip)+''.join(f'<p class="diagram-label">{gap(n)}</p>' for n in missing));all_controls.update(missing);continue
   content.append(d.render(first,last,rep,skip))
  sections.append({'number':sec,'html':'\n'.join(content)})
 assert all_controls==set(range(1,41)),(module,test,'controls missing',set(range(1,41))-all_controls,'extra',all_controls-set(range(1,41)))
 answers={str(n):answer_for(types[str(n)],raw[str(n)],n,banks.get(n)) for n in range(1,41)}
 for q in multi:
  allowed=list(dict.fromkeys(x for n in range(q['n'],q['n']+q['size']) for v in answers[str(n)] for x in v.split('/')))
  assert len(allowed)==q['size'] and all(x in banks[q['n']] for x in allowed),(module,test,q['n'],allowed)
  for n in range(q['n'],q['n']+q['size']):answers[str(n)]=['/'.join(allowed)]
 for n,(value,note) in FIXES.get((module,test),{}).items():answers[n]=value;warnings.append(note)
 # Same answer written another way (phone number with separators as in the transcript).
 for n,v in EXTRA.get((module,test),{}).items():answers[n]=list(dict.fromkeys(answers[n]+v))
 if module=='listening':
  for sec,(key,script,ex,end) in enumerate(ksecs,1):
   assert script is not None,(test,sec,'no script')
   seg=[]
   for i in range(script+1,ex):
    if not d.lines[i]:continue
    seg.append({'id':f's{sec}-t{len(seg)+1}','text':d.lines[i],'html':'<p>'+d.fmt(d.paras[i])+'</p>','start':None})
   segments[str(sec)]=seg
 links={};unresolved=[]
 for n in range(1,41):
  sec=(n-1)//10+1 if module=='listening' else 1 if n<=13 else 2 if n<=26 else 3
  sec=next((s['number'] for s in sections if f'data-q="{n}"' in s['html'] or f'data-render-choice="{n}"' in s['html'] or any(f'data-render-pair="{q["n"]}"' in s['html'] for q in multi if q['n']<=n<q['n']+q['size'])),sec)
  segs=segments[str(sec)];kind=types[str(n)];found=[]
  if kind=='heading':found=[x['id'] for x in segs if x.get('headingQuestion')==n]
  if not found and kind=='matching' and module=='reading':
   qhtml=sections[sec-1]['html'];at=qhtml.find(f'data-q="{n}"');start=max(qhtml.rfind('subheading',0,at),0)
   if 'which paragraph' in qhtml[start:at].lower():found=[x['id'] for x in segs if x.get('letter')==answers[str(n)][0]]
  if not found:found=evidence(segs,ev.get(str(n),[]),answers[str(n)] if kind=='gap' else [])
  if not found and kind=='gap':
   c=[x['id'] for x in segs if any(len(norm(v))>=4 and re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',x['text'],re.I) for v in answers[str(n)])]
   if len(c)==1:found=c
  links[str(n)]=found
  if not found:unresolved.append(n)
 data={'id':test,'module':module,'vol':10,'sections':sections,'passages':passages,'singles':singles,'pairs':multi,'answers':answers,'explanations':expl,'transcriptSegments':segments,
  'transcripts':{s:''.join(x['html'] for x in segs) for s,segs in segments.items()},'questionSegments':links,'headingsBySection':headings_by_section,
  'grading':{'pairs':[q['n'] for q in multi if q['size']==2],'sets':[{'n':q['n'],'size':q['size']} for q in multi]},
  'groups':[[1,10],[11,20],[21,30],[31,40]] if module=='listening' else [[1,13],[14,26],[27,40]],
  'questionTypes':types,'sourceAnswerKey':raw,'sourceNotes':warnings,'hasAnswerKey':True}
 if module=='listening':
  audio=hosted_audio(test,out)
  if audio:data['audio']=audio
 target='VOL10_TESTS' if module=='listening' else 'VOL10_READING_TESTS'
 (out/'test.js').write_text(f'window.{target}[{test}]='+json.dumps(data,ensure_ascii=False)+';\n')
 print(module,'vol10',test,'OK',len(expl),'explanations; unlinked evidence',unresolved)
 return {'module':module,'vol':10,'test':test,'source':source.name,'questions':len(all_controls),'answers':len(answers),'explanations':len(expl),'images':len(list(out.glob('*.png'))),'audio':module=='listening' and 'audio' in data,'unlinkedEvidence':unresolved,'warnings':warnings}

TESTS={'listening':range(1,9),'reading':[1,2,7,8,9,10]}
if __name__=='__main__':
 only=sys.argv[1:]
 report=[import_test(m,t) for m,ts in TESTS.items() for t in ts if not only or f'{m[0]}{t}' in only]
 if not only:(ROOT/'scripts/import-vol10-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
