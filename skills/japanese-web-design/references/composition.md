# 改行と日本語組版

版: 1.1.0。資料確認日: 2026-12-05。

catalog.jsonから生成。数値の目安と公開実践は、用途に合わせて比較する。

## C01 言語を宣言して禁則を確認する

根拠の種類: 技術仕様・標準の解説。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: すべて

使う場面: HTMLの言語が不明か、和文の行頭・行末で句読点や括弧の位置が不自然なとき。

日本語の文書には適切なlangを宣言する。通常の改行を基点にし、必要な箇所でline-break:strictを比較する。

例: 「『次の一歩』を、今日から。」の句読点と括弧を見る。

例外・注意: strictは全ての見出しの意味的な改行を保証しない。多言語ページ全体をjaにしない。

確認: 「、。）」が行頭に孤立せず、「（」が行末に残らないか対象ブラウザで確認する。

出典: [W3C Declaring language in HTML](https://www.w3.org/International/questions/qa-html-language-declarations)、[W3C CSS Text Level 3](https://www.w3.org/TR/css-text-3/)

## C02 CJKの折り返しを止めない

根拠の種類: 技術仕様・標準の解説。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: すべて

使う場面: 狭いカードで和文がはみ出すか、全体指定で英単語まで途中で切れるとき。

word-break:normalを基点にし、keep-allを日本語本文全体に設定しない。break-allも英語の長い語を壊すため、全体への設定を避ける。

例: 「お問い合わせはこちらから」を狭いカードへ入れる。

例外・注意: 短い固有名詞を一塊にしたい場合は局所指定と、幅不足の処理を用意する。

確認: 320px相当と長い固有名詞で横にはみ出さないか確かめる。

出典: [Mozilla word-break](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/word-break)

## C03 意味の切れ目と画面幅を両方見る

根拠の種類: 編集上の仮説（実画面で比較する）。対象: 日本語。

レビュー時の優先度の目安: `polish`（仕上げ）

よく使う画面: LP、記事

使う場面: 短い見出しの折り返しで、助詞や接尾辞が一字だけ孤立するとき。

文言・幅・サイズを調整してから、短い見出しで文節単位のwbrやBudouX、auto-phraseを比較する。分割結果を確認し、段落全体のkeep-allや見出し全体のnowrapは避ける。

例: 「毎日の経理を、もっと軽く。」を一行、二行、三行で読む。

避ける例: 狭い画面でも見出し全体をnowrap。

修正例: 短い見出しに文節ごとの候補を置き、320pxと文字拡大で再確認。

例外・注意: 一字だけの最終行は直ちに規格違反ではない。短歌や固有のコピーは意図を守る。

確認: 各幅で意味を追え、調整のために主張を変えていないか確認する。

出典: [W3C 日本語組版処理の要件](https://www.w3.org/TR/jlreq/)、[Mozilla word-break](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/word-break)

## C04 固定改行は対象のコピーに限定する

根拠の種類: 編集上の仮説（実画面で比較する）。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: LP、記事

使う場面: 特定幅で整えるために見出しのコピーへbrを直接挿入しようとするとき。

CMS本文へ表示幅依存のbrを埋め込まず、短いコピーに必要な場合だけ使う。wbrは改行候補であり、日本語の他の改行を禁止しない。

例: PC用の「二行の見出し」をスマホでも同じ改行に固定しない。

例外・注意: 詩、住所の構造、編集上の改行には意味があるため保つ。

確認: 文字を拡大し、brの前後に一字だけの行が出ないか確認する。

出典: [W3C CSS Text Level 3](https://www.w3.org/TR/css-text-3/)、[W3C WCAG 2.2 Understanding: Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)

## C05 均等配置の副作用を見極める

根拠の種類: 編集上の仮説（実画面で比較する）。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: 記事

使う場面: 和文本文を均等配置にし、短い行や和欧混在行の空きが広がったとき。

短い説明文やカードでは左揃えを基点にし、text-align:justifyによる字間の伸びを確認する。長文の均等配置は目的がある場合に比較する。

例: 数字と英語を含む短い段落で、文字間の空きが大きく変わらないかを見る。

避ける例: bodyにtext-align: justifyを指定。

修正例: 左揃え相当のstartを起点に、言語を宣言した本文だけで均等配置を比較。

例外・注意: 出版物に近い長文の組版まで一律に禁止しない。

確認: 段落末尾、長い英語、約物の連続を含む実文で比較する。

出典: [W3C CSS Text Level 3](https://www.w3.org/TR/css-text-3/)

## C06 paltと句読点の調整を区別する

根拠の種類: 技術仕様・標準の解説。対象: 日本語。

レビュー時の優先度の目安: `polish`（仕上げ）

よく使う画面: すべて

使う場面: 括弧やかなの詰めにOpenType機能や句読点の空き調整を使うとき。

paltはフォントの字幅・間隔に関わる機能で、pwidとは異なる。句読点の空きを調整する目的ならtext-spacing-trimも比較し、本文全体への重ね掛けを避ける。

例: 短い見出しの括弧だけを検討し、表の桁揃えは保つ。

例外・注意: 対応するOpenType機能がなければ同じ結果にはならない。

確認: 有効・無効の両方で本文、括弧、価格、表の幅を比較する。

出典: [Mozilla font-feature-settings](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/font-feature-settings)、[Mozilla font-variant-east-asian](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/font-variant-east-asian)、[Mozilla text-spacing-trim](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/text-spacing-trim)

## C07 和欧間隔をデータの空白だけで作らない

根拠の種類: 技術仕様・標準の解説。対象: 日本語で差が出やすい共通事項。

レビュー時の優先度の目安: `polish`（仕上げ）

よく使う画面: すべて

使う場面: 和文と半角英数字の境界を整えるために、原文への空白挿入を検討するとき。

text-autospace等を検討するときは対応環境を確認し、保存する文字列と見た目の間隔を区別する。原文の空白を一括挿入・削除しない。

例: 「AIで作るWebサイト」と「2026年11月」の空きを比較する。

例外・注意: 製品名・コード・利用者入力の空白には意味があり得る。

確認: コピーした値を照合し、機能が無効でも文意が保たれるか確かめる。

出典: [Mozilla text-autospace](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/text-autospace)、[W3C CSS Text Level 4](https://www.w3.org/TR/css-text-4/)

## C08 ルビと縦組みは専用の確認をする

根拠の種類: 技術仕様・標準の解説。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: 記事

使う場面: 難読語に読みを添えるか、縦組みの中に数字・欧字・括弧が入るとき。

ルビはrubyとrtで表し、対応しない表示への括弧をrpに置く。縦組みの二桁だけを横に並べたい場合は、その部分にtext-combine-uprightを使い、範囲を広げすぎない。

例: 「組版」にルビを付け、縦組みの「2026」「（仮）」を見る。

避ける例: 漢字の後ろに小さいspanで読みを足す。

修正例: ruby・rtで意味を伝え、rpで非対応時の括弧も入れる。

```html
<ruby>組版<rp>（</rp><rt>くみはん</rt><rp>）</rp></ruby>
```

例外・注意: 横組みの全画面を縦組みに変える義務はない。読み上げ挙動は環境で異なる。

確認: 数字・括弧の向き、ルビの重なり、選択・コピー、読み上げ順を実機で確認する。

出典: [WHATWG HTML ruby](https://html.spec.whatwg.org/multipage/text-level-semantics.html#the-ruby-element)、[Mozilla writing-mode](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/writing-mode)
