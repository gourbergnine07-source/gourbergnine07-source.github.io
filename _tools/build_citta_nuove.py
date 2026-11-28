import re, os, sys
sys.argv = ['x', 'none']
exec(open('gen.py').read().split("if __name__")[0])
from PIL import Image
setup()
NEW = [x for x in CB if x['city'] in ('aosta', 'torino')]
ASSETS = '/home/claude/rork-tavolata/ios-tavolata/Tavolata/Assets.xcassets'
for r in NEW:
    for l in LANGS:
        open(os.path.join(SITE, path(l, r['id'])), 'w', encoding='utf-8').write(render(l, r))
    im = Image.open(f'{ASSETS}/dish_{r["dishId"]}.imageset/dish_{r["dishId"]}.png').convert('RGBA')
    w = round(im.width * 600 / im.height)
    im.resize((w, 600), Image.LANCZOS).quantize(256, method=Image.Quantize.FASTOCTREE).save(f'{SITE}/img/{r["id"]}.png', optimize=True)
# indice: chip e sezione dopo Milano
for l in LANGS:
    f = os.path.join(SITE, 'index.html' if l == 'it' else f'{l}/index.html')
    p = open(f, encoding='utf-8').read()
    pre = '' if l == 'it' else '../'
    for city in ('torino', 'aosta'):  # inseriti in ordine inverso dopo Milano
        if f'data-city="{city}"' in p: continue
        p = p.replace('<button class="chip" data-c="milano" aria-pressed="false">Milano</button>',
                      '<button class="chip" data-c="milano" aria-pressed="false">Milano</button>'
                      f'<button class="chip" data-c="{city}" aria-pressed="false">{CITY_NAME[city]}</button>', 1)
        sec = re.search(r'<section data-city="milano">.*?</section>', p, re.S).group(0)
        head = re.search(r'<h2 class="sec">Milano (<small>.*?</small>)</h2>', sec).group(1)
        new = (f'<section data-city="{city}"><h2 class="sec">{CITY_NAME[city]} {head}</h2><div class="grid">'
               + ''.join(card(l, x, pre) for x in city_recipes(city)) + '</div></section>')
        p = p.replace(sec, sec + new, 1)
    open(f, 'w', encoding='utf-8').write(p)
# sitemap
sm = '/home/claude/gourbergnine07-source.github.io/sitemap.xml'
s = open(sm).read()
add = ''.join(f'<url><loc>{BASE}{path(l, r["id"])}</loc><lastmod>2026-11-28</lastmod></url>\n' for l in LANGS for r in NEW if BASE + path(l, r['id']) not in s)
s = s.replace('</urlset>', add + '</urlset>')
open(sm, 'w').write(s)
print(len(NEW), 'ricette')
