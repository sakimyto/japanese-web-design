# 日本語Webデザイン補助

いつものデザインスキルに、日本語の調整を。

和欧混植、見出しの改行、文字の密度、UI文言、日本語入力を扱うAgent Skillです。frontend-designなどの既存スキルと併用し、ブランドや構成を保ちながら日本語の実文で調整します。

[Webガイド](https://sakimyto.com/japanese-web-design) · [AI向け資料](https://sakimyto.com/japanese-web-design/for-ai) · [v1.0.1のZIP](https://github.com/sakimyto/japanese-web-design/releases/tag/v1.0.1) · [sakimytoの実験](https://sakimyto.com/lab/japanese-web-design)

公開済みはv1.0.1です。開発中の1.1.0では64項目の適用条件と優先度、実装例、評価チェックを更新し、検索CLIと静的チェッカーを追加しています。下のインストール例は公開済みのv1.0.1を指定します。

## 導入

[skills CLI](https://github.com/vercel-labs/skills)で、プロジェクトのディレクトリから追加します。Node.jsの条件はCLIの公式資料で確認してください。

```sh
npx skills add https://github.com/sakimyto/japanese-web-design/tree/v1.0.1/skills/japanese-web-design --skill japanese-web-design
```

導入するエージェントを選びます。Codexへ指定する場合は `--agent codex`、Claude Codeへ指定する場合は `--agent claude-code` を付けられます。同名のスキルがある場合は、更新前に内容を確認してください。グローバル導入は必要なときだけ選びます。

ZIPを使う場合は、展開した `japanese-web-design/` フォルダ全体をエージェントのスキル探索先へ配置します。Codexのプロジェクト設定なら `.agents/skills/japanese-web-design/` です。探索先やZIPアップロードへの対応は製品ごとに異なります。

## 既存のデザインスキルと使う

```text
frontend-design と japanese-web-design を使って、日本語の料金ページを作って。
既存のブランド方針を保ち、見出しの改行、文字の密度、価格と条件のまとまり、
操作ラベルを調整して。適用したルールと、未確認の表示・動作も教えて。
```

レビューにも使えます。

```text
japanese-web-design を使って、この画面の日本語をレビューして。
まず実文の改行と和欧混植を確認し、入力欄があればIMEと文字数制限も見て。
指摘にはルールID、観測した問題、修正案、確認方法を付けて。
```

スキル同士を自動で順番に起動する機能はありません。併用を依頼すると、補助スキルが必要な分野の資料を参照します。既存のデザインシステムを上書きするCSS、必須のネット接続、実行スクリプト、フォント本体はスキルへ含めていません。

## 収録内容

開発版は資料42件を参照した8分野64項目です。各項目に適用条件、例、例外、確認方法、出典があり、1.1.0から優先度の目安と主な対象画面が加わります。

| 分野 | 主な内容 |
| --- | --- |
| [書体と文字の密度](skills/japanese-web-design/references/typography.md) | 日本語の実グリフ、OS差、行高・字間、和欧混植、フォント配信 |
| [改行と日本語組版](skills/japanese-web-design/references/composition.md) | 禁則、keep-all、固定改行、palt、約物、ルビ、縦組み |
| [情報のまとまり](skills/japanese-web-design/references/layout.md) | 日本語見出し、行長、余白、密度、カード、ボタン |
| [UI文言](skills/japanese-web-design/references/writing.md) | 操作語、状態、敬語、エラー、リンク、コピーの意味 |
| [日本語入力](skills/japanese-web-design/references/forms.md) | IME、氏名、ふりがな、住所、先頭0、最大長 |
| [表記とデータ](skills/japanese-web-design/references/locale.md) | Unicode正規化、通貨、万・億、日時、和暦、桁揃え |
| [アクセシビリティ](skills/japanese-web-design/references/accessibility.md) | 拡大、字間変更、文字画像、読み上げ、ターゲット領域 |
| [評価](skills/japanese-web-design/references/review.md) | 実文、比較条件、境界幅、例外、効果の主張 |

[実装例](skills/japanese-web-design/references/recipes.md)と[8つの評価課題](skills/japanese-web-design/references/evaluation.md)も同梱します。

技術仕様・標準の解説、企業等の公開実践、編集上の仮説は区別します。特定企業のサイズ基準や数値の目安を、全ての日本語サイトの義務にはしません。日本語固有の判断に加え、日本語で問題が出やすい共通事項も含みます。

## 検証と限界

データ・出典の整合、生成資料との一致、ZIPの内容を検査します。Webガイドは sakimyto.com のアプリにあり、検索条件の組合せや不正な文字列の検査はそちらで行います。

生成AIの出力改善率や、日本語話者による独立した比較評価はまだ測定していません。Webガイドの修正例は自作の編集例であり、スキルの効果を測った実験結果ではありません。実IMEやスクリーンリーダーを含む全環境への対応も保証しません。確認した範囲は [検証記録](docs/verification.md) に残します。

## 開発版の検索と静的チェック

リポジトリのルートから実行します。追加ライブラリは不要です。これらのツールは `scripts/` にあり、スキルZIPには入りません。

```sh
python3 scripts/package.py list
python3 scripts/package.py show F01
python3 scripts/package.py search '和欧混植'
python3 scripts/lint_jp_ui.py path/to/page.html path/to/theme.css path/to/form.js
```

`list` と `search` はルールID・分野・タイトルをタブ区切りで表示します。`show` は実装例と出典を含むルール詳細を表示します。検索は全角・半角や英字の大小を区別しません。英数字だけの語は、別の英数字の途中では一致しません。該当なしは終了コード1です。

静的チェッカーは指定したUTF-8のHTML・CSS・JavaScriptを読み、ファイルと行番号、ルールIDを返します。文字サイズの `clamp()`、全体の字間、言語を考慮しない均等配置、ルビの `rp`、独自EnterのIMEガードを確認します。終了コードは0が指摘なし、1が要確認箇所あり、2が読み込み・入力形式のエラーです。テンプレート言語、CSSカスケードやJSのデータフローは解釈せず、実ブラウザや支援技術でも確認してください。

## 開発

Python 3.15.0とNode.js 26.12.1で検査しています。生成に追加ライブラリは不要です。JavaScript実装例のテストにはNode.jsを使います。

```sh
bun run build
bun run test
```

編集元は `catalog.json`。構造は [catalog.schema.json](catalog.schema.json)、出典の取得記録と監査専用資料の区別は `source-audit.json` にあります。ルールを変えたら、生成した参照Markdownと同じ変更に含めます。Webガイドは、リリースしたタグの `catalog.json` を sakimyto.com 側へ取り込んで表示します。CSS例・実装例・評価課題・スキル本体はそれぞれの元ファイルを編集します。

公開手順と復旧方法は [releasing.md](docs/releasing.md) にあります。

## ライセンスと出典

自作部分は[MIT](LICENSE)。第三者の資料はリンクで参照し、ライセンスを変更したり、本文・フォント・画像を再配布したりしません。[参照資料と限界](skills/japanese-web-design/references/sources.md)に各資料の役割を記録しています。

## English quick start

An additive Agent Skill for Japanese web typography and UI. Use it alongside your preferred design skill; it preserves the project's visual direction and adds Japanese-content checks. The reference material is in Japanese.

Install with the command above, then ask: “Use frontend-design and japanese-web-design to build this Japanese page. Preserve the brand direction and review real Japanese copy, line breaks, mixed Latin/Japanese type, density, and form input.”

The 64 rules distinguish technical specifications, published practices, and editorial hypotheses. This project does not claim a measured improvement in generated designs or conversion rates.
