<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: 무인센서카메라 이미지 위의 돋보기" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <strong>한국어</strong> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>시각 모델이 실제로 무엇에 의존하는지 알아보세요.</strong></p>
  <p>이미지 분류기를 위한 로컬 기반의 재현 가능한 지름길 학습 및 데이터 누출 감사 도구입니다.</p>
  <a href="LICENSE">MIT 라이선스</a> · <a href="docs/METHODOLOGY.md">방법론</a> · <a href="experiments/REAL_PILOT.md">실제 이미지 예비 실험</a> · <a href="CONTRIBUTING.md">기여하기</a>
</div>

> **연구용 프로토타입.** Finder는 통제된 이미지 변화에 대한 민감도를 측정하고 명시된 데이터셋 분할을 확인합니다. 분류기를 인증하거나 인과관계를 증명하거나 사전 학습 모델이 테스트 이미지를 본 적이 없음을 입증하는 도구는 아닙니다.

> 이 README는 한국어 번역본입니다. 링크된 상세 문서와 그래프는 영어로 제공됩니다.

## 왜 Finder인가요?

분류기는 프레임 속 동물 대신 카메라 설치 위치를 인식할 수 있습니다. 익숙한 위치에서 얻은 높은 점수는 모델이 새로운 장소를 접하면 사라질 수 있습니다. Finder는 데이터 분할 점검, 짝지은 이미지 개입, 그룹별 평가 지표 및 오프라인 보고서를 하나의 작업 흐름으로 통합합니다.

![통제된 합성 벤치마크와 실제 이미지 예비 실험에서 관찰된 정확도](docs/assets/benchmark.svg)

합성 실험은 학습에서 제외한 카메라의 배경과 클래스 사이의 상관관계를 의도적으로 뒤집습니다. 전체 이미지를 활용하는 모델의 정확도는 100%에서 0%로 하락하지만, 통제된 전경 전용 기준 모델은 100%를 유지합니다. 소규모 Caltech 예비 실험에서는 야생동물 사진에 대한 감사가 가능함을 확인했으나, 첫 번째 분류기는 새로운 카메라에서 50%의 정확도만 달성했습니다. 두 실험의 결과 모두 실제 환경에서 모델이 효과적이라는 주장을 뒷받침하지 않습니다. 두 가지 탐색적 특징 기반 기준 모델에서도 동일한 소규모 데이터 분할을 재사용했을 때 성능 격차가 나타났습니다. 전체 결과는 예비 실험 기록을 참조하세요.

## 빠른 시작

Python 3.10+가 필요하며 GPU나 API 키는 필요하지 않습니다.

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
# Activate: source .venv/bin/activate (Linux/macOS)
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[demo]"
finder-audit demo --output runs/demo
```

브라우저에서 `runs/demo/report.html`을 여세요. 함께 제공되는 JSON에는 짝지은 예측 결과가 포함됩니다. 데모는 미리 작성된 점수를 재생하는 것이 아니라 실제 분류기를 학습시킵니다.

## 자신의 모델 감사하기

매니페스트 파일을 기준으로 한 상대 경로가 포함된 UTF-8 CSV를 만드세요.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

각 행은 레이블이 지정된 단일 이미지와 하나의 경계 상자(픽셀 좌표, 상한값 미포함)를 나타냅니다. 그룹은 카메라 위치를, 시퀀스는 독립적인 촬영 이벤트를 나타냅니다. 로컬에서 가져올 수 있는 **신뢰할 수 있는** Python 어댑터를 사용하고, 해당 함수가 예측 레이블과 신뢰도를 반환하도록 하세요.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

```bash
finder-audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder는 그룹 및 시퀀스의 중복, 디코딩된 픽셀이 완전히 일치하는 중복 이미지, 그룹별·클래스별 평가 지표, 카메라에 동일한 가중치를 적용한 정확도 및 최소 카메라 수 조건을 적용한 카메라 단위 부트스트랩 요약, 짝지은 예측 레이블 변화, 전경·배경 마스킹 시의 정확도, 그리고 가능한 경우 동일 면적의 배경 대조군을 보고합니다. 원본 이미지나 로컬 파일 경로는 보고서에 복사되지 않습니다. 다만 그룹 이름과 클래스 레이블은 여전히 민감할 수 있습니다.

선택 사항: 감사 명령에 `--near-duplicates`를 추가하여 데이터 분할 간 지각적 유사성(64비트 차이 해시)을 표시할 수 있습니다. 특히 고정 카메라의 배경에서는 후보 쌍을 검토해야 하며, 중단된 검색은 명시적으로 불완전하다고 표시됩니다. [방법론](docs/METHODOLOGY.md)을 참조하세요.

## 근거 및 진행 상황

- [통제된 합성 벤치마크](docs/SYNTHETIC_BENCHMARK.md): 학습 이미지 200장, 테스트 이미지 160장.
- [실제 이미지 예비 실험](experiments/REAL_PILOT.md): 사진 120장, 카메라 6대, 두 종, 이벤트당 이미지 한 장 선택.
- [방법론 및 한계](docs/METHODOLOGY.md): 실험 설계, 해석 및 증거 판단 기준.
- [로드맵](ROADMAP.md): 더 강력한 실제 데이터 기준 모델, 그룹 구조를 고려한 불확실성 및 통합 기능.

## 개발

```bash
python -m unittest discover -s tests -v
```

코드는 [MIT 라이선스](LICENSE)로 제공되며 외부 데이터나 모델 가중치의 라이선스는 변경하지 않습니다. 이 저장소에는 야생동물 이미지나 외부에서 가져온 모델 가중치가 포함되어 있지 않습니다.

과학적 기반: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
