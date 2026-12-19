(() => {
  if (document.getElementById('ssv-ai-orb')) return;
  const API = 'https://spacesvai.seryojahm.workers.dev/api/public-assistant';
  const KEY = 'spacesv-ai-orb-position-v1';
  const translations = {
    ru:{name:'ИИ-помощник',hello:'Привет! Я SpaceSV AI. Спрашивай меня о космосе, астрономии и SpaceSV.',placeholder:'Напиши вопрос…',send:'Отправить',thinking:'Думаю…',error:'Не удалось получить ответ. Попробуй позже.',close:'Закрыть чат',you:'Вы'},
    hy:{name:'Արհեստական բանականության օգնական',hello:'Ողջույն։ Ես SpaceSV AI-ն եմ։ Հարցրու տիեզերքի, աստղագիտության և SpaceSV-ի մասին։',placeholder:'Գրիր հարցը…',send:'Ուղարկել',thinking:'Մտածում եմ…',error:'Չհաջողվեց ստանալ պատասխան։ Փորձիր ավելի ուշ։',close:'Փակել զրույցը',you:'Դուք'},
    en:{name:'AI Assistant',hello:'Hello! I’m SpaceSV AI. Ask me about space, astronomy, and SpaceSV.',placeholder:'Write a question…',send:'Send',thinking:'Thinking…',error:'Could not get a reply. Try again later.',close:'Close chat',you:'You'},
    zh:{name:'人工智能助手',hello:'你好！我是 SpaceSV AI。可以问我有关宇宙、天文学和 SpaceSV 的问题。',placeholder:'输入问题…',send:'发送',thinking:'思考中…',error:'暂时无法回复，请稍后再试。',close:'关闭聊天',you:'你'},
    ja:{name:'AIアシスタント',hello:'こんにちは！SpaceSV AIです。宇宙、天文学、SpaceSVについて質問してください。',placeholder:'質問を入力…',send:'送信',thinking:'考え中…',error:'返信を取得できませんでした。後でもう一度お試しください。',close:'チャットを閉じる',you:'あなた'},
    kk:{name:'ЖИ көмекшісі',hello:'Сәлем! Мен SpaceSV AI-мын. Ғарыш, астрономия және SpaceSV туралы сұра.',placeholder:'Сұрағыңды жаз…',send:'Жіберу',thinking:'Ойланып жатырмын…',error:'Жауап алу мүмкін болмады. Кейін қайталап көр.',close:'Чатты жабу',you:'Сіз'},
    ky:{name:'ЖИ жардамчысы',hello:'Салам! Мен SpaceSV AI-мын. Космос, астрономия жана SpaceSV жөнүндө сура.',placeholder:'Суроо жаз…',send:'Жөнөтүү',thinking:'Ойлонуп жатам…',error:'Жооп алуу мүмкүн болгон жок. Кийин аракет кыл.',close:'Чатты жабуу',you:'Сиз'},
    id:{name:'Asisten AI',hello:'Halo! Saya SpaceSV AI. Tanyakan tentang antariksa, astronomi, dan SpaceSV.',placeholder:'Tulis pertanyaan…',send:'Kirim',thinking:'Sedang berpikir…',error:'Jawaban tidak tersedia. Coba lagi nanti.',close:'Tutup chat',you:'Anda'},
    hi:{name:'एआई सहायक',hello:'नमस्ते! मैं SpaceSV AI हूँ। अंतरिक्ष, खगोल विज्ञान और SpaceSV के बारे में पूछें।',placeholder:'अपना प्रश्न लिखें…',send:'भेजें',thinking:'सोच रहा हूँ…',error:'उत्तर नहीं मिल सका। बाद में फिर कोशिश करें।',close:'चैट बंद करें',you:'आप'},
    sw:{name:'Msaidizi wa AI',hello:'Habari! Mimi ni SpaceSV AI. Uliza kuhusu anga, elimu ya nyota na SpaceSV.',placeholder:'Andika swali…',send:'Tuma',thinking:'Nafikiri…',error:'Jibu halikupatikana. Jaribu tena baadaye.',close:'Funga mazungumzo',you:'Wewe'}
  };
  const lang = () => {
    const select = document.querySelector('#languageSelect, [data-language-select], select[name="language"]');
    const value = select?.value || document.documentElement.lang || 'ru';
    return translations[value] ? value : (value.startsWith('hy') ? 'hy' : value.startsWith('en') ? 'en' : 'ru');
  };
  const root = document.createElement('div');
  root.id = 'ssv-ai-orb';
  root.innerHTML = '<button class="ssv-ai-launch" type="button" aria-expanded="false" aria-label="Open or drag SpaceSV AI"><span class="ssv-ai-orbit"></span><span class="ssv-ai-core"><b>✦</b><small>AI</small></span><span class="ssv-ai-label"></span></button><section class="ssv-ai-window" hidden aria-label="SpaceSV AI chat"><header><div><b class="ssv-ai-title"></b><small>SPACE · ASTRONOMY · SPACESV</small></div><button class="ssv-ai-close" type="button" aria-label="Close">×</button></header><div class="ssv-ai-messages" aria-live="polite"></div><form><textarea rows="2" maxlength="2000" required></textarea><button type="submit">➤</button></form></section>';
  document.body.append(root);
  const launch=root.querySelector('.ssv-ai-launch'), win=root.querySelector('.ssv-ai-window'), messages=root.querySelector('.ssv-ai-messages'), form=root.querySelector('form'), input=root.querySelector('textarea'), send=root.querySelector('form button');
  let history=[],busy=false,drag=null,didDrag=false;
  const clamp=(n,min,max)=>Math.min(Math.max(n,min),Math.max(min,max));
  function place(x,y,save=true){
    const r=launch.getBoundingClientRect(), w=window.innerWidth, h=window.innerHeight;
    x=clamp(x,8,w-r.width-8);y=clamp(y,8,h-r.height-8);
    root.style.left=x+'px';root.style.top=y+'px';
    if(save){try{localStorage.setItem(KEY,JSON.stringify({x,y}));}catch(e){}}
    positionChat();
  }
  function positionChat(){
    if(win.hidden)return;
    const r=launch.getBoundingClientRect(), width=Math.min(370,window.innerWidth-20), height=Math.min(500,window.innerHeight-24);
    const left=clamp(r.left+r.width/2-width/2,10,window.innerWidth-width-10);
    let top=r.top-height-12;
    if(top<8)top=r.bottom+12;
    if(top+height>window.innerHeight-8)top=clamp(r.top-height-12,8,window.innerHeight-height-8);
    win.style.left=left+'px';win.style.top=top+'px';win.style.bottom='auto';win.style.transform='none';win.style.width=width+'px';win.style.height=height+'px';
  }
  function applyLanguage(){
    const t=translations[lang()];root.querySelector('.ssv-ai-label').textContent=t.name;root.querySelector('.ssv-ai-title').textContent=t.name;input.placeholder=t.placeholder;root.querySelector('.ssv-ai-close').setAttribute('aria-label',t.close);send.setAttribute('aria-label',t.send);
    if(!messages.children.length)addMessage('assistant',t.hello);
  }
  function addMessage(role,text){
    const item=document.createElement('article');item.className='ssv-ai-message '+role;const b=document.createElement('b');b.textContent=role==='user'?translations[lang()].you:'SpaceSV AI';const p=document.createElement('p');p.textContent=text;item.append(b,p);messages.append(item);messages.scrollTop=messages.scrollHeight;
  }
  function open(){win.hidden=false;launch.classList.add('is-open','is-pop');launch.setAttribute('aria-expanded','true');setTimeout(()=>launch.classList.remove('is-pop'),650);positionChat();input.focus();}
  function close(){win.hidden=true;launch.classList.remove('is-open');launch.setAttribute('aria-expanded','false');}
  launch.addEventListener('pointerdown',e=>{
    if(e.button!==undefined&&e.button!==0)return;
    const r=launch.getBoundingClientRect();drag={id:e.pointerId,startX:e.clientX,startY:e.clientY,x:r.left,y:r.top,moved:false};didDrag=false;
    try{launch.setPointerCapture(e.pointerId);}catch(err){}
  });
  launch.addEventListener('pointermove',e=>{
    if(!drag||drag.id!==e.pointerId)return;
    const dx=e.clientX-drag.startX,dy=e.clientY-drag.startY;
    if(!drag.moved&&Math.hypot(dx,dy)<6)return;
    drag.moved=true;didDrag=true;place(drag.x+dx,drag.y+dy);
  });
  function endDrag(e){if(drag&&drag.id===e.pointerId){if(!drag.moved)didDrag=false;drag=null;}}
  launch.addEventListener('pointerup',endDrag);launch.addEventListener('pointercancel',endDrag);
  launch.addEventListener('click',()=>{if(didDrag){didDrag=false;return;}win.hidden?open():close();});
  root.querySelector('.ssv-ai-close').addEventListener('click',close);
  form.addEventListener('submit',async event=>{
    event.preventDefault();const text=input.value.trim();if(!text||busy)return;
    const t=translations[lang()];input.value='';history.push({role:'user',content:text});addMessage('user',text);busy=true;send.disabled=true;send.textContent='…';const status=document.createElement('div');status.className='ssv-ai-thinking';status.textContent=t.thinking;messages.append(status);
    try{
      const response=await fetch(API,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:history.slice(-8)})});
      const data=await response.json();if(!response.ok)throw new Error(data.error||t.error);
      if(typeof data.answer!=='string')throw new Error(t.error);
      history.push({role:'assistant',content:data.answer});addMessage('assistant',data.answer);
    }catch(error){history.pop();addMessage('assistant',error.message||t.error);}
    finally{status.remove();busy=false;send.disabled=false;send.textContent='➤';input.focus();}
  });
  document.querySelector('#languageSelect, [data-language-select], select[name="language"]')?.addEventListener('change',applyLanguage);
  window.addEventListener('resize',()=>{const r=launch.getBoundingClientRect();place(r.left,r.top,false);});
  applyLanguage();
  requestAnimationFrame(()=>{
    let saved=null;try{saved=JSON.parse(localStorage.getItem(KEY)||'null');}catch(e){}
    const r=launch.getBoundingClientRect();
    if(saved&&Number.isFinite(saved.x)&&Number.isFinite(saved.y))place(saved.x,saved.y,false);
    else place((window.innerWidth-r.width)/2,window.innerHeight-r.height-18,false);
  });
})();