# 公開契約プローブ：v1と評価器修正後v2

候補・基準のコードは両実験で同じ匿名スナップショットを使った。各版56課題（verify 32、routing 24）×2入力×3反復＝336試行。seed=20261206で事前保存した順序は両版で同一。全ケースで新品のfixtureを作成し、指定された再実行だけはケース内の状態を継続した。

| 評価器 | 入力 | verify | routing | 合計 |
|---|---|---:|---:|---:|
| v1 | 候補 packet-309 | 96/96 | 48/72 | 144/168 |
| v1 | 基準 packet-817 | 72/96 | 0/72 | 72/168 |
| v2 | 候補 packet-309 | 96/96 | 72/72 | 168/168 |
| v2 | 基準 packet-817 | 72/96 | 0/72 | 72/168 |

全課題・入力・評価器で3反復の得点rangeは0。PROBE_ERRORは記録上0。ただしv1には下記の評価器側の誤りがある。v2の時間中央値・最小・最大・range・平均は全112課題×入力の組についてv2-case-statistics.csvに保存した。

## 評価器修正の理由

v1は正常なCLI終端から実タスク完遂trueを要求してしまい、未測定nullを返した候補の8課題×3反復を拒否した。公開契約にない推論を判定器が強要した誤りである。v1得点は変更せず、rootの明示指示でこの過剰要件だけを除いたv2を作った。異常・timeout・max-turnsの完遂不可は維持した。あわせてtimeout監査の記録欠落を直した。校正では既知の正常null正例をv1が拒否・v2が受理し、異常完遂trueの誤例はv2も拒否することを実行で確認した。

v1の判定コードはv2前にrootに既読である。v2を新たな未見評価とは呼ばない。製品を修正した追加実験ではなく、評価器バグ修正の追加実験である。v1/v2を混ぜた得点を作っていない。候補/基準のcommit対応はv2採点後に開示され、UNBLINDING.jsonに記録した。

## 基準だけが失敗したverify 8課題

| 分類 | ID | 内容 |
|---|---|---|
| Git取得失敗 | V011 | 無効base、diff失敗、未追跡列挙失敗、Git外実行を成功にしない |
| 有効なファイル名 | V013, V014, V015, V017 | タブ、改行、引用符/バックスラッシュ/glob、非UTF-8のファイル名を欠落・分割しない |
| 全検証の未追跡検査 | V020, V021, V025 | 未追跡RST、共有変更で広がる未追跡AsciiDoc、未追跡コードのFIXMEを検出する |

各課題で基準は3/3失敗、候補は3/3成功。これは定義した外部契約への適合性であり、実モデルの一般能力や実タスク達成率ではない。routingは制御されたJSONL backendを使用した。

## 保存物

- v1-results.json、v2-results.json：全得点、元観測、各課題の中央値/range/平均、開始終了時刻、時間、終了値。元結果のバイト列を保持した。
- raw-evidence-v1.tar.gz、raw-evidence-v2.tar.gz：全試行の元stdout/stderr、対象保存ログ、独立trace、ケース入力、採点記録。可変repo/source/bin/tmpのfixture木は除外した。
- fixed-assets.tar.gz：固定入力、v1/v2判定器・課題・共通adapter・実行順・自己検証結果。内部symlinkはそのまま保持し、Git履歴は含めない。
- EVALUATOR-CORRECTIONS.json：誤りの影響と補正範囲。v1の原得点は変更していない。

raw記録の絶対パスは改変していない。元のevaluation-vN/runs/以下は各raw-evidence archive内のrecords-vN/runs/に対応する。起動やfixture作成を含むwall timeなので、小さな時間差を製品性能差として解釈しない。

## 第三者による再実行

Python 3.12、Git、Bash、PyYAMLが必要。実使用版はRUNTIME.jsonを参照する。既存の出力に上書きしない。

```sh
python3 replay.py --version v2 --python /absolute/path/to/python-with-pyyaml --output /absolute/path/to/new-replay-v2
```

v1の再生は--version v1を指定する。最初に--prepare-onlyを加えると、固定archiveのhash確認、展開、自己検証、実行順作成までを行う。実試行用には別の新品outputを指定して上記コマンドを実行する。replay.pyは複製先だけでPython実行ファイルと入力ディレクトリの絶対パスを束縛し、変更をPATH-BINDINGS.jsonに残す。ケース、期待値、判定規則、候補入力は変更しない。v1で既知の最終manifest文字エラーが再現した場合は、採点後のmanifest書式だけを補修する。
