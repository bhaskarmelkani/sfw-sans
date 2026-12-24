#!/usr/bin/env python3
"""Write demo/index.html, the page for trying and sharing the font, next to copies of the web fonts.

demo/ is a complete static site: deploy that folder as it is (vercel.json at the repo root
points Vercel at it). The numbers on the page come from build/build_info.json and the two
reports, so run this after evaluate.py.
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, FAMILY_NAME, FILE_STEM, ROOT, VERSION

DEMO = os.path.join(ROOT, "demo")
REPO_URL = "https://github.com/bhaskarmelkani/sans-tacos"

# Version 0.1 measured on the same sentences, before the rewrite (kept for the comparison table).
BEFORE = {"holdout_recall": 52, "holdout_precision": 88, "dev_recall": 56, "dev_precision": 92, "woff2_kb": 102}

SAMPLES = {
    "en": "Forty minutes late and the fries were fucking cold. Damn good burger though. "
          "The driver was a total asshole about it and support is bullshit. Give me my money back, you fucking thieves.",
    "es": "La pizza estaba de puta madre, pero el reparto fue una mierda. Una hora esperando, joder. "
          "El hijo de puta del repartidor me ha cobrado dos veces y encima no contesta. No mames, qué pinche servicio.",
    "dodge": "f*ck  sh1t  fuuuuuck  a$$hole  f u c k  b!tch  mierdaaaa  p*ta  ｆｕｃｋ  𝓯𝓾𝓬𝓴  "
             "absofuckinglutely  c_a_b_r_o_n  kbron  5hit  gilipoyas  hijoeputa",
    "clean": "Scunthorpe, a cocktail, class, assess. Shiitake mushrooms. Harshit Dikshit. Dick Van Dyke. Spotted dick. "
             "Moby Dick. The cock crows at dawn. Dos huevos fritos. Una concha de vieira. El pinche de cocina. "
             "Mi perra Luna. Un forro polar. El pedido llegó retrasado. Gracias, Kike.",
}

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__NAME__: a font that stars out swearing</title>
<meta name="description" content="A typeface that hides swear words in English and Spanish while the text is drawn. No JavaScript, no server. Type in the page to try it.">
<meta property="og:title" content="__NAME__: a font that stars out swearing">
<meta property="og:description" content="A typeface that hides swear words in English and Spanish while the text is drawn. No JavaScript, no server.">
<meta property="og:type" content="website">
<meta property="og:image" content="og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F3F4F7">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23D6E2FF'/%3E%3Cpath d='M16 6.5v19M7.8 11.25l16.4 9.5M7.8 20.75l16.4-9.5' stroke='%23000' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E">
<link rel="preload" href="__STEM__-Bold.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="__STEM__-Regular.woff2" as="font" type="font/woff2" crossorigin>
<style>
/* Cool paper, black ink and one accent: blue-pencil blue, the colour editors and censors
   marked cuts with. The page is set in the font it describes, so its own copy is masked too.
   To recolour the page, change --blue and --wash. */
@font-face{font-family:"__NAME__";src:url("__STEM__-Regular.woff2") format("woff2");font-weight:400;font-display:block}
@font-face{font-family:"__NAME__";src:url("__STEM__-Bold.woff2") format("woff2");font-weight:700;font-display:block}
@font-palette-values --marks{font-family:"__NAME__";override-colors:0 #A15C00,1 #E5261F}
@font-palette-values --marks-on-wash{font-family:"__NAME__";override-colors:0 #8A4B00,1 #C8102E}
:root{
  --ink:#000;--paper:#F3F4F7;--sheet:#fff;--blue:#2343F0;--wash:#D6E2FF;--line:#D5D8E0;--grey:#575C6B;
  --mild:#A15C00;--bleep:#E5261F;
  --sans:"__NAME__",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
  --pad:clamp(1.25rem,4vw,3rem);--r:1.25rem;--ffs:normal;
}
*{box-sizing:border-box}
html{color-scheme:light;-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:400 1.0625rem/1.55 var(--sans);
  font-feature-settings:var(--ffs);font-palette:--marks}
a{color:inherit;text-decoration-thickness:.07em;text-underline-offset:.2em}
a:hover{color:var(--blue)}
:focus-visible{outline:3px solid var(--blue);outline-offset:3px}
h1,h2,h3,p,ol,ul,figure{margin:0}
.wrap{max-width:74rem;margin:0 auto;padding-left:var(--pad);padding-right:var(--pad)}
.mono{font-family:var(--mono);font-feature-settings:normal;font-size:.92em}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.nb{white-space:nowrap}
.card{background:var(--sheet);border-radius:var(--r)}

.btn{display:inline-flex;align-items:center;padding:.62rem 1.2rem;border-radius:99rem;border:1.5px solid var(--ink);
  background:var(--ink);color:#fff;font:700 1rem/1.2 var(--sans);font-feature-settings:inherit;text-decoration:none;cursor:pointer}
.btn:hover{background:var(--blue);border-color:var(--blue);color:#fff}
.btn.ghost{background:transparent;color:var(--ink)}
.btn.ghost:hover{background:var(--ink);border-color:var(--ink);color:#fff}
.btn.small{padding:.45rem .95rem;font-size:.95rem}

/* a pill switch: radio buttons underneath */
.seg{display:inline-flex;flex-wrap:wrap;max-width:100%;padding:.2rem;margin:0;border:0;border-radius:1.3rem;background:rgba(0,0,0,.07)}
.seg label{cursor:pointer}
.seg input{position:absolute;opacity:0;pointer-events:none}
.seg span{display:block;padding:.36rem .9rem;border-radius:99rem;font-size:.95rem;line-height:1.3;white-space:nowrap}
.seg input:checked+span{background:var(--ink);color:#fff}
.seg input:focus-visible+span{outline:3px solid var(--blue);outline-offset:2px}
@media (max-width:26rem){.seg span{padding:.36rem .62rem;font-size:.9rem}}

/* top bar and hero */
.top{display:flex;justify-content:space-between;align-items:center;gap:1rem;padding-top:1.1rem;padding-bottom:1.1rem}
.name{display:flex;align-items:center;gap:.55rem;font-weight:700;font-size:1.2rem;letter-spacing:-.02em;text-decoration:none}
.name:hover{color:inherit}
.name{gap:.4rem}
.name i{font-style:normal;font-size:2.2em;line-height:.5;color:var(--blue);transform:translateY(.2em)}
.top nav{display:flex;align-items:center;gap:1.6rem;font-size:.98rem}
.top nav a:not(.btn){text-decoration:none}
@media (max-width:46rem){.top nav a:not(.btn){display:none}}
.hero{display:grid;grid-template-columns:minmax(0,.95fr) minmax(0,1.05fr);gap:2.5rem clamp(2rem,5vw,4.5rem);align-items:center;
  padding-top:clamp(2rem,5vw,4.5rem);padding-bottom:clamp(2.5rem,5vw,4.5rem)}
.hero h1{font-size:clamp(2.7rem,5.9vw,5.25rem);line-height:.96;letter-spacing:-.045em;font-weight:700;text-wrap:balance}
.lede{margin-top:1.4rem;font-size:clamp(1.1rem,1.5vw,1.25rem);line-height:1.45;max-width:31rem}
.cta{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:1.75rem}
.specimen{background:var(--wash);border-radius:var(--r);padding:clamp(1.4rem,3vw,2.4rem);font-palette:--marks-on-wash}
.lines{font-size:clamp(1.3rem,2.2vw,1.8rem);line-height:1.34;letter-spacing:-.02em}
.lines .off{visibility:hidden}
.specimen[data-plain] .lines{font-feature-settings:"ss05"}
.specimen .foot{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.75rem 1rem;
  margin-top:clamp(1.25rem,2.6vw,2rem);font-size:.95rem}
@media (max-width:60rem){
  .hero{grid-template-columns:minmax(0,1fr)}
  .lines{font-size:clamp(1.15rem,4.9vw,1.9rem)}
}

/* type something */
.play{padding:clamp(1rem,2.4vw,1.75rem)}
.play:has(.sheet:focus-visible){outline:3px solid var(--blue);outline-offset:0}
.play .head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.75rem 1.5rem}
.play h2{font-size:1.35rem;line-height:1.2;letter-spacing:-.02em}
.sheet{display:block;width:100%;margin:1.1rem 0 .4rem;padding:0;border:0;outline:0;background:transparent;color:var(--ink);
  font:400 clamp(1.25rem,2.4vw,1.85rem)/1.42 var(--sans);letter-spacing:-.012em;font-feature-settings:inherit;font-palette:inherit;
  min-height:9.5rem;field-sizing:content;resize:vertical}
.opts{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.7rem 2rem;padding-top:1rem;
  border-top:1px solid var(--line);font-size:.98rem}
.loads,.ticks{display:flex;flex-wrap:wrap;align-items:center;gap:.35rem 1.2rem}
.loads button{font:inherit;font-feature-settings:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;
  text-decoration:underline;text-decoration-thickness:.07em;text-underline-offset:.2em}
.loads button:hover{color:var(--blue)}
.loads button[aria-pressed="true"]{text-decoration-thickness:.18em}
.loads span{color:var(--grey)}
.tick{display:flex;align-items:center;gap:.45rem;cursor:pointer}
.tick input{width:1.1rem;height:1.1rem;margin:0;accent-color:#000}
.tick:has(input:disabled){opacity:.45;cursor:default}
.readout{display:flex;justify-content:space-between;align-items:center;gap:1rem;margin-top:1rem;padding:.8rem .8rem .8rem 1.1rem;
  border-radius:.8rem;background:var(--paper)}
.readout code{font:400 .88rem/1.6 var(--mono);font-feature-settings:normal;white-space:pre-wrap}
.copy{flex:none;padding:.45rem .85rem;border-radius:99rem;border:1.5px solid currentColor;background:transparent;color:inherit;
  font:700 .85rem/1.1 var(--sans);font-feature-settings:inherit;cursor:pointer}
.copy:hover{background:var(--blue);border-color:var(--blue);color:#fff}
.under{margin-top:1rem;font-size:.95rem;color:var(--grey);max-width:46rem}
.under strong{color:var(--ink)}

/* sections */
.band{padding:clamp(3.5rem,7vw,6rem) 0}
.band+.band{padding-top:0}
.band+.band::before,footer::before{content:"";display:block;width:min(100% - 2*var(--pad),74rem - 2*var(--pad));
  margin:0 auto clamp(3.5rem,7vw,6rem);border-top:1px solid var(--line)}
.band h2{font-size:clamp(1.9rem,3.7vw,3rem);line-height:1.02;letter-spacing:-.04em;text-wrap:balance}
.split{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:2rem clamp(2rem,6vw,5rem);align-items:start}
@media (max-width:56rem){.split{grid-template-columns:minmax(0,1fr)}}
.aside{margin-top:1.1rem;color:var(--grey);max-width:27rem}
.items>div+div{margin-top:1.6rem;padding-top:1.6rem;border-top:1px solid var(--line)}
.items h3{font-size:1.15rem;line-height:1.3;letter-spacing:-.015em;margin-bottom:.4rem}
.items p{max-width:37rem}

/* what it hides */
.spec-card{margin-top:2.25rem;padding:.5rem clamp(1rem,2.4vw,1.75rem) .75rem}
.spec{width:100%;border-collapse:collapse}
.spec thead th{text-align:left;font-weight:400;font-size:.9rem;color:var(--grey);padding:.9rem 1.5rem .2rem 0}
.spec tbody th{text-align:left;font-weight:700;font-size:1.2rem;letter-spacing:-.015em;padding:2rem 0 .6rem}
.spec tbody:first-of-type th{padding-top:.9rem}
.spec td{border-top:1px solid var(--line);padding:.7rem 1.5rem .7rem 0;vertical-align:baseline}
.spec td.typed{font:400 .88rem/1.5 var(--mono);font-feature-settings:normal;color:var(--grey);width:31%}
.spec td.drawn{font-size:clamp(1.15rem,1.9vw,1.45rem);line-height:1.35;letter-spacing:-.01em}
.spec td.why{font-size:.95rem;color:var(--grey);width:25%;padding-right:0}
@media (max-width:46rem){
  .spec thead{display:none}
  .spec tr{display:block;border-top:1px solid var(--line);padding:.7rem 0}
  .spec tbody tr:first-child{border-top:0;padding:0}
  .spec td,.spec td.typed,.spec td.why{display:block;width:auto;border:0;padding:0}
  .spec tbody th{display:block}
}

/* mild and strong */
.tones{padding:clamp(1.25rem,3vw,2.25rem)}
.tones>div+div{margin-top:1.4rem;padding-top:1.4rem;border-top:1px solid var(--line)}
.say{font-size:clamp(1.3rem,2.2vw,1.7rem);line-height:1.25;letter-spacing:-.02em;font-feature-settings:"ss01"}
.note{margin-top:.45rem;font-size:.95rem;color:var(--grey)}
.key{display:inline-block;width:1.6em;height:.22em;vertical-align:.18em;margin-right:.5em}
.key.m{background:var(--mild)}.key.a{background:var(--bleep)}

/* numbers */
.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:2.25rem clamp(1.5rem,4vw,3.5rem);margin:2.5rem 0}
@media (max-width:46rem){.stats{grid-template-columns:minmax(0,1fr)}}
.stats>div{border-top:2px solid var(--ink);padding-top:1rem}
.stats b{display:block;font-size:clamp(3.4rem,7.4vw,5.75rem);line-height:.95;letter-spacing:-.055em;color:var(--blue);font-variant-numeric:tabular-nums}
.stats b small{font-size:.5em;letter-spacing:-.03em;margin-left:.12em}
.stats strong{display:block;margin-top:.8rem;font-size:1.15rem;line-height:1.25;letter-spacing:-.015em}
.stats p{margin-top:.35rem;font-size:.95rem;color:var(--grey)}
details{border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
summary{display:flex;justify-content:space-between;align-items:center;gap:1rem;padding:1rem 0;cursor:pointer;font-weight:700;list-style:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";font-weight:400;font-size:1.5rem;line-height:1}
details[open] summary::after{content:"\2212"}
details .inner{padding:.25rem 0 1.75rem}
.nums{width:100%;max-width:52rem;border-collapse:collapse;font-variant-numeric:tabular-nums}
.nums th,.nums td{text-align:left;padding:.7rem 1.5rem .7rem 0;border-top:1px solid var(--line);vertical-align:baseline}
.nums thead th{border-top:0;font-weight:400;font-size:.9rem;color:var(--grey)}
.nums td{font-size:1.35rem;font-weight:700;letter-spacing:-.02em;white-space:nowrap;width:6.5rem}
.nums td.was{font-weight:400;color:var(--grey)}
.nums th[scope=row]{font-weight:400}
.nums th small{display:block;font-size:.9rem;color:var(--grey)}
.inner p{margin-top:1.25rem;max-width:44rem}
@media (max-width:46rem){
  .nums thead{display:none}
  .nums tr{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--line);padding:.75rem 0}
  .nums th[scope=row]{grid-column:1/-1;border:0;padding:0 0 .4rem}
  .nums td{border:0;padding:0;width:auto}
  .nums td::before{content:attr(data-l);display:block;font-size:.85rem;font-weight:400;color:var(--grey);letter-spacing:0}
}

/* how it works */
.swap{display:flex;flex-wrap:wrap;align-items:center;gap:.75rem 1.1rem;margin-top:2.25rem;font:700 clamp(1.5rem,3vw,2.1rem)/1 var(--sans)}
.swap .chip{padding:.42em .5em .42em .72em;border-radius:.22em;background:var(--sheet);letter-spacing:.22em;font-feature-settings:"ss05"}
.swap .chip.out{background:var(--ink);color:#fff;font-feature-settings:normal}
.swap .verb{font:400 .95rem/1.3 var(--sans);color:var(--grey)}

/* use it */
.code{background:var(--ink);color:#fff;border-radius:var(--r);overflow:hidden}
.code-head{display:flex;justify-content:space-between;align-items:center;gap:1rem;padding:.7rem .8rem .7rem 1.4rem;border-bottom:1px solid #2E2E2E;font-size:.9rem}
pre{margin:0;padding:1.2rem 1.4rem 1.5rem;overflow-x:auto;font:400 .88rem/1.65 var(--mono);font-feature-settings:normal;tab-size:2}
pre .c{color:#9DB4FF}
.sets{width:100%;border-collapse:collapse;margin-top:1.75rem;font-size:.98rem}
.sets td{border-top:1px solid var(--line);padding:.55rem 1rem .55rem 0;vertical-align:baseline}
.sets tr:last-child td{border-bottom:1px solid var(--line)}
.sets td:first-child{font:400 .88rem/1.5 var(--mono);font-feature-settings:normal;white-space:nowrap}
.get{display:flex;flex-wrap:wrap;align-items:center;gap:.75rem;margin-top:1.75rem}

footer{padding:0 0 3rem;font-size:.95rem;color:var(--grey)}
footer::before{margin-bottom:2rem}
footer .row{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.75rem 2rem}
footer .links{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style>
</head>
<body id="top">

<header>
  <div class="wrap top">
    <a class="name" href="#top"><i aria-hidden="true">*</i>__NAME__</a>
    <nav aria-label="On this page">
      <a href="#try">Try it</a>
      <a href="#how">How it works</a>
      <a href="#numbers">Results</a>
      <a class="btn small" href="#use">Get the font</a>
    </nav>
  </div>
  <div class="wrap hero">
    <div>
      <h1>This font doesn't give a fuck.</h1>
      <p class="lede">__NAME__ is a typeface that stars out swearing in English and Spanish while the text is being drawn. No script, no server. One line of CSS.</p>
      <p class="cta"><a class="btn" href="#try">Try it</a><a class="btn ghost" href="#use">Get the font</a></p>
    </div>
    <div class="specimen" id="specimen">
      <div class="lines" id="lines">
        <p>The fries were fucking cold.</p>
        <p lang="es">Una hora esperando, joder.</p>
        <p>Sh1t service, f*ck this app.</p>
        <p>Best cocktail in Scunthorpe.</p>
      </div>
      <div class="foot">
        <span>Four lines of ordinary text.</span>
        <fieldset class="seg">
          <legend class="vh">Draw the sample</legend>
          <label><input type="radio" name="draw" value="on" checked><span>With the font</span></label>
          <label><input type="radio" name="draw" value="off"><span>Without</span></label>
        </fieldset>
      </div>
    </div>
  </div>
</header>

<main>
<section class="wrap" id="try">
  <div class="card play">
    <div class="head">
      <h2><label for="sheet">Type something</label></h2>
      <fieldset class="seg">
        <legend class="vh">Show flagged words as</legend>
        <label><input type="radio" name="mode" value="stars" checked><span>Stars</span></label>
        <label><input type="radio" name="mode" value="bars"><span>Bars</span></label>
        <label><input type="radio" name="mode" value="underline"><span>Underlines</span></label>
        <label><input type="radio" name="mode" value="symbols"><span>Symbols</span></label>
        <label><input type="radio" name="mode" value="plain"><span>Plain</span></label>
      </fieldset>
    </div>
    <textarea class="sheet" id="sheet" spellcheck="false" autocomplete="off" autocapitalize="off">__SAMPLE_EN__</textarea>
    <div class="opts">
      <div class="loads" id="loads">
        <span>Load</span>
        <button type="button" data-sample="en" aria-pressed="true">an English review</button>
        <button type="button" data-sample="es" aria-pressed="false">una reseña en español</button>
        <button type="button" data-sample="dodge" aria-pressed="false">spellings that dodge filters</button>
        <button type="button" data-sample="clean" aria-pressed="false">words it must leave alone</button>
      </div>
      <div class="ticks">
        <label class="tick"><input type="checkbox" id="mild"> Let mild words through</label>
        <label class="tick"><input type="checkbox" id="strict"> Strict</label>
      </div>
    </div>
    <div class="readout">
      <code id="readout">font-feature-settings: normal;</code>
      <button type="button" class="copy" data-copy="readout">Copy</button>
    </div>
  </div>
  <p class="under"><strong>The switches change this whole page, headline included.</strong> The text itself is never touched: select it, copy it, paste it somewhere else, and every word is still there.</p>
</section>

<section class="band" id="catches">
  <div class="wrap">
    <h2>What it hides, and what it leaves alone</h2>
    <div class="card spec-card">
    <table class="spec">
      <thead><tr><th scope="col">Typed</th><th scope="col">Drawn</th><th scope="col"></th></tr></thead>
      <tbody>
        <tr><th colspan="3" scope="rowgroup">Hidden</th></tr>
        <tr><td class="typed">fuck, shit, asshole, bullshit</td><td class="drawn">fuck, shit, asshole, bullshit</td><td class="why">English, with UK, US, Irish and Australian slang</td></tr>
        <tr><td class="typed">puta, mierda, gilipollas, cabrón, joder</td><td class="drawn">puta, mierda, gilipollas, cabrón, joder</td><td class="why">Spanish from Spain, Mexico, Argentina, Chile, Colombia</td></tr>
        <tr><td class="typed">f*ck, sh1t, a$$hole, fuuuuck, f u c k</td><td class="drawn">f*ck, sh1t, a$$hole, fuuuuck, f u c k</td><td class="why">Symbols, digits, stretched and spaced-out letters</td></tr>
        <tr><td class="typed">ｆｕｃｋ, 𝓯𝓾𝓬𝓴, 𝕗𝕦𝕔𝕜, ⓕⓤⓒⓚ</td><td class="drawn">ｆｕｃｋ, 𝓯𝓾𝓬𝓴, 𝕗𝕦𝕔𝕜, ⓕⓤⓒⓚ</td><td class="why">Fancy Unicode letters</td></tr>
        <tr><td class="typed">absofuckinglutely, dogshit, motherfucker</td><td class="drawn">absofuckinglutely, dogshit, motherfucker</td><td class="why">Swearing inside a longer word</td></tr>
        <tr><td class="typed">no mames, hijo de perra</td><td class="drawn"><span class="nb">no mames</span>, <span class="nb">hijo de perra</span></td><td class="why">Ordinary words that are rude only in a phrase</td></tr>
      </tbody>
      <tbody>
        <tr><th colspan="3" scope="rowgroup">Left alone</th></tr>
        <tr><td class="typed">Scunthorpe, cocktail, class, assess</td><td class="drawn">Scunthorpe, cocktail, class, assess</td><td class="why">A rude word hiding inside a clean one</td></tr>
        <tr><td class="typed">shiitake, Harshit Dikshit, Dick Van Dyke, Kike</td><td class="drawn"><span class="nb">shiitake</span>, <span class="nb">Harshit Dikshit</span>, <span class="nb">Dick Van Dyke</span>, <span class="nb">Kike</span></td><td class="why">Food and people's names</td></tr>
        <tr><td class="typed">dos huevos fritos, mi perra Luna, el pinche de cocina</td><td class="drawn"><span class="nb">dos huevos fritos</span>, <span class="nb">mi perra Luna</span>, <span class="nb">el pinche de cocina</span></td><td class="why">The same Spanish words, used innocently</td></tr>
        <tr><td class="typed">prick the sausages, a Bloody Mary</td><td class="drawn"><span class="nb">prick the sausages</span>, <span class="nb">a Bloody Mary</span></td><td class="why">Unless you turn on Strict</td></tr>
      </tbody>
    </table>
    </div>
  </div>
</section>

<section class="band">
  <div class="wrap split">
    <div>
      <h2>It can tell a grumble from an insult</h2>
      <p class="aside">Every flagged word is graded mild or strong from the words next to it. Swearing about cold fries is mild. Swearing at the driver is strong. Slurs are always strong.</p>
      <p class="aside">Tick “Let mild words through” in the box above and only the strong ones stay hidden.</p>
    </div>
    <div class="card tones">
      <div><p class="say">Damn good burger.</p><p class="note"><span class="key m"></span>Mild: said about a thing, for emphasis.</p></div>
      <div><p class="say">Give me my money back, you fucking thieves.</p><p class="note"><span class="key a"></span>Strong: aimed at a person.</p></div>
      <div><p class="say" lang="es">La pizza estaba de puta madre.</p><p class="note"><span class="key m"></span>Mild, and in Spain a compliment.</p></div>
      <div><p class="say" lang="es">Hijo de puta, me has cobrado dos veces.</p><p class="note"><span class="key a"></span>Strong: same word, different target.</p></div>
    </div>
  </div>
</section>

<section class="band" id="numbers">
  <div class="wrap">
    <h2>How well it does, measured honestly</h2>
    <div class="stats">
      <div><b>__HR__<small>%</small></b><strong>of swear words hidden</strong><p>In __HOLD_N__ sentences the word list was never tuned on. The first version hid __B_HR__%.</p></div>
      <div><b>__HP__<small>%</small></b><strong>of hidden words really were swearing</strong><p>Same sentences, many of them written as traps. The rest were false alarms.</p></div>
      <div><b>__KB__<small>KB</small></b><strong>for one weight of the web font</strong><p>The letter shapes plus all __RULES__ rules. Nothing else to load.</p></div>
    </div>
    <details>
      <summary>How we measured, and how the first version did</summary>
      <div class="inner">
        <table class="nums">
          <thead><tr><th scope="col"></th><th scope="col">Version 0.1</th><th scope="col">Now</th></tr></thead>
          <tbody>
            <tr><th scope="row">Swear words hidden<small>__HOLD_N__ sentences the word list was never tuned on</small></th><td class="was" data-l="Version 0.1">__B_HR__%</td><td data-l="Now">__HR__%</td></tr>
            <tr><th scope="row">Hidden words that really were swearing<small>same sentences, many written as traps</small></th><td class="was" data-l="Version 0.1">__B_HP__%</td><td data-l="Now">__HP__%</td></tr>
            <tr><th scope="row">Swear words hidden<small>sentences used while building the list</small></th><td class="was" data-l="Version 0.1">__B_DR__%</td><td data-l="Now">__DR__%</td></tr>
            <tr><th scope="row">Still works when the page sets letter-spacing or turns ligatures off</th><td class="was" data-l="Version 0.1">No</td><td data-l="Now">Yes</td></tr>
            <tr><th scope="row">Download size, one weight</th><td class="was" data-l="Version 0.1">__B_KB__ KB</td><td data-l="Now">__KB__ KB</td></tr>
          </tbody>
        </table>
        <p>The first two rows are the ones to trust. Those sentences were written by authors who never saw the word list: reviews, chat and rants in eight regional varieties of Spanish and English, plus innocent sentences built to trip a filter. What still gets through is mostly regional slang and inventive misspelling.</p>
      </div>
    </details>
  </div>
</section>

<section class="band" id="how">
  <div class="wrap split">
    <div>
      <h2>How a font can read</h2>
      <div class="swap" aria-hidden="true">
        <span class="chip">shit</span>
        <span class="verb">is drawn as</span>
        <span class="chip out">shit</span>
      </div>
    </div>
    <div class="items">
      <div><h3>Your page sends the text as written</h3><p>Nothing is rewritten on the way. The words in the HTML, in the database and on the clipboard stay exactly as the person typed them.</p></div>
      <div><h3>The font's own rules run while the text is drawn</h3><p>Fonts can swap one glyph for another depending on its neighbours. That is how “fi” becomes a ligature. This font carries __RULES__ such rules, compiled from a list of __FORMS__ words and stems.</p></div>
      <div><h3>Matching letters are drawn as asterisks</h3><p>Each letter of a flagged word is swapped for a star, one for one, so a four-letter word still looks like a four-letter word. If you prefer redaction bars, one switch draws solid bars exactly as wide as the letters they cover.</p></div>
    </div>
  </div>
</section>

<section class="band" id="use">
  <div class="wrap split">
    <div>
      <h2>Use it on your own page</h2>
      <p class="aside">Put the file next to your stylesheet and set the font on text other people wrote: reviews, comments, chat. Switches go in <span class="mono">font-feature-settings</span>.</p>
      <table class="sets">
        <tbody>
          <tr><td>no setting</td><td>Flagged words are drawn as asterisks</td></tr>
          <tr><td>"ss01"</td><td>Underline them instead: amber for mild, red for strong</td></tr>
          <tr><td>"ss02"</td><td>Let mild words through</td></tr>
          <tr><td>"ss03"</td><td>Draw comic-strip symbols instead of asterisks</td></tr>
          <tr><td>"ss04"</td><td>Strict: also hide words that are only sometimes rude</td></tr>
          <tr><td>"ss05"</td><td>Off: draw everything as typed</td></tr>
          <tr><td>"ss06"</td><td>Draw solid bars instead of asterisks</td></tr>
        </tbody>
      </table>
      <p class="get"><a class="btn" href="__STEM__-Regular.woff2" download>Download Regular</a><a class="btn ghost" href="__STEM__-Bold.woff2" download>Download Bold</a></p>
    </div>
    <div class="code">
      <div class="code-head"><span>style.css</span><button type="button" class="copy" data-copy="css">Copy CSS</button></div>
<pre id="css"><code><span class="c">/* 1. load it */</span>
@font-face {
  font-family: "__NAME__";
  src: url("__STEM__-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: block;
}

<span class="c">/* 2. set it on text other people wrote */</span>
.review {
  font-family: "__NAME__", system-ui, sans-serif;
}

<span class="c">/* 3. optional: underline instead of hiding */</span>
.review.moderator-view {
  font-feature-settings: "ss01";
}</code></pre>
    </div>
  </div>
</section>

<section class="band" id="limits">
  <div class="wrap split">
    <div>
      <h2>What it will not do</h2>
      <p class="aside">It softens what people see. It does not remove anything.</p>
    </div>
    <div class="items">
      <div><h3>It is not moderation</h3><p>The words are still in the page. Copy and paste, search, translation tools and screen readers all get the original text. Use it next to real moderation, not instead of it.</p></div>
      <div><h3>No font, no stars</h3><p>Until the file has loaded, or if it fails to, the fallback font shows everything. Preload it and keep <span class="mono">font-display: block</span>.</p></div>
      <div><h3>It can be outsmarted</h3><p>A word split across two differently styled elements, or spelled with look-alike letters from another alphabet, is drawn as typed. Rules that look at neighbouring words (“hijo de perra”, or the exception for “pinche de cocina”) stop working where a line wraps in the middle of the phrase.</p></div>
      <div><h3>It reads two languages</h3><p>A word that is rude in English or Spanish and ordinary elsewhere gets hidden too: the Swedish for “end”, the Portuguese for “kid”.</p></div>
      <div><h3>It costs something</h3><p>__KB__ KB per weight, and text takes about thirty times longer to lay out than with the plain typeface. That is still around __SPEED__ letters a second.</p></div>
    </div>
  </div>
</section>
</main>

<footer>
  <div class="wrap">
    <div class="row">
      <span>__NAME__ __VERSION__, built on DM Sans. Free to use under the SIL Open Font License.</span>
      <span class="links"><a href="#try">Back to the editor</a><a href="__REPO__">Source and word lists</a></span>
    </div>
  </div>
</footer>

<script>
(function () {
  var SAMPLES = __SAMPLES__;
  var root = document.documentElement;
  var sheet = document.getElementById('sheet');
  var mild = document.getElementById('mild');
  var strict = document.getElementById('strict');
  var readout = document.getElementById('readout');
  var specimen = document.getElementById('specimen');
  var loads = document.querySelectorAll('#loads button');

  function apply() {
    var mode = document.querySelector('input[name=mode]:checked').value;
    var plain = mode === 'plain';
    var on = [];
    if (plain) on.push('"ss05"');
    else {
      if (mode === 'bars') on.push('"ss06"');
      if (mode === 'underline') on.push('"ss01"');
      if (mode === 'symbols') on.push('"ss03"');
      if (mild.checked) on.push('"ss02"');
      if (strict.checked) on.push('"ss04"');
    }
    mild.disabled = strict.disabled = plain;
    var value = on.length ? on.join(', ') : 'normal';
    root.style.setProperty('--ffs', value);
    readout.textContent = 'font-feature-settings: ' + value + ';';
  }

  function load(key) {
    sheet.value = SAMPLES[key];
    loads.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.sample === key)); });
  }

  document.querySelectorAll('input[name=mode]').forEach(function (i) { i.addEventListener('change', apply); });
  mild.addEventListener('change', apply);
  strict.addEventListener('change', apply);
  loads.forEach(function (b) { b.addEventListener('click', function () { load(b.dataset.sample); }); });
  document.querySelectorAll('input[name=draw]').forEach(function (i) {
    i.addEventListener('change', function () { specimen.toggleAttribute('data-plain', i.value === 'off' && i.checked); });
  });
  apply();

  document.querySelectorAll('[data-copy]').forEach(function (b) {
    var label = b.textContent;
    b.addEventListener('click', function () {
      var text = document.getElementById(b.dataset.copy).textContent;
      function done() { b.textContent = 'Copied'; setTimeout(function () { b.textContent = label; }, 1400); }
      function old() {
        var t = document.createElement('textarea');
        t.value = text; t.style.position = 'fixed'; t.style.opacity = '0';
        document.body.appendChild(t); t.select();
        try { document.execCommand('copy'); done(); } catch (e) {}
        t.remove();
      }
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, old);
      else old();
    });
  });

  // One moment on load: the sample is typed out, so each word is starred out as it completes.
  // The untyped part stays in place, invisible, so nothing moves while it runs.
  var lines = [].slice.call(document.querySelectorAll('#lines p'));
  if (lines.length && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var texts = lines.map(function (p) { return p.textContent; });
    var parts = lines.map(function (p, i) {
      var on = document.createElement('span'), off = document.createElement('span');
      off.className = 'off'; off.textContent = texts[i];
      p.textContent = ''; p.appendChild(on); p.appendChild(off);
      return [on, off];
    });
    var li = 0, n = 0, rest = 12;
    var timer = setInterval(function () {
      if (rest > 0) { rest -= 1; return; }
      n += 1;
      parts[li][0].textContent = texts[li].slice(0, n);
      parts[li][1].textContent = texts[li].slice(n);
      if (n >= texts[li].length) {
        lines[li].textContent = texts[li];
        li += 1; n = 0; rest = 7;
        if (li >= lines.length) clearInterval(timer);
      }
    }, 30);
  }
})();
</script>
</body>
</html>
"""


