#!/usr/bin/env python3
"""Google Scholar via camofox-browser."""
import argparse, json, os, time
from pathlib import Path
from urllib.parse import urlencode, quote_plus

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV = ROOT / ".env"


def load_env(path=DEFAULT_ENV):
    p = Path(path).expanduser()
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Camofox:
    def __init__(self):
        self.base = os.getenv('CAMOFOX_URL', 'http://127.0.0.1:9377').rstrip('/')
        self.key = os.getenv('CAMOFOX_API_KEY', '')
        self.user = os.getenv('GS_USER_ID', 'google-scholar-camofox')
        self.session = os.getenv('GS_SESSION_KEY', 'google-scholar')
        self.timeout = float(os.getenv('GS_TIMEOUT', '45'))
        self.delay = float(os.getenv('GS_DELAY', '1'))
        self.http = requests.Session()

    def headers(self, auth=False):
        h = {'content-type': 'application/json'}
        if auth and self.key:
            h['Authorization'] = 'Bearer ' + self.key
        return h

    def create_tab(self, url):
        r = self.http.post(self.base + '/tabs', headers=self.headers(), json={
            'userId': self.user, 'sessionKey': self.session, 'url': url
        }, timeout=self.timeout)
        r.raise_for_status()
        time.sleep(self.delay)
        return r.json()['tabId']

    def navigate(self, tab, url):
        r = self.http.post(self.base + f'/tabs/{tab}/navigate', headers=self.headers(), json={
            'userId': self.user, 'url': url
        }, timeout=self.timeout)
        r.raise_for_status()
        time.sleep(self.delay)

    def evaluate(self, tab, expression):
        if not self.key:
            raise SystemExit('CAMOFOX_API_KEY is required')
        r = self.http.post(self.base + f'/tabs/{tab}/evaluate', headers=self.headers(auth=True), json={
            'userId': self.user, 'expression': expression
        }, timeout=self.timeout)
        r.raise_for_status()
        return r.json().get('result')

    def close_tab(self, tab):
        self.http.delete(self.base + f'/tabs/{tab}?userId={quote_plus(self.user)}', timeout=self.timeout)


EXTRACT_JS = r"""
(() => {
  const abs = h => h ? new URL(h, location.href).href : '';
  const txt = e => (e?.textContent || '').replace(/\s+/g, ' ').trim();
  const qp = (h, k) => { try { return new URL(abs(h)).searchParams.get(k) || ''; } catch { return ''; } };
  const captcha = !!document.querySelector('#gs_captcha_ccl') || /not a robot|unusual traffic/i.test(document.body.innerText || '');
  const start = +(new URL(location.href).searchParams.get('start') || 0);
  const results = [...document.querySelectorAll('#gs_res_ccl .gs_r.gs_or.gs_scl')].map((item, i) => {
    const title = item.querySelector('.gs_rt a');
    const full = item.querySelector('.gs_ggs a, .gs_or_ggsm a');
    const cited = item.querySelector('a[href*="cites="]');
    const related = item.querySelector('a[href*="related:"]');
    const versions = item.querySelector('a[href*="cluster="]');
    const relatedUrl = abs(related?.getAttribute('href'));
    const relatedId = (relatedUrl.match(/related:([^:]+):scholar\.google\.com/) || [,''])[1];
    return {
      n: start + i + 1,
      title: txt(title || item.querySelector('.gs_rt')).replace(/^\[[^\]]+\]\s*/, ''),
      url: abs(title?.getAttribute('href')),
      meta: txt(item.querySelector('.gs_a')),
      snippet: txt(item.querySelector('.gs_rs')),
      dataCid: item.getAttribute('data-cid') || '',
      fullText: { label: txt(full), url: abs(full?.getAttribute('href')) },
      citedBy: { text: txt(cited), url: abs(cited?.getAttribute('href')), id: qp(cited?.getAttribute('href'), 'cites') },
      related: { url: relatedUrl, id: relatedId },
      versions: { text: txt(versions), url: abs(versions?.getAttribute('href')), id: qp(versions?.getAttribute('href'), 'cluster') }
    };
  });
  return {
    ok: !captcha,
    captcha,
    url: location.href,
    totalText: txt(document.querySelector('#gs_ab_md')),
    parentTitle: txt(document.querySelector('#gs_res_ccl_top h2 a, h2 a')),
    start,
    count: results.length,
    results
  };
})()
"""


def scholar_url(**params):
    params = {k: v for k, v in params.items() if v not in (None, '', False)}
    return os.getenv('GS_BASE_URL', 'https://scholar.google.com/scholar') + '?' + urlencode(params)


def common(args, **params):
    params.setdefault('hl', args.hl or os.getenv('GS_HL', 'en'))
    params.setdefault('num', args.num or os.getenv('GS_NUM', '10'))
    if args.start:
        params['start'] = args.start
    if args.sort == 'date':
        params['scisbd'] = '1'
    return params


