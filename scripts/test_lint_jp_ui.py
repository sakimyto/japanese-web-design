import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lint_jp_ui import lint

ROOT = Path(__file__).resolve().parents[1]


class LintTests(unittest.TestCase):
    def test_representative_boundary_and_counterexample_fixtures(self):
        cases = (
            ('css', '.title { font-size: clamp(2rem, 5vw, 3.5rem); }', ['A02']),
            ('css', '.x {font-size: clamp(12px, calc(1px + 2dvi), 40px)}', ['A02']),
            ('css', '.x {font-size: clamp(12px, calc(1rem + min(2vw, 2vi)), 3rem)}', []),
            ('css', '.x {width: clamp(2rem, 5vw, 3.5rem)}', []),
            ('css', '/* body {letter-spacing:.2em} */\n.card {content: "font-size: clamp(1px, 2vw, 3px)"}', []),
            ('css', '@media (width > 320px) { h1 {font-size: clamp(1rem, 3vw, 3rem)} }', ['A02']),
            ('css', 'html, body { letter-spacing: .1em }', ['T05']),
            ('css', 'body.page { letter-spacing: .1em }', ['T05']),
            ('css', 'body { letter-spacing: .1em; letter-spacing: normal }', []),
            ('css', '* {letter-spacing: -1px !important}', ['T05']),
            ('css', 'body {letter-spacing: 0em !important} .label {letter-spacing:.1em}', []),
            ('css', 'article {text-align: justify}', ['C05']),
            ('css', 'article:lang(ja) {text-align: justify}', []),
            ('css', 'article:not(:lang(ja)) {text-align: justify}', ['C05']),
            ('css', 'article:lang(en) {text-align: justify; hyphens:auto}', []),
            ('css', 'article:lang(en) {text-align: justify}', ['C05']),
            ('css', 'article:lang(ja), body {text-align: justify}', ['C05']),
            ('html', '<ruby>組版<rt>くみはん</rt></ruby>', ['C08']),
            ('html', '<RUBY>組版<rp>（</rp><rt>くみはん</rt><rp>）</rp></RUBY>', []),
            ('html', '<ruby>組<rp>（</rp><rt>くみ</rt></ruby>', ['C08']),
            ('html', '<ruby>組<rp>（</rp><rt>くみ</rt><rp>）</rp>版<rt>はん</rt></ruby>', ['C08']),
            ('html', '<ruby>組<rp>（<rt>くみ<rp>）</ruby>', []),
            ('html', '<ruby>組<rp>（<rt>くみ<rp>）版<rt>はん<rp>）</ruby>', ['C08']),
            ('html', '<ruby>組<rp>（<rt>くみ<rp>）版<rp>（<rt>はん<rp>）</ruby>', []),
            ('html', '<!-- <ruby><rt>例</rt></ruby> --><p>&lt;ruby&gt;</p>', []),
            ('html', '<style>\nbody {letter-spacing:.1em}\n</style>', ['T05']),
            ('html', '<p style="font-size: clamp(1rem, 3vw, 2rem)">見出し</p>', ['A02']),
            ('js', "if (e.key === 'Enter' && !e.isComposing) submit();", ['F01']),
            ('js', "function f(e) { if (e.key !== 'Enter') return false; return !e.isComposing; }", ['F01']),
            ('js', "function f(e) { if (e.key !== 'Enter') return false; return !e.isComposing && e.keyCode !== 229; }", []),
            ('js', "if (e.isComposing) return; if (e.key === 'Enter') submit();", ['F01']),
            ('js', "if ('Enter' === e.key && !e.isComposing && e.keyCode !== 229) submit();", []),
            ('js', "if (e.key === 'Enter' && !e.isComposing && 229 !== other.keyCode) submit();", ['F01']),
            ('js', "function a(e) { if (e.key === 'Enter' && !e.isComposing) submit(); } function b(e) { return e.keyCode === 229; }", ['F01']),
            ('js', "if (e.key === 'Enter' && !e.isComposing) submit(); /* e.keyCode !== 229 */", ['F01']),
            ('js', "const example = \"if (e.key === 'Enter' && !e.isComposing)\";", []),
            ('js', "if (e.key === 'Escape' && !e.isComposing) close();", []),
            ('js', "root.addEventListener('input', e => { if (!e.isComposing) updateCount(); });", []),
            ('html', '<script>\nif (e.key === "Enter" && !e.isComposing) submit();\n</script>', ['F01']),
            ('html', '<script type="application/json">"example"</script>', []),
        )
        for kind, source, expected in cases:
            with self.subTest(kind=kind, source=source):
                self.assertEqual([item.rule for item in lint(source, kind)], expected)

    def test_locations_and_order_are_stable(self):
        source = '<style>\nbody {\n letter-spacing: 2px;\n}\n</style>\n<ruby><rt>読</rt></ruby>'
        self.assertEqual([(item.line, item.rule) for item in lint(source, 'html')], [(3, 'T05'), (6, 'C08')])

    def test_enter_guard_belongs_to_its_expression_bodied_handler(self):
        cases = (
            ("el.addEventListener('keydown', e => e.key === 'Enter' && !e.isComposing && send());\n"
             "other.addEventListener('keydown', e => e.keyCode === 229);", [(1, 'F01')]),
            ("el.addEventListener('keydown', (e) => (e.key === 'Enter' &&\n"
             "  !e.isComposing && ready(1, 2) && e.keyCode !== 229 && send()));", []),
            ("each(e => e.keyCode === 229,\n"
             "  e => e.key === 'Enter' && !e.isComposing && send());", [(2, 'F01')]),
            ("const sendOnEnter = e => e.key === 'Enter' && !e.isComposing &&\n"
             "  events.some(e => e.keyCode === 229) && send();", [(1, 'F01')]),
            ("const isIME = e => e.keyCode === 229;\n"
             "if (e.key === 'Enter' && !e.isComposing) send();", [(2, 'F01')]),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual([(item.line, item.rule) for item in lint(source, 'js')], expected)

    def test_cli_exit_codes_and_locations(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / 'example.css'
            cmd = [sys.executable, 'scripts/lint_jp_ui.py', str(path)]
            path.write_text('article {text-align: start}', encoding='utf-8')
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual((result.returncode, result.stdout), (0, ''))
            path.write_text('\narticle {text-align: justify}', encoding='utf-8')
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(f'{path}:2: C05', result.stdout)
            path.write_bytes(b'\xff')
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(str(path), result.stderr)


class ExampleTests(unittest.TestCase):
    def test_starter_is_opt_in_and_uses_japanese_fallback(self):
        css = (ROOT / 'skills/japanese-web-design/assets/starter.css').read_text()
        base = re.search(r'^\.jp-content:lang\(ja\) \{([^}]+)\}', css, re.M)[1]
        self.assertNotIn('line-break: strict', base)
        self.assertNotIn('system-ui', base)
        self.assertIn('font-synthesis: none', base)
        for selector in ('jp-strict', 'jp-autospace', 'jp-trim-start'):
            self.assertIn(f'.jp-content:lang(ja).{selector}', css)
        self.assertEqual(lint(css, 'css'), [])

    @unittest.skipUnless(shutil.which('node'), 'Node is required to execute the JavaScript recipe')
    def test_postal_normalization_preserves_composition_and_leading_zero(self):
        recipe = javascript_recipe('normalizePostal')
        probe = """
import assert from 'node:assert/strict'
const handlers = {}
const postal = {
  value: '０６０－０００１',
  addEventListener(event, handler) { handlers[event] = handler },
}
""" + recipe + """
handlers.compositionstart()
handlers.blur()
assert.equal(postal.value, '０６０－０００１')
handlers.compositionend()
handlers.blur()
assert.equal(postal.value, '0600001')
assert.equal(normalizePostal('０６０-0001'), '0600001')
assert.equal(normalizePostal('０６０-０００'), '０６０-０００')
assert.equal(normalizePostal('０６０の０００１'), '０６０の０００１')
"""
        result = run_js(probe)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node is required to execute the JavaScript recipe')
    def test_grapheme_recipe_counts_only_committed_values(self):
        probe = """
import assert from 'node:assert/strict'
const handlers = {}
const composer = {
  value: '',
  addEventListener(event, handler) { handlers[event] = handler },
}
const counter = {textContent: '0文字'}
""" + javascript_recipe('countCommitted') + """
handlers.compositionstart()
composer.value = 'が👩‍💻'
handlers.input({isComposing: true})
assert.equal(counter.textContent, '0文字')
handlers.compositionend()
assert.equal(counter.textContent, '2文字')
composer.value += '𠮷'
handlers.input({isComposing: false})
assert.equal(counter.textContent, '3文字')
assert.equal(composer.value, 'が👩‍💻𠮷')
"""
        result = run_js(probe)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node is required to execute the JavaScript recipe')
    def test_keyboard_recipe_executes_confirm_then_submit_once(self):
        handler = javascript_recipe('shouldSubmitOnEnter')
        setup = """
import assert from 'node:assert/strict'
let keydown
let submissions = 0
let prevented = 0
const submitButton = {}
const composer = {addEventListener(type, handler) {
  assert.equal(type, 'keydown')
  keydown = handler
}}
const form = {requestSubmit(button) {
  assert.equal(button, submitButton)
  submissions += 1
}}
"""
        assertions = """
const enter = {key: 'Enter', isComposing: false, keyCode: 13,
  preventDefault() { prevented += 1 }}
keydown({...enter, isComposing: true})
keydown({...enter, isComposing: false, keyCode: 229})
keydown({...enter, shiftKey: true})
keydown({...enter, altKey: true})
keydown({...enter, repeat: true})
assert.equal(submissions, 0)
assert.equal(prevented, 0)
keydown(enter)
assert.equal(submissions, 1)
assert.equal(prevented, 1)
"""
        result = run_js(setup + handler + assertions)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(lint(handler, 'js'), [])
        broken_handler = handler.replace(' && event.keyCode !== 229', '')
        self.assertEqual([item.rule for item in lint(broken_handler, 'js')], ['F01'])
        broken = run_js(setup + broken_handler + assertions)
        self.assertNotEqual(broken.returncode, 0)
        self.assertIn('1 !== 0', broken.stderr)



def javascript_recipe(name):
    recipes = (ROOT / 'skills/japanese-web-design/references/recipes.md').read_text(encoding='utf-8')
    snippet, = [source for source in re.findall(r'```js\n(.*?)```', recipes, re.S) if name in source]
    return snippet


def run_js(probe):
    return subprocess.run(['node', '--input-type=module'], input=probe, capture_output=True, text=True)


if __name__ == '__main__':
    unittest.main()
