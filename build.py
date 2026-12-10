"""Build the multilingual Cyber Neva site using only the Python standard library."""
from datetime import date, datetime, timezone, timedelta
from email.utils import format_datetime
from hashlib import sha256
from html import escape, unescape
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
from urllib.parse import quote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
LANGS = ('ru', 'en', 'zh')
BASE = 'https://cyberneva.ru'
FEEDS = {'ru': '584469834161', 'en': '870231148441', 'zh': '236944033581'}
NAMES = {'ru': 'RUS', 'en': 'ENG', 'zh': '中文'}
NEWS = {'ru': 'Новости компании', 'en': 'Company news', 'zh': '公司新闻'}
LANG_LABEL = {'ru': 'Язык', 'en': 'Language', 'zh': '语言'}
SOURCE = {'ru': 'Источник', 'en': 'Source', 'zh': '来源'}
HOME = {'ru': 'На главную', 'en': 'Home', 'zh': '首页'}
TOKENS = re.compile(r'\{\{([\w.]+)\}\}')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def layout(name):
    return (ROOT / 'layouts' / (name + '.html')).read_text(encoding='utf-8')


def render(template, values):
    return TOKENS.sub(lambda m: values[m[1]], template)


def translated(mapping, field):
    if set(mapping) != set(LANGS):
        raise ValueError(f'{field} must contain ru, en and zh')
    if any(not str(v).strip() for v in mapping.values()):
        raise ValueError(f'Empty translation in {field}')
    return mapping


def path_url(route):
    if route.endswith('.html'):
        return route
    return route.rstrip('/') + '/'


def plain(markup):
    return ' '.join(unescape(re.sub('<[^>]+>', ' ', markup)).split())


def schema_script(data):
    payload = json.dumps({'@context': 'https://schema.org', **data}, ensure_ascii=False)
    return '<script type="application/ld+json">' + payload.replace('<', r'\u003c') + '</script>'


def page_meta(routes, lang, title, description):
    links = ''.join(f'<link rel="alternate" hreflang="{key}" href="{BASE}{quote(path_url(routes[key]))}">' for key in LANGS)
    links += f'<link rel="alternate" hreflang="x-default" href="{BASE}{quote(path_url(routes["ru"]))}">'
    brand = {'ru': 'Логотип КИБЕР НЕВА', 'en': 'Cyber Neva logo', 'zh': '赛博涅瓦标志'}
    share = render(layout('share'), {'share_url': BASE + '/images/cyber-neva-share.jpg', 'share_alt': brand[lang]})
    return dict(lang=lang, page_title=escape(title), meta_description=escape(plain(description)), social_image=share, robots_meta='', structured_data='',
                canonical=BASE + quote(path_url(routes[lang])), alternates=links)


def write_text(out, name, text):
    target = out / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')


def legacy_redirect(out, rules, filename, target, label):
    # Pages also serves a static HTML file at its extensionless address.
    for alias in (filename, PurePosixPath(filename).stem):
        rules.append(f'/{alias} {target} 301')
    write_text(out, filename, '<!doctype html><meta charset="utf-8">'
               f'<link rel="canonical" href="{BASE}{quote(target)}">'
               f'<meta http-equiv="refresh" content="0;url={escape(target)}">'
               f'<a href="{escape(target)}">{escape(label)}</a>'
               f'<script>location.replace({json.dumps(target)}+location.search+location.hash)</script>')


