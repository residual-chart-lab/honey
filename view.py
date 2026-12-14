"""Render 16 selectable, offline views using the same notebook and reader as the CLI."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from specimen import WORDS,walk,masks,reference,peek
ROOT=Path(__file__).resolve().parent
states=[walk(w)[0] for w in WORDS]

def draw(i,m):
    s=states[i]
    w=WORDS[i]
    v=peek(s,"moving",m)
    h=reference(w,m)
    dots=""
    for n,c in enumerate(w,1):
        on=c in m
        dots+=f'<div class="dot {"on" if on else ""}"><small>{n}</small><b>{c}</b><em>{reference(w[:n],m) if on else "·"}</em></div>'
    return f'<div class="path"><p>経路 {i+1}　<span>読んだ歩数の和　{h:+}</span></p><div class="strip">{dots}</div><div class="result">次の候補　{v["candidate"]} <strong>{v["value"]}</strong></div></div>'

page="""<!doctype html><html lang="ja"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>蜜 01 ｜ ふたつの道</title><style>
*{box-sizing:border-box}body{margin:auto;max-width:980px;padding:5vh 5vw;background:#101e25;color:#eff7f4;font:16px/1.7 system-ui,sans-serif}
header{display:flex;justify-content:space-between;letter-spacing:.2em;color:#ffc877;font:14px monospace}
h1{font:600 clamp(22px,4vw,36px) serif;margin:30px 0 16px}p,footer{color:#bbcece}nav{display:flex;flex-wrap:wrap;gap:7px;margin:20px 0}
nav label{padding:7px 0;text-align:center;flex:1 0 11%;border:1px solid #48626a;cursor:pointer;border-radius:6px;font:16px monospace}
input{position:absolute;opacity:0}nav label:hover{border-color:#ffc877}article{display:none}
.path{padding:15px 0 22px;border-top:1px solid #435156;display:grid;grid-template-columns:3fr 1fr;gap:12px;align-items:center;--ink:#ffcc80}
.path+.path{--ink:#85dbd2}.path p{margin:0;grid-column:span 2;color:var(--ink)}span{color:#b5c5cb;font-size:14px}
.strip{display:flex;gap:4px;justify-content:space-between}.dot{text-align:center;flex:1;color:#9eb2ba}
small,em{display:block;font:14px monospace;padding:4px}b{background:#20323b;display:block;border-radius:6px;font:22px/2 monospace}
.on b{background:var(--ink);color:#11282e}.on em{color:var(--ink)}.result{text-align:center;font-size:14px}strong{display:block;font:36px serif;color:var(--ink)}
footer{font-size:14px;margin-top:20px}summary{cursor:pointer;color:#ffc877}
@media(max-width:580px){.path{grid-template-columns:1fr}.path p{grid-column:auto}strong{display:inline;font-size:24px}nav label{flex-basis:21%}}
"""
buttons=""
panels=""
for i,m in enumerate(masks()):
    page+=f'#m{i}:checked~main #p{i}{{display:block}}#m{i}:checked~nav [for=m{i}]{{background:#ffcf84;color:#102129}}#m{i}:focus-visible~nav [for=m{i}]{{outline:2px solid white}}'
    buttons+=f'<label for=m{i}>{m or "なし"}</label>'
    panels+=f'<article id=p{i}>{draw(0,m)}{draw(1,m)}</article>'
page+="""</style><header>蜜　/　HONEY　01 <span>8 STEPS</span></header>
<h1>どの頂点に来たとき、読む？</h1>
<p>二手目と三手目だけが入れ替わる。最後の姿勢はどちらも ADBC。<br>下から読む頂点の組を選んでみよう。まず AB、次に ABC。</p>"""
for i,m in enumerate(masks()):
    page+=f'<input type=radio id=m{i} name=choice {"checked" if m=="AB" else ""}>'
page+=f'<nav>{buttons}</nav><main>{panels}</main>'
page+="""<footer>上の数字は手順、色のついた文字が読んだ頂点。下の数字はその時点までの有向歩数の和。<br>
各経路の最後の一枚を残して、前の九枚は掃除済み。候補は掃除後の状態から計算し、図の途中経過は比較用に元の経路から再計算した。
<details><summary>どうやって読んだ？</summary>位相は毎手 0 → 1 → 2 → 0 と進む。選んだ頂点に来たときだけ、前に読んだ位相から短い向きにたどる。二歩進んだ位置は一歩戻った位置と重なる。合計を3で割って最寄りの整数に丸め、D（風）→ B（光）→ C（海）の順に、負なら逆に進む。これは試作で選んだ候補の出し方。接合するかは使い手が決める。</details></footer></html>"""
(ROOT/"view.html").write_text(page,encoding="utf-8")
