import copy
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SPEC = importlib.util.spec_from_file_location('skill_package', Path(__file__).with_name('package.py'))
PACKAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACKAGE)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.data = PACKAGE.load_catalog()

    def test_released_archive_keeps_its_published_hash(self):
        evidence = json.loads((PACKAGE.ROOT / 'docs' / 'release-evidence.json').read_text())
        published = {item['sha256'] for item in evidence['deployment']['results'] if 'sha256' in item}
        self.assertEqual(len(published), 1)
        self.assertRegex(next(iter(published)), r'^[0-9a-f]{64}$')
        artifact = PACKAGE.archive(self.data)
        if self.data['version'] == evidence['version']:
            self.assertEqual({hashlib.sha256(artifact).hexdigest()}, published)
        else:
            def version(value):
                return tuple(map(int, value.split('.')))

            self.assertGreater(version(self.data['version']), version(evidence['version']))
            self.assertEqual(artifact, PACKAGE.archive(PACKAGE.load_catalog()))

    def test_every_rule_has_valid_sources(self):
        self.assertIs(PACKAGE.validate(self.data), self.data)
        for section in self.data['sections']:
            for rule in section['rules']:
                self.assertIn(f"## {rule['id']} ", PACKAGE.render(self.data)[f"references/{section['id']}.md"])

    def test_each_required_field_rejects_missing_and_empty_variants(self):
        cases = 0
        for section_index, section in enumerate(self.data['sections']):
            for rule_index, rule in enumerate(section['rules']):
                for field in ('id', 'title', 'advice', 'example', 'exception', 'check', 'when', 'sources', 'kind', 'scope'):
                    for empty in (None, ''):
                        data = copy.deepcopy(self.data)
                        changed = data['sections'][section_index]['rules'][rule_index]
                        if empty is None:
                            changed.pop(field)
                        else:
                            changed[field] = empty
                        with self.subTest(rule=rule['id'], field=field, empty=empty):
                            with self.assertRaises(ValueError):
                                PACKAGE.validate(data)
                        cases += 1
        self.assertEqual(cases, 1280)

    def test_semantically_broken_catalogs_are_rejected(self):
        variants = []
        data = copy.deepcopy(self.data)
        data['sources'].pop(0)
        variants.append(data)
        data = copy.deepcopy(self.data)
        data['sections'][1]['rules'][0]['id'] = data['sections'][0]['rules'][0]['id']
        variants.append(data)
        data = copy.deepcopy(self.data)
        data['sections'][0]['id'] = '../outside'
        variants.append(data)
        data = copy.deepcopy(self.data)
        data['sources'][0]['url'] = 'file:///private/source'
        variants.append(data)
        data = copy.deepcopy(self.data)
        data['sources'][0]['url'] = 'https://user:password@example.com/'
        variants.append(data)
        for index, variant in enumerate(variants):
            with self.subTest(variant=index):
                with self.assertRaises(ValueError):
                    PACKAGE.validate(variant)


    def test_new_catalog_invariants_reject_broken_variants(self):
        def rule(data):
            return data['sections'][0]['rules'][0]

        cases = (
            ('Orphan source', lambda d: d['sources'].append(dict(d['sources'][0], id='unused'))),
            ('Duplicate source reference', lambda d: rule(d)['sources'].extend(rule(d)['sources'])),
            ('Invalid or duplicate rule', lambda d: rule(d).update(id='W99')),
            ('Duplicate when', lambda d: rule(d).update(when=d['sections'][0]['rules'][1]['when'])),
            ('severity', lambda d: rule(d).update(severity='urgent')),
            ('appliesTo', lambda d: rule(d).update(appliesTo=['all', 'lp'])),
            ('appliesTo', lambda d: rule(d).update(appliesTo=['form', 'form'])),
            ('badExample', lambda d: rule(d).update(badExample=' ')),
            ('code', lambda d: rule(d).update(code={'language': 'unknown', 'snippet': 'x'})),
        )
        for expected, mutate in cases:
            with self.subTest(expected=expected):
                data = copy.deepcopy(self.data)
                mutate(data)
                with self.assertRaisesRegex(ValueError, expected):
                    PACKAGE.validate(data)

    def test_schema_documents_the_catalog_fields_and_enums(self):
        schema = json.loads((PACKAGE.ROOT / 'catalog.schema.json').read_text())
        self.assertEqual(set(schema['required']), set(self.data))
        definitions = schema['$defs']
        sections = self.data['sections']
        for key, entries in (
            ('source', self.data['sources']),
            ('section', sections),
            ('rule', [rule for section in sections for rule in section['rules']]),
        ):
            shape = definitions[key]
            for entry in entries:
                self.assertLessEqual(set(shape['required']), entry.keys())
                self.assertLessEqual(entry.keys(), shape['properties'].keys())
        properties = definitions['rule']['properties']
        for key, values in (('kind', PACKAGE.KINDS), ('scope', PACKAGE.SCOPES),
                            ('severity', PACKAGE.SEVERITIES)):
            self.assertEqual(set(properties[key]['enum']), values.keys())
        self.assertEqual(set(properties['appliesTo']['items']['enum']), PACKAGE.CONTEXTS.keys())
        self.assertEqual(set(definitions['code']['properties']['language']['enum']), set(PACKAGE.CODE_LANGUAGES))

    def test_source_audit_rejects_drift(self):
        original = json.loads((PACKAGE.ROOT / 'source-audit.json').read_text())
        PACKAGE.validate_source_audit(self.data, original)
        cases = (
            ('Missing audit', lambda results: results.pop(0)),
            ('Audit URL', lambda results: results[0].update(requestedUrl='https://example.com/')),
            ('Duplicate audit', lambda results: results.append(results[0])),
            ('audit-only', lambda results: results.append({'id': 'unclassified'})),
        )
        for expected, mutate in cases:
            with self.subTest(expected=expected):
                audit = copy.deepcopy(original)
                mutate(audit['results'])
                with self.assertRaisesRegex(ValueError, expected):
                    PACKAGE.validate_source_audit(self.data, audit)

    def test_query_cli(self):
        def cli(*args):
            return subprocess.run(
                [sys.executable, 'scripts/package.py', *args], cwd=PACKAGE.ROOT,
                capture_output=True, text=True,
            )

        listing = cli('list')
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertEqual(len(listing.stdout.splitlines()), 64)
        self.assertIn('F01', listing.stdout)
        result = cli('show', 'f01')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('## F01', result.stdout)
        self.assertIn('https://', result.stdout)
        self.assertNotIn('## F02', result.stdout)
        result = cli('search', '  ＩＭＥ  ')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('F01', result.stdout)
        self.assertNotIn('N04', result.stdout)
        self.assertNotIn('N05', result.stdout)
        for args in [('show', 'Z99'), ('search', 'not-a-result-12345'), ('search', ' ')]:
            with self.subTest(args=args):
                self.assertNotEqual(cli(*args).returncode, 0)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.data = PACKAGE.load_catalog()
        self.temporary = tempfile.TemporaryDirectory(dir=PACKAGE.ROOT)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / PACKAGE.SKILL_NAME
        shutil.copytree(PACKAGE.SKILL, self.root)

    def test_actual_archive_matches_only_skill_files(self):
        result = PACKAGE.archive(self.data, self.root)
        with zipfile.ZipFile(io.BytesIO(result)) as bundle:
            expected = set(PACKAGE.STATIC_FILES) | set(PACKAGE.render(self.data))
            self.assertEqual(set(bundle.namelist()), {f'{PACKAGE.SKILL_NAME}/{name}' for name in expected})
            for entry in bundle.infolist():
                self.assertEqual(bundle.read(entry), (self.root.parent / entry.filename).read_bytes())

    def test_archive_is_identical_after_timestamp_changes(self):
        first = PACKAGE.archive(self.data, self.root)
        for file in self.root.rglob('*'):
            if file.is_file():
                os.utime(file, (1234567890, 1234567890))
        self.assertEqual(first, PACKAGE.archive(self.data, self.root))

    def test_extra_file_is_rejected(self):
        (self.root / 'unreviewed.txt').write_text('not part of the skill')
        with self.assertRaisesRegex(ValueError, 'extra='):
            PACKAGE.archive(self.data, self.root)

    def test_missing_file_is_rejected(self):
        (self.root / 'LICENSE.txt').unlink()
        with self.assertRaisesRegex(ValueError, 'missing='):
            PACKAGE.archive(self.data, self.root)

    def test_symlink_is_rejected(self):
        (self.root / 'assets' / 'linked.css').symlink_to(self.root / 'assets' / 'starter.css')
        with self.assertRaisesRegex(ValueError, 'Symlink rejected'):
            PACKAGE.archive(self.data, self.root)

    def test_render_refuses_symlinked_destination(self):
        target = self.root / 'references' / 'typography.md'
        outside = self.root.parent / 'untouched.md'
        outside.write_text('original')
        target.unlink()
        target.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'Symlink rejected'):
            PACKAGE.sync(self.data, self.root)
        self.assertEqual(outside.read_text(), 'original')

    def test_stale_reference_is_rejected(self):
        (self.root / 'references' / 'typography.md').write_text('outdated advice')
        with self.assertRaisesRegex(ValueError, 'Generated file differs'):
            PACKAGE.archive(self.data, self.root)

    def test_local_link_outside_package_is_rejected(self):
        skill = self.root / 'SKILL.md'
        skill.write_text(skill.read_text() + '\n[outside](../outside.md)\n')
        (self.root.parent / 'outside.md').write_text('outside')
        with self.assertRaisesRegex(ValueError, 'Invalid local link'):
            PACKAGE.archive(self.data, self.root)

    def test_version_mismatch_is_rejected(self):
        skill = self.root / 'SKILL.md'
        skill.write_text(skill.read_text().replace(f'version: "{self.data["version"]}"', 'version: "0.0.0"'))
        with self.assertRaisesRegex(ValueError, 'metadata does not match'):
            PACKAGE.archive(self.data, self.root)


    def test_package_version_mismatch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'package.json version'):
            PACKAGE.archive(self.data, self.root, package_version='1.0.0')

    def test_frontmatter_rejects_false_matches(self):
        skill = self.root / 'SKILL.md'
        original = skill.read_text()
        version = f'  version: "{self.data["version"]}"'
        for content in (
            original.replace(version, '  version: "0.0.0"') + version,
            original.replace(version, version + '\n' + version),
            original.replace(version, version.lstrip()),
            original.replace('license: MIT', 'license: [MIT'),
            original.replace('name: japanese-web-design', 'name: &alias japanese-web-design'),
        ):
            skill.write_text(content)
            with self.assertRaisesRegex(ValueError, 'Skill (metadata|frontmatter)'):
                PACKAGE.archive(self.data, self.root)

    def test_unknown_rule_links_are_rejected_in_every_handwritten_reference(self):
        for name in ('SKILL.md', 'references/recipes.md', 'references/evaluation.md'):
            path = self.root / name
            original = path.read_text()
            path.write_text(original + '\nルールZ99を確認。\n')
            with self.assertRaisesRegex(ValueError, f'Unknown rule.*{name}'):
                PACKAGE.archive(self.data, self.root)
            path.write_text(original)

    def test_section_link_must_be_an_actual_link(self):
        skill = self.root / 'SKILL.md'
        original = skill.read_text().replace('](references/forms.md)', ']')
        for decoy in (' no-open](references/forms.md)', '```md\n[forms](references/forms.md)\n```'):
            skill.write_text(f'{original}\n{decoy}\n')
            with self.assertRaisesRegex(ValueError, 'Missing section link.*forms'):
                PACKAGE.archive(self.data, self.root)

    def test_license_must_match_verbatim(self):
        (self.root / 'LICENSE.txt').write_text('MIT')
        with self.assertRaisesRegex(ValueError, 'License differs'):
            PACKAGE.archive(self.data, self.root)

    def test_forbidden_assets_and_secrets_are_rejected_without_echoing_values(self):
        cases = (
            ('assets/font.WOFF2', b'fake font', 'Forbidden font'),
            ('assets/starter.css', b'\xff', 'UTF-8'),
            ('assets/starter.css', ('ghp_' + 'x' * 36).encode(), 'Potential secret'),
        )
        for name, content, expected in cases:
            path = self.root / name
            original = path.read_bytes() if path.exists() else None
            path.write_bytes(content)
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, expected) as caught:
                    PACKAGE.archive(self.data, self.root)
                self.assertNotIn(content.decode(errors='ignore').strip() or '\ufffd', str(caught.exception))
            if original is None:
                path.unlink()
            else:
                path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