def article_html(routes, lang, item, home, contact_block, day=None, publisher=None):
    image = item.get('image', '')
    body = item.get('body', '')
    source = item.get('source', '')
    author = escape(item.get('author', ''))
    if author and item.get('authorUrl'):
        author = f'<a href="{escape(item["authorUrl"])}">{author}</a>'
    cover = ''
    if image and not re.search(r'<(?:img|iframe|video)\b', body, re.I):
        cover = f'<img class="cover" src="{escape(image)}" alt="{escape(item.get("imageAlt") or item["title"])}">'
        if item.get('imageCaption'):
            cover = f'<figure class="news-cover">{cover}<figcaption>{escape(item["imageCaption"])}</figcaption></figure>'
    nav = []
    for key in LANGS:
        current = ' aria-current="page"' if key == lang else ''
        nav.append(f'<a href="{escape(path_url(routes[key]))}" lang="{key}" hreflang="{key}"{current}>{NAMES[key]}</a>')
    data = page_meta(routes, lang, item['title'], item['summary'])
    if day:
        article = {
            '@type': 'NewsArticle', 'mainEntityOfPage': data['canonical'],
            'headline': plain(item['title']), 'description': plain(item['summary']),
            'datePublished': day, 'inLanguage': lang, 'image': BASE + quote(image),
            'publisher': publisher,
        }
        if source:
            article['citation'] = source
        if item.get('author'):
            article['author'] = {'@type': item.get('authorType', 'Person'),
                                 'name': item['author']}
            if item.get('authorUrl'):
                article['author']['url'] = item['authorUrl']
        data['structured_data'] = schema_script(article)
    data.update(home=home, contact_block=contact_block, back_url=home + ('#news' if day else ''), back_label=NEWS[lang] if day else HOME[lang],
                language_label=LANG_LABEL[lang], language_links=''.join(nav),
                date_line=f'<time datetime="{day}">{date.fromisoformat(day):%d.%m.%Y}</time>' if day else '',
                cover=cover, summary='<div class="summary">'+item['summary']+'</div>' if item['summary'] and (not body or not day) else '',
                body=body, byline=f'<p class="byline">{author}</p>' if author else '',
                source=f'<p><a href="{escape(source)}">{SOURCE[lang]} · {escape(urlsplit(source).netloc)}</a></p>' if source else '')
    return render(layout('article'), data)


def migrated_links(s, lang, localized):
    def replace(m):
        href = unescape(m[1])
        u = urlsplit(href)
        if u.netloc and u.hostname not in ('cyberneva.ru', 'www.cyberneva.ru'):
            return m[0]
        if u.scheme and u.scheme not in ('http', 'https'):
            return m[0]
        if not href.startswith(('/', 'http://', 'https://')):
            return m[0]
        path = u.path.rstrip('/') or '/'
        if path not in localized:
            return m[0]
        route = path_url(localized[path][lang])
        return 'href="' + escape(route + ('?' + u.query if u.query else '') + ('#' + u.fragment if u.fragment else '')) + '"'
    return re.sub(r'\bhref="([^"]*)"', replace, s)


def news_card(item, day):
    title = escape(item['title'])
    image = item.get('image', '')
    if image:
        thumbnail = '/news/thumbs/' + PurePosixPath(image).stem + '.webp'
        if (ROOT / 'assets' / thumbnail.lstrip('/')).is_file():
            image = thumbnail
    media = f'<img src="{escape(image)}" alt="{escape(item.get("imageAlt") or "")}" loading="lazy" decoding="async">' if image else ''
    url = escape(path_url(item['route']))
    return (f'<li><a href="{url}">{media}<div class="news-copy"><h3>{title}</h3>'
            f'<p>{escape(plain(item["summary"]))}</p><time datetime="{day}">{date.fromisoformat(day):%d.%m.%Y}</time></div></a></li>')


