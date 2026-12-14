毎日更新の手順: index.html / hiraeth_tokyo.ics を更新した後に必ず `python3 tools/hime_overlay.py` を実行してからcommit/push。
姫咲こはく(@KOHAKU_HIRAETH)・新メンバー・開場/開演の情報は tools/overlay.json で管理（新しい告知が出たらここを更新）。

表示のしくみ:
- ページを開いた日（日本時間）の1週間前より前の予定は、index.html に残っていても JavaScript が非表示にする。過去分を手で消す必要はない。.ics は従来どおり過去分も残す。
- 週間カレンダー（今週・来週くらい／今日の1週間前〜2週間先）はやや詳細。月カレンダーは短い名前（スマホでは件数）だけ。
- 月カレンダーで予定がある日付をタップすると、週間カレンダー（範囲内）またはその月の予定一覧（範囲外・折りたたみは自動で開く）のその日へスクロールする。日付の id とリンクは JavaScript が付ける。
- バナーは公式発表と最新の確認日を先に出し、古い確認メモは折りたたむ（hime_overlay.py が自動で分ける）。
- 各イベントの特典・チケット・食い違い注記は折りたたみ。開場・開演・出番・メンバーの出欠・こはくの重要情報は見える位置に残す。
- 「今日」の印も JavaScript が日本時間で付けるので、日付クラスの付け忘れがあっても表示はずれない。
- ホーム画面アイコン（apple-touch-icon.png / icons/ / favicon / manifest.json）は静的ファイル。index.html の <head> にある icon と manifest の link は消さない。hime_overlay.py は <!--HO--> 以外の head を触らない。

毎日更新の手順に追加: `python3 tools/hime_overlay.py` のあと（または index.html だけを直したあと）に `python3 tools/write_build_version.py` を実行する。version.json と `<meta name="build">` が今の日本時間に更新される。これを push すると、開いているページが古いコピーを捨てて最新版を取りにいける。

キャッシュと「更新」ボタン:
- GitHub Pages は HTML / .ics / manifest に Cache-Control: max-age=600（10分）を付ける。サービスワーカーは使っていない。予定データは hiraeth_tokyo.ics を実行時に読み込むのではなく、index.html に直接書いてある。
- このため、iPhone のホーム画面アプリ（standalone）や通常のブラウザ再読み込みでも、最大10分＋端末側のキャッシュで古いページが出ることがある。
- 対策: no-cache の meta、開いたときとフォアグラウンドに戻ったとき（visibilitychange / pageshow）に version.json を cache: 'no-store' と ?v=時刻 で取り、ページ内の build と違えば ?v=時刻 を付けて再読み込みする。誰でも使える ↻ ボタンも同じキャッシュ回避の再読み込みをする。manifest.json の start_url は ./?app=1 で、ホーム画面アプリ用の入口を分けている。
- 「更新」（Bot 再確認）ボタンは初期状態では出ない。オーナー用 URL（?owner=キー）を一度開くと、ページの JS が SHA-256(キー) を埋め込んだハッシュと比べ、合えば localStorage にフラグを残してアドレスバーからパラメータを外す。キーそのものはリポジトリに置かない。実体の権限チェックは GitHub Actions（.github/workflows/refresh.yml）で、laviera9 がタイトルに「更新」を含む issue を立てたときだけ webhook を飛ばす。
- ボタンを押すと確認ダイアログのあと、キャッシュ回避の再読み込みと、refresh ラベル付きの issue 作成画面を新しいタブで開く。GitHub で laviera9 としてサインインした状態で「Submit new issue」を押すと、Bot がひめ・公式のポストと公式サイトを読み直す。反映まで数分。
- ホーム画面アプリの localStorage は iOS では Safari と別になることがある。アプリ側でもオーナー用 URL を一度開くか、オーナー用 URL を開いた状態でホーム画面に追加する（start_url にはキーを入れない。最近の iOS では、そのページから追加するとフラグが引き継がれることがある）。フラグを消すには「この端末のオーナー設定を解除」。
- タイトル下に「最終更新 11/29(日) 2:31」のような日本時間を出す（write_build_version.py とページ内の build メタ）。↻・オーナーの「更新」・自動の新版チェックで再読み込みしたあとは、前回見た build（localStorage）と比べて「最新の内容に更新しました」か「すでに最新です」のトーストを約3秒出す。オーナーの「更新」では確認後に、GitHub送信で数分後に最終更新が変わる旨のトーストも出す。

