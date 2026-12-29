"""Presentation only. The illustrations use static SVG geometry and escaped labels."""

from base64 import b64encode
from html import escape
import streamlit as st

STYLE = """
<style>
[data-testid="stMainBlockContainer"]{max-width:1110px;padding:4.1rem 2.4rem 2rem}
[data-testid="stVerticalBlock"]{gap:.86rem}
[data-testid="stVerticalBlockBorderWrapper"]{box-shadow:none}
[data-testid="stForm"]{background:white}
[data-testid="stButtonGroup"] button{min-height:40px}
[data-testid="stButtonGroup"] button p{font-weight:600}
[data-testid="stWidgetLabel"] p{font-weight:600;color:#37445b}
[data-testid="stHeading"] h2{font-size:1.47rem;padding-top:.2rem}
[data-testid="stHeading"] h3{font-size:1.13rem;padding-top:.2rem}
[data-testid="stMarkdownContainer"] a{color:#42319c}
.lv-brand{display:flex;gap:11px;align-items:center;color:#1e2743;font-weight:750;font-size:22px;letter-spacing:-.8px}
.lv-brand img{display:block;width:34px;height:34px;flex-shrink:0}
.lv-brand span{font-size:14px;color:#596278;font-weight:450;letter-spacing:0;border-left:1px solid #ced0de;padding-left:14px;margin-left:4px}
.lv-hero{border-radius:19px;display:grid;grid-template-columns:1.52fr 1fr;gap:22px;align-items:center;padding:28px 34px;background:#352c87;color:white}
.lv-hero h1{color:white;font:600 clamp(1.85rem,3.4vw,2.85rem)/1.15 Georgia,serif;letter-spacing:-.8px;margin:8px 0 10px;padding:0}
.lv-hero p{max-width:555px;font-size:16px;line-height:1.55;color:#f1efff;margin:0}
.lv-kicker{font:650 12px/1.55 sans-serif;letter-spacing:1.55px;text-transform:uppercase;color:#ffe291}
.lv-hero img{width:100%;min-width:0;height:auto;display:block;max-height:141px;object-fit:contain}
.lv-step{padding:17px 10px 17px 0;border-bottom:1px solid #dedfe6}
.lv-step:first-child{padding-top:6px}
.lv-step:last-child{border:none}
.lv-step h3{font-weight:680;font-size:1.08rem;padding:0 0 .32rem;color:#242157;margin:0}
.lv-step p{font-size:1.01rem;color:#25334d;line-height:1.62;margin:0;white-space:pre-line}
.lv-box{padding:21px 23px;border-radius:15px;background:#edeafc;color:#231e55}
.lv-box b{display:block;font-size:.85rem;color:#4539ad;margin:0 0 8px}
.lv-box p{font-size:1.03rem;font-weight:550;line-height:1.55;margin:0}
.lv-stat{display:flex;flex-wrap:wrap;gap:18px 55px;padding:16px 22px;background:#edeafc;border-radius:15px}
.lv-stat strong{display:block;font-size:26px;color:#342879}
.lv-stat span{font-size:14px;color:#3d4160}
:lang(te){line-height:1.7;letter-spacing:normal}
@media(max-width:720px){
[data-testid="stMainBlockContainer"]{padding:3.6rem 1rem 1.6rem}
.lv-hero{padding:21px;grid-template-columns:1fr;gap:14px}
.lv-hero img{max-height:109px}
.lv-brand span{display:none}
.lv-step{padding:13px 0}
.lv-hero h1{font-size:1.9rem}
[data-testid="stButtonGroup"] button{padding:5px 10px}
}
</style>"""


