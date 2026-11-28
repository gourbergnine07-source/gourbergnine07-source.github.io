"""Genera le pagine ricetta del sito dal cookbook.json di Tavolata.
I testi fissi di ogni lingua si ricavano dalla pagina esistente della cassoeula
(modello); il controllo 'check' rigenera le pagine esistenti e le confronta."""
import unicodedata
import json, re, sys, html, os, urllib.parse
SITE = '/home/claude/gourbergnine07-source.github.io/ricette'
CB = json.load(open('/home/claude/rork-tavolata/ios-tavolata/Tavolata/Resources/cookbook.json'))['recipes']
LANGS = ['it', 'en', 'fr', 'es', 'pt', 'de', 'ja', 'zh']
BASE = 'https://gourbergnine07-source.github.io/ricette/'
MODEL = 'cassoeula'
CITY_NAME = {}  # id -> nome italiano (i nomi delle città restano in italiano)

def esc(s): return html.escape(s, quote=True)
def path(l, rid): return f'{rid}.html' if l == 'it' else f'{l}/{rid}.html'
def T(x, l): return x[l]

UNITS = {}  # l -> (h, min)
def fmt(l, m):
    h, mi = UNITS[l]
    a, b = divmod(m, 60)
    if a and b: return f'{a} {h} {b} {mi}'
    if a: return f'{a} {h}'
    return f'{b} {mi}'
def iso(m):
    a, b = divmod(m, 60); return f'PT{a}H{b}M'

def load_model(l):
    p = open(os.path.join(SITE, path(l, MODEL)), encoding='utf-8').read()
    r = next(x for x in CB if x['id'] == MODEL)
    return p, r

UI = {}
def learn(l):
    p, r = load_model(l)
    u = {}
    g = lambda pat: re.search(pat, p, re.S).group(1)
    name = T(r['name'], l)
    title = html.unescape(g(r'<title>(.*?)</title>'))
    u['title'] = title.replace(name, '{N}').replace('Milano', '{C}')
    u['phrase'] = u['title'].replace('{N} – ', '').replace(' | Tavolata', '')  # «ricetta tradizionale di {C}»
    u['kw'] = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', p).group(1))['keywords'].replace(name, '{N}').replace('Milano', '{C}')
    u['cuisine'] = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', p).group(1))['recipeCuisine']
    facts = re.findall(r'<span>(.*?)</span><b>(.*?)</b>', g(r'(<div class="facts">.*?</div></div>)'))
    u['f_serv'], u['f_prep'], u['f_cook'], u['f_diff'] = [f[0] for f in facts]
    u['diff_medium'] = facts[3][1]
    m = re.match(r'2 (.+) 40 (.+)', facts[2][1]); UNITS[l] = (m.group(1), m.group(2))
    u['allerg_label'] = g(r'<p class="small">(.*?): ')
    # pezzi fissi della pagina: tutto tra i blocchi variabili
    u['raw'] = p
    UI[l] = u

def learn_maps():
    """Etichette di difficoltà, riposo e allergeni ricavate dalle pagine esistenti."""
    for l in LANGS:
        u = UI[l]; u['diff'] = {}; u['allerg'] = {}
        for r in CB:
            f = os.path.join(SITE, path(l, r['id']))
            if not os.path.exists(f): continue
            p = open(f, encoding='utf-8').read()
            facts = re.findall(r'<span>(.*?)</span><b>(.*?)</b>', re.search(r'(<div class="facts">.*?</div></div>)', p).group(1))
            u['diff'][r['difficulty']] = facts[-1][1]
            if r['restMin'] and r['cookMin']: u['f_rest'] = facts[3][0]
            labels = re.search(r'<p class="small">[^:]*: (.*?)</p>', p).group(1)
            labels = labels.split(', ') if labels else []
            for k, v in zip(r['allergens'], labels): u['allerg'][k] = v

def city_recipes(city): return [x for x in CB if x['city'] == city]

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')

