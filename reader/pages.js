'use strict';

// Let the browser lay out the original paragraphs (including punctuation,
// search marks and explicit section breaks) in viewport-sized columns.
// Persist text offsets instead of screen-dependent page numbers.
class ChapterPages {
  constructor(stage, flow, callbacks) {
    this.stage = stage;
    this.flow = flow;
    this.callbacks = callbacks;
    this.motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    this.index = 0;
    this.pars = [];
    this.starts = [];
    this.saved = null;
    this.gesture = null;
    this.blockClick = false;
    this.applyGestures();
    let raf = 0;
    const check = () => {
      if (!this.active || raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        if (this.active && this.viewport !== this.measure()) callbacks.onResize();
      });
    };
    if (window.ResizeObserver) {
      this.observer = new ResizeObserver(check);
      this.observer.observe(stage);
    }
    window.addEventListener('resize',check);
    window.visualViewport?.addEventListener('resize',check);
    document.fonts?.addEventListener('loadingdone',() => {
      if (this.active) callbacks.onResize();
    });
  }
  get active() { return document.body.classList.contains('paged'); }
  get count() { return this.starts.length; }
  get last() { return this.index === this.count-1; }
  measure() {
    return [this.stage.clientWidth,this.stage.clientHeight,document.querySelector('.leafHead').offsetWidth].join('/');
  }
  reset() {
    this.gesture = null;
    this.saved = null;
    this.index = 0;
    this.pars = [];
    this.starts = [];
    this.viewport = null;
    this.flow.classList.remove('turn');
    this.flow.style.removeProperty('transform');
    this.flow.style.removeProperty('--page-width');
    this.flow.style.removeProperty('--page-gap');
  }
  // Build a range for a UTF-16 offset without splitting the DOM. A matched
  // term may have added any number of <mark> elements to the paragraph.
  charRange(p, offset) {
    const walker = document.createTreeWalker(p,NodeFilter.SHOW_TEXT);
    const r = document.createRange();
    let node;
    while ((node = walker.nextNode())) {
      if (offset < node.length) {
        r.setStart(node,Math.max(0,offset));
        r.setEnd(node,Math.min(offset+1,node.length));
        if (r.getClientRects().length) return r;
        break;
      }
      offset -= node.length;
    }
    return null;
  }
  col(rect,left) {
    return Math.max(0,Math.floor((rect.left+Math.min(4,rect.width/2)-left+.25)/this.stride));
  }
  pageOf(p,ch=0) {
    const node = this.pars[p];
    if (!node) return 0;
    const r = ch>0 && this.charRange(node,Math.min(ch,node.textContent.length-1));
    const rect = (r || node).getClientRects()[0];
    if (!rect) return 0;
    return this.col(rect,this.flow.getBoundingClientRect().left);
  }
  // Only paragraphs actually crossing a page boundary need this search.
  firstOffset(node, test) {
    let lo=0, hi=Math.max(0,node.textContent.length-1);
    while (lo<hi) {
      const mid=(lo+hi)>>1;
      const rect=this.charRange(node,mid)?.getClientRects()[0];
      if (!rect || test(rect)) hi=mid;
      else lo=mid+1;
    }
    return lo;
  }
  offsetAtLine(node, y) {
    if (!node || node.tagName!=='P') return 0;
    return this.firstOffset(node, r => r.bottom>=y);
  }
  layout(pars) {
    this.reset();
    this.pars = pars;
    this.stride = Math.max(1,this.stage.clientWidth);
    // Rounding once avoids a fractional pixel of drift per page on long chapters.
    const width = Math.min(this.stride,document.querySelector('.leafHead').offsetWidth);
    this.flow.style.setProperty('--page-width',width+'px');
    this.flow.style.setProperty('--page-gap',(this.stride-width)+'px');
    this.viewport = this.measure();
    this.stage.scrollLeft = 0;
    const left=this.flow.getBoundingClientRect().left;
    let max=0;
    pars.forEach((node,p)=>{
      let first=true;
      for (const rect of node.getClientRects()) {
        if (!rect.height || !rect.width) continue;
        const page=this.col(rect,left);
        max=Math.max(max,page);
        if (node.tagName==='P' && !this.starts[page]) {
          const ch=first?0:this.firstOffset(node,r=>this.col(r,left)>=page);
          this.starts[page]={p,ch};
        }
        first=false;
      }
    });
    // Title-only pages and an isolated separator are possible at extreme text zoom.
    for (let i=max; i>=0; i--) {
      if (!this.starts[i]) this.starts[i]=this.starts[i+1]||{p:Math.max(0,pars.length-1),ch:0};
    }
  }
  paint(dx=0,animate=false) {
    this.flow.classList.toggle('turn',animate && !this.motion.matches);
    this.flow.style.transform='translate3d('+(-this.index*this.stride+dx)+'px,0,0)';
    // Older engines implement overflow:clip as hidden. Focus or selection
    // should never displace the viewport in addition to our page transform.
    if (this.stage.scrollLeft) this.stage.scrollLeft=0;
  }
  jump(index, animate=false) {
    this.index=Math.max(0,Math.min(index,this.count-1));
    this.saved=null;
    this.paint(0,animate);
  }
  restore(p,ch,atStart=false,atEnd=false) {
    const i=atEnd?this.count-1:atStart?0:this.pageOf(p,ch);
    this.jump(i);
    if (!atStart && !atEnd) this.saved={p,ch};
  }
  // Hold the exact anchor through font, orientation and layout changes.
  // Advance to the next page's first readable character on an actual page turn.
  anchor() { return this.saved||this.starts[this.index]||{p:0,ch:0}; }
  applyGestures() {
    const target=this.stage.parentElement;
    const controls='button,a,input,dialog,#deck,[data-tab]';
    const selected=()=>Boolean(window.getSelection()?.toString());
    const valid=e=>this.active&&!document.querySelector('dialog[open]')&&
      !e.target.closest(controls) && (window.visualViewport?.scale||1)<=1.01;
    const tap=clientX=>{
      const x=clientX/this.stride;
      if (x<.32 || x>.68) this.callbacks.onTurn(x<.32?-1:1);
      else this.callbacks.onMenu();
    };
    target.addEventListener('pointerdown',e=>{
      if (!valid(e) || !e.isPrimary || e.button!==0) {
        if (this.gesture) this.paint(0,true);
        this.gesture=null;
        return;
      }
      this.blockClick=false;
      this.gesture={id:e.pointerId,x:e.clientX,y:e.clientY,t:performance.now(),axis:null,selected:selected()};
    },{passive:true});
    target.addEventListener('pointermove',e=>{
      const g=this.gesture;
      if (!g||e.pointerId!==g.id) return;
      const dx=e.clientX-g.x,dy=e.clientY-g.y;
      if (!g.axis && Math.max(Math.abs(dx),Math.abs(dy))>9) {
        g.axis=Math.abs(dx)>1.2*Math.abs(dy)?'x':'y';
        this.blockClick=true;
      }
      if (g.axis!=='x'||e.pointerType==='mouse'||selected()||g.selected) return;
      const beyond=dx>0?this.index===0:this.last;
      if(!this.motion.matches)this.paint(beyond?dx*.22:dx);
    },{passive:true});
    target.addEventListener('pointerup',e=>{
      const g=this.gesture;
      this.gesture=null;
      if (!g||g.id!==e.pointerId||!this.active) return;
      const dx=e.clientX-g.x,dy=e.clientY-g.y,dt=performance.now()-g.t;
      const far=Math.abs(dx)>Math.min(68,this.stride*.14);
      const fast=Math.abs(dx)>24 && Math.abs(dx)/Math.max(1,dt)>.32;
      if (g.selected||selected()||!valid(e)||Math.abs(dx)>9||Math.abs(dy)>9||dt>430)this.blockClick=true;
      if (!g.selected && !selected() && valid(e) && g.axis!=='y' && Math.abs(dx)>1.2*Math.abs(dy) && (far||fast)) {
        this.callbacks.onTurn(dx<0?1:-1);
      } else if (g.axis==='x') this.paint(0,true);
      else if (e.pointerType!=='mouse' && !this.blockClick) {
        // A quick tap as a swipe ends may not get a synthetic click.
        // Handle it here and consume any later compatibility click.
        this.blockClick=true;
        tap(e.clientX);
      }
    },{passive:true});
    target.addEventListener('pointercancel',()=>{
      if (!this.gesture) return;
      this.gesture=null;
      this.blockClick=true;
      this.paint(0,true);
    },{passive:true});
    target.addEventListener('click',e=>{
      if (this.blockClick||selected()||!valid(e)||!e.detail) return;
      tap(e.clientX);
    });
  }
}
