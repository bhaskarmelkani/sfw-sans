#!/usr/bin/env python3
"""Write demo/index.html, a page for trying the font, next to a copy of the web font."""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, ROOT

DEMO = os.path.join(ROOT, "demo")

SAMPLE = """Fuck, the fries were cold again. Damn good burger though.
You fucking thieves, give me my money back!
La pizza estaba de puta madre, pero el reparto fue una mierda.
Hijo de puta, me has cobrado dos veces. Joder, qué tarde.

Spelled to dodge a filter: f*ck, sh1t, fuuuuck, mierdaaaa, a$$hole, f u c k
Should stay readable: shiitake, pollo, cono de helado, Scunthorpe, class, spotted dick"""

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sans Tacos</title>
<meta name="claude:search" content="Sans Tacos is a font that hides swear words in English and Spanish while the text is drawn. Type in the box and switch between mask, highlight, mild shown, symbols and off. A plain light or dark page with an editable text box, sample reviews and the CSS needed to use the font. Also called a profanity filter font or a model in a font.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700&family=DM+Sans:opsz,wght@9..40,400;9..40,600&display=swap" rel="stylesheet">
<style>
/* one column, redaction-bar black on cool paper; amber = mild, red = strong */
:root{--paper:#F1F4F6;--card:#FFFFFF;--ink:#14171A;--muted:#5A646E;--line:#D3DAE0;--mild:#B97F00;--strong:#C92626;
  --display:"Bricolage Grotesque","DM Sans",system-ui,sans-serif;--body:"DM Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--paper:#101316;--card:#181C21;--ink:#EEF1F4;--muted:#98A3AE;--line:#2B323A;--mild:#FFC83D;--strong:#FF6B6B}}
:root[data-theme="dark"]{color-scheme:dark;--paper:#101316;--card:#181C21;--ink:#EEF1F4;--muted:#98A3AE;--line:#2B323A;--mild:#FFC83D;--strong:#FF6B6B}
@font-face{font-family:"Sans Tacos";src:url("SansTacos-Regular.woff2") format("woff2");font-display:block}
@font-palette-values --tacos-dark{font-family:"Sans Tacos";base-palette:1}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:400 1rem/1.55 var(--body)}
main{max-width:44rem;margin:0 auto;padding:1.5rem 1rem 3rem;display:flex;flex-direction:column;gap:2rem}
h1,h2{font-family:var(--display);text-wrap:balance;margin:0}
h2{font-size:1.25rem}
p{margin:0}
.tacos{font-family:"Sans Tacos",var(--body)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .tacos{font-palette:--tacos-dark}}
:root[data-theme="dark"] .tacos{font-palette:--tacos-dark}
[data-mode="mask"] .tacos{font-feature-settings:"calt" 1}
[data-mode="highlight"] .tacos{font-feature-settings:"calt" 1,"ss01" 1}
[data-mode="lenient"] .tacos{font-feature-settings:"calt" 1,"ss02" 1}
[data-mode="symbols"] .tacos{font-feature-settings:"calt" 1,"ss03" 1}
[data-mode="off"] .tacos{font-feature-settings:"calt" 0}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
</head>
<body data-mode="mask">
<main>

<style>
header{display:flex;flex-direction:column;gap:.5rem}
h1{font-size:clamp(2.25rem,9vw,3.25rem);line-height:1}
h1 span{background:var(--ink);color:var(--ink);border-radius:.12em;padding:0 .08em;margin-left:.12em}
.lede{color:var(--muted);max-width:36rem}
</style>
<header>
  <h1>Sans Tacos<span aria-hidden="true">xxxx</span></h1>
  <p class="lede">A font that hides swear words in English and Spanish. It works while the letters are drawn, so the page runs no filter and nothing leaves your device. In Spain, <em>tacos</em> are swear words.</p>
</header>

<style>
.try{display:flex;flex-direction:column;gap:.75rem}
.modes{display:flex;flex-wrap:wrap;gap:.5rem;border:0;padding:0;margin:0}
.modes legend{padding:0;margin-bottom:.4rem;color:var(--muted);font-size:.875rem}
.modes label{cursor:pointer}
.modes input{position:absolute;opacity:0}
.modes span{display:block;padding:.45rem .8rem;border:1.5px solid var(--line);border-radius:999px;background:var(--card);font-weight:600;font-size:.9375rem}
.modes input:checked+span{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.modes input:focus-visible+span{outline:3px solid var(--mild);outline-offset:2px}
#tryit{width:100%;min-height:21rem;padding:1rem;border:1.5px solid var(--line);border-radius:.75rem;background:var(--card);color:var(--ink);font-size:1.125rem;line-height:1.6;resize:vertical}
#tryit:focus-visible{outline:3px solid var(--mild);outline-offset:2px}
.hint{color:var(--muted);font-size:.875rem}
.key{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;font-size:.875rem;color:var(--muted)}
.key b{font-weight:600;border-bottom:3px solid var(--mild);color:var(--ink)}
.key b.s{border-color:var(--strong)}
.rawrow{display:flex;align-items:center;gap:.5rem;font-size:.9375rem}
#raw{display:none;margin:0;padding:1rem;border:1.5px dashed var(--line);border-radius:.75rem;white-space:pre-wrap;overflow-wrap:anywhere;font:400 1rem/1.6 var(--body);color:var(--muted)}
#raw.on{display:block}
</style>
<section class="try" aria-labelledby="try-h">
  <h2 id="try-h">Try it</h2>
  <fieldset class="modes">
    <legend>How flagged words are drawn</legend>
    <label><input type="radio" name="mode" id="mode-mask" value="mask" checked><span>Mask</span></label>
    <label><input type="radio" name="mode" id="mode-highlight" value="highlight"><span>Highlight</span></label>
    <label><input type="radio" name="mode" id="mode-lenient" value="lenient"><span>Mild shown</span></label>
    <label><input type="radio" name="mode" id="mode-symbols" value="symbols"><span>Symbols</span></label>
    <label><input type="radio" name="mode" id="mode-off" value="off"><span>Off</span></label>
  </fieldset>
  <textarea id="tryit" class="tacos" spellcheck="false" autocapitalize="off" autocomplete="off" aria-label="Text to check">__SAMPLE__</textarea>
  <p class="hint">Sample text. Edit it or paste your own. Each line is read by itself.</p>
  <p class="key"><span>In Highlight: <b>mild</b> is casual or about a thing,</span><span><b class="s">strong</b> is aimed at a person.</span></p>
  <label class="rawrow"><input type="checkbox" id="showraw"> Show the text as stored</label>
  <pre id="raw" aria-live="polite"></pre>
</section>

<style>
.reviews{display:flex;flex-direction:column;gap:.75rem}
.reviews ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:.75rem}
.reviews li{background:var(--card);border:1.5px solid var(--line);border-radius:.75rem;padding:.9rem 1rem;display:flex;flex-direction:column;gap:.25rem}
.stars{font-size:.875rem;color:var(--mild);letter-spacing:.1em}
.who{font-size:.8125rem;color:var(--muted)}
.reviews .tacos{font-size:1.0625rem}
</style>
<section class="reviews" aria-labelledby="rev-h">
  <h2 id="rev-h">On customer reviews</h2>
  <p class="hint">Made-up reviews. They follow the mode you picked above.</p>
  <ul>
    <li><span class="stars" aria-label="5 of 5">★★★★★</span><span class="tacos">De puta madre. Llegó en quince minutos y todo caliente.</span><span class="who">Spanish, positive slang</span></li>
    <li><span class="stars" aria-label="1 of 5">★☆☆☆☆</span><span class="tacos">The fucking order was wrong again. Shit service, cold fries.</span><span class="who">English, angry about a thing</span></li>
    <li><span class="stars" aria-label="1 of 5">★☆☆☆☆</span><span class="tacos">Sois unos cabrones, me habéis cobrado dos veces. Que os jodan.</span><span class="who">Spanish, aimed at people</span></li>
    <li><span class="stars" aria-label="4 of 5">★★★★☆</span><span class="tacos">Pollo asado, huevos rotos y un cono de helado. Shiitake ramen was great.</span><span class="who">Food words that a naive list would hit</span></li>
  </ul>
</section>

<style>
.use{display:flex;flex-direction:column;gap:.75rem}
pre.code{margin:0;padding:1rem;background:var(--card);border:1.5px solid var(--line);border-radius:.75rem;overflow-x:auto;font:400 .875rem/1.6 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
</style>
<section class="use" aria-labelledby="use-h">
  <h2 id="use-h">Use it on a page</h2>
<pre class="code"><code>@font-face {
  font-family: "Sans Tacos";
  src: url("SansTacos-Regular.woff2") format("woff2");
}
.reviews { font-family: "Sans Tacos", sans-serif; }

/* optional modes */
.highlight { font-feature-settings: "ss01"; }  /* underline, do not hide */
.lenient   { font-feature-settings: "ss02"; }  /* hide only the strong tier */
.symbols   { font-feature-settings: "ss03"; }  /* #@$%! */
.off       { font-feature-settings: "calt" 0; }</code></pre>
</section>

<style>
.limits{display:flex;flex-direction:column;gap:.75rem}
.limits ul{margin:0;padding-left:1.1rem;display:flex;flex-direction:column;gap:.4rem;max-width:38rem}
.facts{color:var(--muted);font-size:.875rem;font-variant-numeric:tabular-nums}
</style>
<section class="limits" aria-labelledby="lim-h">
  <h2 id="lim-h">Limits</h2>
  <ul>
    <li>It only changes what is drawn. Copy, search and screen readers still get the original words, so this is a display layer and not moderation.</li>
    <li>It reads one line at a time. A phrase that wraps across two lines can lose its context.</li>
    <li>The word list is short and it guesses the tier from one word on each side. It will miss things and get some tiers wrong.</li>
    <li>Checked with the text engine used by Chrome, Firefox and Android. Safari and iPhone use a different one and have not been checked.</li>
  </ul>
  <p class="facts">Version __VERSION__ · __FORMS__ word forms · __RULES__ substitution rules · __KB__ KB web font · built on DM Sans (SIL Open Font License)</p>
</section>

</main>
<script>
(function () {
  var body = document.body, box = document.getElementById('tryit'), raw = document.getElementById('raw'), show = document.getElementById('showraw');
  function mirror() { raw.textContent = box.value; }
  document.querySelectorAll('input[name="mode"]').forEach(function (r) {
    r.addEventListener('change', function () { if (r.checked) body.setAttribute('data-mode', r.value); });
    if (r.checked) body.setAttribute('data-mode', r.value);
  });
  box.addEventListener('input', mirror);
  show.addEventListener('change', function () { raw.classList.toggle('on', show.checked); mirror(); });
  mirror();
})();
</script>
<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>
</body>
</html>
"""


def main():
    info = json.load(open(os.path.join(BUILD, "build_info.json")))
    os.makedirs(DEMO, exist_ok=True)
    shutil.copy(os.path.join(BUILD, "SansTacos-Regular.woff2"), os.path.join(DEMO, "SansTacos-Regular.woff2"))
    html = (PAGE.replace("__SAMPLE__", SAMPLE)
            .replace("__VERSION__", "0.1")
            .replace("__FORMS__", f"{info['forms']:,}")
            .replace("__RULES__", f"{info['rules_total']:,}")
            .replace("__KB__", str(round(info["woff2_bytes"] / 1000))))
    with open(os.path.join(DEMO, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    print("wrote", os.path.join(DEMO, "index.html"))


if __name__ == "__main__":
    main()
