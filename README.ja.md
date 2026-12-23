<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder：カメラトラップの画像に重ねた拡大鏡" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>日本語</strong> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>画像認識モデルが実際に何に依存しているのかを明らかにする。</strong></p>
  <p>画像分類器を対象とした、ローカルで再現可能なショートカット学習とデータ漏洩の監査ツール。</p>
  <a href="LICENSE">MIT ライセンス</a> · <a href="docs/METHODOLOGY.md">方法論</a> · <a href="experiments/REAL_PILOT.md">実画像での予備実験</a> · <a href="CONTRIBUTING.md">コントリビュート</a>
</div>

> **研究用プロトタイプ。** Finder は制御された画像変化に対する感度を測定し、指定されたデータセットの分割を確認します。分類器の性能を保証したり、因果関係を証明したり、事前学習済みモデルがテスト画像を一度も見ていないと立証したりするものではありません。

> この README は日本語訳です。リンク先の詳細なドキュメントや図表は英語のままです。

## なぜ Finder なのか？

分類器が画像内の動物ではなく、カメラの設置場所を識別していることがあります。既知の設置場所で高い性能を示していても、モデルが新たな場所の画像を処理すると、その性能が失われる可能性があります。Finder はデータ分割の確認、対応する画像への介入、グループ別の評価指標、オフラインレポートを一つのワークフローにまとめます。

![制御された合成データのベンチマークと実画像での予備実験において観測された正解率](docs/assets/benchmark.svg)

合成データの実験では、学習から除外したカメラについて背景とクラスの相関を意図的に反転させています。画像全体を用いるモデルの正解率は 100% から 0% に低下し、前景のみを用いる制御されたベースラインは 100% を維持します。小規模な Caltech の予備実験では、野生動物の写真でも監査を実行できることを確認しましたが、最初の分類器が新しいカメラで達成した正解率は 50% にとどまります。いずれの結果も実環境でのモデルの有効性を主張するものではありません。また、二つの探索的な特徴量ベースラインでも、同じ小規模なデータ分割を再利用した際に性能差が観測されています。すべての結果については予備実験の記録を参照してください。

## クイックスタート

Python 3.10+ が必要です。GPU や API キーは不要です。

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
# Activate: source .venv/bin/activate (Linux/macOS)
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[demo]"
finder-audit demo --output runs/demo
```

ブラウザーで `runs/demo/report.html` を開いてください。付属の JSON には対応する予測結果が含まれます。このデモはあらかじめ記録したスコアを再生するのではなく、実際に分類器を学習させます。

## 自分のモデルを監査する

マニフェストファイルからの相対パスを用いた UTF-8 の CSV を作成します。

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

各行は、ラベル付き画像一枚と一つのバウンディングボックス（ピクセル座標、上限値は含まない）を表します。グループはカメラの設置場所を、シーケンスは独立した撮影イベントを表します。ローカルでインポートできる**信頼できる** Python アダプターを使用し、その関数がラベルと信頼度を返すようにします。

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

```bash
finder-audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder は、グループとシーケンスの重複、デコード後のピクセルが完全一致する重複画像、グループ別・クラス別の指標、カメラごとに等しい重みを与えた正解率と最小カメラ数の制約を設けたカメラ単位のブートストラップ集計、対応する予測ラベルの変化、前景・背景をマスクした場合の正解率、そして実施可能な場合の同面積の背景対照を報告します。元画像やローカルファイルパスはレポートにコピーされません。ただし、グループ名やクラスラベルにも機微な情報が含まれる可能性があります。

オプション：監査コマンドに `--near-duplicates` を追加すると、データ分割間の知覚的な類似性（64 ビット差分ハッシュ）を検出できます。特に固定カメラの背景では候補の確認が必要です。打ち切られた検索は明示的に未完了と表示されます。[方法論](docs/METHODOLOGY.md)を参照してください。

## エビデンスと進捗状況

- [制御された合成データのベンチマーク](docs/SYNTHETIC_BENCHMARK.md)：学習画像 200 枚、テスト画像 160 枚。
- [実画像での予備実験](experiments/REAL_PILOT.md)：写真 120 枚、カメラ 6 台、2 種、各撮影イベントから画像 1 枚を選択。
- [方法論と限界](docs/METHODOLOGY.md)：実験設計、解釈、エビデンスの判定基準。
- [ロードマップ](ROADMAP.md)：より強力な実データのベースライン、グループ構造を考慮した不確実性、各種統合。

## 開発

```bash
python -m unittest discover -s tests -v
```

コードは [MIT ライセンス](LICENSE) のもとで提供されます。外部データやモデルの重みのライセンスを変更するものではありません。このリポジトリには野生動物の画像や外部から取得したモデルの重みは含まれていません。

科学的基盤：[Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
