# ruff: noqa: E501  (markup and styles read better unwrapped)
"""Shared page frame: logo, animated 3D header and styles. Pure CSS and SVG: no scripts, no external assets."""

import time

LOGO = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' width='64' height='64'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#22a7e8'/><stop offset='1' stop-color='#0b5c8e'/></linearGradient></defs><rect width='64' height='64' rx='3' fill='url(#g)'/><path fill='none' stroke='#fff' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round' d='M32 11l19 10v22L32 53 13 43V21z'/><path fill='none' stroke='#fff' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round' d='M13 21l19 10 19-10M32 31v22'/></svg>"""
SMALL = LOGO.replace("width='64' height='64'", "width='40' height='40'", 1)
FAVICON = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' width='64' height='64'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='%2322a7e8'/><stop offset='1' stop-color='%230b5c8e'/></linearGradient></defs><rect width='64' height='64' rx='3' fill='url(%23g)'/><path fill='none' stroke='%23fff' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round' d='M32 11l19 10v22L32 53 13 43V21z'/><path fill='none' stroke='%23fff' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round' d='M13 21l19 10 19-10M32 31v22'/></svg>"
HERO = """<section class=hero><figure class=pal><span>That line is new.</span><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 160 180' width='160' height='180' role='img' aria-label='Jasoos the fox'><ellipse cx='80' cy='171' rx='44' ry='6' fill='#000' opacity='.2'/><g><animateTransform attributeName='transform' type='translate' values='0 0;0 -5;0 0' dur='3.4s' repeatCount='indefinite'/><path d='M108 150c34 8 50-18 40-48-4 20-18 26-34 24z' fill='#e8702a'/><path d='M148 102c4 14 1 25-6 33l-8-14c8-4 12-10 14-19z' fill='#fff4e6'/><path d='M46 170c-4-40 8-66 34-66s38 26 34 66z' fill='#e8702a'/><path d='M62 170c-2-30 4-46 18-46s20 16 18 46z' fill='#fff4e6'/><path d='M34 60L26 8l40 28zM126 60l8-52-40 28z' fill='#e8702a'/><path d='M36 42l-3-22 17 14zM124 42l3-22-17 14z' fill='#3b2316'/><path d='M28 62c0-26 26-36 52-36s52 10 52 36c0 14-26 52-52 56-26-4-52-42-52-56z' fill='#f08030'/><path d='M28 66c16 2 36 14 52 34 16-20 36-32 52-34-4 18-28 48-52 52-24-4-48-34-52-52z' fill='#fff4e6'/><g><circle cx='60' cy='68' r='6.5' fill='#111827'/><circle cx='62' cy='66' r='2.2' fill='#fff'/><circle cx='100' cy='68' r='6.5' fill='#111827'/><circle cx='102' cy='66' r='2.2' fill='#fff'/><animate attributeName='opacity' values='1;1;0;1' keyTimes='0;0.94;0.97;1' dur='4.2s' repeatCount='indefinite'/></g><ellipse cx='80' cy='104' rx='8' ry='6' fill='#1f1410'/><path d='M36 34c6-20 26-26 44-26s38 6 44 26c-28-8-60-8-88 0z' fill='#4b6584'/><path d='M30 36c30-10 70-10 100 0l-4 7c-30-8-62-8-92 0z' fill='#364a63'/><path d='M46 134l-18 24' stroke='#3b2316' stroke-width='9' stroke-linecap='round'/><circle cx='57' cy='120' r='20' fill='#c6f6d5' fill-opacity='.35' stroke='#d9a73a' stroke-width='6'/></g></svg><figcaption>Jasoos</figcaption></figure><div class=words><h3>Catch the update that changes behaviour</h3><span class=badge>Never installs or runs code</span><span class=badge>npm and PyPI</span><span class=badge>Compares with history</span></div><div class=scene aria-hidden=true><div class=world><span class=face style='transform:rotateY(0deg) translateZ(52px)'>{ }</span><span class=face style='transform:rotateY(90deg) translateZ(52px)'>&lt;/&gt;</span><span class=face style='transform:rotateY(180deg) translateZ(52px)'>&#8645;</span><span class=face style='transform:rotateY(270deg) translateZ(52px)'>!</span><span class=face style='transform:rotateX(90deg) translateZ(52px)'>npm</span><span class=face style='transform:rotateX(-90deg) translateZ(52px)'>PyPI</span><span class=scan></span></div></div></section>"""
CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#111827;--muted:#6b7280;--line:#e5e7eb;--accent:#22a7e8;--ok:#047857;--ok-bg:#ecfdf5;--warn:#b45309;--warn-bg:#fffbeb;--bad:#b91c1c;--bad-bg:#fef2f2}
@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--card:#171a21;--ink:#e5e7eb;--muted:#9ca3af;--line:#2a2f3a;--accent:#22a7e8;--ok:#34d399;--ok-bg:#0c2a21;--warn:#fbbf24;--warn-bg:#2b210a;--bad:#f87171;--bad-bg:#2d1315}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,"Segoe UI",sans-serif}
header{background:var(--card);border-bottom:1px solid var(--line)}
header div{max-width:68rem;margin:0 auto;padding:.9rem 1.25rem;display:flex;align-items:center;gap:.75rem;flex-wrap:wrap}
.logo{width:2rem;height:2rem;border-radius:.5rem;background:var(--accent);color:#fff;display:grid;place-items:center;font-weight:700}
header h1{font-size:1.1rem;margin:0}header p{margin:0;color:var(--muted);font-size:.85rem}
nav{margin-left:auto;display:flex;gap:1rem}a{color:var(--accent);text-decoration:none}
main{max-width:68rem;margin:0 auto;padding:1.25rem}
h2{font-size:.8rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:1.5rem 0 .6rem}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.75rem}
.stat,.card{background:var(--card);border:1px solid var(--line);border-radius:.75rem;padding:1rem}
.stat b{display:block;font-size:1.7rem;line-height:1.2}.stat span{color:var(--muted);font-size:.85rem}
.card{margin-bottom:.75rem}.row{display:flex;gap:.75rem;align-items:center;flex-wrap:wrap}
.badge{font-size:.75rem;font-weight:600;border-radius:99px;padding:.15rem .6rem;background:var(--line)}
.ok{color:var(--ok);background:var(--ok-bg)}.warn{color:var(--warn);background:var(--warn-bg)}.bad{color:var(--bad);background:var(--bad-bg)}
.note{border-radius:.5rem;padding:.45rem .75rem;margin:.5rem 0;font-size:.9rem}
.muted{color:var(--muted)}.right{margin-left:auto}
input,select,button{font:inherit;color:inherit}
input,select{background:var(--card);border:1px solid var(--line);border-radius:.5rem;padding:.45rem .65rem}
button{background:var(--accent);color:#fff;border:0;border-radius:.5rem;padding:.5rem 1rem;font-weight:600;cursor:pointer}
button.ghost{background:transparent;color:var(--ink);border:1px solid var(--line)}
table{width:100%;border-collapse:collapse;font-size:.9rem}th,td{text-align:left;padding:.45rem .5rem;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600}code,pre{font:.85rem/1.5 Consolas,monospace}pre{background:var(--bg);border-radius:.5rem;padding:.75rem;overflow:auto;margin:.5rem 0}
.empty{text-align:center;color:var(--muted);padding:2rem}

.hero{background:radial-gradient(120% 140% at 85% 20%,color-mix(in srgb,var(--accent) 45%,#0b1020),#0b1020 70%);
color:#fff;border-radius:1rem;padding:1.5rem 2rem;display:flex;gap:1.5rem;align-items:center;justify-content:space-between;
margin-bottom:1.25rem;overflow:hidden;flex-wrap:wrap}
.hero h3{font-size:1.7rem;line-height:1.25;margin:0 0 .8rem;max-width:24rem}
.hero .badge{background:rgba(255,255,255,.14);color:#fff;margin-right:.35rem;display:inline-block;margin-bottom:.35rem}
.pal{margin:0;text-align:center;font:600 12px system-ui;position:relative}
.pal span{display:inline-block;background:#fff;color:#111827;border-radius:12px 12px 12px 2px;padding:5px 11px;margin-bottom:2px}
.pal svg{display:block;width:9.5rem;height:auto;margin:0 auto}.words{flex:1;min-width:14rem}
.scene{width:17rem;height:12.5rem;perspective:700px;position:relative;margin:0 auto}
.world{position:absolute;left:50%;top:50%;width:0;height:0;transform-style:preserve-3d;
animation:spin 16s linear infinite;animation-delay:var(--t,0s)}
.world>*{position:absolute;left:0;top:0;transform-style:preserve-3d}
@keyframes spin{from{transform:rotateX(-14deg) rotateY(0)}to{transform:rotateX(-14deg) rotateY(360deg)}}
@keyframes sway{0%,100%{transform:rotateX(8deg) rotateY(-34deg)}50%{transform:rotateX(-6deg) rotateY(34deg)}}
@keyframes sweep{0%,100%{translate:0 -62px}50%{translate:0 62px}}
@keyframes pulse{50%{box-shadow:0 0 22px 8px rgba(248,113,113,.75)}}
@keyframes counter{from{transform:rotateY(0)}to{transform:rotateY(-360deg)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
@media (max-width:40rem){.hero{padding:1.25rem}.hero h3{font-size:1.3rem}}
.card{box-shadow:0 1px 2px rgba(0,0,0,.05),0 8px 24px -18px rgba(0,0,0,.35)}
.stat{transition:transform .2s}.stat:hover{transform:translateY(-3px)}
header img{width:2.4rem;height:2.4rem}

.face{width:104px;height:104px;margin:-52px;display:flex!important;align-items:center;justify-content:center;font:700 26px Consolas,monospace;
background:rgba(129,140,248,.16);border:1.5px solid rgba(186,230,253,.8);border-radius:8px}
.scan{width:150px;height:2px;margin-left:-75px;background:#34d399;box-shadow:0 0 16px 4px #34d399;translate:0 0;animation:sweep 3.2s ease-in-out infinite}

:root{--bg:#0b1a2b;--card:#10243a;--ink:#d7e6f5;--muted:#7f9ab5;--line:#24486b;--accent:#4cc2ff;--ok:#5ee08a;--ok-bg:#0e2f26;--warn:#ffd166;--warn-bg:#31290f;--bad:#ff7b8a;--bad-bg:#37172a}
body{font-family:Consolas,'Cascadia Mono',monospace;background-image:linear-gradient(rgba(76,194,255,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(76,194,255,.07) 1px,transparent 1px);background-size:28px 28px}
header{background:#081321}header h1::before{content:'$ ';color:var(--ok)}
h2::before{content:'// '}h2{text-transform:none;font-size:.95rem}
.stat,.card,.badge,.note,input,select,button{border-radius:3px}button{color:#04121f}button.ghost{color:var(--ink)}
.hero{background:#081321;border:1px solid var(--line);border-radius:8px;padding-top:2.8rem;position:relative}
.hero::before{content:'● ● ●';position:absolute;left:0;right:0;top:0;padding:.3rem .9rem;background:var(--line);letter-spacing:.2em;color:#9db8d2;font-size:.8rem}
.hero h3{font-size:1.45rem;color:var(--ok)}.hero h3::before{content:'+ '}
.hero .badge{border:1px solid var(--accent);background:transparent;color:var(--accent)}
.stat{border-style:dashed;background:transparent}.stat b::before{content:'[';color:var(--muted)}.stat b::after{content:']';color:var(--muted)}
.card{border-left:3px solid var(--accent)}
"""


def frame(body: str, nav: str = "", head: str = "", extra_css: str = "") -> str:
    """`body`, `nav` and `head` are HTML: callers escape anything that did not come from this code."""
    phase = f"--t:-{time.time() % 1584:.2f}s"  # keeps animations in step when a page reloads itself
    return (
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        f"<title>PkgSentinel</title><link rel=icon href=\"{FAVICON}\">{head}<style>{CSS}{extra_css}</style></head>"
        f"<body style='{phase}'><header><div>{SMALL}"
        "<section><h1>PkgSentinel</h1><p>What did this release start doing that earlier ones did not?</p></section>"
        f"<nav>{nav}</nav></div></header><main>{HERO}{body}</main></body></html>"
    )


def stat(value: object, label: str, tone: str = "") -> str:
    return f"<div class='stat {tone}'><b>{value}</b><span>{label}</span></div>"
