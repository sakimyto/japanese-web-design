# 日本語入力とフォーム

版: 1.1.0。資料確認日: 2026-12-05。

catalog.jsonから生成。数値の目安と公開実践は、用途に合わせて比較する。

## F01 変換確定Enterで送信しない

根拠の種類: 公開実践（適用範囲を確認する）。対象: 日本語。

レビュー時の優先度の目安: `blocker`（操作不能・データ喪失）

よく使う画面: フォーム

使う場面: keydownのEnterに検索・送信を割り当てるか、変換確定で誤送信の報告があるとき。

独自Enterを必要としなければネイティブフォームと送信ボタンを使う。独自処理ではisComposingに加え、compositionendが先に来るSafari系のキーコード229を除外し、変換確定中に既定動作を奪わない。

例: 変換候補の確定をEnterで行い、その後の明示的な送信を区別する。

避ける例: EnterとisComposingだけを見て送信。

修正例: 通常のフォームと送信ボタンを使い、独自送信なら229を受けたEnterを処理しない。

例外・注意: 229は非推奨APIを使う互換策。固定時間で次のEnterを抑制せず、対象OS・IMEでイベント列と送信の回数を確認する。

確認: 実OS・IMEで変換中、確定直後、通常Enter、Shift+Enter、送信ボタンを確認する。