「更新」ボタンのワンタップ方式:
- 初回だけ prompt で fine-grained PAT（laviera9/hiraeth-calendar のみ・Issues: Read and write のみ）を貼り付けると localStorage の hiraethCalendar.ghToken に保存される（リポジトリには置かない）。以降は「更新」→確認で GitHub API（POST /repos/laviera9/hiraeth-calendar/issues、タイトル「更新リクエスト」）を直接呼び、既存の refresh.yml がそのまま webhook を飛ばす。201 なら version.json を15秒おき最大約6分見て、最終更新が変われば再読み込みして既存の freshnessToast で知らせる。
- 401/403/404 はトークンを削除して従来の issue 作成画面（ISSUE_URL）にフォールバック。ネットワークエラー・トークン未入力（キャンセル）も同様。「この端末のオーナー設定を解除」でトークンも削除。

各日付のタイトル（<a class="ev">）のリンク先は、そのイベントについての最新の公式X（@hiraeth_tokyo）ポストにする:
- 公式が「情報更新のため再度の告知」「出演時間変更」「指名入場特典追加」などで同じイベントを再告知したら、tools/overlay.json の events[元のhref(キー)] に "link": "https://x.com/hiraeth_tokyo/status/最新ID" を足す／書き換える。キー（最初に載せたポストURL）は変えない。hime_overlay.py がキーで <a class="ev"> を見つけ、href を link に差し替え、元のキーは data-base 属性に残す（冪等。次回以降 link を更新しても同じイベントに当たる）。
- 最新ポストは @hiraeth_tokyo の投稿一覧から、イベント名・日付が同じもののうち一番新しいもの（引用・リポストだけで内容が増えないものは除く。お礼＋「次のライブ」だけの投稿もリンクには使わない）。画像（フライヤー・タイムテーブル）で開場/開演・出番が変わっていないかも見る。変わっていたら dt の開場/開演も直す。
- hime_overlay.py を実行したとき "NEWER?" と出たら、そのイベントの dt/new に今のリンクより新しい公式ポストURLが書かれている（＝link の更新漏れ）。過去の日付の分は無視してよい。
- .ics も同様に、公式Xのポストを URL にしているイベントは URL: 行を最新ポストに合わせる（チケットURLを URL にしているイベントはそのまま）。

確認メモ（バナーの【確認日 …】）は新しい順に最大3件だけ残す（2026-12-14 ユーザー指示）:
- overlay.json の banner の先頭に新しい確認メモを足す運用のまま。hime_overlay.py が【確認日】の4件目以降を自動で捨て、overlay.json も書き戻す。過去の確認メモを手で残す必要はない。

ネガティブな情報は自動では公開しない（2026-12-14 ユーザー指示。青葉咲來の休養・体調関連から。表示してよいかはユーザーに確認してから）:
- 対象: 休養・活動休止・卒業（卒業生/卒業メンバーのゲスト出演は除く）・脱退・トラブル・療養・払い戻し・体調不良、メンバー名の「〜についてのお知らせ」など。
- hime_overlay.py が overlay.json の banner / dt / new / hime と .ics の DESCRIPTION を検査し、該当する文・項目は外し（overlay.json・.ics・index.html から消える）、「体調不良」などの理由語だけは削ってお休み（出欠）の事実は残す。外した内容は標準出力の "HELD" 行と、リポジトリの外の hiraeth-calendar-refresh/held_negative.txt に出る。
- 更新担当は HELD が出たら、そのまま報告に載せて親エージェント経由でユーザーに表示可否を聞く。ユーザーがOKするまで、該当の文を overlay.json / .ics / index.html（このリポジトリは公開）に書かない。
- こはく本人の喉・声の不調などの健康メモも対象（2026-12-14 ユーザー「喉の不調メモは隠して」）。出演・休演の事実は残す。12/13名古屋の「出演中止」と12/19チェキ会の「卒業メンバー汐音亜美奈が特別参加」はユーザー判断で表示のまま。
