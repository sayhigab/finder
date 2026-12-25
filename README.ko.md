<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: 무인센서카메라 이미지 위의 돋보기" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <strong>한국어</strong> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>이미지 분류 모델은 정말 필요한 특징을 학습하고 있을까요?</strong></p>
  <p>Finder는 이미지 분류기와 데이터셋에서 지름길 학습과 데이터 누출의 징후를 로컬에서 재현 가능한 방식으로 확인하는 감사 도구입니다.</p>
  <a href="LICENSE">MIT 라이선스</a> · <a href="docs/METHODOLOGY.md">방법론</a> · <a href="experiments/REAL_PILOT.md">실제 이미지 예비 실험</a> · <a href="CONTRIBUTING.md">기여하기</a>
</div>

> **연구용 프로토타입.** Finder는 통제된 이미지 변화에 대한 민감도를 측정하고 명시된 데이터셋 분할을 확인합니다. 분류기를 인증하거나 인과관계를 증명하거나 사전 학습 모델이 테스트 이미지를 본 적이 없음을 입증하는 도구는 아닙니다.

*링크된 상세 방법론과 실제 이미지 보고서는 영어로 제공됩니다. 이 README와 그래프, 합성 벤치마크는 번역되었습니다.*

## 왜 Finder인가요?

동물을 식별하도록 학습한 모델이 동물 자체가 아니라 사진의 배경을 알아보고 정답을 맞힐 수도 있습니다. 카메라 위치가 바뀌면 정확도가 떨어질 수 있습니다. Finder는 데이터 분할 간 중복을 검사하고 같은 이미지의 일부를 가린 뒤 예측과 카메라별 성능을 비교합니다. 결과는 오프라인에서 볼 수 있습니다. Finder는 감사 도구이지 종 식별 모델이 아닙니다.

![통제된 합성 벤치마크와 실제 이미지 예비 실험에서 관찰된 정확도](docs/assets/benchmark.ko.svg)

합성 실험은 학습에서 제외한 카메라의 배경과 클래스 사이의 상관관계를 의도적으로 뒤집습니다. 전체 이미지를 활용하는 모델의 정확도는 100%에서 0%로 하락하지만, 통제된 전경 전용 기준 모델은 100%를 유지합니다. 소규모 Caltech 예비 실험에서는 야생동물 사진에 대한 감사가 가능함을 확인했으나, 첫 번째 분류기는 새로운 카메라에서 50%의 정확도만 달성했습니다. 두 실험의 결과 모두 실제 환경에서 모델이 효과적이라는 주장을 뒷받침하지 않습니다. 두 가지 탐색적 특징 기반 기준 모델에서도 동일한 소규모 데이터 분할을 재사용했을 때 성능 격차가 나타났습니다. 전체 결과는 예비 실험 기록을 참조하세요.

**400장 규모의 새 연구:** [사전 정의된 프로토콜에 따른 다운스트림 평가](experiments/LOCKED_RESULTS.md)에서 동결된 MobileNetV3의 정확도는 익숙한 카메라에서 78%, 새로운 카메라에서 56%로 사전 목표 65%에 미달했습니다. 원시 픽셀 기준 모델은 72%, 56.5%를 기록했습니다. 이 부정적 결과를 모두 보고하며, 인과적 지름길 학습이나 실제 환경에서의 효과를 입증하지 않습니다.

**독립 SWG 연구(이미지 288장, 위치 그룹 18개):** [사전 정의 프로토콜 결과](experiments/SWG_RESULTS.md)에서 동결된 ResNet50은 보류 위치에서 82.6%, MobileNetV3는 84.7% 정확도를 기록했습니다. 대상 마스킹에 대한 반응은 모델마다 달랐으며, 이는 인과적 결론이 아닌 기술적 결과입니다.

## Finder 직접 테스트하기

