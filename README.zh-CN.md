<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder：相机陷阱图像上的放大镜" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <strong>简体中文</strong> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>图像分类模型真的学到了该学的特征吗？</strong></p>
  <p>Finder 是图像分类模型和数据集的审计工具，在本地进行可复现的检查，发现捷径学习和数据泄漏的迹象。</p>
  <a href="LICENSE">MIT 许可证</a> · <a href="docs/METHODOLOGY.md">方法论</a> · <a href="experiments/REAL_PILOT.md">真实数据试验</a> · <a href="CONTRIBUTING.md">参与贡献</a>
</div>

> **研究原型。** Finder 衡量模型对受控图像变化的敏感性，并检查所声明的数据集划分。它不能为分类器提供认证、证明因果关系，也不能证明预训练模型从未见过某张测试图像。

*链接中的详细方法论及真实图像报告为英文；本 README、其图表和合成基准测试均已翻译。*

## 为什么选择 Finder？

用于识别动物的模型可能靠背景猜对答案，而不是真正识别动物。相机换个地点，准确率就可能下降。Finder 检查数据集划分是否重叠，遮挡同一张图像的不同区域并比较预测结果，同时按相机统计表现。报告可离线查看。Finder 是审计工具，而不是物种识别模型。

![受控合成基准测试和真实图像试验中观测到的准确率](docs/assets/benchmark.zh-CN.svg)

合成实验在留出的相机组中故意反转背景相关性。整幅图像模型的准确率从 100% 降到 0%；受控的仅前景基线始终保持 100%。小规模 Caltech 试验证实审计流程可以处理野生动物照片，但其中第一个分类器在新相机上的准确率仅为 50%。这两项结果都不能作为模型具备实际应用效能的证明。另外，两种探索性特征基线在同一个重复使用的小规模划分上也出现了差距：所有结果见试验记录。

**新研究（400 张图像）：**[预先确定协议的下游评估](experiments/LOCKED_RESULTS.md)中，冻结的 MobileNetV3 在已见相机上准确率为 78%，在新相机上为 56%，未达到预先设定的 65% 目标。原始像素基线分别为 72% 和 56.5%。完整报告了这一负面结果，不证明因果捷径学习或实际应用效能。

**独立 SWG 研究（288 张图像，18 个地点组）：**[预先确定协议的结果](experiments/SWG_RESULTS.md)显示，冻结的 ResNet50 在留出地点上的准确率为 82.6%，MobileNetV3 为 84.7%。不同模型对目标遮挡的反应不同；这些是描述性结果，不代表因果结论。

## 亲自测试 Finder

首次测试不需要野生动物照片、训练好的模型或 API 密钥。演示会生成 360 张合成图像，使用其中 200 张训练两个小型分类器，并用剩余 160 张进行评估。需要 Python 3.10+、Git 和用于安装依赖的网络连接。不需要 GPU。

[无需 Git 或克隆仓库即可安装](docs/INSTALL.md)（英文指南）。

1. 打开终端（Windows 使用 PowerShell；Linux/macOS 使用终端）。根据你的操作系统逐行复制相应的命令。这些命令会下载 Finder、创建独立的 Python 环境、安装依赖并运行基准测试。如果系统无法识别 git 或 python，请从官方网站安装 Git 和 Python，然后重新打开终端。如果 finder 文件夹已存在，跳过 git clone 命令并进入该文件夹。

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

### 3. 打开报告

当终端输出 Report: 路径时，在浏览器中打开 runs/demo/report.html 文件。在 finder 文件夹中，Windows 用户可以使用下方命令，Linux/macOS 用户可以从文件管理器打开该文件。audit.json 包含机器可读的配对预测结果。如需再次运行演示，请选择新的输出文件夹，例如 runs/demo-2。

```powershell
Start-Process .\runs\demo\report.html
```

### 4. 了解结果

在这个刻意引入偏差的合成基准测试中，使用完整图像的模型在熟悉的相机上获得 100% 的准确率，但在新相机上降为 0%。仅前景对照模型在两种情况下均保持 100%。请查看原始输入和遮挡输入对应的行、样本数、准确率下降幅度及标签变化。演示检验的是已知的人工捷径，而非实际应用性能。真实照片试验另有文档记录。

### 5. 使用可运行的示例尝试审计

演示结束后，可以使用随附的示例适配器，通过简单的形状规则审计生成的清单。它只用于演示，并非训练或校准过的模型。运行与你的操作系统对应的命令，然后打开 runs/demo-custom/report.html。再次运行时请使用新的输出文件夹。

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## 审计自己的模型（进阶）

[审计本地 ONNX / torch.export 或 TorchScript 模型](docs/LOCAL_MODELS.md)（英文指南），无需编写 Python 适配器。

[使用本地 MLflow 比较实验](docs/MLFLOW.md)（英文指南）。

[阅读、翻译或生成本地 HTML 报告摘要](docs/REPORT.md)（英文指南）。

创建 UTF-8 编码的 CSV 文件，图像路径相对于清单文件。

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

每行表示一张带标签的图像和一个边界框（像素坐标，上界不包含在内）。组代表相机位置；序列表示数据中记录的拍摄事件，并不保证统计独立性。使用**可信的**、可在本地导入的 Python 适配器，其函数返回预测标签与置信度。

下方示例展示的是适配器接口，而不是独立模型。请将占位符替换为实际训练模型的推理代码；适配器必须可导入且可信。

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

