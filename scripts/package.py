"""Validate the catalog, render references, and build an offline skill archive."""

import argparse
import hashlib
import io
import json
import re
import sys
import unicodedata
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = 'japanese-web-design'
SKILL = ROOT / 'skills' / SKILL_NAME
KINDS = {
    'specification': '技術仕様・標準の解説',
    'practice': '公開実践（適用範囲を確認する）',
    'hypothesis': '編集上の仮説（実画面で比較する）',
}
SCOPES = {'japanese': '日本語', 'mixed': '日本語で差が出やすい共通事項', 'shared': '全言語に共通'}
STATIC_FILES = ('SKILL.md', 'LICENSE.txt', 'references/evaluation.md', 'assets/starter.css', 'references/recipes.md')

PREFIXES = dict(typography='T', composition='C', layout='L', writing='W', forms='F',
                locale='N', accessibility='A', review='R')
SEVERITIES = {'blocker': '操作不能・データ喪失', 'major': '内容理解・操作に支障', 'polish': '仕上げ'}
CONTEXTS = {'lp': 'LP', 'article': '記事', 'dashboard': '業務画面', 'form': 'フォーム',
            'navigation': 'ナビゲーション', 'all': 'すべて'}
CODE_LANGUAGES = ('css', 'html', 'js')
VERSION = r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)'
RULE_TOKEN = re.compile(r'(?<![A-Za-z0-9])([A-Z][0-9]{2})(?![A-Za-z0-9])')
EVALUATION_IDS = {f'E{number:02}' for number in range(1, 9)}
LINK = re.compile(r'(?<!\\)\[[^\]\n]+\]\(([^)\n]+)\)')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
TEXT_FIELDS = ('title', 'when', 'advice', 'example', 'exception', 'check')
FONT_SUFFIXES = {'.woff', '.woff2', '.ttf', '.otf', '.ttc', '.eot'}
FONT_MAGIC = (b'wOFF', b'wOF2', b'OTTO', b'ttcf', b'\x00\x01\x00\x00')
SECRET = re.compile(
    r'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----'
    r'|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}'
    r'|xox[baprs]-[A-Za-z0-9-]{12,}|(?:AKIA|ASIA)[A-Z0-9]{16}'
    r'|sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{35})\b'
)


def checked_text(path, name):
    if path.suffix.lower() in FONT_SUFFIXES:
        raise ValueError(f'Forbidden font: {name}')
    raw = path.read_bytes()
    if raw.startswith(FONT_MAGIC):
        raise ValueError(f'Forbidden font: {name}')
    try:
        content = raw.decode('utf-8')
    except UnicodeDecodeError:
        raise ValueError(f'Expected UTF-8 text: {name}') from None
    if SECRET.search(content):
        raise ValueError(f'Potential secret: {name}')
    return content


def load_json(name):
    return json.loads(checked_text(ROOT / name, name))


def check_fields(obj, required, optional=()):
    if not isinstance(obj, dict) or set(required) - obj.keys() or obj.keys() - set(required) - set(optional):
        raise ValueError(f'Expected fields: {", ".join(required)}')


def check_date(value):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        raise ValueError('Expected YYYY-MM-DD')
    date.fromisoformat(value)


def required_text(obj, key):
    if not isinstance(obj, dict):
        raise ValueError('Expected object')
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'Missing text: {key}')
    return value