첫 번째 테스트에는 야생동물 사진, 학습된 모델 또는 API 키가 필요하지 않습니다. 데모는 합성 이미지 360장을 생성해 두 개의 소규모 분류기를 200장으로 학습시키고 160장으로 평가합니다. Python 3.10+, Git 및 의존성 설치를 위한 인터넷 연결이 필요합니다. GPU는 필요하지 않습니다.

[Git이나 저장소 복제 없이 설치](docs/INSTALL.md)(영어 가이드).

1. 터미널(Windows에서는 PowerShell, Linux/macOS에서는 터미널)을 열고 사용하는 운영체제에 맞는 명령을 한 줄씩 복사하세요. 아래 명령으로 Finder를 다운로드하고, 독립된 Python 환경을 생성하고, 의존성을 설치한 뒤 벤치마크를 실행합니다. git 또는 python 명령이 인식되지 않으면 공식 웹사이트에서 Git과 Python을 설치한 후 터미널을 다시 여세요. finder 폴더가 이미 있으면 git clone 명령을 건너뛰고 해당 폴더로 이동하세요.

### 2. Windows(PowerShell)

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

### 3. 보고서 열기

터미널에 Report:로 시작하는 경로가 표시되면 브라우저에서 runs/demo/report.html 파일을 여세요. Windows에서는 finder 폴더에서 아래 명령을 실행하고, Linux/macOS에서는 파일 관리자에서 파일을 여세요. audit.json에는 기계 판독이 가능한 형식의 짝지은 예측 결과가 포함됩니다. 데모를 다시 실행하려면 runs/demo-2처럼 새로운 출력 폴더를 선택하세요.

```powershell
Start-Process .\runs\demo\report.html
```

### 4. 결과 이해하기

의도적으로 편향을 부여한 이 합성 벤치마크에서 전체 이미지를 활용하는 모델은 익숙한 카메라에서 100%, 새로운 카메라에서 0%의 정확도를 보입니다. 전경 전용 대조 모델은 두 경우 모두 100%를 유지합니다. 원본 입력과 마스킹된 입력에 해당하는 행, 표본 수, 정확도 하락 및 예측 레이블 변화를 살펴보세요. 데모는 알려진 인위적 지름길을 검증하는 실험이며 실제 환경 성능을 의미하지 않습니다. 실제 사진을 사용한 예비 실험은 별도로 문서화되어 있습니다.

### 5. 동작하는 예제로 감사하기

데모 실행 후, 함께 제공되는 예제 어댑터를 사용해 간단한 형태 판별 규칙으로 생성된 매니페스트를 감사할 수 있습니다. 이 예제는 시연용일 뿐, 학습되거나 보정된 모델이 아닙니다. 운영체제에 해당하는 명령을 실행한 다음 runs/demo-custom/report.html을 여세요. 다시 실행할 때는 새로운 출력 폴더를 사용하세요.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## 자신의 모델 감사하기(고급)

[로컬 ONNX / torch.export 또는 TorchScript 모델 감사](docs/LOCAL_MODELS.md) (영어 안내서), Python 어댑터가 필요하지 않습니다.

[로컬 MLflow에서 실험 비교](docs/MLFLOW.md) (영어 안내서).

[로컬 HTML 보고서 읽기, 번역 및 요약](docs/REPORT.md) (영어 안내서).

매니페스트 파일을 기준으로 한 상대 경로가 포함된 UTF-8 CSV를 만드세요.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

각 행은 레이블이 지정된 단일 이미지와 하나의 경계 상자(픽셀 좌표, 상한값 미포함)를 나타냅니다. 그룹은 카메라 위치를, 시퀀스는 기록된 촬영 이벤트를 나타내며 통계적 독립성을 보장하지는 않습니다. 로컬에서 가져올 수 있는 **신뢰할 수 있는** Python 어댑터를 사용하고, 해당 함수가 예측 레이블과 신뢰도를 반환하도록 하세요.

