<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder：カメラトラップの画像に重ねた拡大鏡" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>日本語</strong> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>画像認識モデルは本当に必要な特徴を学習しているか？</strong></p>
  <p>Finder は画像分類器とデータセットを対象に、ショートカット学習やデータ漏洩の兆候をローカルで再現可能な方法で調べる監査ツールです。</p>
  <a href="LICENSE">MIT ライセンス</a> · <a href="docs/METHODOLOGY.md">方法論</a> · <a href="experiments/REAL_PILOT.md">実画像での予備実験</a> · <a href="CONTRIBUTING.md">コントリビュート</a>
</div>

> **研究用プロトタイプ。** Finder は制御された画像変化に対する感度を測定し、指定されたデータセットの分割を確認します。分類器の性能を保証したり、因果関係を証明したり、事前学習済みモデルがテスト画像を一度も見ていないと立証したりするものではありません。

*リンク先の詳細な方法論と実画像レポートは英語です。この README、図表、および合成データのベンチマークは翻訳済みです。*

## なぜ Finder なのか？

動物を識別するモデルが、動物そのものではなく背景を覚えて正解することがあります。カメラの設置場所が変わると精度が落ちるかもしれません。Finder はデータ分割の重複を調べ、同じ画像の一部を隠して予測を比較し、カメラごとの精度を測ります。結果はオフラインで閲覧できます。Finder は監査ツールであり、種を識別するモデルではありません。

![制御された合成データのベンチマークと実画像での予備実験において観測された正解率](docs/assets/benchmark.ja.svg)

合成データの実験では、学習から除外したカメラについて背景とクラスの相関を意図的に反転させています。画像全体を用いるモデルの正解率は 100% から 0% に低下し、前景のみを用いる制御されたベースラインは 100% を維持します。小規模な Caltech の予備実験では、野生動物の写真でも監査を実行できることを確認しましたが、最初の分類器が新しいカメラで達成した正解率は 50% にとどまります。いずれの結果も実環境でのモデルの有効性を主張するものではありません。また、二つの探索的な特徴量ベースラインでも、同じ小規模なデータ分割を再利用した際に性能差が観測されています。すべての結果については予備実験の記録を参照してください。

**400 枚の新たな研究：**[事前に定めたプロトコルでの下流評価](experiments/LOCKED_RESULTS.md)では、凍結した MobileNetV3 が既知のカメラで 78%、新しいカメラで 56% を達成し、事前設定した 65% の目標を下回りました。生ピクセルのベースラインは 72% と 56.5% でした。この否定的な結果を完全に報告しており、因果的なショートカット学習や実環境での有効性を証明するものではありません。

**独立した SWG 研究（288 枚、18 地点グループ）：**[事前に定めたプロトコルの結果](experiments/SWG_RESULTS.md)では、凍結した ResNet50 が未使用の地点で 82.6%、MobileNetV3 が 84.7% の精度を達成しました。対象のマスクへの反応はモデルによって異なり、記述的な結果であって因果的な結論ではありません。

## Finder を実際に試す

最初のテストには野生動物の写真、学習済みモデル、API キーは不要です。デモは 360 枚の合成画像を生成し、そのうち 200 枚で二つの小規模な分類器を学習させ、160 枚で評価します。Python 3.10+、Git、依存関係をインストールするためのインターネット接続が必要です。GPU は不要です。

[Git やリポジトリのクローンなしでインストール](docs/INSTALL.md)（英語ガイド）。

1. ターミナル（Windows では PowerShell、Linux/macOS ではターミナル）を開きます。お使いの OS に対応するコマンドを一行ずつコピーしてください。Finder のダウンロード、独立した Python 環境の作成、依存関係のインストール、ベンチマークの実行が行われます。git または python が認識されない場合は、公式サイトから Git と Python をインストールしてターミナルを開き直してください。finder フォルダーがすでに存在する場合は git clone の行を省略し、そのフォルダーに移動してください。

### 2. Windows（PowerShell）

```powershell
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[demo]"
.\.venv\Scripts\python.exe -m finder_audit demo --output runs/demo
```