def validate(data):
    check_fields(data, ('version', 'reviewedAt', 'sources', 'sections'))
    if not re.fullmatch(VERSION, required_text(data, 'version')):
        raise ValueError('Invalid version')
    check_date(required_text(data, 'reviewedAt'))
    sources = data.get('sources')
    sections = data.get('sections')
    if not isinstance(sources, list) or not sources or not isinstance(sections, list) or not sections:
        raise ValueError('Nonempty sources and sections required')
    source_ids, section_ids, rule_ids = set(), set(), set()
    used, triggers = set(), set()
    for source in sources:
        check_fields(source, ('id', 'title', 'limits', 'reviewedAt', 'url'))
        sid = required_text(source, 'id')
        if not re.fullmatch(r'[a-z][a-z0-9-]*', sid) or sid in source_ids:
            raise ValueError(f'Invalid or duplicate source: {sid}')
        source_ids.add(sid)
        required_text(source, 'title')
        required_text(source, 'limits')
        check_date(required_text(source, 'reviewedAt'))
        raw_url = required_text(source, 'url')
        url = urlsplit(raw_url)
        if (not raw_url.startswith('https://') or re.search(r'[\s\\]', raw_url)
                or not url.hostname or url.username is not None or url.password is not None):
            raise ValueError(f'Invalid source URL: {sid}')
    for section in sections:
        check_fields(section, ('id', 'title', 'rules'))
        sid = required_text(section, 'id')
        if sid not in PREFIXES or sid in section_ids:
            raise ValueError(f'Invalid or duplicate section: {sid}')
        section_ids.add(sid)
        required_text(section, 'title')
        rules = section.get('rules')
        if not isinstance(rules, list) or not rules:
            raise ValueError(f'Empty section: {sid}')
        for rule in rules:
            check_fields(rule, ('id', 'kind', 'scope', 'sources', *TEXT_FIELDS),
                         ('severity', 'appliesTo', 'badExample', 'goodExample', 'code'))
            rid = required_text(rule, 'id')
            if not re.fullmatch(fr'{PREFIXES[sid]}[0-9]{{2}}', rid) or rid in rule_ids:
                raise ValueError(f'Invalid or duplicate rule: {rid}')
            rule_ids.add(rid)
            if required_text(rule, 'kind') not in KINDS or required_text(rule, 'scope') not in SCOPES:
                raise ValueError(f'Invalid evidence classification: {rid}')
            for key in TEXT_FIELDS:
                required_text(rule, key)
            refs = rule.get('sources')
            if not isinstance(refs, list) or not refs:
                raise ValueError(f'Missing sources: {rid}')
            if any(not isinstance(ref, str) or ref not in source_ids for ref in refs):
                raise ValueError(f'Unknown source: {rid}')
            if len(set(refs)) != len(refs):
                raise ValueError(f'Duplicate source reference: {rid}')
            used.update(refs)
            trigger = normalized(rule['when'])
            if trigger in triggers:
                raise ValueError(f'Duplicate when: {rid}')
            triggers.add(trigger)
            validate_rule_metadata(rule)
    if orphaned := source_ids - used:
        raise ValueError(f'Orphan source: {", ".join(sorted(orphaned))}')
    return data


def load_catalog():
    return validate(load_json('catalog.json'))


def normalized(value):
    return unicodedata.normalize('NFKC', value).casefold().strip()


def validate_rule_metadata(rule):
    rid = rule['id']
    if 'severity' in rule and required_text(rule, 'severity') not in SEVERITIES:
        raise ValueError(f'Invalid severity: {rid}')
    if 'appliesTo' in rule:
        contexts = rule['appliesTo']
        if (not isinstance(contexts, list) or not contexts
                or any(not isinstance(context, str) or context not in CONTEXTS for context in contexts)
                or len(set(contexts)) != len(contexts) or ('all' in contexts and len(contexts) != 1)):
            raise ValueError(f'Invalid appliesTo: {rid}')
    for key in ('badExample', 'goodExample'):
        if key in rule:
            required_text(rule, key)
    if 'code' in rule:
        code = rule['code']
        if not isinstance(code, dict) or set(code) != {'language', 'snippet'}:
            raise ValueError(f'Invalid code fields: {rid}')
        if required_text(code, 'language') not in CODE_LANGUAGES or '```' in required_text(code, 'snippet'):
            raise ValueError(f'Invalid code: {rid}')


def validate_source_audit(data, audit):
    catalog = {source['id']: source['url'] for source in data['sources']}
    covered = set()
    results = audit.get('results') if isinstance(audit, dict) else None
    if not isinstance(results, list):
        raise ValueError('Expected audit results')
    for result in results:
        sid = required_text(result, 'id')
        if sid in covered:
            raise ValueError(f'Duplicate audit entry: {sid}')
        covered.add(sid)
        if sid in catalog:
            if result.get('classification', 'catalog') != 'catalog' or result.get('requestedUrl') != catalog[sid]:
                raise ValueError(f'Audit URL or classification differs: {sid}')
        else:
            if result.get('classification') != 'audit-only':
                raise ValueError(f'Unexpected source without audit-only classification: {sid}')
            required_text(result, 'reason')
    if missing := catalog.keys() - covered:
        raise ValueError(f'Missing audit entries: {", ".join(sorted(missing))}')


