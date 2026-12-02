"""Publish posts/<name>/article.html to Telegraph (telegra.ph) and print the page URL.

article.html uses a small HTML subset: h3, h4, p, b, i, a, ul/ol/li, blockquote, img, figure, figcaption, br, hr.
Relative image paths (img_*.png) are turned into raw GitHub URLs of this commit.
The title is the first line of article_title.txt.
Env: REPO, SHA. Usage: python3 scripts/telegraph.py <name>
"""
import json, os, sys, urllib.parse, urllib.request
from html.parser import HTMLParser

ALLOWED = {'a', 'aside', 'b', 'blockquote', 'br', 'code', 'em', 'figcaption', 'figure', 'h3', 'h4', 'hr',
           'i', 'img', 'li', 'ol', 'p', 'pre', 's', 'strong', 'u', 'ul'}
VOID = {'br', 'hr', 'img'}


class ToNodes(HTMLParser):
    def __init__(self, image_base):
        super().__init__()
        self.root = {'children': []}
        self.stack = [self.root]
        self.image_base = image_base

    def handle_starttag(self, tag, attrs):
        if tag not in ALLOWED:
            return
        node = {'tag': tag}
        a = {k: v for k, v in attrs if k in ('href', 'src')}
        if 'src' in a and not a['src'].startswith('http'):
            a['src'] = self.image_base + a['src']
        if a:
            node['attrs'] = a
        self.stack[-1].setdefault('children', []).append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag in ALLOWED and tag not in VOID and len(self.stack) > 1 and self.stack[-1]['tag'] == tag:
            self.stack.pop()

    def handle_data(self, data):
        if data.strip():
            self.stack[-1].setdefault('children', []).append(data.replace('\n', ' '))


def call(method, params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen('https://api.telegra.ph/' + method, data=data, timeout=30) as r:
        res = json.load(r)
    if not res.get('ok'):
        sys.exit(f"::error::Telegraph: {res.get('error')}")
    return res['result']


def main():
    name = sys.argv[1]
    folder = f'posts/{name}'
    title = open(f'{folder}/article_title.txt', encoding='utf-8').readline().strip()
    base = f"https://raw.githubusercontent.com/{os.environ['REPO']}/{os.environ['SHA']}/{folder}/"
    parser = ToNodes(base)
    parser.feed(open(f'{folder}/article.html', encoding='utf-8').read())
    account = call('createAccount', {'short_name': 'chesskage', 'author_name': 'Chesskage Шахматы'})
    page = call('createPage', {
        'access_token': account['access_token'],
        'title': title,
        'author_name': 'Chesskage Шахматы',
        'content': json.dumps(parser.root['children'], ensure_ascii=False),
    })
    print(page['url'])


if __name__ == '__main__':
    main()
