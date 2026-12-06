"""Report mechanical Japanese UI review candidates in UTF-8 CSS, HTML and JS."""

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import NamedTuple


class Finding(NamedTuple):
    line: int
    rule: str
    message: str


MESSAGES = {
    'A02': 'clamp() の可変項がビューポート依存です。文字相対単位を加え、実際に拡大して確認してください。',
    'T05': 'ページ全体の字間指定です。和文本文と字間を調整したい部品を分けてください。',
    'C05': '均等配置の適用言語が不明です。和文に限定するか、他言語の言語指定とhyphensを確認してください。',
    'C08': 'rubyのrtの前後にrpを置き、ルビ非対応時も読みを括弧で区別してください。',
    'F01': 'EnterのisComposing判定だけではSafari系の確定キーを見逃します。ネイティブ送信か229ガードを検討してください。',
}
KINDS = {'.css': 'css', '.html': 'html', '.htm': 'html', '.js': 'js', '.mjs': 'js', '.cjs': 'js'}
QUOTED = r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')"""
CSS_MASK = re.compile(r'/\*[\s\S]*?\*/|' + QUOTED)
BLOCK = re.compile(r'([^{}]+)\{([^{}]*)\}')
DECLARATION = re.compile(r'(?:^|;)\s*([\w-]+)\s*:\s*([^;]+)')
VIEWPORT = re.compile(r'\d(?:[sld]?v(?:w|h|i|b|min|max))\b', re.I)
FONT_RELATIVE = re.compile(r'\d(?:r?(?:em|ex|ch|cap|ic|lh)\b|%)', re.I)
NEUTRAL_SPACING = re.compile(r'(?:normal|[+-]?(?:0+(?:\.0*)?|\.0+)(?:[a-z]+|%)?)')
LANG = re.compile(r""":lang\(\s*['"]?([a-z][a-z0-9-]*)['"]?\s*\)""", re.I)
JS_TOKEN = re.compile(
    r'\/\*[\s\S]*?\*\/|\/\/[^\n]*|' + QUOTED
    + r'|`(?:\\.|[^`\\])*`|[\w$]+|===|!==|==|!=|=>|\?\.|[^\s]'
)


def finding(text, index, rule):
    return Finding(text.count('\n', 0, index) + 1, rule, MESSAGES[rule])


def blank(match):
    return re.sub(r'[^\n]', ' ', match.group())


def clamp_preferred(value):
    match = re.match(r'clamp\(', value)
    if not match:
        return None
    depth = argument = 0
    start = match.end()
    for index, char in enumerate(value[start:], start):
        if char == '(':
            depth += 1
        elif char == ')':
            if depth == 0:
                break
            depth -= 1
        elif char == ',' and depth == 0:
            if argument == 1:
                return value[start:index]
            argument += 1
            start = index + 1
    return None


def lint_css(text, *, inline=False):
    masked = CSS_MASK.sub(blank, text)
    blocks = [(0, '', masked)] if inline else (
        (match.start(2), match[1], match[2]) for match in BLOCK.finditer(masked)
    )
    for offset, selector, body in blocks:
        declarations = list(DECLARATION.finditer(body.lower()))
        props = {match[1]: re.sub(r'\s*!\s*important\s*$', '', match[2]).strip() for match in declarations}
        last_index = {match[1]: index for index, match in enumerate(declarations)}
        selectors = [part.strip() for part in selector.lower().split(',')]
        for index, match in enumerate(declarations):
            key = match[1]
            value = re.sub(r'\s*!\s*important\s*$', '', match[2]).strip()
            rule = None
            if key == 'font-size':
                preferred = clamp_preferred(value)
                if preferred and VIEWPORT.search(preferred) and not FONT_RELATIVE.search(preferred):
                    rule = 'A02'
            elif key == 'letter-spacing' and index == last_index[key] and not NEUTRAL_SPACING.fullmatch(value):
                if any(re.fullmatch(r'(?:html|body|\*|:root)(?:[.#\[][^\s>+~]*)?', part) for part in selectors):
                    rule = 'T05'
            elif key == 'text-align' and index == last_index[key] and value == 'justify':
                # Get quoted :lang("ja") values from the original selector, ignoring negated :not(...).
                original = text[offset - len(selector) - 1:offset - 1] if not inline else ''
                languages = [LANG.search(re.sub(r':not\([^)]*\)', '', part)) for part in original.split(',')]
                if any(not lang or (lang[1].lower().split('-')[0] != 'ja' and props.get('hyphens') != 'auto')
                       for lang in languages):
                    rule = 'C05'
            if rule:
                yield finding(text, offset + match.start(1), rule)