def render_rule(rule, sources):
    links = '、'.join(f"[{sources[ref]['title']}]({sources[ref]['url']})" for ref in rule['sources'])
    parts = [
        f"## {rule['id']} {rule['title']}", '',
        f"根拠の種類: {KINDS[rule['kind']]}。対象: {SCOPES[rule['scope']]}。", '',
    ]
    if 'severity' in rule:
        parts += [f"レビュー時の優先度の目安: `{rule['severity']}`（{SEVERITIES[rule['severity']]}）", '']
    if 'appliesTo' in rule:
        contexts = '、'.join(CONTEXTS[key] for key in rule['appliesTo'])
        parts += [f'よく使う画面: {contexts}', '']
    parts += [f"使う場面: {rule['when']}", '', rule['advice'], '', f"例: {rule['example']}", '']
    for key, label in (('badExample', '避ける例'), ('goodExample', '修正例')):
        if key in rule:
            parts += [f"{label}: {rule[key]}", '']
    if code := rule.get('code'):
        parts += [f"```{code['language']}", code['snippet'], '```', '']
    return parts + [f"例外・注意: {rule['exception']}", '', f"確認: {rule['check']}", '',
                    f'出典: {links}', '']


def render(data):
    validate(data)
    sources = {source['id']: source for source in data['sources']}
    result = {}
    for section in data['sections']:
        parts = [f"# {section['title']}", '',
                 f"版: {data['version']}。資料確認日: {data['reviewedAt']}。", '',
                 'catalog.jsonから生成。数値の目安と公開実践は、用途に合わせて比較する。', '']
        for rule in section['rules']:
            parts += render_rule(rule, sources)
        result[f"references/{section['id']}.md"] = '\n'.join(parts)
    parts = ['# 参照資料と限界', '', f"資料確認日: {data['reviewedAt']}。原文の転載ではなく、自作の説明から参照する。", '']
    for source in data['sources']:
        parts += [f"## {source['id']}", '', f"[{source['title']}]({source['url']})", '', source['limits'], '']
    result['references/sources.md'] = '\n'.join(parts)
    return result


def sync(data, root=SKILL):
    generated = render(data)
    for name in generated:
        target = root / name
        if root.is_symlink() or target.parent.is_symlink() or target.is_symlink():
            raise ValueError(f'Symlink rejected: {name}')
    for name, content in generated.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8', newline='\n')


def frontmatter(content):
    # Accept only the single-line scalar and nested version mapping used by this skill.
    lines = content.split('\n')
    if lines[0] != '---' or '---' not in lines[1:]:
        raise ValueError('Skill frontmatter must have opening and closing delimiters')
    fields = {}
    for line in lines[1:lines.index('---', 1)]:
        match = re.fullmatch(r'(  )?([a-z]+):(?: (\S(?:.*\S)?))?', line)
        if not match:
            raise ValueError('Skill frontmatter contains unsupported YAML')
        indent, key, value = match.groups()
        if indent:
            if key != 'version' or not isinstance(fields.get('metadata'), dict) or fields['metadata']:
                raise ValueError('Skill frontmatter expects metadata.version once')
            if not value or not re.fullmatch(fr'"{VERSION}"', value):
                raise ValueError('Skill frontmatter version must be a quoted x.y.z string')
            fields['metadata'][key] = json.loads(value)
        elif key in fields or key not in {'name', 'description', 'license', 'metadata'}:
            raise ValueError('Skill frontmatter contains an unknown or duplicate key')
        elif key == 'metadata' and value is None:
            fields[key] = {}
        elif key != 'metadata' and value and re.fullmatch(r'[\w][^\x00-\x1f#]*', value) and ': ' not in value:
            fields[key] = value
        else:
            raise ValueError('Skill frontmatter contains an invalid scalar')
    if set(fields) != {'name', 'description', 'license', 'metadata'} or not fields['metadata']:
        raise ValueError('Skill frontmatter is incomplete')
    return fields


def verify_skill_version(data, skill, package_version):
    fields = frontmatter(skill)
    if fields['name'] != SKILL_NAME or fields['license'] != 'MIT' or fields['metadata']['version'] != data['version']:
        raise ValueError('Skill metadata does not match catalog')
    if package_version != data['version']:
        raise ValueError('package.json version does not match catalog')


def markdown_links(content):
    fence = None
    for line in content.splitlines():
        match = FENCE.fullmatch(line)
        if fence is None:
            if match:
                fence = match[1]
            else:
                yield from LINK.findall(line)
        elif match and match[1].startswith(fence) and not match[2].strip():
            fence = None