def page(args, url):
    cf = Camofox()
    tab = args.tab_id or cf.create_tab(url)
    if args.tab_id:
        cf.navigate(tab, url)
    data = cf.evaluate(tab, EXTRACT_JS)
    data['tabId'] = tab
    if not args.keep_tab and not args.tab_id:
        cf.close_tab(tab)
    return data


def output(data, fmt):
    if fmt == 'json':
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    if data.get('captcha'):
        print('CAPTCHA')
        return
    print(data.get('totalText') or data.get('url'))
    if data.get('parentTitle'):
        print('For: ' + data['parentTitle'])
    for r in data['results']:
        ft = r['fullText']['url']
        ids = f"dataCid={r['dataCid']} citesId={r['citedBy']['id']} clusterId={r['versions']['id']}"
        print(f"{r['n']}. {r['title']}")
        print(f"   {r['meta']}")
        print(f"   {ids}" + (f" | {r['fullText']['label']}: {ft}" if ft else ''))
        if r['url']:
            print(f"   url={r['url']}")


def cmd_search(args):
    output(page(args, scholar_url(**common(args, q=' '.join(args.query), as_sdt='0,5'))), args.format)


def cmd_advanced(args):
    params = common(args, q=' '.join(args.query), as_sdt='0,5')
    for attr, key in [('author','as_sauthors'), ('publication','as_publication'), ('year_from','as_ylo'), ('year_to','as_yhi'), ('exact','as_epq'), ('or_words','as_oq'), ('exclude','as_eq')]:
        value = getattr(args, attr)
        if value:
            params[key] = value
    if args.title_only:
        params['as_occt'] = 'title'
    output(page(args, scholar_url(**params)), args.format)


def cmd_cited_by(args):
    params = common(args, cites=args.cites_id, as_sdt='2005', sciodt='0,5')
    if args.within:
        params['q'] = args.within
    output(page(args, scholar_url(**params)), args.format)


def cmd_related(args):
    output(page(args, scholar_url(**common(args, q=f'related:{args.data_cid}:scholar.google.com/', as_sdt='0,5'))), args.format)


def cmd_versions(args):
    output(page(args, scholar_url(**common(args, cluster=args.cluster_id, as_sdt='0,5'))), args.format)


def cmd_bibtex(args):
    cf = Camofox()
    tab = args.tab_id or cf.create_tab('https://scholar.google.com/')
    info = cf.evaluate(tab, f"""
(async () => {{
  const r = await fetch('https://scholar.google.com/scholar?q=info:{args.data_cid}:scholar.google.com/&output=cite', {{credentials:'include'}});
  const d = new DOMParser().parseFromString(await r.text(), 'text/html');
  const a = [...d.querySelectorAll('#gs_citi a')].find(x => x.textContent.trim() === 'BibTeX');
  return {{bibtexUrl: a ? a.href : ''}};
}})()
""")
    if not info.get('bibtexUrl'):
        raise SystemExit('bibtex_not_found')
    cf.navigate(tab, info['bibtexUrl'])
    bib = cf.evaluate(tab, 'document.body.innerText || document.body.textContent || ""')
    if not args.keep_tab and not args.tab_id:
        cf.close_tab(tab)
    if args.format == 'json':
        print(json.dumps({'dataCid': args.data_cid, 'bibtexUrl': info['bibtexUrl'], 'bibtex': bib}, ensure_ascii=False, indent=2))
    else:
        print(bib)


def main():
    p = argparse.ArgumentParser(prog='gs.py')
    p.add_argument('--env', default=str(DEFAULT_ENV))
    p.add_argument('--format', choices=['text', 'json'], default='text')
    p.add_argument('--tab-id')
    p.add_argument('--keep-tab', action='store_true')
    p.add_argument('--hl')
    p.add_argument('--num')
    p.add_argument('--start', type=int, default=0)
    p.add_argument('--sort', choices=['relevance', 'date'], default='relevance')
    sub = p.add_subparsers(dest='cmd', required=True)

    s = sub.add_parser('search'); s.add_argument('query', nargs='+'); s.set_defaults(fn=cmd_search)
    a = sub.add_parser('advanced'); a.add_argument('query', nargs='*'); a.add_argument('--author'); a.add_argument('--publication'); a.add_argument('--year-from'); a.add_argument('--year-to'); a.add_argument('--exact'); a.add_argument('--or-words'); a.add_argument('--exclude'); a.add_argument('--title-only', action='store_true'); a.set_defaults(fn=cmd_advanced)
    c = sub.add_parser('cited-by'); c.add_argument('cites_id'); c.add_argument('--within'); c.set_defaults(fn=cmd_cited_by)
    r = sub.add_parser('related'); r.add_argument('data_cid'); r.set_defaults(fn=cmd_related)
    v = sub.add_parser('versions'); v.add_argument('cluster_id'); v.set_defaults(fn=cmd_versions)
    b = sub.add_parser('bibtex'); b.add_argument('data_cid'); b.set_defaults(fn=cmd_bibtex)

    args = p.parse_args()
    load_env(args.env)
    args.fn(args)


if __name__ == '__main__':
    main()
