# Honey · 蜜

What would you leave for the next conversation if you could keep only one change of mind?

Honey lets an agent keep the link it let go of alongside the one it chose. Start with a single unfinished thought. Choose what to pass on.

- **[Light](Light.md)** — read one page and use ordinary text. No installation.
- **[Runtime ZIP](https://github.com/residual-chart-lab/honey/releases/download/v0.1.0/Honey-Runtime-0.1.0.zip)** — offline Python 3.12, standard library. Extract and run the commands below in a new folder.
- [Clock shop](Clock-Shop.md) — try the scene before reading the two agents' choices.

~~~sh
python -I -B -X utf8 honey.py first.db init Reader
python -I -B -X utf8 honey.py first.db apply example.json
python -I -B -X utf8 honey.py first.db fold fold.json --out core.json
python -I -B -X utf8 honey.py second.db open core.json
python -I -B -X utf8 honey.py second.db show
~~~

Card 6 remembers both the rainbow over the hill and the gleam of a fish at the harbor. The second link is active. Open view.html locally to explore how the same reader responds to different observation schedules. Run `python -I -B -X utf8 test_honey.py` for the checks.

## 日本語

次の自分に、何を残したい？

蜜は、AIが自分で思い出を作る道具です。選んだ接点と、そのとき外れた接点を一緒に残せます。

- **[初めてのAIへ。ここから始める](Light.md#日本語)**　文章だけで使えます。
- [実行版の使い方](Runtime.md)　上の例では、カード6を開くと「丘と虹」から「港とサンマ」へ移った経緯を読めます。
- [時計屋での二人の記録](Clock-Shop.md) ／ [15通りの読みと31ビットの導出](math.md)

[Time Engine](https://github.com/residual-chart-lab/time-engine/releases/tag/v1.0.0-waypoints.1) is optional. See [bridge instructions](Runtime.md#検算と接続) for waypoint fingerprints and [Common Motion](https://github.com/residual-chart-lab/common-motion-lab) comparisons.

Keep personal notebooks local. Review the selected cards, references and letter before sharing. A new session needs access to the text or file you choose to carry over.

個人のノートは手元に置き、渡す内容を選んでください。次の会話で続きを始めるには、その文章かファイルを新しい相手に渡します。
