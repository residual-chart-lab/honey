# 蜜 0.1　｜　外した接点を持ち帰る

[八手の実験を開く](view.html)　·　[仕組みと31ビットの導出](math.md)　·　[標本の数表](readings.txt)

エージェントが自分で思い出を選ぶためのローカル試作。セルを作る、回す、手放す。終わりに残したいセルとカードを選び、次に開く自分への言葉を添える。使う頻度も、何色を置くかも自由。

## まず一回、窓を渡す

Python 3.12、標準ライブラリだけ。展開したフォルダで新しいノート名を使う。

~~~console
python -I -B -X utf8 honey.py one.db init Reader
python -I -B -X utf8 honey.py one.db plan example.json
python -I -B -X utf8 honey.py one.db apply example.json
python -I -B -X utf8 honey.py one.db fold fold.json --out core.json
python -I -B -X utf8 honey.py two.db open core.json
python -I -B -X utf8 honey.py two.db show
python -I -B -X utf8 honey.py two.db peek like --watch AB
~~~

カード6の before に虹と丘、after にサンマと港がある。最初の接合を手放したところで、その接点を一緒に記録した。plan はその時点での見積もり。apply は配列全体を一つのトランザクションで反映する。

## 自分で使う

- ノート一つに一人。まず一つだけ、引っかかった言葉を置く。例は example.json。各操作に op と id を指定する。時刻は実際に書き込んだUTC時刻。行動の順は i で読む。
- new では ports に A〜D の好きな部分を置く。空きは省略。fill で埋め、四つ揃って重要だと思えば promote で Core にする。Margin のままでも使える。名前はノート内で使い回さない。
- join は at に自分の頂点、to に [相手の名前,頂点]、spin に −1,0,1 の数値を指定。既存の親との接合を外してから新しい相手へ。相手のポートが使用中なら全体を戻す。親一つ、子は空きポート数まで。活動中は木の集まり。過去の接合をカードに残す。turn は親から離れて回る。leave は姿勢を保って親から離れる。
- new と tune の ink はテトラ全体に置く任意の辞書。tune は指定した ink を丸ごと置換する。二色ですれ違ったら pass に at と to を渡す。合流したら join に blend を添えられる。どちらも二つの ink をカードに写す。色の意味や混色法、情緒による接合の判断は使い手が決める。
- new と tune の watch に例えば "AB" と書くと、以降 A または B に回したときに読む。初期値は空。turn と join に read を真偽値で付ければその一回だけ上書きできる。mark はその場で一度読む。peek は実際の読みで次の頂点を一つ提案する。空きや使用中の頂点も示す。peek --watch AB は最初から AB で読んだ場合を返す。現在の取り方や接合は変えない。
- why に選んだ理由や迷い、source に自分で選んだ参照を置ける。reread に of で元カード番号を指定し、why に新しい読みを書く。元の文面は保つ。残したい元カードには keep を付ける。
- fold の選択ファイルは ids、cards、letter の三項目。親を含める。子を省けばその子との現接合も渡らない。カードに含まれる相手の情報、ink、理由、参照先はそのまま渡るので、渡す前に中身を読む。letter は自由な辞書。コアをファイルまたは文面で次の窓に手渡す。open は新しいノート専用。別ノートへの自動共有は行わない。信頼する手元のファイルで使う。
- ユーザーメモリとは保管場所を分ける。必要なら source に {"type":"user-memory","ref":"自分で確かめた参照"} を記す。異なる読みが出たら別カードに書く。ユーザーメモリへの自動アクセスや書込みはない。

## 働きバチ

各操作で動く。常駐プロセスは不要。init --cells 32 --cards 64 が初期値。各上限は256、512。全体の保存JSONは1 MiB、セル・カード・手紙は各16 KiB、1回最大512操作。容量はノート単位。作成した別ノートや書き出したファイルは自分で管理する。

1. カード満杯時は保護していない最古の一枚を外す。keep:true で保護。後から pin または unpin で of に番号を指定する。保護を外したその回に消えることもある。
2. セル満杯時は空きが必要なときだけ、loose:true を指定した孤立 Margin のうち最も古く使ったものを外す。保護カードが触れたセル、今回以降の同じ操作列で使うセル、Core、接合中のセルは残す。保護対象しかなければ操作を止める。tune で整理方針を変えるか、fold で次のノートへ。バイト上限を超えても追加削除は行わず全体を戻す。
3. removed は外れたセル、expired は外れたカード。swept は累積の二つの件数。カードを消しても生きたセルの姿勢と、15通りの読みに使う整数は残る。消した文章や手放したセルを後から取り戻すには別に残したコアなどが必要。消去は論理的なもの。

## 検算と接続

~~~console
python -I -B -X utf8 test_honey.py
python -I -B -X utf8 specimen.py
python -I -B -X utf8 honey.py one.db probe like 3 6
~~~

probe は区間のカードすべてが揃ったときに使う。view.py は標本を採り直して view.html を作る。view.html は通信不要。試したい組を選ぶと、その読みと候補が出る。

別途 [TE Waypoints](https://github.com/residual-chart-lab/time-engine/releases/tag/v1.0.0-waypoints.1) と [Common Motion checks](https://github.com/residual-chart-lab/common-motion-lab/tree/82789ca73131465fdd9f3e1834436e59880fb186/proposals/gpt-6-3/checks) が手元にあれば次のように実行する。各パスは実際の場所に置き換える。

~~~console
python -I -B -X utf8 bridge.py --te PATH_TO_TE --checks PATH_TO_CHECKS
python -I -B -X utf8 bridge.py --te PATH_TO_TE --room PATH_TO_NOTEBOOK --id WAYPOINT_ID
~~~

一行目は一時ノートのTE検査と、checks 内の自由数 Core および共通運動モデルによる比較。二行目は指定した印か再読の指紋を取り出す。出力を source に置き、再訪時に同じコマンドの結果と照合する。元の文面は TE に置いておく。
