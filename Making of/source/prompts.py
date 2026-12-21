"""Create a zero-server record of the exact creative prompts and their inputs."""

from pathlib import Path
from html import escape
import json

d = Path(__file__).resolve().parents[1] / "prompts"
records = json.loads((d / "requests.json").read_text(encoding="utf-8"))
guide = [
    (
        "From table to mill",
        "Each input had one job. The escapement gave us the enamel and brass, the ball gave us the moving reflection and the old tower suggested a larger room.",
    ),
    (
        "The discarded belt",
        "The laces took all the attention. We wanted to see a material stretch across a growing tear. This concept stayed out of the film and the belt model kit.",
    ),
    (
        "Reinforced rubber",
        "The pale cords are easy to follow against the black rubber. In the animation, they stretch and snap at different times.",
    ),
    (
        "A circle in the same place",
        "The rotating hub gives way to a circular gauge. We kept the green spoke and brass finish in view to tie the shots together.",
    ),
    (
        "Stay with the union",
        "We used the end of the gauge shot to locate a joint we could follow into the next close-up. The window bends through the last amber drop.",
    ),
    (
        "Back into the pit",
        "The last reference combined the moving wheel with three pieces of earlier work. In the 3D scene we added the failing floor and the returning ball.",
    ),
]
lines = [
    """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Making Yield | Image prompts</title>
<style>
@font-face{font-family:h;src:url('../fonts/BarlowCondensed-SemiBold.ttf')}@font-face{font-family:b;src:url('../fonts/OldStandard-Regular.ttf')}
*{box-sizing:border-box}html{background:#071c19;color:#f5f0e4}body{margin:auto;max-width:1640px;padding:2.75vw 5.5vw 6vw;font:21px/1.4 b,Georgia,serif}h1,h2,nav,a,small,summary,button,.index{font:normal 20px/1.15 h,system-ui,sans-serif;text-transform:uppercase;letter-spacing:.035em}a,small,.index,summary{color:#eabb76}a{text-underline-offset:4px}h1,h2{letter-spacing:-.02em;line-height:1.02}h1{font-size:clamp(45px,7vw,96px);margin:48px 0 24px}h2{font-size:clamp(33px,3.25vw,60px);margin:17px 0 26px}nav,header,.flex{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:22px}header{border-bottom:1px solid #456960;padding:18px 0}nav{justify-content:flex-start;padding:23px 0 30px}nav a{font-size:19px}article{border-top:1px solid #456960;padding:52px 0;scroll-margin:12px}.top{display:grid;grid-template-columns:1fr 1.48fr;gap:4.4%;align-items:start}.refs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px}img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}p{max-width:790px;color:#c5d7cf}figure{margin:0}figcaption{margin-top:12px}summary{cursor:pointer;padding:16px 0}details{border-top:1px solid #294740;margin-top:27px}button{cursor:pointer;background:#eabb76;color:#061411;padding:12px 18px;border:none}pre{margin:22px 0;white-space:pre-wrap;font:19px/1.65 system-ui,sans-serif;max-width:1050px;overflow-wrap:anywhere}.quoted{padding:30px 35px;background:#102e28}small{font-size:17px}.muted{color:#c0d2c9}*:focus-visible{outline:3px solid #ffd996;outline-offset:4px}
@media(max-width:880px){.top{grid-template-columns:1fr;gap:27px}.quoted{padding:18px}.refs{max-width:620px}body{font-size:19px}.index{font-size:18px}pre{font-size:17px}article{padding:35px 0}}
</style><header id="start"><span class="index">Yield &nbsp; / &nbsp; Under Load</span><a href="../index.html">Open slides ↗</a></header>
<h1>The image prompts</h1>
<p>Six stills guided the design of five scenes. This is the original wording, including the discarded belt idea. Each strip shows the actual inputs in order. Select an image to open it on its own.</p>
<p>The moving shots were animated in 3D. These concept images appear only in the production notes.</p>
<nav>"""
]
for i, item in enumerate(records, 1):
    lines.append(f'<a href="#i{i}">{i:02d} &nbsp; {escape(item["title"])}</a>')
lines.append("</nav>")
for i, (item, (title, desc)) in enumerate(zip(records, guide), 1):
    assert (d.parent / "images" / item["result"]).exists()
    refs = []
    for j, key in enumerate(item["images"], 1):
        assert (d / "inputs" / key).exists() and Path(key).name == key
        refs.append(
            f'<a href="inputs/{escape(key)}" title="{escape(key)}"><img src="inputs/{escape(key)}" alt="Input {j} for {escape(title)}"><small>{j:02d}</small></a>'
        )
    state = "Discarded concept" if item["status"] == "discarded" else "Concept image"
    mdl = escape(item["model"])
    lines.append(f"""<article id="i{i}"><div class="top"><div><small>{i:02d} &nbsp; / &nbsp; {escape(item["title"])}</small><h2>{escape(title)}</h2><p>{escape(desc)}</p>
    <small class="muted">Inputs in prompt order</small><div class="refs">{"".join(refs)}</div></div>
    <figure><a href="../images/{item["result"]}"><img src="../images/{item["result"]}" alt="{escape(title)}"></a>
    <figcaption class="flex"><small>{state}</small><small class="muted">GPT Image 2.6 Sunburst &nbsp; / &nbsp; {item["resolution"]}</small></figcaption></figure></div>
    <details><summary>Read the full prompt</summary><div class="quoted"><div class="flex"><small>{mdl} &nbsp; / &nbsp; {item["operation"]} &nbsp; / &nbsp; {item["aspect_ratio"]}</small><button data-id="prompt-{i}">Copy prompt</button></div><pre id="prompt-{i}">{escape(item["prompt"])}</pre><a href="#start">Back to the list ↑</a></div></details></article>""")
lines.append("""<a href="requests.json" download>Download the six requests</a>
<script>for(const btn of document.querySelectorAll('button'))btn.onclick=async()=>{
const node=document.getElementById(btn.dataset.id);try{await navigator.clipboard.writeText(node.textContent);btn.textContent='Copied'}catch(e){const range=document.createRange();range.selectNodeContents(node);const s=getSelection();s.removeAllRanges();s.addRange(range);btn.textContent='Selected for copying'}
}</script></html>""")
(d / "index.html").write_text("\n".join(lines), encoding="utf-8", newline="\n")