def lint_js(text):
    tokens = [match for match in JS_TOKEN.finditer(text) if not match[0].startswith(('//', '/*'))]
    values = [match[0] for match in tokens]
    scopes = {}
    stack = [0]
    parens = []
    closer = {}
    expression_arrows = []
    group_depth = 0
    controls = {'if', 'for', 'while', 'switch', 'catch', 'with'}
    for index, value in enumerate(values):
        previous = values[index - 1] if index else ''
        # A comma or closing group ends an arrow body only outside its nested expressions.
        if value in {',', ';', ')', ']', '}'}:
            while expression_arrows and expression_arrows[-1][0] == group_depth:
                expression_arrows.pop()
        if value in {'(', '[', '{'}:
            group_depth += 1
        elif value in {')', ']', '}'}:
            group_depth = max(0, group_depth - 1)
        elif value == '=>' and values[index + 1:index + 2] != ['{']:
            expression_arrows.append((group_depth, index))
        if value == '(':
            parens.append(index)
        elif value == ')' and parens:
            closer[index] = parens.pop()
        elif value == '{':
            opening = closer.get(index - 1, 0)
            callable_block = previous == '=>' or (opening > 0 and values[opening - 1] not in controls)
            stack.append(index if callable_block else stack[-1])
        elif value == '}' and len(stack) > 1:
            stack.pop()
        if index >= 2 and previous in {'.', '?.'} and value in {'key', 'keyCode', 'which', 'isComposing'}:
            # Scope IDs are start tokens, so the larger ID is the innermost callable.
            scope = max(stack[-1], expression_arrows[-1][1]) if expression_arrows else stack[-1]
            scopes.setdefault((scope, values[index - 2]), {}).setdefault(value, []).append(index)

    def compared(index, targets, operators):
        return (
            index + 2 < len(values) and values[index + 1] in operators and values[index + 2] in targets
        ) or (
            index >= 4 and values[index - 3] in operators and values[index - 4] in targets
        )

    for props in scopes.values():
        if 'isComposing' not in props or not any(
            compared(index, {'"Enter"', "'Enter'"}, {'===', '==', '!==', '!='}) for index in props.get('key', ())
        ):
            continue
        if any(compared(index, {'229'}, {'===', '==', '!==', '!='})
               for key in ('keyCode', 'which') for index in props.get(key, ())):
            continue
        yield finding(text, tokens[props['isComposing'][0]].start(), 'F01')


class UIHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.findings = []
        self.ruby = []
        self.embedded = None

    def add(self, items, start):
        self.findings.extend(Finding(item.line + start - 1, item.rule, item.message) for item in items)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        line, _ = self.getpos()
        if values.get('style'):
            self.add(lint_css(values['style'], inline=True), line)
        if tag == 'style':
            self.embedded = 'css'
        if tag == 'script' and (values.get('type') or '').lower() in {
            '', 'module', 'text/javascript', 'application/javascript',
        }:
            self.embedded = 'js'
        if tag == 'ruby':
            self.ruby.append((line, []))
        elif tag in ('rt', 'rp') and self.ruby:
            self.ruby[-1][1].append(tag)

    def handle_endtag(self, tag):
        if tag in ('style', 'script'):
            self.embedded = None
        if tag == 'ruby' and self.ruby:
            line, annotations = self.ruby.pop()
            if any(
                index == 0 or annotations[index - 1:index + 2] != ['rp', 'rt', 'rp']
                or (index >= 2 and annotations[index - 2] == 'rt')
                for index, element in enumerate(annotations) if element == 'rt'
            ):
                self.findings.append(Finding(line, 'C08', MESSAGES['C08']))

    def handle_data(self, text):
        if self.embedded:
            self.add(lint(text, self.embedded), self.getpos()[0])


def lint(text, kind):
    if kind == 'css':
        return sorted(lint_css(text))
    if kind == 'js':
        return sorted(lint_js(text))
    if kind == 'html':
        parser = UIHTMLParser()
        parser.feed(text)
        parser.close()
        return sorted(parser.findings)
    raise ValueError(f'Unsupported language: {kind}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='+', help='Explicit CSS, HTML or JavaScript files')
    args = parser.parse_args()
    status = 0
    for path in args.files:
        kind = KINDS.get(path.suffix.lower())
        if kind is None:
            print(f'{path}: unsupported file extension', file=sys.stderr)
            status = 2
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeError) as error:
            print(f'{path}: {error}', file=sys.stderr)
            status = 2
            continue
        for item in lint(text, kind):
            print(f'{path}:{item.line}: {item.rule} {item.message}')
            status = max(status, 1)
    return status


if __name__ == '__main__':
    sys.exit(main())
