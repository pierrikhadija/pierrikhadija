"""Disegna assets/activity.svg: attività degli ultimi 6 mesi (quadratini blu/viola) + lab notes."""
import datetime, html, json, os, urllib.request

USER = os.environ.get("GH_USER", "pierrikhadija")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
WEEKS = 26

def fetch_counts():
    if not TOKEN:
        return {}
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
          weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    try:
        data = json.load(urllib.request.urlopen(req, timeout=20))
    except Exception as err:
        print("contributions not available:", err)
        return {}
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}

def level(n):
    return 0 if n == 0 else 1 if n < 2 else 2 if n < 4 else 3 if n < 7 else 4

def build(counts):
    BG, LINE, INK, MUT, SOFT, BLUE, VIOL = "#0a0b14", "#262b45", "#ecebff", "#8d91ad", "#b9bcd6", "#7b8cff", "#a970ff"
    MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
    cols = ["#1a1e3a", "#2c3477", "#4a5fd0", "#7b8cff", "#a970ff"]
    W, H = 591, 500
    today = datetime.date.today()
    end = today + datetime.timedelta(days=(5 - today.weekday()) % 7)  # sabato della settimana corrente
    start = end - datetime.timedelta(days=WEEKS * 7 - 1)
    cell, gap, x0, y0 = 14, 4, 30, 78
    rects, active = [], 0
    for w in range(WEEKS):
        for d in range(7):
            day = start + datetime.timedelta(days=w * 7 + d)
            if day > today:
                continue
            n = counts.get(day.isoformat(), 0)
            active += n > 0
            rects.append(f'<rect class="c" x="{x0+w*(cell+gap)}" y="{y0+d*(cell+gap)}" width="{cell}" height="{cell}" rx="2" '
                         f'fill="{cols[level(n)]}" style="animation-delay:{w*0.03:.2f}s"/>')
    gy = y0 + 7 * (cell + gap) + 18
    legend = "".join(f'<rect x="{W-30-40-4*14+i*14}" y="{gy-10}" width="10" height="10" rx="2" fill="{c}"/>' for i, c in enumerate(cols[1:]))
    notes = [("debugging in heels since 2020", VIOL), ("method before code, order before haste", SOFT),
             ("my contribution graph is in its minimalist era", SOFT), ("my Postman collections are tidier than my desk", SOFT),
             ("soldering more than I should", SOFT)]
    ny = gy + 52
    note_svg = "".join(f'<text class="m" x="30" y="{ny+44+i*26}" font-size="14" fill="{c}">· {html.escape(t)}</text>' for i, (t, c) in enumerate(notes))
    def head(y, t, c):
        return (f'<rect x="30" y="{y-11}" width="12" height="12" fill="{BLUE}"/>'
                f'<text class="m" x="54" y="{y}" font-size="17" font-weight="700" fill="{INK}">{t}</text>'
                f'<text class="m" x="{54+len(t)*10.4+12}" y="{y}" font-size="14" fill="{MUT}">{c}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Activity in the last 6 months ({active} active days) and lab notes">
<style>.m{{font-family:{MONO}}}
</style>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="18" fill="{BG}" stroke="{LINE}"/>
{head(48, "activity", "git log --since=6.months")}
{"".join(rects)}
<text class="m" x="30" y="{gy}" font-size="13" fill="{MUT}">last 6 months · {active} active days</text>
<text class="m" x="{W-30-40-4*14-6}" y="{gy}" font-size="13" fill="{MUT}" text-anchor="end">less</text>{legend}
<text class="m" x="{W-30}" y="{gy}" font-size="13" fill="{MUT}" text-anchor="end">more</text>
{head(ny, "lab notes", "tail -5 notes.log")}
{note_svg}
</svg>'''


def inner(svg_text):
    """Ritorna (viewBox, contenuto) di un file svg."""
    head = svg_text[:svg_text.index(">") + 1]
    vb = head.split('viewBox="')[1].split('"')[0]
    return vb, svg_text[svg_text.index(">") + 1: svg_text.rindex("</svg>")]

def compose(parts_dir, activity_svg):
    W, PAD, G = 1200, 24, 18
    def part(name):
        with open(os.path.join(parts_dir, name + ".svg")) as f:
            return f.read()
    rows = [[("banner", part("banner"))], [("intro", part("intro"))], [("projects", part("projects"))],
            [("stack", part("stack")), ("activity", activity_svg)], [("contact", part("contact"))]]
    body, y = [], PAD
    for row in rows:
        x, rh = PAD, 0
        for name, txt in row:
            vb, content = inner(txt)
            w, h = (float(v) for v in vb.split()[2:])
            body.append(f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{vb}">{content}</svg>')
            x += w + G; rh = max(rh, h)
        y += rh + G
    H = y - G + PAD
    TW = W + 2 * PAD
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TW} {H:.0f}" width="{TW}" height="{H:.0f}" '
            f'role="img" aria-label="Khadija Pierri — GitHub profile">'
            f'<rect width="{TW}" height="{H:.0f}" rx="24" fill="#0d1117"/>' + "".join(body) + "</svg>")

if __name__ == "__main__":
    root = os.path.join(os.path.dirname(__file__), "..", "..")
    act = build(fetch_counts())
    with open(os.path.join(root, "assets", "profile.svg"), "w") as f:
        f.write(compose(os.path.join(root, "assets", "parts"), act))