def _svg_image(shapes, width, height, alt=""):
    """Encode only the static artwork below. Keep labels outside the SVG."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}">{shapes}</svg>')
    data = b64encode(svg.encode("utf-8")).decode("ascii")
    return (f'<img width="{width}" height="{height}" alt="{escape(alt)}" '
            f'src="data:image/svg+xml;base64,{data}">')


def brand():
    st.html(STYLE)
    mark = _svg_image("""
        <path d="M1 9Q10 9 18 15V37Q10 31 1 31Z" fill="#5142BC"/>
        <path d="M39 9Q30 9 22 15V37Q30 31 39 31Z" fill="#08796B"/>
        <circle cx="20" cy="6" r="5" fill="#EB992E"/>
    """, 40, 40)
    st.html(f'<div class="lv-brand">{mark}Lesson Studio<span>English &nbsp; / &nbsp; తెలుగు</span></div>')


def drawing(topic):
    yellow, mint, lilac = "#FFD471", "#7AE3C2", "#655CB0"

    def circle(x, y, r, fill):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'

    def label(x, y, word):
        return f'<text x="{x}" y="{y}" font-size="20" font-weight="600" fill="white" text-anchor="middle">{word}</text>'

    if topic == "fractions":
        parts = []
        for y, count, color in [(17, 2, yellow), (81, 4, mint)]:
            unit = 252 / count
            for i in range(count):
                fill = color if i < count / 2 else lilac
                parts.append(f'<rect x="{i*unit+10}" y="{y}" width="{unit-4}" height="42" rx="6" fill="{fill}"/>')
            parts.append(label(300, y+28, f"{count//2}/{count}"))
        return "".join(parts)
    if topic == "ratios":
        return "".join(circle(41+34*i, 34, 14, mint) for i in range(3)) + "".join(
            circle(41+34*i, 88, 14, yellow) for i in range(5)) + label(269,76,'3 : 5')
    if topic == "percentages":
        return "".join(f'<rect x="{i%10*13+45}" y="{i//10*13+6}" height="11" width="11" rx="2" fill="{mint if i<72 else lilac}"/>'
                       for i in range(100)) + label(245,77,"72%")
    if topic == "photosynthesis":
        return (circle(78,35,22,yellow) + '<path d="M108 48L142 64M109 29L147 40M93 62L124 89" stroke="#FFD471" stroke-width="3"/>'
                '<path d="M180 122Q161 23 294 14Q291 121 180 122" fill="#7AE3C2"/>'
                '<path d="M162 135L278 30M190 111L198 61M221 82L264 82" stroke="#147B69" stroke-width="5"/>')
    if topic == "matter":
        return "".join(circle(x+dx, y, 6, color)
                       for dx, color, points in [
                           (20,yellow,[(23+i%3*15,57+i//3*15) for i in range(9)]),
                           (124,mint,[(15,84),(30,86),(46,84),(62,84),(77,86),(21,70),(36,68),(53,70),(70,68)]),
                           (230,"#cdc9ff",[(18,28),(65,34),(42,55),(19,74),(80,66),(41,90),(77,106),(17,116),(50,120)])]
                       for x,y in points)
    return ('<path d="M30 105Q4 49 80 42Q82 100 30 105" fill="#7AE3C2"/>'
            '<path d="M91 75H130M120 65L130 75L120 85M209 75H248M238 65L248 75L238 85" stroke="white" stroke-width="3" fill="none"/>'
            + ''.join(circle(150+i*15,75-i*3,10,yellow) for i in range(4))
            + '<path d="M260 100Q251 60 299 65L311 44L323 58L339 62L321 73Q314 110 260 100" fill="#d7d0ff"/>'
            + circle(314,56,3,"#352c87"))


_ALT = {
    "fractions": ("Equal lengths shaded as 1/2 and 2/4.", "సమాన పొడవులకు 1/2, 2/4 భాగాలుగా రంగు వేశారు."),
    "ratios": ("Three green dots to five yellow dots.", "మూడు ఆకుపచ్చ చుక్కలకు ఐదు పసుపు చుక్కలు."),
    "percentages": ("72 of 100 squares are green.", "100 గళ్లలో 72 ఆకుపచ్చ రంగులో ఉన్నాయి."),
    "photosynthesis": ("Sunlight reaches a green leaf.", "పచ్చని ఆకుపై సూర్యకాంతి పడుతోంది."),
    "matter": ("Particles in a solid, liquid and gas.", "ఘన, ద్రవ, వాయు స్థితుల్లో కణాలు."),
    "food_chains": ("Energy passes from leaf to caterpillar to bird.", "శక్తి ఆకు నుంచి గొంగళిపురుగుకు, ఆపై పక్షికి చేరుతుంది."),
}


def hero(topic_id, title, note, kicker, lang):
    illustration = _svg_image(drawing(topic_id), 350, 140, _ALT[topic_id][int(lang == "te")])
    st.html(f"""<section class="lv-hero" lang="{escape(lang)}"><div>
    <div class="lv-kicker">{escape(kicker)}</div><h1>{escape(title)}</h1>
    <p>{escape(note)}</p></div>{illustration}</section>""")


def block(title, body, lang, callout=False):
    tag = "b" if callout else "h3"
    style = "lv-box" if callout else "lv-step"
    return (f'<div class="{style}" lang="{lang}"><{tag}>{escape(title)}</{tag}>'
            f'<p>{escape(body)}</p></div>')


def stats(items):
    st.html('<div class="lv-stat">' + ''.join(
        f'<div><span>{escape(label)}</span><strong>{escape(str(value))}</strong></div>'
        for label, value in items) + '</div>')
