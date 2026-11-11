#!/usr/bin/env python3
"""Build a portable, offline talk from its editable Quarto/Markdown source.

No Quarto or web service is needed: Pandoc supplies slide markup/native
MathML, and Chromium prints the same slides. Speaker notes stay in the HTML
and an exported Markdown transcript; the PDF contains slides only.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import mimetypes
from pathlib import Path
import re
import shutil
import subprocess
import sys

import yaml
from lxml import html as LH

ROOT = Path(__file__).resolve().parents[1]

NAV = r"""
(() => {
 const slides = [...document.querySelectorAll('.slides > section')];
 const notes = document.getElementById('notes-panel');
 const status = document.getElementById('position-label');
 let index = Math.max(0, Number(location.hash.slice(1) || 1)-1);
 let start = Date.now();
 function fit(){document.documentElement.style.setProperty('--scale',Math.min(innerWidth/1280,innerHeight/720));}
 function show(n){
  index = Math.max(0,Math.min(slides.length-1,n));
  slides.forEach((s,k)=>s.classList.toggle('active',k===index));
  history.replaceState(null,'','#'+(index+1));
  const content=slides[index].querySelector('aside.notes');
  notes.innerHTML='<div class="note-index">Speaker notes · slide '+(index+1)+' / '+slides.length+'</div><div class="elapsed"></div><h3>'+slides[index].querySelector('h1,h2').textContent+'</h3>'+(content?content.innerHTML:'<p>No speaker notes.</p>')+'<div class="help">N or S: close notes · R: restart timer · O: overview · F: fullscreen · arrows/space: advance</div>';
  status.textContent=(index+1)+' / '+slides.length+' · N notes · O overview · F fullscreen';
  window.__slideIndex=index;
 }
 function overview(){document.body.classList.toggle('overview');}
 document.getElementById('prev').onclick=()=>show(index-1);
 document.getElementById('next').onclick=()=>show(index+1);
 document.getElementById('toggle-notes').onclick=()=>notes.classList.toggle('open');
 document.addEventListener('keydown',e=>{
  if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();show(index+1);}
  else if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(index-1);}
  else if(e.key==='Home')show(0);
  else if(e.key==='End')show(slides.length-1);
  else if(['n','N','s','S'].includes(e.key))notes.classList.toggle('open');
  else if(['o','O','Escape'].includes(e.key))overview();
  else if(['f','F'].includes(e.key)){if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen().catch(()=>{});}
  else if(['r','R'].includes(e.key))start=Date.now();
 });
 slides.forEach((s,k)=>s.addEventListener('click',()=>{if(document.body.classList.contains('overview')){overview();show(k);}}));
 addEventListener('resize',fit);
 setInterval(()=>{const t=Math.floor((Date.now()-start)/1000),el=notes.querySelector('.elapsed');if(el)el.textContent='Elapsed '+Math.floor(t/60)+':'+String(t%60).padStart(2,'0');},1000);
 window.goToSlide=show;window.__slides=slides;
 fit();show(index);
})();
"""


def normalize_color_commands(source: str) -> str:
    """Retain math contents when the source uses unsupported color wrappers."""
    pattern = re.compile(r"\\textcolor\{[^{}]*\}\{")
    while (m := pattern.search(source)):
        depth, pos = 1, m.end()
        while pos < len(source) and depth:
            if source[pos] == "{" and (pos == 0 or source[pos-1] != "\\"):
                depth += 1
            elif source[pos] == "}" and (pos == 0 or source[pos-1] != "\\"):
                depth -= 1
            pos += 1
        if depth:
            raise ValueError("Unclosed \\textcolor command")
        source = source[:m.start()] + source[m.end():pos-1] + source[pos:]
    return source


def metadata(source: str) -> dict:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", source, re.S)
    return yaml.safe_load(match.group(1)) if match else {}


def embed_images(fragment: str, base: Path) -> str:
    def replace(match: re.Match) -> str:
        target = html.unescape(match.group(2))
        if target.startswith(('data:', 'https:', 'http:')):
            if not target.startswith('data:'):
                raise ValueError(f"Remote image prevents offline build: {target}")
            return f'{match.group(1)}="{target}"'
        file = (base/target).resolve()
        if not file.is_file():
            raise FileNotFoundError(file)
        mime = mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
        data = base64.b64encode(file.read_bytes()).decode()
        return f'src="data:{mime};base64,{data}"'
    return re.sub(r'\b(data-src|src)="([^"]+)"', replace, fragment)


def title_slide(meta: dict) -> str:
    title=html.escape(str(meta.get('title', 'Research talk')))
    subtitle=html.escape(str(meta.get('subtitle', '')))
    author=meta.get('author', '')
    if isinstance(author,list):
        author=' · '.join(str(x.get('name',x)) if isinstance(x,dict) else str(x) for x in author)
    affiliation=html.escape(str(meta.get('affiliation','Department of Biostatistics · University of Michigan')))
    eyebrow=html.escape(str(meta.get('talk-label','RESEARCH TALK · 30–40 MINUTES')))
    return f'<section id="title-slide" class="slide title-slide"><div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p class="subtitle">{subtitle}</p><p class="author">{html.escape(str(author))}</p><p class="affiliation">{affiliation}</p><aside class="notes"><p>0:30. Introduce the scientific question: how can we assess the downstream impact of an intervention that learns to personalize its delivery? The talk follows one motivating study from the trial design to the causal target and its evaluation.</p></aside></section>'


def build(source_path: Path, output_dir: Path) -> tuple[Path,dict]:
    source=source_path.read_text()
    meta=metadata(source)
    p=subprocess.run(['pandoc','-f','markdown','-t','revealjs','--slide-level=2','--mathml'],input=normalize_color_commands(source),text=True,capture_output=True,check=True)
    if 'Could not convert TeX math' in p.stderr:
        raise RuntimeError('Math conversion failed:\n'+p.stderr)
    if p.stderr.strip():
        print(p.stderr.strip(),file=sys.stderr)
    fragment=title_slide(meta)+p.stdout
    fragment=embed_images(fragment,source_path.parent)
    container=LH.fragment_fromstring(fragment,create_parent='div')
    sections=container.xpath('./section')
    if any(s.xpath('./section') for s in sections):
        raise ValueError('Nested slides found; use one ## heading per slide.')
    core=[s for s in sections if 'backup' not in s.get('class','').split()]
    footer=html.escape(str(meta.get('footer','Personalized JITAIs · Downstream impact')))
    notes_lines=['# Speaker notes\n',f"Source: `{source_path.name}`\n"]
    for i,sec in enumerate(sections,1):
        heading=sec.xpath('.//h1|.//h2')
        label=' '.join(heading[0].text_content().split()) if heading else f'Slide {i}'
        is_backup='backup' in sec.get('class','').split()
        number=f'Backup {i-len(core)}' if is_backup else str(i)
        f=LH.fragment_fromstring(f'<div class="slide-footer"><span>{footer}</span><span>{number}</span></div>')
        sec.append(f)
        note=sec.xpath('.//aside[contains(@class,"notes")]')
        notes_lines += [f'\n## {i}. {label}\n',note[0].text_content().strip()+'\n' if note else 'No speaker notes.\n']
    fragment='\n'.join(LH.tostring(s,encoding='unicode',method='html') for s in sections)
    css=(ROOT/'theme/michigan-talk.css').read_text()
    title=html.escape(str(meta.get('title','Research talk')))
    doc=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="Offline research presentation with native MathML and speaker notes"><title>{title}</title><style>{css}</style></head><body><main class="stage"><div class="slides">{fragment}</div></main><div class="controls"><button id="prev" aria-label="Previous slide">←</button><button id="toggle-notes">Notes</button><button id="next" aria-label="Next slide">→</button></div><div class="position-label" id="position-label"></div><aside class="notes-panel" id="notes-panel"></aside><script>{NAV}</script></body></html>'
    output_dir.mkdir(parents=True,exist_ok=True)
    target=output_dir/(source_path.stem+'.html')
    target.write_text(doc)
    (output_dir/(source_path.stem+'-speaker-notes.md')).write_text('\n'.join(notes_lines))
    info={'slides':len(sections),'core_slides':len(core),'backup_slides':len(sections)-len(core),'math_blocks':len(container.xpath('.//math[@display="block"]')),'math_inline':len(container.xpath('.//math[@display="inline"]')),'source':str(source_path),'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'html':str(target)}
    return target,info


def render(html_path: Path, info: dict, screenshots: bool) -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        launch_options={'args':['--no-sandbox','--disable-dev-shm-usage']}
        chromium_path=shutil.which('chromium') or shutil.which('chromium-browser')
        if chromium_path:
            launch_options['executable_path']=chromium_path
        browser=p.chromium.launch(**launch_options)
        page=browser.new_page(viewport={'width':1280,'height':720},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        # The file is self-contained; injecting its contents also works on
        # managed browsers whose URL policy disables file:// navigation.
        page.set_content(html_path.read_text(),wait_until='networkidle')
        page.evaluate('document.fonts.ready')
        page.evaluate('goToSlide(0)')
        page.keyboard.press('ArrowRight')
        assert page.evaluate('window.__slideIndex') == 1
        page.keyboard.press('n')
        assert page.locator('#notes-panel').evaluate("e=>e.classList.contains('open')")
        page.keyboard.press('n')
        page.keyboard.press('o')
        assert page.evaluate("document.body.classList.contains('overview')")
        page.keyboard.press('o')
        page.evaluate('goToSlide(0)')
        page.keyboard.press('f')
        page.wait_for_function('document.fullscreenElement!==null')
        page.keyboard.press('f')
        page.wait_for_function('document.fullscreenElement===null')
        info['navigation_verified']=True
        info['images_verified']=page.evaluate("[...document.querySelectorAll('.slides img')].every(i=>i.complete&&i.naturalWidth>0)")
        if not info['images_verified']:
            raise RuntimeError('A slide image did not load')
        overflow=page.evaluate('''() => [...document.querySelectorAll('.slides > section')].map((s,i)=>{
            s.style.display='flex';
            const bounds=s.getBoundingClientRect();
            const footer=s.querySelector('.slide-footer').getBoundingClientRect();
            const imageSlide=s.classList.contains('image-slide');
            const children=[...s.children].filter(x=>!x.matches('aside.notes,.slide-footer')&&getComputedStyle(x).display!=='none');
            const bad=children.filter(x=>{
                const r=x.getBoundingClientRect();
                if(imageSlide)return r.top<bounds.top-.5||r.bottom>bounds.bottom+.5||r.right>bounds.right+.5||r.left<bounds.left-.5;
                return r.bottom>footer.top-5||r.right>bounds.right-35||r.left<bounds.left;
            });
            const out={slide:i+1,title:s.querySelector('h1,h2').textContent,scrollWidth:s.scrollWidth,scrollHeight:s.scrollHeight,
                overflow:bad.map(x=>({tag:x.tagName,cls:x.className,bottom:Math.round(x.getBoundingClientRect().bottom),footer:Math.round(imageSlide?bounds.bottom:footer.top)}))};
            s.style.display='';
            return out;
        })''')
        # Title-slide circles intentionally extend beyond their clipped canvas.
        info['overflow']=[x for x in overflow if x['overflow'] or (x['slide']!=1 and (x['scrollWidth']>1280 or x['scrollHeight']>720))]
        info['browser_errors']=errors
        # The canonical PDF includes the appendix; retain the full-deck alias.
        page.emulate_media(media='print')
        page.evaluate("document.body.classList.remove('core-only')")
        pdf=html_path.with_suffix('.pdf')
        page.pdf(path=str(pdf),print_background=True,prefer_css_page_size=True)
        info['pdf']=str(pdf)
        combined=html_path.with_name(html_path.stem+'-with-backup.pdf')
        shutil.copyfile(pdf,combined)
        info['combined_pdf']=str(combined)
        main_only=html_path.with_name(html_path.stem+'-main-only.pdf')
        page.evaluate("document.body.classList.add('core-only')")
        try:
            page.pdf(path=str(main_only),print_background=True,prefer_css_page_size=True)
        finally:
            page.evaluate("document.body.classList.remove('core-only')")
        info['main_only_pdf']=str(main_only)
        if screenshots:
            page.emulate_media(media='screen')
            page.add_style_tag(content='.controls,.position-label{visibility:hidden}')
            shot_dir=html_path.parent/(html_path.stem+'-slides')
            shot_dir.mkdir(exist_ok=True)
            for i in range(info['slides']):
                page.evaluate('(n)=>goToSlide(n)',i)
                page.screenshot(path=str(shot_dir/f'{i+1:02}.png'))
            info['screenshots']=str(shot_dir)
            from PIL import Image, ImageDraw
            columns=4
            thumb_w,thumb_h=384,216
            label_h=25
            rows=(info['slides']+columns-1)//columns
            contact=Image.new('RGB',(columns*thumb_w,rows*(thumb_h+label_h)), '#dce3e9')
            draw=ImageDraw.Draw(contact)
            for i in range(info['slides']):
                thumb=Image.open(shot_dir/f'{i+1:02}.png').convert('RGB').resize((thumb_w,thumb_h))
                x,y=(i%columns)*thumb_w,(i//columns)*(thumb_h+label_h)
                contact.paste(thumb,(x,y))
                draw.text((x+8,y+thumb_h+5),f'Slide {i+1}',fill='#00274c')
            contact_path=html_path.with_name(html_path.stem+'-contact-sheet.png')
            contact.save(contact_path)
            info['contact_sheet']=str(contact_path)
        browser.close()
    html_path.with_name(html_path.stem+'-build-report.json').write_text(json.dumps(info,indent=2))


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',nargs='?',type=Path,default=ROOT/'jitai-policy-gradients.qmd')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'_output')
    parser.add_argument('--html-only',action='store_true')
    parser.add_argument('--screenshots',action='store_true')
    args=parser.parse_args()
    path,info=build(args.source.resolve(),args.output_dir.resolve())
    if not args.html_only:
        render(path,info,args.screenshots)
    print(json.dumps(info,indent=2))


if __name__=='__main__':
    main()