Finder 报告组与序列的重叠、解码后像素完全相同的重复图像、按组和类别统计的指标、各相机等权准确率以及带最小相机数保护的相机级自助法摘要、配对标签变化、遮挡前景或背景后的准确率，以及可行时采用的等面积背景对照。报告不会复制原始图像或本地文件路径；但组名与类别标签仍可能包含敏感信息。

可选：在审计命令中添加 `--near-duplicates`，以标记不同数据划分之间的感知相似性（64 位差分哈希）。候选图像对需要人工复核，尤其是固定相机的背景；截断的搜索会明确标记为不完整。详见[方法论](docs/METHODOLOGY.md)。

**仅数据集审计：**使用 `finder-audit scan` 无需模型即可检查划分重叠并生成手动复核队列。可选的第二个 pHash 信号可排序候选而不移除任何候选。`finder-audit review` 验证人工决定，`finder-audit iwildcam` 检查 WILDS 元数据，每次运行在 `run.json` 中记录本地来源信息。参见[命令、源代码归属与局限](docs/UPSTREAM_DESIGN.md)以及[哈希对比实测](experiments/HASH_CHALLENGE.md)。 对于本地 Camtrap DP 1.0.2 数据包，请参阅[元数据预检及经审核的本地图像导入](docs/CAMTRAP_DP.md)。 对于显微镜数据，[孔位元数据预检](docs/MICROSCOPY_WELLS.md) 无需打开图像，即可检查声明的孔位、孔板和批次划分。 [视野与通道清单](docs/MICROSCOPY_SITES.md)检查每次采集、孔和视野的文件覆盖情况。 [本地 TIFF 检查](docs/MICROSCOPY_TIFFS.md)验证选定的灰度通道文件，不降低位深度。 [显式张量输入约定](docs/MICROSCOPY_TENSORS.md)按顺序准备 float32 通道，不进行 RGB 转换或基于数据拟合缩放。 [可信本地 ONNX 检查](docs/MICROSCOPY_ONNX.md)验证分类器输入输出的兼容性，不声称测得准确率。 [配对通道替换审计](docs/MICROSCOPY_ABLATION.md)使用显式基线和不变输入对照，测量固定目标的概率变化。 [按板留出测试的训练实验](experiments/CPJUMP1_CELLLINE_RESULTS.md)在真实图像上审计双通道基线模型，并指出采集顺序的混杂因素（英文结果）。 [采集顺序预检](docs/MICROSCOPY_ACQUISITION.md)标记不同板之间仍可能存在的标签与声明采集顺序的混杂。 对于序列级标签，[事件预测指标](docs/SEQUENCE_PREDICTIONS.md)评估完整事件，不把各帧视为已单独验证标签。 使用 `finder-audit sequence-scores`，利用完整帧概率和事件标签评估已知及新组别的指标。 [时间邻近审计](docs/EVENT_TEMPORAL.md)统计明确声明的组和时钟范围内跨分区的事件对。 [时间审查组件](docs/TEMPORAL_COMPONENTS.md)按明确的间隔建立传递邻居组，而不重新分配记录。 [候选事件支持度](docs/CANDIDATE_SUPPORT.md)根据已验证的扫描统计唯一事件对，而不将每一对相似帧视为独立样本。 [固定测试时间顺序审计](docs/EVENT_CHRONOLOGY.md)使用明确的时间间隔比较不变的未来测试窗口之前的假设训练支持度。 [事件预测配对比较](docs/PAIRED_EVENT_PREDICTIONS.md)在同一组已声明的测试事件上比较两套完整预测，不会丢弃未匹配的记录。 可选参数 `--class-support` 增加平衡准确率，并标出预测集中于单一类别的情况。 对于完整的帧概率导出，请使用共享类别顺序的 `finder-audit paired-sequence-scores`。 添加 `--class-support` 可查看各固定测试范围内匿名的类别召回率和平衡准确率。 在两个序列概率命令中均可添加 `--calibration`，检查事件级 Brier 分数、对数损失和置信度可靠性；小样本会限制结果的解释。

[受控位置审计](docs/POSITION_AUDIT.md)：在固定填充画布中平移完整视觉内容，使用完整事件概率和重复中心对照进行比较。位置敏感性并不证明捷径学习。

[独立 Copydays 测试](experiments/COPYDAYS_RESULTS.md)：固定哈希漏掉了大多数重度编辑副本（即使取并集也仅找到 8/229）。完整扫描并不能证明不存在数据泄漏。

[离线可视化复核](docs/VISUAL_REVIEW.md)（英文指南）：并排比较候选图像并下载完整 CSV。私有 HTML 文件包含图片内容。

[实验性几何扫描](docs/GEOMETRY.md)无需哈希预筛选即可搜索匹配的局部区域。

## 证据与进展

- [受控合成基准测试](docs/SYNTHETIC_BENCHMARK.zh-CN.md)：200 张训练图像，160 张测试图像。
- [真实图像试验](experiments/REAL_PILOT.md)：120 张照片、六台相机、两个物种，每个事件选取一张图像。
- [方法论与局限性](docs/METHODOLOGY.md)：设计、解释及证据阈值。
- [发展路线图](ROADMAP.md)：更强的真实数据基线、考虑分组结构的不确定性以及集成方案。

## 开发

```bash
python -m unittest discover -s tests -v
```

代码采用 [MIT 许可证](LICENSE)，这不会改变外部数据或模型权重原有的许可证。本仓库不包含野生动物图像或外部来源的模型权重。

科学基础：[Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
