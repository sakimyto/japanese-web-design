# 日本語の画面で試す実装例

既存のコンポーネントとデザイントークンを先に確認する。以下は特定の問題を比較するための例であり、画面全体への一括適用はしない。数値は編集上の仮説。対象ブラウザと実フォントで確認する。

## 見出しが窮屈に見える

関係する項目は T04、T05、C02、C03、A02。日本語の複数行見出しでは、英語の短い見出し向けの行高と字間を見直す。

```css
.hero-title:lang(ja) {
  font-size: clamp(1.75rem, 1rem + 3vw, 3.5rem);
  line-height: 1.4;
  letter-spacing: normal;
  word-break: normal;
}
```

まず幅と文字サイズで調整する。可変項に文字相対単位を含めても、拡大率を保証する式ではない。ブラウザの200%文字拡大と狭い幅で別々に確認する。`white-space: nowrap` を見出し全体へ加えたり、本文へ幅に依存する `br` を大量に埋め込んだりしない。助詞だけの最終行を避ける場合も、コピーの条件や意味を削らない。`word-break: auto-phrase` を比較するときは対象ブラウザと無効時の表示を確認し、短い見出しと長い本文を別に評価する。

## 本文の幅を日本語で検討する

関係する項目: L03、C05。`ic` は基準文字の送り幅から決まる単位で、文章中の文字数そのものではない。`ch` も日本語一文字の幅ではない。

```css
.article-body:lang(ja) {
  max-inline-size: 42rem;
  max-inline-size: 40ic;
  line-height: 1.75;
  letter-spacing: normal;
  text-align: start;
}

.article-body .long-url {
  overflow-wrap: anywhere;
}
```

40icと1.75は試す値。横幅、字面、読む目的で調整する。長いURLの折り返しを解決する指定は対象へ絞り、和文全体を `break-all` にしない。

## 約物と和欧間隔を比較する

関係する項目: C06、C07。字幅を変えるOpenType機能、句読点の空き、和欧の自動間隔は別々に比較する。表示調整のために元の文字列へ空白を一括挿入しない。

```css
@supports (text-spacing-trim: trim-start) {
  .display-title:lang(ja) {
    text-spacing-trim: trim-start;
  }
}

@supports (text-autospace: normal) {
  .mixed-copy:lang(ja) {
    text-autospace: normal;
  }
}
```

「『AI』で作るWebサイト、2026年11月。」など、括弧・英字・数字を含む実文を比較する。`@supports` は構文を受理するかの検査であり、望む組版になる保証ではない。対象フォントが変わった場合と、指定を外した場合も見る。

## 和欧混植で字面を揃える

関係する項目は T01、T02、T07、T08、A01。「API連携（月額3,000円）」を実際のフォントで確認する。OS標準だけを使うなら、欧文のArial、日本語のヒラギノとメイリオ、最後に汎用フォールバックの順から試す。`system-ui` を先頭へ置くとOS側の和文グリフで指定書体が使われないことがある。Windowsの游ゴシック400が細く見える環境では、メイリオや手元で確認した実ウェイトを比較する。

欧文フェイスだけを調整したい場合の例。ローカルのArialがなければ次のフォントへ落ちる。記号や英字アクセントまで一律に担当させず、実際に使う範囲を確認する。

```css
@font-face {
  font-family: "UI Latin";
  src: local("Arial");
  font-weight: 400;
  unicode-range: U+0020-007E;
  size-adjust: 100%;
}

.price-copy:lang(ja) {
  font-family: "UI Latin", Arial, "Hiragino Kaku Gothic ProN", Meiryo, sans-serif;
  font-synthesis: none;
}
```

100%は測定前の開始値。実際の欧文サイズ・和文基線・切り替え時の行送りを測る。`font-synthesis: none` で擬似斜体だけでなく擬似太字も消えるため、必要なウェイトを用意するか、太さに依存しない強調にする。暗色テーマでも細い文字の判読性とコントラストを別々に確認する。[CSSのfont-face定義](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/%40font-face)

## 短い見出しに文節で折り返す候補を置く

関係する項目は C01、C02、C03、C04。まずコピーと表示幅を変えずに、読みやすい切れ目へ `<wbr>` を置く。短い見出しだけに適用し、長い文節が収まらなければ途中でも折り返せるようにする。

```html
<h2 class="phrase-title" lang="ja">部署をまたいだ<wbr>承認作業を、<wbr>ひとつに。</h2>
```