def summary(report):
    """(recall, precision) from the last line of a report written by evaluate.py."""
    text = open(os.path.join(BUILD, report), encoding="utf-8").read()
    m = re.search(r"Recall ([\d.]+)%, precision ([\d.]+)%", text)
    if not m:
        raise SystemExit(f"no summary line in build/{report}: run src/evaluate.py first")
    return round(float(m.group(1))), round(float(m.group(2)))


def section_totals(report, name):
    """(texts, swear words, caught, false alarms) from one row of a report table."""
    for line in open(os.path.join(BUILD, report), encoding="utf-8"):
        cells = [c.strip(" *") for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == name:
            return tuple(int(c) for c in cells[1:5])
    raise SystemExit(f"no '{name}' row in build/{report}")


def main():
    info = json.load(open(os.path.join(BUILD, "build_info.json")))
    for need in ("holdout_report.md", "test_report.md"):
        if not os.path.exists(os.path.join(BUILD, need)):
            raise SystemExit(f"build/{need} is missing: run src/evaluate.py and src/evaluate.py --holdout first")
    hold_r, hold_p = summary("holdout_report.md")
    hold_texts = section_totals("holdout_report.md", "total")[0]
    # the dev rows of the test report: everything except the original hand-written test set
    dev = [0, 0, 0, 0]
    for line in open(os.path.join(BUILD, "test_report.md"), encoding="utf-8"):
        cells = [c.strip(" *") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.match(r"(es|en|evasion|neg)-[A-Za-z]+(-\w+)?$", cells[0]) and \
                not re.match(r"(en|es)-(plain|evasion|clean)$", cells[0]):
            dev = [a + int(b) for a, b in zip(dev, cells[1:5])]
    dev_r = round(100 * dev[2] / dev[1]) if dev[1] else 0
    kb = round(info["woff2_bytes"] / 1000)
    speed = os.environ.get("SFW_SPEED", "240,000")
    os.makedirs(DEMO, exist_ok=True)
    for style in info["styles"]:
        shutil.copy(os.path.join(BUILD, f"{FILE_STEM}-{style}.woff2"), os.path.join(DEMO, f"{FILE_STEM}-{style}.woff2"))
    repl = {
        "__NAME__": FAMILY_NAME, "__STEM__": FILE_STEM, "__VERSION__": VERSION, "__REPO__": REPO_URL,
        "__SAMPLE_EN__": SAMPLES["en"], "__SAMPLES__": json.dumps(SAMPLES, ensure_ascii=False),
        "__RULES__": f"{info['rules_total']:,}", "__FORMS__": f"{info['forms']:,}",
        "__HOLD_N__": f"{hold_texts:,}", "__HR__": str(hold_r), "__HP__": str(hold_p), "__DR__": str(dev_r),
        "__B_HR__": str(BEFORE["holdout_recall"]), "__B_HP__": str(BEFORE["holdout_precision"]),
        "__B_DR__": str(BEFORE["dev_recall"]), "__B_KB__": str(BEFORE["woff2_kb"]),
        "__KB__": str(kb), "__SPEED__": speed,
    }
    page = PAGE
    for key, value in repl.items():
        page = page.replace(key, value)
    left = re.findall(r"__[A-Z_]+__", page)
    if left:
        raise SystemExit(f"placeholders left in the page: {sorted(set(left))}")
    with open(os.path.join(DEMO, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"wrote demo/index.html ({len(page) // 1000} KB) and {len(info['styles'])} web fonts; "
          f"holdout recall {hold_r}%, precision {hold_p}%, dev recall {dev_r}%")


if __name__ == "__main__":
    main()