def card(l, x, prefix=''):
    n = T(x['name'], l)
    return (f'<a class="card" href="{x["id"]}.html" data-n="{esc(norm(n + " " + CITY_NAME[x["city"]]))}">'
            f'<div class="ph"><img src="{prefix}img/{x["id"]}.png" alt="{esc(n)}" loading="lazy" width="300" height="300"></div>'
            f'<div class="tx"><b>{esc(n)}</b><span>{fmt(l, x["prepMin"] + x["cookMin"])} · {UI[l]["diff"][x["difficulty"]]}</span></div></a>')

def render(l, r):
    u = UI[l]; p = u['raw']; m = next(x for x in CB if x['id'] == MODEL)
    pre = '' if l == 'it' else '../'
    name, city = T(r['name'], l), CITY_NAME[r['city']]
    fact, tip = T(r['fact'], l), T(r['tip'], l)
    title = u['title'].replace('{N}', name).replace('{C}', city)
    phrase = u['phrase'].replace('{C}', city)
    desc = f'{name}: {phrase}. {fact}'
    def sub(pat, new):
        nonlocal p
        p2 = re.sub(pat, lambda _: new, p, count=1, flags=re.S)
        assert p2 != p or re.search(pat, p, re.S).group(0) == new, pat
        p = p2
    sub(r'<title>.*?</title>', f'<title>{esc(title)}</title>')
    sub(r'<meta name="description" content=".*?">', f'<meta name="description" content="{esc(desc)}">')
    sub(r'<meta property="og:title" content=".*?">', f'<meta property="og:title" content="{esc(name)} – {city}">')
    sub(r'<meta property="og:description" content=".*?">', f'<meta property="og:description" content="{esc(desc)}">')
    ings = [(T(i['name'], l), T(i['amount'], l)) for i in r['ingredients']]
    ld = {"@context": "https://schema.org", "@type": "Recipe", "name": name, "image": [BASE + f'img/{r["id"]}.png'],
          "description": desc, "recipeCuisine": u['cuisine'], "recipeYield": str(r['servings']),
          "recipeIngredient": [(f'{a} {n}' if l not in ('ja', 'zh') else f'{a} {n}') for n, a in ings],
          "keywords": u['kw'].replace('{N}', name).replace('{C}', city),
          "recipeInstructions": [{"@type": "HowToStep", "text": T(s['text'], l)} for s in r['steps']],
          "author": {"@type": "Organization", "name": "Tavolata"}, "inLanguage": l if l != 'zh' else json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', u['raw']).group(1))['inLanguage'],
          "prepTime": iso(r['prepMin'])}
    if r['cookMin']: ld["cookTime"] = iso(r['cookMin'])
    ld["totalTime"] = iso(r['prepMin'] + r['cookMin'] + r['restMin'])
    sub(r'<script type="application/ld\+json">.*?</script>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>')
    # canonical/alternate/og:url/select: sostituzione dell'id del modello
    for pat in [r'<link rel="canonical".*?<link rel="icon"', r'<meta property="og:url" content=".*?">', r'<select class="lang".*?</select>']:
        blk = re.search(pat, p, re.S).group(0); sub(re.escape(blk), blk.replace(f'{MODEL}.html', f'{r["id"]}.html'))
    sub(r'<meta property="og:image" content=".*?">', f'<meta property="og:image" content="{BASE}img/{r["id"]}.png">')
    crumb = re.search(r'<div class="crumb">(<a href="index.html">.*?</a>) › .*?</div>', p).group(1)
    sub(r'<div class="crumb">.*?</div>', f'<div class="crumb">{crumb} › {city}</div>')
    tag = re.search(r'<div class="tag">(.*?)Milano</div>', u['raw']).group(1)
    sub(r'<div class="tag">.*?</div>', f'<div class="tag">{tag}{city}</div>')
    sub(r'<h1>.*?</h1>', f'<h1>{esc(name)}</h1>')
    sub(r'<p class="lead">.*?</p>', f'<p class="lead">{esc(fact)}</p>')
    facts = [(u['f_serv'], str(r['servings'])), (u['f_prep'], fmt(l, r['prepMin'])), ] + ([(u['f_cook'], fmt(l, r['cookMin']))] if r['cookMin'] else [])
    if r['restMin']: facts.append((u['f_rest'], fmt(l, r['restMin'])))
    facts.append((u['f_diff'], u['diff'][r['difficulty']]))
    sub(r'<div class="facts">.*?</div></div>', '<div class="facts">' + ''.join(f'<div><span>{a}</span><b>{b}</b></div>' for a, b in facts) + '</div>')
    sub(r'<p class="small">.*?</p>', f'<p class="small">{u["allerg_label"]}: ' + ', '.join(u['allerg'][a] for a in r['allergens']) + '</p>')
    pin_desc = urllib.parse.quote(title, safe='')
    url = urllib.parse.quote(BASE + path(l, r['id']), safe='')
    media = urllib.parse.quote(BASE + f'img/{r["id"]}.png', safe='')
    sub(r'<div class="pic">.*?</div>', f'<div class="pic"><img src="{pre}img/{r["id"]}.png" alt="{esc(name)}" width="440" height="440">'
        + re.sub(r'href="[^"]*"', f'href="https://www.pinterest.com/pin/create/button/?url={url}&media={media}&description={pin_desc}"', re.search(r'<a class="pin".*?</a>', p).group(0), count=1) + '</div>')
    sub(r'<ul>.*?</ul>', '<ul>' + ''.join(f'<li><b>{esc(n)}</b> · {esc(a)}</li>' for n, a in ings) + '</ul>')
    sub(r'<ol>.*?</ol>', '<ol>' + ''.join(f'<li>{esc(T(s["text"], l))}</li>' for s in r['steps']) + '</ol>')
    box = re.search(r'<div class="box"><b>(.*?)</b> ', p).group(1)
    sub(r'<div class="box">.*?</div>', f'<div class="box"><b>{box}</b> {esc(tip)}</div>')
    others = [x for x in city_recipes(r['city']) if x['id'] != r['id']][:4]
    h = re.search(r'<h2 class="h">([^<]*Milano[^<]*)</h2><div class="grid">', u['raw']).group(1).replace('Milano', city)
    sub(r'<h2 class="h">[^<]*</h2><div class="grid">.*?</main>',
        f'<h2 class="h">{h}</h2><div class="grid">' + ''.join(card(l, x, pre) for x in others) + '</div></main>')
    return p

def setup():
    for x in CB: CITY_NAME.setdefault(x['city'], None)
    it = json.load(open('/home/claude/rork-tavolata/ios-tavolata/Tavolata/Resources/it.json'))
    for c in CITY_NAME: CITY_NAME[c] = it.get(f'city.{c}') or c.capitalize()
    for l in LANGS: learn(l)
    learn_maps()

if __name__ == '__main__':
    setup()
    mode = sys.argv[1]
    ids = sys.argv[2:]
    bad = 0; n = 0
    for r in CB:
        if ids and r['id'] not in ids: continue
        for l in LANGS:
            f = os.path.join(SITE, path(l, r['id']))
            out = render(l, r)
            if mode == 'check':
                if not os.path.exists(f): continue
                n += 1
                cur = open(f, encoding='utf-8').read()
                if cur != out:
                    bad += 1
                    if bad <= 3 or bad % 25 == 0:
                        i = next(k for k in range(min(len(cur), len(out))) if cur[k] != out[k])
                        print('DIFF', l, r['id'], '\n  cur:', cur[i-80:i+120], '\n  new:', out[i-80:i+120])
            else:
                open(f, 'w', encoding='utf-8').write(out); n += 1
    print(mode, n, 'pagine,', bad, 'diverse')
