#!/usr/bin/env python3
"""The look shared by all text pages (colours, type, bars, player).

Used by make_review.py and ../../dhammacakka/scripts/make_page.py.
"""
CSS = """
:root,[data-theme=dawn]{--bg:linear-gradient(180deg,#46536A 0%,#66748B 38%,#8E8799 72%,#AE9893 100%);--card:rgba(30,36,52,.50);--card2:rgba(30,36,52,.35);
 --text:#F7F4EE;--sub:#D8D3CB;--gold:#F0CF96;--gold2:#F6DFB2;--line:rgba(255,255,255,.16);--mark:rgba(240,207,150,.28);--btn:rgba(255,255,255,.10);--optbg:#3E4A5E;--opttext:#F7F4EE}
[data-theme=sunset]{--bg:linear-gradient(180deg,#3E3350 0%,#6E4A62 35%,#B06A5E 70%,#DE9F6B 100%);--card:rgba(44,28,44,.52);--card2:rgba(44,28,44,.36);
 --text:#FBF3EA;--sub:#E9D7C8;--gold:#FFD39A;--gold2:#FFE2B8;--line:rgba(255,255,255,.18);--mark:rgba(255,211,154,.28);--btn:rgba(255,255,255,.10);--optbg:#4A3346;--opttext:#FBF3EA}
[data-theme=morning]{--bg:linear-gradient(180deg,#D9E4EC 0%,#E9EEF0 50%,#F5EEE4 100%);--card:rgba(255,255,255,.78);--card2:rgba(255,255,255,.55);--text:#2F3640;--sub:#5D6670;
 --gold:#8A5A1E;--gold2:#6F4613;--line:#D5DCE2;--mark:rgba(214,170,96,.30);--btn:rgba(60,80,100,.06);--optbg:#FFFFFF;--opttext:#2F3640}
[data-theme=forest]{--bg:linear-gradient(180deg,#2E3B33 0%,#45574A 50%,#6A7A62 100%);--card:rgba(24,34,28,.50);--card2:rgba(24,34,28,.34);--text:#F2F0E6;--sub:#D3D6C6;
 --gold:#E6D08F;--gold2:#F0E0AE;--line:rgba(255,255,255,.15);--mark:rgba(230,208,143,.26);--btn:rgba(255,255,255,.09);--optbg:#2E3B33;--opttext:#F2F0E6}
[data-theme=twilight]{--bg:linear-gradient(180deg,#323D55 0%,#3D4962 40%,#4D586F 62%,#6A6C7C 78%,#9A8775 91%,#C2A06E 100%);
 --card:rgba(30,36,52,.50);--card2:rgba(30,36,52,.34);--text:#F4F1EA;--sub:#D5D2CB;--gold:#EBCB8B;--gold2:#F3DCAA;--line:rgba(255,255,255,.15);
 --mark:rgba(235,203,139,.26);--btn:rgba(255,255,255,.09);--optbg:#323D55;--opttext:#F4F1EA}
[data-theme=shijima-rain]{--bg:repeating-linear-gradient(105deg,rgba(255,255,255,0) 0 22px,rgba(255,255,255,.035) 22px 23px),
 linear-gradient(180deg,#5A7385 0%,#7891A0 30%,#9DB1BA 55%,#86A09A 80%,#4E6A5F 100%);
 --card:rgba(28,46,54,.56);--card2:rgba(28,46,54,.38);--text:#F3F8F8;--sub:#D2E0E2;--gold:#CBE7EC;--gold2:#E6F4F6;--line:rgba(255,255,255,.18);
 --mark:rgba(203,231,236,.24);--btn:rgba(255,255,255,.10);--optbg:#2C434D;--opttext:#F3F8F8}
main{position:relative;z-index:1}
[data-theme=night]{--bg:#150F1C;--card:#241A2C;--card2:#1C1424;--text:#F5EFE0;--sub:#CFC6B4;--gold:#E3A857;--gold2:#F4D58D;--line:#3A2C45;--mark:rgba(227,168,87,.25);--btn:rgba(255,255,255,.07);--optbg:#241A2C;--opttext:#F5EFE0}
*{box-sizing:border-box}html{background:#46536A}body{margin:0;min-height:100vh;background:var(--bg);background-attachment:fixed;color:var(--text);
 font:17px/1.75 "Noto Serif","Noto Serif JP","Noto Serif Thai","Yu Mincho",serif}
main{max-width:800px;margin:auto;padding:20px 16px 120px}
.kicker{color:var(--sub);font-size:.85rem;letter-spacing:.08em;text-transform:uppercase}
h1{font-weight:500;color:var(--gold);margin:.1em 0 .1em;font-size:1.7rem;line-height:1.35}
h1 small{display:block;color:var(--sub);font-size:.95rem;font-weight:400}
.intro{background:var(--card2);border-radius:14px;padding:12px 16px;margin:12px 0;font-size:.95rem}
.meta{color:var(--sub);font-size:.78rem}
.bar{position:sticky;top:64px;z-index:5;background:var(--card);backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:14px;padding:8px 12px;margin:10px 0;
 display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;font-size:.85rem}
.bar label{display:flex;gap:6px;align-items:center;color:var(--sub)}
select,button{background:var(--btn);color:var(--text);border:1px solid var(--gold);border-radius:999px;padding:4px 12px;font:inherit;font-size:.9rem;cursor:pointer}
select{background:var(--optbg);min-height:2em}
option,optgroup{background:var(--optbg);color:var(--opttext)}
option:checked{background:var(--gold);color:var(--optbg)}
button:disabled{opacity:.45;cursor:default}
.group{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;margin:22px 0}
.gtitle{color:var(--gold);font-size:.95rem;margin-bottom:.3em}.gplay,.vplay{padding:0 9px;font-size:.78rem}
.v.sel{box-shadow:-3px 0 0 var(--gold);padding-left:10px}
.v{border-top:1px solid var(--line);padding:12px 0 6px}.v:first-of-type{border-top:0}
.v.playing{outline:2px solid var(--gold);outline-offset:6px;border-radius:8px}
.vid{color:var(--gold2);font-size:.85rem;letter-spacing:.05em}.story{color:var(--sub);font-size:.78rem;margin-left:.6em}
.pali{font-size:1.5rem;margin:.4em 0 .7em;line-height:1.75;letter-spacing:.01em}@media(max-width:600px){.pali{font-size:1.3rem}}
mark{background:var(--mark);color:inherit;border-radius:4px;padding:0 2px}
details{margin:.35em 0}summary{cursor:pointer;color:var(--gold);font-size:.85rem}
table{border-collapse:collapse;width:100%;font-size:.84rem;margin-top:.3em}
td{border-top:1px solid var(--line);padding:3px 6px;vertical-align:top}td.pi{color:var(--gold2);white-space:nowrap;font-size:1.08rem}td.gr{color:var(--sub)}
td.pi.t{text-decoration:underline dotted var(--gold)}
.lab{display:inline-block;min-width:5.6em;color:var(--sub);font-size:.78rem}
.row{margin:.3em 0}.st{font-size:.68rem;border:1px solid var(--gold);color:var(--gold);border-radius:999px;padding:0 .5em;margin-left:.4em;vertical-align:middle}
.note{font-size:.84rem;color:var(--sub);border-left:2px solid var(--gold);padding-left:.7em;margin:.35em 0}
.term{font-size:.84rem;margin:.45em 0;padding:.4em .7em;background:var(--card2);border-radius:10px}
.term b{color:var(--gold2)}.term ul{margin:.2em 0 .2em 1.1em;padding:0}
.todo{color:var(--sub);font-style:italic}
.tr,.en-modern,.en-literal,.en-muller,.h-ja,.h-en,.i-ja,.i-en{display:none}
.tr.on,.h-ja.on,.h-en.on,.i-ja.on,.i-en.on{display:block}
body.show-modern .en-modern,body.show-literal .en-literal,body.show-muller .en-muller{display:block}
.ens{display:inline-flex;align-items:center;gap:.3em;flex-wrap:wrap}.ens .chip{display:inline-flex;align-items:center;gap:.25em;border:1px solid var(--line);border-radius:999px;padding:.1em .6em;cursor:pointer;font-size:.85rem}
.ens .chip:has(input:checked){border-color:var(--gold);color:var(--gold2)}.ens input{accent-color:var(--gold);margin:0}
#player{position:fixed;left:50%;transform:translateX(-50%);bottom:12px;z-index:6;white-space:nowrap;background:var(--card);backdrop-filter:blur(8px);border:1px solid var(--line);
 border-radius:999px;padding:6px 12px;display:flex;gap:8px;align-items:center;font-size:.82rem;max-width:96vw;flex-wrap:nowrap;justify-content:center}
@media (max-width:560px){#player{flex-wrap:wrap;border-radius:16px}}
#pstat{color:var(--sub)}
.panel{background:var(--card);backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:14px;padding:10px 14px;margin:8px 0;font-size:.88rem}
.panel p{margin:.3em 0}.prow{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin:.4em 0}
.filebtn{border:1px solid var(--gold);border-radius:999px;padding:3px 12px;cursor:pointer}
input[type=range]{accent-color:var(--gold)}input[type=checkbox]{accent-color:var(--gold)}
.vtools{float:right;font-size:.78rem;color:var(--sub)}.vtools button{padding:0 8px;font-size:.75rem}
.sform input{font:inherit;font-size:.85rem;padding:3px 12px;border-radius:999px;border:1px solid var(--line);background:var(--card2);color:var(--text);width:12em}
.v:target{outline:2px solid var(--gold);outline-offset:4px;border-radius:12px}
.src{font-size:.8rem;background:var(--card2);border-radius:10px;padding:6px 10px;margin:.3em 0}.src a{color:var(--gold2)}
.v.read .vid{opacity:.75}.v.read .vid::after{content:" ✓";color:var(--gold)}
.memo{width:100%;min-height:3.2em;margin:.3em 0;background:var(--card2);color:var(--text);border:1px solid var(--line);border-radius:10px;padding:6px 8px;font:inherit;font-size:.86rem}
td.sp{width:2em}.say{border:0;background:none;padding:0 2px;font-size:.95rem}.say.na{opacity:.35}
"""