```css
.phrase-title:lang(ja) {
  word-break: keep-all;
  overflow-wrap: anywhere;
}
```

動的な原稿に規則的に候補を置くなら、ビルド側で [BudouX](https://github.com/google/budoux) の日本語パーサーで文節に分け、各文節をエスケープされるテキストとして出力する。区切りにだけ `wbr` 要素を挟む。未信頼の文字列をHTMLとして挿入しない。`word-break: auto-phrase` と比較する場合は別案にし、未対応時は通常の禁則を残す。いずれも原文の `textContent` を保持し、狭い画面と拡大時に文節が長すぎないか確認する。

## 金額・日付・長い列見出しを揃える

関係する項目は N02、N04、N05、N06。通貨・時刻帯・暦をデータ表示の境界で決める。下の瞬間は東京で2026年12月5日00:30。製品上の意味が「時刻を持たない日付」なら、UTCの瞬間に変換せず別の値として扱う。

```js
const yen = new Intl.NumberFormat('ja-JP', { style: 'currency', currency: 'JPY' })
const tokyo = new Intl.DateTimeFormat('ja-JP', {
  timeZone: 'Asia/Tokyo', dateStyle: 'medium', timeStyle: 'short',
})
const era = new Intl.DateTimeFormat('ja-JP', {
  timeZone: 'Asia/Tokyo', calendar: 'japanese', era: 'long',
  year: 'numeric', month: 'long', day: 'numeric',
})
const instant = new Date('2026-12-04T15:30:00Z')
yen.format(3000)
tokyo.format(instant)
era.format(instant)
```

欠損値はフォーマッターへ渡す前に分岐し、「未集計」など状態を示す。実際の0円や税込・税別と混同しない。比較列にだけ `text-align: end` と `font-variant-numeric: tabular-nums` を設定する。`<th scope="col">` の「今月のご請求金額（税込）」は省略せず折り返す。二次元比較が必要なら表の外枠でスクロールを受け止め、ページ全体にはみ出させない。

## 氏名・郵便番号・電話番号を受け取る

関係する項目は F02、F03、F05、F06、F07、A08。ラベルは入力値と独立して表示する。郵便番号は日本国内の仕様に限定した例。電話の国番号や内線を受け付けるかは別に決める。

```html
<label for="full-name">氏名</label>
<input id="full-name" name="full-name" autocomplete="name">

<label for="postal">郵便番号</label>
<p id="postal-help">例：0600001（ハイフンを含む貼り付けも可）</p>
<input id="postal" name="postal" inputmode="numeric" autocomplete="postal-code"
       aria-describedby="postal-help">

<label for="phone">電話番号</label>
<input type="tel" id="phone" name="phone" autocomplete="tel">
```

住所に住所欄があるなら `street-address` または `address-level1`、`address-level2`、`address-line1` などを実データに合わせて使う。自動補完後も編集可能にする。氏名を分ける要件がある場合は `family-name` と `given-name` を使う。ふりがなを氏名用トークンで代用しない。

```js
function normalizePostal(value) {
  const text = value.trim().replace(/[０-９]/g,
    digit => String.fromCharCode(digit.charCodeAt(0) - 0xFEE0))
  return /^[0-9]{3}[-－]?[0-9]{4}$/.test(text) ? text.replace(/[-－]/, '') : value
}

let composingPostal = false
postal.addEventListener('compositionstart', () => { composingPostal = true })
postal.addEventListener('compositionend', () => { composingPostal = false })
postal.addEventListener('blur', () => {
  if (composingPostal) return
  const normalized = normalizePostal(postal.value)
  if (normalized !== postal.value) postal.value = normalized
})
```

ここでの `postal` は対象の入力要素。入力中は値を書き換えない。blur時にまだ変換中なら更新を見送る。変換確定後の送信境界でも同じ処理を通す。無効な値は消さず、エラーが出たら `aria-invalid="true"` と説明への参照を追加する。他の欄も残す。電話番号は先頭0、国番号のプラス、許可した区切りを文字列のまま検証・保存する。氏名にはこの正規化を適用しない。

## 変換確定Enterと送信を分ける

関係する項目は F01、F02。独自のEnter送信を仕様に含めないフォームでは、標準の `<form>` と `<button type="submit">` を使い、送信処理を `submit` に集約する。

チャットなど、複数行の `textarea` でEnterを送信へ割り当てる場合の例。`composer` はテキストエリア、`form` は所属フォーム、`submitButton` はその送信ボタンを指す。変換確定キーはキャンセルせず、送信にも回さない。

```js
function shouldSubmitOnEnter(event) {
  if (event.key !== 'Enter' || event.defaultPrevented) return false
  if (event.shiftKey || event.altKey || event.ctrlKey || event.metaKey || event.repeat) return false
  return !event.isComposing && event.keyCode !== 229
}

composer.addEventListener('keydown', (event) => {
  if (!shouldSubmitOnEnter(event)) return
  event.preventDefault()
  form.requestSubmit(submitButton)
})
```

一部のSafari系環境では `compositionend` が先に届き、確定Enterの `keydown` では `isComposing` が偽でも `keyCode` が229になる。一方、続く `keyup` では `keyCode` が13・`isComposing` が偽になるため、送信判定は `keyup` や `keypress` ではなく `keydown` に限定する。フラグを `compositionend` で消すだけではこの順序を扱えない。229は非推奨APIを使う互換策で、固定時間で後続のEnterを止めない。ボタンとキーの両方を `submit` で処理し、`form.submit()` で検証を迂回しない。実機で候補確定、次のEnter、Shift+Enter、ボタン、モバイルキーボードを試す。[WebKitの観測記録](https://bugs.webkit.org/show_bug.cgi?id=324380)

## 確定済みの入力を書記素単位で数える

関係する項目は F02、F08、N08。「が」と「👩‍💻」はそれぞれ視覚上の一まとまりとして数える。UTF-16の `length` やコードポイント分割で代用しない。

```js
const segmenter = typeof Intl.Segmenter === 'function'
  ? new Intl.Segmenter('ja', { granularity: 'grapheme' })
  : null

function countCommitted(value) {
  return segmenter ? Array.from(segmenter.segment(value)).length : null
}

let composing = false
composer.addEventListener('compositionstart', () => { composing = true })
composer.addEventListener('compositionend', () => {
  composing = false
  refreshCount()
})
composer.addEventListener('input', event => {
  if (!composing && !event.isComposing) refreshCount()
})
function refreshCount() {
  const count = countCommitted(composer.value)
  counter.textContent = count === null ? '' : `${count}文字`
}
```

`counter` はカウンターの表示要素。ブラウザによって確定の最終 `input` が `compositionend` の後に届くため、両方で表示のみを更新する。未対応時は正確でない表示を出さず、必要なら別途書記素分割を用意する。入力値を切り捨てず、送信時にサーバーの保存条件と合わせて超過を伝える。IME中、貼り付け、上限ちょうど、上限を一書記素超えたときを確認する。

## ルビと縦組みの数字を扱う

関係する項目は C08、A06。非対応環境で「組版（くみはん）」になるように `rp` を添える。括弧も句読点も読める順番で書く。

```html
<p class="vertical-copy" lang="ja">
  <ruby>組版<rp>（</rp><rt>くみはん</rt><rp>）</rp></ruby>の資料は
  <span class="two-digits">12</span>月に公開します。
</p>
```

```css
.vertical-copy:lang(ja) {
  writing-mode: vertical-rl;
  text-orientation: mixed;
}
.vertical-copy:lang(ja) .two-digits {
  text-combine-upright: all;
}
```

`all` は指定要素の中身をまとめる。大きい数字や長い英字まで同じspanに入れない。表示、コピー、読み上げは別々に試す。

## 破壊的な操作の確認文を書く

関係する項目は W01、W03。削除対象と影響範囲が分かる日本語にする。例は「請求書の下書き『11月分』を削除しますか？」。本文は「この下書きだけが削除されます。送信済みの請求書は変更されません。削除後は復元できません。」。実際に復元できるサービスなら最後の文は変更する。

```html
<dialog aria-labelledby="delete-title" aria-describedby="delete-impact">
  <h2 id="delete-title">請求書の下書き「11月分」を削除しますか？</h2>
  <p id="delete-impact">下書きだけが削除されます。送信済みの請求書は変更されません。削除後は復元できません。</p>
  <form method="dialog">
    <button value="cancel" autofocus>キャンセル</button>
    <button value="delete">下書きを削除</button>
  </form>
</dialog>
```

モーダルは `showModal()` で開き、開く直前に `returnValue` を空に戻す。明示的な削除確定だけを処理し、キャンセルとEscではデータを変更しない。閉じた後は起点ボタン、対象の削除で起点がなくなるなら近くの操作へフォーカスを戻す。[WAIのモーダル設計パターン](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)
