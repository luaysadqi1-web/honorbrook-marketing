/* Honorbrook calculators: "Have an agent check this" under a result (Dec 3, 2026; built by scripts/onyx/annuity_funnel.py).
   Retirement calculator: "Book an annuity appointment" first, then the agent-check form link.
   The calculator still saves and sends nothing by itself. Only when the visitor clicks the button are the numbers copied into
   the quote form as a hidden "Calculator numbers" field; the form then says so, with a "Leave them out" button. */
(function(){
  var BOOK='https://calendar.google.com/calendar/appointments/schedules/AcZssZ29x7XnWsKaAIxIOeIfgoXQUJIy2-RNRZSWgwXnIGTAfv6HQAWsa5wXqVT2eRRpQPW-7-3SJRWP';
  /* retirement calculator: the annuity booking comes first (owner, Dec 3 2026); Luay's Google booking page, no account (Dec 4 2026) */
  var WEALTH=BOOK;
  function txt(el){ return ((el&&el.textContent)||'').replace(/\s+/g,' ').trim(); }
  function summary(f){
    var out=[];
    f.querySelectorAll('input,select').forEach(function(i){
      if(!i.id||i.type==='hidden') return;
      var l=f.querySelector('label[for="'+i.id+'"]'), v=i.tagName==='SELECT'?txt(i.options[i.selectedIndex]):String(i.value).trim();
      if(v!=='') out.push((txt(l)||i.id)+': '+v);
    });
    /* the result refreshes 350 ms after an input changes (calc.js): if it has not caught up yet, do not pair new inputs with an old result */
    var b=f.querySelector('.calc-big');
    if(b&&(f._hbIn||0)>(f._hbOut||0)){ out.push('Result: not recalculated yet'); }
    else if(b){ out.push('Result: '+txt(b.querySelector('.calc-big-l'))+' '+txt(b.querySelector('.calc-big-v'))); }
    return out.join('; ').slice(0,900);
  }
  function quote(){ var q=document.getElementById('quote'); return q&&q.querySelector('form[action*="formspree.io"]'); }
  function hidden(q){ var h=q.querySelector('input[name="Calculator numbers"]'); if(!h){ h=document.createElement('input'); h.type='hidden'; h.name='Calculator numbers'; q.appendChild(h); } return h; }
  function attach(f){
    var out=f.querySelector('.calc-out'); if(!out) return;
    function add(){
      var act=out.querySelector('.calc-actions'); if(!act||act.querySelector('.calc-agent')) return;
      var a=document.createElement('a'); a.className='btn-primary sans calc-agent'; a.href='#quote'; a.textContent='Have an agent check this';
      if(f.getAttribute('data-calc')==='retire'){
        a.textContent='Prefer a call back? Have an agent check this';
        var w=document.createElement('a'); w.className='btn-primary sans calc-agent-wealth'; w.href=WEALTH; w.target='_blank'; w.rel='noopener'; w.setAttribute('data-hb-wealth','calculator result'); w.textContent='Book an annuity appointment';
        var wn=document.createElement('p'); wn.className='hb-calc-note calc-wealth-note'; wn.textContent='Pick a time that works. No account needed. In the form, write your topic (annuities) and your state.';
        act.insertBefore(a,act.firstChild); act.insertBefore(wn,act.firstChild); act.insertBefore(w,act.firstChild);
        return;
      }
      var s=document.createElement('a'); s.className='calc-sec calc-agent-book'; s.href=BOOK; s.target='_blank'; s.rel='noopener'; s.textContent='Or schedule a time';
      act.insertBefore(s,act.firstChild); act.insertBefore(a,act.firstChild);
    }
    add(); new MutationObserver(function(){ f._hbOut=Date.now(); add(); }).observe(out,{childList:true});
    function touched(){ f._hbIn=Date.now(); }
    f.addEventListener('input',touched); f.addEventListener('change',touched);
    /* "Start over" clears the calculator, so numbers already attached to the quote form are dropped too */
    f.addEventListener('click',function(e){
      var t=e.target; if(!t||!t.classList||!t.classList.contains('calc-reset')) return;
      var q=quote(); if(!q||q._hbCalc!==f) return;
      var h=q.querySelector('input[name="Calculator numbers"]'); if(h&&h.parentNode){ h.parentNode.removeChild(h); } q._hbCalc=null;
      var n=q.querySelector('.hb-calc-note'); if(n&&n.parentNode){ n.parentNode.removeChild(n); }
    });
    out.addEventListener('click',function(e){
      var t=e.target&&e.target.closest&&e.target.closest('.calc-agent'); if(!t) return;
      var q=quote(); if(!q) return;
      e.preventDefault();
      var h=hidden(q); h.value=summary(f); h.setAttribute('data-calc-form','1'); q._hbCalc=f;
      var n=q.querySelector('.hb-calc-note');
      if(!n){ n=document.createElement('p'); n.className='hb-calc-note sans'; var c=q.querySelector('.consent'); if(c){ c.parentNode.insertBefore(n,c); } else { q.appendChild(n); } }
      n.innerHTML='Your calculator numbers will be sent with this request so the agent can check them. <button type="button" class="hb-calc-drop">Leave them out</button>';
      var sec=document.getElementById('quote'); if(sec&&sec.scrollIntoView){ sec.scrollIntoView({behavior:'smooth',block:'start'}); }
      var nm=q.querySelector('input[name="Name"]'); if(nm){ try{ nm.focus({preventScroll:true}); }catch(x){ nm.focus(); } }
      try{ if(typeof window.gtag==='function'){ window.gtag('event','calc_agent_click',{calculator:f.getAttribute('data-calc')||''}); } }catch(x){}
    });
  }
  document.addEventListener('click',function(e){
    var t=e.target; if(!t||!t.classList||!t.classList.contains('hb-calc-drop')) return;
    var q=t.closest('form'); if(!q) return;
    var h=q.querySelector('input[name="Calculator numbers"]'); if(h&&h.parentNode){ h.parentNode.removeChild(h); } q._hbCalc=null;
    var n=q.querySelector('.hb-calc-note'); if(n){ n.textContent='Your calculator numbers will not be sent.'; }
  });
  /* keep the numbers current if the visitor changed them after clicking (runs before chat.js reads the form) */
  document.addEventListener('submit',function(e){ var q=e.target; if(q&&q._hbCalc){ var h=q.querySelector('input[name="Calculator numbers"]'); if(h){ h.value=summary(q._hbCalc); } } },true);
  document.querySelectorAll('form[data-calc]').forEach(attach);
})();