아래 예제는 어댑터 인터페이스를 보여 주며 단독으로 실행되는 모델이 아닙니다. 자리 표시자 부분을 실제로 학습한 모델의 추론 코드로 교체하세요. 어댑터는 가져올 수 있고 신뢰할 수 있어야 합니다.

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

Finder는 그룹 및 시퀀스의 중복, 디코딩된 픽셀이 완전히 일치하는 중복 이미지, 그룹별·클래스별 평가 지표, 카메라에 동일한 가중치를 적용한 정확도 및 최소 카메라 수 조건을 적용한 카메라 단위 부트스트랩 요약, 짝지은 예측 레이블 변화, 전경·배경 마스킹 시의 정확도, 그리고 가능한 경우 동일 면적의 배경 대조군을 보고합니다. 원본 이미지나 로컬 파일 경로는 보고서에 복사되지 않습니다. 다만 그룹 이름과 클래스 레이블은 여전히 민감할 수 있습니다.

선택 사항: 감사 명령에 `--near-duplicates`를 추가하여 데이터 분할 간 지각적 유사성(64비트 차이 해시)을 표시할 수 있습니다. 특히 고정 카메라의 배경에서는 후보 쌍을 검토해야 하며, 중단된 검색은 명시적으로 불완전하다고 표시됩니다. [방법론](docs/METHODOLOGY.md)을 참조하세요.

**데이터셋 전용 감사:** `finder-audit scan`으로 모델 없이 데이터 분할 중복을 확인하고 수동 검토 대기열을 만들 수 있습니다. 선택적 보조 pHash는 후보를 삭제하지 않고 순위를 지정합니다. `finder-audit review`는 사람의 결정을 검증하고 `finder-audit iwildcam`은 WILDS 메타데이터를 점검하며 각 실행의 출처 정보는 `run.json`에 기록됩니다. [명령, 출처 및 한계](docs/UPSTREAM_DESIGN.md)와 [해시 비교 실측 결과](experiments/HASH_CHALLENGE.md)를 참조하세요. 로컬 Camtrap DP 1.0.2 패키지는 [메타데이터 사전 점검 및 검토된 로컬 이미지 가져오기](docs/CAMTRAP_DP.md)을 참고하세요. 현미경 데이터의 [웰 메타데이터 사전 점검](docs/MICROSCOPY_WELLS.md)은 이미지를 열지 않고 선언된 웰, 플레이트 및 배치 분할을 확인합니다. [시야 및 채널 인벤토리](docs/MICROSCOPY_SITES.md)는 획득, 웰, 시야별 파일의 포함 여부를 확인합니다. [로컬 TIFF 검사](docs/MICROSCOPY_TIFFS.md)는 비트 깊이를 줄이지 않고 선택한 회색조 채널을 확인합니다. [명시적 텐서 입력 계약](docs/MICROSCOPY_TENSORS.md)은 RGB 변환이나 데이터에 맞춘 스케일링 없이 순서가 지정된 float32 채널을 준비합니다. [신뢰할 수 있는 로컬 ONNX 검사](docs/MICROSCOPY_ONNX.md)는 정확도를 측정했다고 주장하지 않고 분류기의 입출력 호환성을 확인합니다. [채널 교체 대응 감사](docs/MICROSCOPY_ABLATION.md)는 명시적 기준값과 변경하지 않은 입력 대조군을 사용해 고정 대상의 확률 변화를 측정합니다. [플레이트 단위로 테스트를 분리한 학습 실험](experiments/CPJUMP1_CELLLINE_RESULTS.md)은 실제 이미지에서 학습한 2채널 기준 모델을 감사하고 촬영 순서에 따른 교란 요인을 지적합니다(영어 결과). [획득 순서 사전 검사](docs/MICROSCOPY_ACQUISITION.md)는 서로 다른 플레이트에서도 선언된 획득 순서에 따른 라벨 분리를 표시합니다. 시퀀스 단위 라벨은 [이벤트 예측 지표](docs/SEQUENCE_PREDICTIONS.md)로 전체 이벤트를 평가하고 프레임별 라벨 검증을 가정하지 않습니다. `finder-audit sequence-scores`로 전체 프레임 확률과 이벤트 라벨을 사용해 기존/새 그룹별 지표를 평가합니다. [시간 근접성 감사](docs/EVENT_TEMPORAL.md)는 명시된 그룹과 시계 범위에서 분할 간 이벤트 쌍을 계산합니다. [시간 검토 구성요소](docs/TEMPORAL_COMPONENTS.md)는 명시된 간격으로 전이적 이웃을 묶으며 레코드를 재할당하지 않습니다. [후보 이벤트 지원 집계](docs/CANDIDATE_SUPPORT.md)는 검증된 스캔에서 고유 이벤트 쌍을 계산하며 서로 비슷한 프레임 쌍을 독립적인 것으로 보지 않습니다. [고정 테스트의 시간 순서 감사](docs/EVENT_CHRONOLOGY.md)는 미래 테스트 구간을 변경하지 않고 명시적 시간 간격별 가상 학습 지원을 비교합니다. [이벤트 예측 쌍별 비교](docs/PAIRED_EVENT_PREDICTIONS.md)는 동일하게 선언된 테스트 이벤트에서 두 완전한 예측 집합을 비교하며, 일치하지 않는 레코드를 제외하지 않습니다. 선택 옵션 `--class-support`는 균형 정확도를 추가하고 예측이 단일 클래스에 집중되는 경우를 표시합니다. 완전한 프레임 확률 내보내기는 공통 클래스 순서로 `finder-audit paired-sequence-scores`를 사용합니다. `--class-support`로 각 고정 테스트 범위의 익명 클래스별 재현율과 균형 정확도를 확인할 수 있습니다. 두 시퀀스 확률 명령 모두 `--calibration`을 추가하면 이벤트별 Brier 점수, 로그 손실 및 신뢰도의 보정 상태를 확인할 수 있습니다. 표본이 작으면 해석에 한계가 있습니다.