def xml(out, name, root):
    ET.indent(root)
    write_text(out, name, '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding='unicode'))


def sitemap(out, name, routes, index=False):
    root = ET.Element('sitemapindex' if index else 'urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in routes:
        elt = ET.SubElement(root, 'sitemap' if index else 'url')
        ET.SubElement(elt, 'loc').text = BASE + quote(route)
    xml(out, name, root)


def public_assets(out):
    shutil.copytree(ROOT/'assets', out, dirs_exist_ok=True)
    write_text(out, 'robots.txt', f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')


def version_frontend_assets(out):
    # HTML from each deployment must use the matching styles and scripts.
    urls = {}

    def version(url):
        if url not in urls:
            source = out / url.lstrip('/')
            content = source.read_text(encoding='utf-8')
            if source.suffix == '.css':
                content = re.sub(r'@import url\("(/css/[\w-]+\.css)"\);',
                                 lambda m: f'@import url("{version(m[1])}");', content)
            digest = sha256(content.encode('utf-8')).hexdigest()[:16]
            name = f'_static/{source.stem}.{digest}{source.suffix}'
            write_text(out, name, content)
            urls[url] = '/' + name
        return urls[url]

    reference = re.compile(r'\b(href|src)="(/(?:css/[\w-]+\.css|js/[\w-]+\.js))"')
    for page in out.rglob('*.html'):
        html = page.read_text(encoding='utf-8')
        updated = reference.sub(lambda m: f'{m[1]}="{version(m[2])}"', html)
        if updated != html:
            page.write_text(updated, encoding='utf-8')
    write_text(out, '_headers', '/_static/*\n  Cache-Control: public, max-age=31536000, immutable\n')


def language_links(routes, current):
    links=[]
    for lang in LANGS:
        selected=' aria-current="page"' if current==lang else ''
        links.append(f'<a href="{escape(path_url(routes[lang]))}" hreflang="{lang}" lang="{lang}"{selected}>{NAMES[lang]}</a>')
    return ''.join(links)


def navbar(pages, lang, nav):
    def links(labels):
        return ''.join(f'<a href="{path_url(pages[key]["routes"][lang])}">{nav["menu_"+str(number)][lang]}</a>' for key,number in labels)
    return {
        'privacy_url':path_url(pages['privacy']['routes'][lang]),
        'service_links':links([('audit',3),('cyber_defense',4),('incident_management',5),('crew_and_it_team_training',6)]),
        'product_links':links([('ups',8),('ipiv-mr',17),('segmentators_gateways',9),('cyber_firewalls',10),('vpn',11),('siem_soc',12),('uba',13)])
    }


def component_catalog(page, lang):
    labels = {key: values[lang] for key, values in page['sections']['handbook'].items()}
    template = layout('catalog-module')
    blocks = []
    for module in page['modules']:
        columns = [labels[key] for key in module['columns']]
        headings = ''.join(f'<th scope="col">{escape(label)}</th>' for label in columns)
        rows = []
        for row in module['rows']:
            if len(row) != len(columns):
                raise ValueError(f'Column count mismatch in {module["key"]}')
            cells = ''.join(f'<td data-label="{escape(label)}">{escape(value)}</td>'
                            for label, value in zip(columns[1:], row[1:]))
            rows.append(f'<tr><th scope="row">{escape(row[0])}</th>{cells}</tr>')
        drawings = ''.join(f'<a href="/images/ipiv-mr/{file}.webp">{escape(labels[key])}</a>'
                           for key, file in module['drawings'])
        blocks.append(render(template, dict(
            title=labels[module['key']+'_name'], description=labels[module['key']+'_text'],
            photo=module['image'], variants=labels['versions'], headings=headings, rows=''.join(rows),
            drawings=drawings, source=page['document']+'#page='+str(module['page']), pdf_label=labels['docs_link'])))
    return ''.join(blocks)


def power_catalog(page, lang):
    labels = {key: value[lang] for key, value in page['sections']['catalog'].items()}
    rows, choices, figures, cards = [], [], [], []
    card_template = layout('catalog-card')
    for model in page['models']:
        amps, sku = model['amps'], escape(model['sku'])
        name = escape(model['model'])
        group = escape(labels['group_pattern'].format(amps=amps))
        power = f'{model["watts"]} {labels["watt"]}'
        peak = model['peak_amps'].replace('.', ',') if lang == 'ru' else model['peak_amps']
        model_id = 'model-' + sku
        image = escape(model['image'])
        rows.append(f'<tr><th scope="row" data-label="{escape(labels["sku"])}">{sku}</th>'
                    f'<td lang="ru">{name.replace("/", "/<wbr>")}</td><td>{group}</td>'
                    f'<td data-label="{escape(labels["power"])}">{power}</td>'
                    f'<td data-label="{escape(labels["peak"])}">{peak} {labels["amp"]}</td></tr>')
        choices.append(f'<a href="#{model_id}">{amps} {labels["amp"]}</a>')
        default = ' data-default' if amps == 20 else ''
        figures.append(f'<figure id="{model_id}" data-amps="{amps}"{default}><img src="{image}" alt="{name}">'
                       f'<figcaption><strong>{amps} {labels["amp"]} · {power}</strong>'
                       f'<span>{labels["sku"]} {sku}</span></figcaption></figure>')
        cards.append(render(card_template, dict(model_id=model_id, image=image, series=labels['series'],
                            current=f'{amps} {labels["amp"]}', voltage=labels['voltage'], power=power,
                            sku_label=labels['sku'], sku=sku)))
    table = (f'<table class="product-models"><caption>{labels["table"]}</caption><thead><tr>' +
             ''.join(f'<th scope="col">{labels[k]}</th>' for k in ('sku', 'name', 'group', 'power', 'peak')) +
             '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')
    return dict(model_table=table, model_choices=''.join(choices), model_figures=''.join(figures),
                model_cards=''.join(cards),
                catalog_url=path_url(page['routes'][lang]), catalog_label=labels['catalog_link'],
                catalog_pdf=page['document'])


def build(out):
    public_assets(out)
    pages = {p.stem: read_json(p) for p in sorted((ROOT/'content/pages').glob('*.json'))}
    nav = read_json(ROOT/'content/navigation.json')
    ui = read_json(ROOT/'content/interface.json')
    catalogs = {lang: power_catalog(pages['ipiv-mr'], lang) for lang in LANGS}
    interface = {
        lang: {key: translated(value, key)[lang] for key, value in ui.items()}
        for lang in LANGS
    }
    contact_template = layout('contact')
    contacts = {lang: render(contact_template, interface[lang]) for lang in LANGS}
    publishers = {
        lang: {'@type': 'Organization', '@id': BASE + '/#organization', 'url': BASE + '/',
               'name': interface[lang]['company_name'], 'logo': BASE + '/images/cyber-neva-share.jpg'}
        for lang in LANGS
    }
    error_routes = {'ru':'/404.html', 'en':'/en/404.html', 'zh':'/zh/404.html'}
    portal_routes = {'ru':'/members/login','en':'/en/members/login','zh':'/zh/members/login'}
    localized = {r: page['routes'] for page in pages.values() for r in page['routes'].values()}
    written = {}
    def publish(route, text, lang):
        if not route.startswith('/') or route.startswith('//') or any(x in ('.','..') for x in route.split('/')) or any(x in route for x in ('?','#','\\')):
            raise ValueError(f'Invalid route: {route}')
        name = (PurePosixPath(route.lstrip('/'))/'index.html').as_posix()
        if name in written or (out/name).exists():
            raise ValueError(f'Duplicate route: {route}')
        written[name] = lang
        write_text(out,name,text)

    articles = sorted(((p.stem,read_json(p)) for p in (ROOT/'content/news').glob('*.json')), key=lambda v:(v[1]['date'],v[0]), reverse=True)
    cards = {l:[] for l in LANGS}
    feed_maps = {l:[] for l in LANGS}
    rss = {}
    for lang in LANGS:
        root = ET.Element('rss',version='2.0')
        channel = ET.SubElement(root,'channel')
        for k,v in [('title',NEWS[lang]),('link',BASE+path_url(pages['main']['routes'][lang])),('description',NEWS[lang]),('language',lang)]:
            ET.SubElement(channel,k).text=v
        rss[lang]=(root,channel)
    for key, article in articles:
        day=article['date']
        date.fromisoformat(day)
        items=translated(article['translations'],key)
        routes={lang:item['route'] for lang,item in items.items()}
        for field in ('title','summary','route','image'):
            translated({lang:item.get(field,'') for lang,item in items.items()},key+'.'+field)
        for lang,item in items.items():
            if '{{model_table}}' in item.get('body', ''):
                item = {**item, 'body': render(item['body'], catalogs[lang])}
            if not plain(re.sub(r'<a\b[^>]*>.*?</a>', '', item.get('body',''), flags=re.I | re.S)):
                raise ValueError(f'{key}/{lang}: full article text is required')
            for image in [item.get('image',''), *re.findall(r'<img\b[^>]*\bsrc="([^"]+)"',item.get('body',''))]:
                if image and (not image.startswith('/') or not (out/image[1:]).is_file()):
                    raise ValueError(f'{key}/{lang}: missing local image {image}')
            publish(routes[lang],article_html(routes,lang,item,path_url(pages['main']['routes'][lang]),contacts[lang],day,publishers[lang]),lang)
            url=path_url(routes[lang])
            feed_maps[lang].append(url)
            cards[lang].append(news_card(item,day))
            node=ET.SubElement(rss[lang][1],'item')
            when=datetime.combine(date.fromisoformat(day),datetime.min.time(),timezone(timedelta(hours=3)))
            for k,v in [('title',item['title']),('link',BASE+quote(url)),('guid',BASE+quote(url)),('pubDate',format_datetime(when)),('description',item['summary']+item.get('body',''))]:
                el=ET.SubElement(node,k)
                el.text=re.sub(r'(src|href)="(/[^"]*)"',r'\1="'+BASE+r'\2"',v) if k=='description' else v
            if item.get('image'):
                img=out/item['image'][1:]
                ET.SubElement(node,'enclosure',url=BASE+quote(item['image']),length=str(img.stat().st_size),type='image/'+('jpeg' if img.suffix.lower() in ('.jpg','.jpeg') else img.suffix[1:].lower()))
    for lang,posts in cards.items():
        sitemap(out,'sitemap-feed-'+FEEDS[lang]+'.xml',feed_maps[lang])
        xml(out,'rss-feed-'+FEEDS[lang]+'.xml',rss[lang][0])
    news_maps = ['/sitemap-feed-' + feed_id + '.xml' for feed_id in FEEDS.values()]
    sitemap(out,'sitemap-feeds.xml',news_maps,True)
    redirects=[]
    for key,page in pages.items():
        routes=translated(page['routes'],key+'.routes')
        if 'sections' not in page:
            items=translated(page['translations'],key+'.translations')
            for lang,item in items.items():
                if not all(item.get(f,'').strip() for f in ('title','summary','body')):
                    raise ValueError(f'{key}/{lang}: title, summary and body are required')
                publish(routes[lang],article_html(routes,lang,item,path_url(pages['main']['routes'][lang]),contacts[lang]),lang)
            continue
        template=layout(key)
        fields={section+'.'+k:translated(v,key+'.'+section+'.'+k) for section,values in page['sections'].items() for k,v in values.items()}
        translated(page['title'],key+'.title')
        translated(page['description'],key+'.description')
        for lang in LANGS:
            values={k:migrated_links(v[lang],lang,localized) for k,v in fields.items()}
            values.update({k:translated(v,k)[lang] for k,v in nav.items()})
            values.update(page_meta(routes,lang,page['title'][lang],page['description'][lang]))
            values.update(interface[lang])
            values.update(navbar(pages,lang,nav))
            values.update(catalogs[lang])
            if key == 'ipiv-mr':
                values['catalog_modules'] = component_catalog(page, lang)
            values.update(home=path_url(pages['main']['routes'][lang]), portal=path_url(portal_routes[lang]),
                          language_links=language_links(routes,lang), stylesheet=key)
            values['contact_block'] = contacts[lang]
            for i,l in enumerate(k for k in LANGS if k!=lang):
                values['switch_url_'+str(i)]=path_url(routes[l])
                values['switch_label_'+str(i)]=NAMES[l]
            if key == 'main':
                values['structured_data'] = schema_script({'@graph': [
                    publishers[lang],
                    {'@type': 'WebSite', '@id': BASE + '/#website', 'url': BASE + '/',
                     'name': 'КИБЕР НЕВА', 'alternateName': ['Cyber Neva', '赛博涅瓦'],
                     'inLanguage': list(LANGS), 'publisher': {'@id': publishers[lang]['@id']}},
                ]})
                previous = {'ru':'Предыдущая новость','en':'Previous news item','zh':'上一条新闻'}
                following = {'ru':'Следующая новость','en':'Next news item','zh':'下一条新闻'}
                values['news_block'] = render(layout('news'), dict(
                    heading=fields['news.btitle'][lang], cards=''.join(cards[lang]),
                    previous=previous[lang], next=following[lang]))
            doc=render(migrated_links(template,lang,localized),values)
            for old,new in page.get('anchors',{}).get(lang,{}).items():
                doc=doc.replace('<div id="'+new+'"','<span id="'+old+'"></span><div id="'+new+'"',1)
            values['content']=doc
            doc=render(layout('shell'),values)
            publish(routes[lang],doc,lang)
            if lang in page.get('legacyPages',{}):
                legacy_redirect(out, redirects, page['legacyPages'][lang], path_url(routes[lang]), page['title'][lang])
    for lang in LANGS:
        values={**interface[lang], **{k:translated(v,k)[lang] for k,v in nav.items()}}
        values.update(page_meta(portal_routes,lang,nav['menu_16'][lang],ui['invite'][lang]))
        values['robots_meta'] = '<meta name="robots" content="noindex">'
        values.update(navbar(pages,lang,nav))
        values.update(home=path_url(pages['main']['routes'][lang]),portal=path_url(portal_routes[lang]),
                      stylesheet='main',language_links=language_links(portal_routes,lang),contact_block=contacts[lang])
        values['content']=render(layout('portal'),values)
        publish(portal_routes[lang],render(layout('shell'),values),lang)

        title = values['not_found_title']
        values.update(page_meta(error_routes,lang,'404 · '+title+' · Cyber Neva',title))
        values.update(catalogs[lang], stylesheet='not-found', language_links=language_links(error_routes,lang),
                      robots_meta='<meta name="robots" content="noindex">')
        values['content'] = render(layout('404'), values)
        error_page = render(layout('shell'), values)
        write_text(out, error_routes[lang].lstrip('/'), error_page)
        # Legacy translated sections use their own directories outside /en/ and /zh/.
        if lang != 'ru':
            for name, page_lang in written.items():
                if page_lang == lang and not name.startswith(lang + '/'):
                    write_text(out, PurePosixPath(name).parent/'404.html', error_page)
    for old in ('page71604185.html','page71604197.html'):
        legacy_redirect(out, redirects, old, '/', 'Cyber Neva')
    sitemap(out,'sitemap-pages.xml',[path_url(r) for page in pages.values() for r in page['routes'].values()])
    sitemap(out,'sitemap.xml',['/sitemap-pages.xml', *news_maps],True)
    write_text(out,'_redirects','\n'.join(redirects)+'\n')
    version_frontend_assets(out)
    print(f'{len(pages)} pages, {len(articles)} news items, {len(written)} language routes')


if __name__ == '__main__':
    # A failed validation leaves the currently served build intact.
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='.build-') as scratch:
        target=Path(scratch)/'site'
        target.mkdir()
        build(target)
        dist=ROOT/'dist'
        if dist.exists():
            os.replace(dist,Path(scratch)/'previous')
        os.replace(target,dist)
