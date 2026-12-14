# aruaru-IME のオンデマンド起動

easy-web.tokyo のオンライン変換だけを対象とする。Python 3.12、systemd、
既存の aruaru-ime-server.service と open-easy-web (8080)、最長一致の
パス振り分けに対応した open-web-server が必要。

## 仕組み

- 画面表示や health の確認だけでは起動しない。Key または Session の初回入力で
  エンジンを起動し、ローカルの health が応答したら同じリクエストを既存の
  Web API に転送する。入力本文はログに書かない。
- 起動中は日本語と英語で案内する。処理中の変換がなく、最後の処理の終了から
  600 秒経過するとエンジンを停止する。未確定の変換セッションは停止時に失われる。
- /ime/download とその配下はポート 8080 へ直接振り分ける。
- 監視プロセスの再起動時は待ち時間を再計測する。4660 や 8080 へ直接送った
  リクエストは停止タイマーの対象外。公開画面経由で動作確認すること。
- gateway.py は既存 HTML の JavaScript に合わせて起動表示を挿入する。
  画面生成側を変更したら、文字入力・タッチ入力と表示を再確認すること。

## 導入

1. このディレクトリで python3 -B -m unittest -v を実行する。
2. gateway.py と startup.js を /opt/aruaru-ime/ondemand/ に配置し、
   aruaru-ime-demand.service を /etc/systemd/system/ に配置する。
   いずれも root 所有で一般ユーザーからの書き込みを禁止する。
3. systemctl daemon-reload の後、systemctl enable --now aruaru-ime-demand を実行する。
   127.0.0.1:14660/ime の応答を確認する。
4. open-web-server の domains.toml をバックアップする。重複する経路がないことを確認し、
   routes.toml の2項目を追加して TOML を検証する。共通 Web サーバーの再起動に伴い
   一時的に各サイトの接続が切れるため、影響の少ない時間に反映する。
5. 公開経路で画面とダウンロードを確認し、systemctl disable aruaru-ime-server で
   OS 起動時の常駐を解除する。稼働中のエンジンはタイマーで停止する。

## 動作確認と復旧

停止中に /ime/download を開いてもエンジンが停止したままであること、
/ime で a を入力すると起動案内の後に「あ」が表示されること、
最後の入力から10分後に systemctl is-active aruaru-ime-server が inactive に
なることを確認する。

復旧時は systemctl enable --now aruaru-ime-server で常駐に戻し、
domains.toml から追加した2項目だけを取り除いて open-web-server を再起動する。
画面と変換を確認後に systemctl disable --now aruaru-ime-demand を実行する。