[통제된 위치 감사](docs/POSITION_AUDIT.md): 고정된 여백 캔버스에서 시각적 내용을 그대로 이동하고 전체 이벤트 확률과 반복 중앙 대조군을 비교합니다. 위치 민감도가 지름길 학습을 입증하지는 않습니다.

[독립 Copydays 실험](experiments/COPYDAYS_RESULTS.md): 고정 해시는 크게 편집된 복사본 대부분을 놓쳤습니다(합집합에서도 8/229). 전체 검사 완료가 누출 부재를 증명하지는 않습니다.

[오프라인 시각 검토](docs/VISUAL_REVIEW.md)(영어 가이드): 후보의 축소 이미지를 비교하고 전체 CSV를 다운로드합니다. 비공개 HTML에는 이미지가 포함됩니다.

[실험적 기하학 검사](docs/GEOMETRY.md)는 해시 사전 필터 없이 일치하는 지역을 검색합니다.

## 근거 및 진행 상황

- [통제된 합성 벤치마크](docs/SYNTHETIC_BENCHMARK.ko.md): 학습 이미지 200장, 테스트 이미지 160장.
- [실제 이미지 예비 실험](experiments/REAL_PILOT.md): 사진 120장, 카메라 6대, 두 종, 이벤트당 이미지 한 장 선택.
- [방법론 및 한계](docs/METHODOLOGY.md): 실험 설계, 해석 및 증거 판단 기준.
- [로드맵](ROADMAP.md): 더 강력한 실제 데이터 기준 모델, 그룹 구조를 고려한 불확실성 및 통합 기능.

## 개발

```bash
python -m unittest discover -s tests -v
```

코드는 [MIT 라이선스](LICENSE)로 제공되며 외부 데이터나 모델 가중치의 라이선스는 변경하지 않습니다. 이 저장소에는 야생동물 이미지나 외부에서 가져온 모델 가중치가 포함되어 있지 않습니다.

과학적 기반: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