出典: [Google Chrome IME-safe enter-to-submit](https://developer.chrome.com/docs/modern-web-guidance/guides/forms/ime-safe-enter-submit)、[WebKitのIMEイベント順序の報告](https://bugs.webkit.org/show_bug.cgi?id=324380)

## F02 入力中の値を勝手に整形しない

根拠の種類: 編集上の仮説（実画面で比較する）。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: フォーム

使う場面: inputイベントで全半角変換、区切り文字挿入、値の書き戻しを行うとき。

変換中は入力値を書き戻さない。郵便番号など入力契約が明確な欄だけを確定後のblurまたは送信境界で整形し、氏名・住所には一律の文字変換をかけない。

例: かな変換の途中で全角数字を半角へ書き換えない。

例外・注意: 検索補助と登録する氏名では許容できる変換が異なる。仕様があれば優先する。

確認: 候補選択、カーソル移動、貼り付け、取り消しを実際に操作する。

出典: [Google Chrome IME-safe enter-to-submit](https://developer.chrome.com/docs/modern-web-guidance/guides/forms/ime-safe-enter-submit)、[Unicode UAX #15](https://www.unicode.org/reports/tr15/)

## F03 氏名の構造を決めつけない

根拠の種類: 公開実践（適用範囲を確認する）。対象: 日本語で差が出やすい共通事項。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: フォーム

使う場面: 氏名欄を新設するか、姓と名の分割や文字種の必須条件を設計するとき。

業務上の理由がなければ氏名一欄にautocomplete="name"を使う。分割が必要ならgiven-nameとfamily-nameを付け、単名や空白を含む氏名の扱いを用意する。氏名資料は国際化の実装指針であり、分割禁止の技術仕様ではない。

例: 「氏名」一欄と、「姓」「名」の二欄をデータ利用目的から選ぶ。

避ける例: 姓名2項目、漢字必須、国外の名前も同じ入力制約。

修正例: 業務上の理由がなければ氏名一欄とautocomplete="name"。

例外・注意: 本人確認等で構造が指定されている場合は、例外時の案内も用意する。

確認: 長い名前、中黒、空白、単名、漢字以外を含む名前で確認する。

出典: [W3C Personal names around the world](https://www.w3.org/International/questions/qa-personal-names)、[WHATWG HTML autofill](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#autofill)

## F04 ふりがなと文字種の制約を目的から決める

根拠の種類: 編集上の仮説（実画面で比較する）。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: フォーム

使う場面: 氏名とは別にふりがなを求めるか、ひらがな・カタカナの制約を加えるとき。

読み仮名を収集する理由を確認し、必要な文字種と例を入力前に示す。見た目だけで全角やカタカナを強制しない。

例: 「フリガナ」の説明に、受け付ける表記と必要な理由を添える。

例外・注意: 外部システムの制約がある場合は、その範囲と修正方法を案内する。

確認: ひらがな、カタカナ、長音、中黒、空白で期待する受理・案内になるか確認する。

出典: [W3C Personal names around the world](https://www.w3.org/International/questions/qa-personal-names)、[デジタル庁 インプットテキスト: 使い方](https://design.digital.go.jp/dads/components/input-text/usage/)

## F05 住所の自動入力後も修正できるようにする

根拠の種類: 編集上の仮説（実画面で比較する）。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: フォーム

使う場面: 郵便番号やブラウザの自動入力から住所欄へ値を補うとき。

日本の住所を扱う場合は郵便番号補助を検討し、補完失敗や新しい住所でも手動入力できる経路を残す。

例: 郵便番号から都道府県等を補完しても、町名や建物名を編集できるようにする。

例外・注意: 日本語サイトが国内住所だけを受け付けるとは限らない。対象地域を先に決める。

確認: ハイフンあり・なし、補完0件、集合住宅、長い住所、対象外国住所を確認する。

出典: [デジタル庁 インプットテキスト: 使い方](https://design.digital.go.jp/dads/components/input-text/usage/)、[WHATWG HTML autofill](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#autofill)

## F06 桁のある識別子を数値にしない

根拠の種類: 技術仕様・標準の解説。対象: 日本語で差が出やすい共通事項。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: フォーム

使う場面: 郵便番号、電話番号、会員番号など先頭0を持つ識別子を受け取るとき。

郵便番号や電話番号など計算しない文字列を、先頭の0を落とす数値モデルにしない。typeとinputmodeを目的に合わせて選ぶ。

例: 郵便番号はtextとnumeric入力補助、電話番号はtelを候補にする。

避ける例: type="number"の郵便番号を数値へ変換。

修正例: 先頭0を保つ文字列で受け、国内の郵便番号に限り許容した数字とハイフンを整形。

```html
<label for="postal">郵便番号</label>
<input id="postal" name="postal" inputmode="numeric" autocomplete="postal-code">
```

例外・注意: 国際番号、内線、記号の有無は実際の対象範囲で決める。

確認: 先頭0、貼り付け、戻る操作、自動入力で値が変わらないか確認する。

出典: [WHATWG HTML autofill](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#autofill)、[デジタル庁 インプットテキスト: 使い方](https://design.digital.go.jp/dads/components/input-text/usage/)

## F07 説明とエラーを入力中も見せる

根拠の種類: 公開実践（適用範囲を確認する）。対象: 日本語で差が出やすい共通事項。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: フォーム

使う場面: 入力形式の例やエラーをplaceholderだけで伝えるか、説明がフォーカスで消えるとき。

labelを置き、必要な条件と例をサポートテキストにする。placeholderだけに説明を置かず、必須・任意を文字でも示す。

例: 「郵便番号」の下に入力例を表示し、エラーと区別する。

例外・注意: デジタル庁の記号の使い方は、そのデザインシステムのルールであり全製品への義務ではない。

確認: 入力済み、エラー、読み上げの各状態で、条件と対象を特定できるか確認する。

出典: [デジタル庁 インプットテキスト: 使い方](https://design.digital.go.jp/dads/components/input-text/usage/)、[デジタル庁 インプットテキスト: アクセシビリティ](https://design.digital.go.jp/dads/components/input-text/accessibility/)

## F08 文字数制限を変換中に衝突させない

根拠の種類: 公開実践（適用範囲を確認する）。対象: 日本語。

レビュー時の優先度の目安: `major`（内容理解・操作に支障）

よく使う画面: フォーム

使う場面: 文字数の上限・カウンターがあり、結合文字、絵文字、変換途中や貼り付けを扱うとき。

利用者向けの文字数は書記素単位を検討する。Intl.Segmenterで確定した値を数え、変換中に切り捨てない。サーバーの保存上限と利用者向け上限は区別する。

例: 「が」、結合濁点、絵文字を、仕様で定めた文字数として数える。

避ける例: value.lengthで数え、変換中にsliceで切る。

修正例: 確定後の書記素数を表示し、超過時は値を残してエラーを出す。

例外・注意: UTF-16長、書記素数、バイト数のどれが正しいかは保存先の契約で異なる。

確認: 上限前後、長いかなからの漢字変換、貼り付け、送信後の入力保持を確認する。

出典: [Mozilla Intl.Segmenter](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/Segmenter)、[Google Chrome IME-safe enter-to-submit](https://developer.chrome.com/docs/modern-web-guidance/guides/forms/ime-safe-enter-submit)