### 2. Linux/macOS

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[demo]"
.venv/bin/python -m finder_audit demo --output runs/demo
```

### 3. レポートを開く

ターミナルに Report: に続くパスが表示されたら、runs/demo/report.html をブラウザーで開いてください。Windows では finder フォルダーから以下のコマンドを実行し、Linux/macOS ではファイルマネージャーからファイルを開きます。audit.json には機械可読な形式で対応する予測結果が含まれます。デモを繰り返すには、runs/demo-2 など新しい出力フォルダーを指定してください。

```powershell
Start-Process .\runs\demo\report.html
```

### 4. 結果の読み方

意図的に偏りを設けたこの合成データのベンチマークでは、画像全体を用いるモデルは既知のカメラで 100%、新しいカメラで 0% の正解率になります。前景のみを用いる対照モデルはどちらでも 100% を維持します。元の入力とマスク済み入力の行、サンプル数、正解率の低下、予測ラベルの変化を確認してください。このデモは既知の人工的なショートカットを検証するものであり、実環境での性能を示すものではありません。実際の写真を使用した予備実験は別途文書化されています。

### 5. 動作する例で監査を試す

デモの実行後、付属のサンプルアダプターを使い、単純な形状判定ルールで生成済みマニフェストを監査できます。これはデモ用であり、学習済みモデルでも校正済みモデルでもありません。お使いの OS のコマンドを実行し、runs/demo-custom/report.html を開いてください。繰り返し実行するときには新しい出力フォルダーを指定します。

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## 自分のモデルを監査する（上級）

[ローカルの ONNX / torch.export または TorchScript モデルを監査する](docs/LOCAL_MODELS.md)（英語ガイド）。Python アダプター不要。

[ローカル MLflow で実験を比較](docs/MLFLOW.md)（英語ガイド）。

[ローカル HTML レポートの閲覧・翻訳・要約](docs/REPORT.md)（英語ガイド）。

マニフェストファイルからの相対パスを用いた UTF-8 の CSV を作成します。

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

各行は、ラベル付き画像一枚と一つのバウンディングボックス（ピクセル座標、上限値は含まない）を表します。グループはカメラの設置場所を、シーケンスは記録上の撮影イベントを表しますが、統計的独立性を保証するものではありません。ローカルでインポートできる**信頼できる** Python アダプターを使用し、その関数がラベルと信頼度を返すようにします。

下の例はアダプターのインターフェースを示すものであり、単独で動作するモデルではありません。プレースホルダーを実際の学習済みモデルの推論処理に置き換えてください。アダプターはインポート可能で、信頼できるものである必要があります。

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder は、グループとシーケンスの重複、デコード後のピクセルが完全一致する重複画像、グループ別・クラス別の指標、カメラごとに等しい重みを与えた正解率と最小カメラ数の制約を設けたカメラ単位のブートストラップ集計、対応する予測ラベルの変化、前景・背景をマスクした場合の正解率、そして実施可能な場合の同面積の背景対照を報告します。元画像やローカルファイルパスはレポートにコピーされません。ただし、グループ名やクラスラベルにも機微な情報が含まれる可能性があります。

オプション：監査コマンドに `--near-duplicates` を追加すると、データ分割間の知覚的な類似性（64 ビット差分ハッシュ）を検出できます。特に固定カメラの背景では候補の確認が必要です。打ち切られた検索は明示的に未完了と表示されます。[方法論](docs/METHODOLOGY.md)を参照してください。

**データセット単体の監査：** `finder-audit scan` はモデルなしで分割の重複をチェックし、手動レビューキューを生成します。オプションの第二の pHash は候補を削除せずに順位付けします。`finder-audit review` は人間の判断を検証し、`finder-audit iwildcam` は WILDS のメタデータを確認します。各実行の由来情報は `run.json` に記録されます。[コマンド、出典、限界](docs/UPSTREAM_DESIGN.md)および[ハッシュ比較の実測結果](experiments/HASH_CHALLENGE.md)を参照してください。 ローカルの Camtrap DP 1.0.2 パッケージについては、[メタデータの事前確認と確認済みローカル画像の取り込み](docs/CAMTRAP_DP.md)を参照してください。 顕微鏡画像については、[ウェルのメタデータ事前確認](docs/MICROSCOPY_WELLS.md)で画像を開かずにウェル、プレート、バッチの分割情報を確認できます。 [視野・チャネルのインベントリ](docs/MICROSCOPY_SITES.md)では、取得、ウェル、視野ごとにファイルの網羅性を確認します。 [ローカル TIFF の検査](docs/MICROSCOPY_TIFFS.md)では、ビット深度を下げずに選択したグレースケールチャネルを確認します。 [明示的なテンソル入力契約](docs/MICROSCOPY_TENSORS.md)は RGB 変換やデータに基づくスケーリングの学習を行わず、順序付き float32 チャネルを準備します。 [信頼できるローカル ONNX の検査](docs/MICROSCOPY_ONNX.md)は分類器の入出力互換性を確認しますが、精度は測定しません。 [チャネル置換の対応比較監査](docs/MICROSCOPY_ABLATION.md)では、明示的な基準値と未変更入力の対照を用いて固定ターゲットの確率変化を測定します。 [プレート単位でテストデータを分離した学習実験](experiments/CPJUMP1_CELLLINE_RESULTS.md)では、実画像で学習済みの2チャネル基準モデルを監査し、撮影順序による交絡を指摘しています（英語の結果）。 [撮影順序の事前検証](docs/MICROSCOPY_ACQUISITION.md)では、プレートが分離されていても、宣言された撮影順序によるラベルの分離を検出します。 シーケンス単位のラベルには、[イベント予測指標](docs/SEQUENCE_PREDICTIONS.md)でイベント全体を評価し、各フレームのラベルが個別に検証済みだとは仮定しません。 `finder-audit sequence-scores` で、全フレームの確率とイベントラベルから既知・新規グループ別の指標を評価できます。 [時間的近接性監査](docs/EVENT_TEMPORAL.md)では、明示されたグループと時計の範囲で分割間のイベント対を数えます。 [時間的レビュー成分](docs/TEMPORAL_COMPONENTS.md)は明示した間隔で推移的な近接イベントをグループ化し、レコードを再割り当てしません。 [候補のイベント単位の集計](docs/CANDIDATE_SUPPORT.md)は検証済みのスキャンから一意なイベント対を数え、類似フレーム対を独立とはみなしません。 [固定テストの時系列監査](docs/EVENT_CHRONOLOGY.md)は将来のテスト期間を変えず、明示的な経過時間の間隔による仮の学習データ支持を比較します。 [イベント予測の対応比較](docs/PAIRED_EVENT_PREDICTIONS.md)は、同一の宣言済みテストイベントで2組の完全な予測を比較し、対応しないレコードを除外しません。 オプションの `--class-support` は均衡精度を追加し、予測が単一クラスに集中している場合を示します。 完全なフレーム確率のエクスポートには、共通のクラス順序で `finder-audit paired-sequence-scores` を使用します。 `--class-support` を追加すると、固定した各テスト範囲で匿名のクラス別再現率とバランス精度を確認できます。 どちらのシーケンス確率コマンドでも `--calibration` を追加すると、イベント単位の Brier スコア、対数損失、信頼度の較正を確認できます。小規模な標本では解釈に限界があります。

[制御された位置監査](docs/POSITION_AUDIT.md)：固定サイズの余白付きキャンバス上で視覚内容を変えずに移動し、イベント全体の確率と中央位置の反復対照を比較します。位置への感度はショートカット学習の証明ではありません。

[独立した Copydays 検証](experiments/COPYDAYS_RESULTS.md)：固定ハッシュは大幅に編集されたコピーの大半を見逃しました（和集合でも 8/229）。完全なスキャンは漏洩がないことの証明ではありません。

[オフラインでの画像比較](docs/VISUAL_REVIEW.md)（英語ガイド）：候補のサムネイルを比較し、完全な CSV をダウンロードできます。非公開 HTML には画像が含まれます。

[実験的な幾何学スキャン](docs/GEOMETRY.md)はハッシュの事前フィルターなしで対応する局所領域を探します。

## エビデンスと進捗状況

- [制御された合成データのベンチマーク](docs/SYNTHETIC_BENCHMARK.ja.md)：学習画像 200 枚、テスト画像 160 枚。
- [実画像での予備実験](experiments/REAL_PILOT.md)：写真 120 枚、カメラ 6 台、2 種、各撮影イベントから画像 1 枚を選択。
- [方法論と限界](docs/METHODOLOGY.md)：実験設計、解釈、エビデンスの判定基準。
- [ロードマップ](ROADMAP.md)：より強力な実データのベースライン、グループ構造を考慮した不確実性、各種統合。

## 開発

```bash
python -m unittest discover -s tests -v
```

コードは [MIT ライセンス](LICENSE) のもとで提供されます。外部データやモデルの重みのライセンスを変更するものではありません。このリポジトリには野生動物の画像や外部から取得したモデルの重みは含まれていません。

科学的基盤：[Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