def archive(data, root=SKILL, *, package_version=None):
    generated = render(data)
    expected = set(STATIC_FILES) | generated.keys()
    if root.is_symlink():
        raise ValueError('Skill directory must not be a symlink')
    files = {}
    for entry in sorted(root.rglob('*')):
        name = entry.relative_to(root).as_posix()
        if entry.is_symlink():
            raise ValueError(f'Symlink rejected: {name}')
        if entry.is_file():
            files[name] = checked_text(entry, name)
    if files.keys() != expected:
        raise ValueError(f'Package manifest differs: missing={sorted(expected - files.keys())}, extra={sorted(files.keys() - expected)}')
    for name, content in generated.items():
        if files[name] != content:
            raise ValueError(f'Generated file differs: {name}')
    if package_version is None:
        package_version = required_text(load_json('package.json'), 'version')
    verify_skill_version(data, files['SKILL.md'], package_version)
    if (root / 'LICENSE.txt').read_bytes() != (ROOT / 'LICENSE').read_bytes():
        raise ValueError('License differs: LICENSE.txt must match LICENSE')
    rules = {rule['id'] for section in data['sections'] for rule in section['rules']}
    for name in ('SKILL.md', 'references/recipes.md', 'references/evaluation.md'):
        allowed = rules | EVALUATION_IDS if name.endswith('evaluation.md') else rules
        if unknown := set(RULE_TOKEN.findall(files[name])) - allowed:
            raise ValueError(f'Unknown rule in {name}: {", ".join(sorted(unknown))}')
    links = set(markdown_links(files['SKILL.md']))
    if missing := {f"references/{section['id']}.md" for section in data['sections']} - links:
        raise ValueError(f'Missing section link: {", ".join(sorted(missing))}')
    for name, content in files.items():
        if not name.endswith('.md'):
            continue
        for link in markdown_links(content):
            if urlsplit(link).scheme or link.startswith('#'):
                continue
            target = (root / name).parent / link.split('#')[0]
            resolved = target.resolve()
            if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
                raise ValueError(f'Invalid local link in {name}: {link}')
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_STORED) as bundle:
        for name in sorted(expected):
            info = zipfile.ZipInfo(f'{SKILL_NAME}/{name}', date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, files[name].encode('utf-8'))
    return output.getvalue()


def query(data, command, term=None):
    sources = {source['id']: source for source in data['sources']}
    needle = normalized(term) if term is not None else None
    if needle == '':
        raise ValueError('Query must not be blank')
    pattern = re.escape(needle) if needle else ''
    if needle and re.fullmatch(r'[a-z0-9]+', needle):
        pattern = fr'(?<![a-z0-9]){pattern}(?![a-z0-9])'
    matches = re.compile(pattern).search
    found = False
    for section in data['sections']:
        for rule in section['rules']:
            if command == 'show':
                if normalized(rule['id']) == needle:
                    print('\n'.join(render_rule(rule, sources)))
                    return
                continue
            indexed = [section['id'], section['title'], json.dumps(rule, ensure_ascii=False),
                       *(sources[ref]['title'] for ref in rule['sources'])]
            if command == 'list' or any(matches(normalized(value)) for value in indexed):
                print(f"{rule['id']}\t{section['id']}\t{rule['title']}")
                found = True
    if not found:
        raise ValueError('No matching rule')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('render', 'check', 'pack', 'list'):
        commands.add_parser(command)
    commands.add_parser('show').add_argument('id')
    commands.add_parser('search').add_argument('term')
    args = parser.parse_args()
    data = load_catalog()
    if args.command in ('list', 'show', 'search'):
        query(data, args.command, getattr(args, 'id', getattr(args, 'term', None)))
        return
    validate_source_audit(data, load_json('source-audit.json'))
    package_version = required_text(load_json('package.json'), 'version')
    verify_skill_version(data, checked_text(SKILL / 'SKILL.md', 'SKILL.md'), package_version)
    if args.command == 'render':
        sync(data)
    else:
        result = archive(data, package_version=package_version)
        if args.command == 'pack':
            destination = ROOT / 'dist'
            destination.mkdir(exist_ok=True)
            name = f'{SKILL_NAME}-{data["version"]}.zip'
            (destination / name).write_bytes(result)
            (destination / f'{name}.sha256').write_text(f'{hashlib.sha256(result).hexdigest()}  {name}\n')
    count = sum(len(section['rules']) for section in data['sections'])
    print(f'{args.command}: OK ({count} rules, {len(data["sources"])} sources)')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError) as error:
        print(f'package: {error}', file=sys.stderr)
        sys.exit(1)
