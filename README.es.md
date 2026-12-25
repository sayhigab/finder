<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: una lupa sobre una imagen de una cámara trampa" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <strong>Español</strong> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>¿Tu modelo de visión aprende lo que debería?</strong></p>
  <p>Finder audita clasificadores de imágenes y sus datos mediante comprobaciones locales y reproducibles de aprendizaje por atajos y fugas de datos.</p>
  <a href="LICENSE">Licencia MIT</a> · <a href="docs/METHODOLOGY.md">Metodología</a> · <a href="experiments/REAL_PILOT.md">Estudio piloto con imágenes reales</a> · <a href="CONTRIBUTING.md">Contribuye</a>
</div>

> **Prototipo de investigación.** Finder mide la sensibilidad ante cambios controlados de las imágenes y comprueba las particiones declaradas del conjunto de datos. No certifica un clasificador, demuestra causalidad ni establece que un modelo preentrenado nunca haya visto una imagen de prueba.

*La metodología detallada y el informe con imágenes reales enlazados están en inglés; este README, su gráfico y el benchmark sintético están traducidos.*

## ¿Por qué Finder?

Un modelo entrenado para identificar animales puede acertar porque reconoce el fondo de la foto, no al animal. Su precisión puede caer al cambiar de ubicación la cámara. Finder comprueba el solapamiento de las particiones, oculta regiones de una misma imagen y compara las predicciones y el rendimiento por cámara. Los resultados se pueden consultar sin conexión. Finder es una herramienta de auditoría, no un identificador de especies.

![Exactitud observada en la evaluación sintética controlada y en el estudio piloto con imágenes reales](docs/assets/benchmark.es.svg)

El experimento sintético invierte intencionadamente la correlación del fondo en las cámaras reservadas para prueba. El modelo que utiliza la imagen completa cae del 100 % al 0 %; un modelo de referencia controlado que utiliza solamente el primer plano se mantiene en el 100 %. El pequeño estudio piloto de Caltech confirma que la auditoría funciona con fotografías de fauna silvestre, pero su primer clasificador solo alcanza el 50 % en cámaras nuevas. Ninguno de estos resultados demuestra la eficacia de un modelo en condiciones reales. Otros dos modelos de referencia exploratorios, basados en características extraídas de las imágenes, también mostraron diferencias de rendimiento en la misma partición reducida reutilizada: consulta las notas del estudio piloto para ver todos los resultados.

**Nuevo estudio con 400 imágenes:** la [evaluación con protocolo predefinido](experiments/LOCKED_RESULTS.md) midió un 78 % de exactitud en cámaras conocidas y un 56 % en cámaras nuevas con MobileNetV3 congelada, por debajo del objetivo predefinido del 65 % en cámaras reservadas. El modelo de píxeles sin procesar obtuvo un 72 % y un 56,5 %. Se documenta íntegramente este resultado negativo; no demuestra aprendizaje por atajos causal ni eficacia real.

**Estudio independiente SWG (288 imágenes, 18 grupos de ubicaciones):** los [resultados del protocolo predefinido](experiments/SWG_RESULTS.md) alcanzaron un 82,6 % de exactitud en ubicaciones reservadas con ResNet50 congelada y un 84,7 % con MobileNetV3. La respuesta a la máscara del objeto varió según el modelo; son resultados descriptivos, no causales.

## Prueba Finder por tu cuenta

No necesitas fotografías de fauna silvestre, un modelo entrenado ni una clave de API para la primera prueba. La demostración genera 360 imágenes sintéticas, entrena dos clasificadores pequeños con 200 y los evalúa con las 160 restantes. Requiere Python 3.10+, Git e internet para instalar las dependencias. No hace falta una GPU.

[Instalación sin Git ni clonación del repositorio](docs/INSTALL.md) (guía en inglés).

1. Abre una terminal (PowerShell en Windows; Terminal en Linux/macOS). Copia el bloque correspondiente a tu sistema operativo, una línea cada vez. Los comandos descargan Finder, crean un entorno Python aislado, instalan las dependencias y ejecutan el benchmark. Si git o python no se reconocen, instala Git y Python desde sus sitios web oficiales y vuelve a abrir la terminal. Si la carpeta finder ya existe, omite la línea git clone y entra en ella.

### 2. Windows (PowerShell)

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

### 3. Abre tu informe

Cuando la terminal muestre una ruta tras Report:, abre el archivo runs/demo/report.html en tu navegador. Desde la carpeta finder, usa el comando de abajo en Windows o abre el archivo desde el gestor de archivos en Linux/macOS. audit.json contiene las predicciones pareadas en un formato legible por máquina. Para repetir la demostración, elige una nueva carpeta de salida, como runs/demo-2.

```powershell
Start-Process .\runs\demo\report.html
```

### 4. Entiende lo que estás viendo

El modelo que utiliza la imagen completa obtiene el 100 % en cámaras conocidas, pero el 0 % en cámaras nuevas en este benchmark sintético deliberadamente sesgado. El modelo de control que utiliza solo el primer plano mantiene el 100 % en ambos casos. Observa las filas de las entradas originales y enmascaradas, el número de muestras, la caída en exactitud y los cambios de etiqueta. La demostración comprueba un atajo artificial conocido; no representa el rendimiento en condiciones reales. El estudio piloto con fotografías reales está documentado por separado.

### 5. Prueba la auditoría con un ejemplo funcional

Después de la demostración, el adaptador de ejemplo incluido puede auditar el manifiesto generado mediante una sencilla regla basada en la forma de las figuras. Es solo una demostración, no un modelo entrenado ni calibrado. Ejecuta el bloque correspondiente a tu sistema operativo y después abre runs/demo-custom/report.html. Usa una nueva carpeta de salida cada vez que repitas la ejecución.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## Audita tu propio modelo (avanzado)

[Audita un modelo ONNX / torch.export o TorchScript local](docs/LOCAL_MODELS.md) (guía en inglés), sin escribir un adaptador Python.

[Compara experimentos en MLflow local](docs/MLFLOW.md) (guía en inglés).

[Lee, traduce o resume el informe HTML local](docs/REPORT.md) (guía en inglés).

Crea un CSV en UTF-8 con rutas relativas al manifiesto.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Cada fila representa una única imagen etiquetada y un cuadro delimitador (coordenadas en píxeles, con límite superior exclusivo). Los grupos representan las ubicaciones de las cámaras; las secuencias identifican eventos de captura declarados, sin demostrar independencia estadística. Utiliza un adaptador Python local, importable y **de confianza**, cuya función devuelva la etiqueta y la confianza de la predicción.

El ejemplo de abajo define el contrato del adaptador; no es un modelo independiente. Sustituye el código de ejemplo por la inferencia de tu modelo entrenado real; el adaptador debe ser importable y de confianza.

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

Finder informa de solapamientos de grupos y secuencias, duplicados con píxeles decodificados idénticos, métricas por grupo y clase, exactitud con igual peso por cámara y resúmenes de bootstrap por cámara con requisitos mínimos de soporte, cambios pareados de etiquetas, exactitud con el primer plano o el fondo enmascarado y controles de fondo con área equivalente cuando son viables. No copia las imágenes originales ni las rutas locales de archivos en los informes. Los nombres de los grupos y las etiquetas de las clases pueden seguir siendo información sensible.

Opcional: añade `--near-duplicates` al comando de auditoría para señalar similitudes perceptuales entre particiones (hash de diferencias de 64 bits). Los pares candidatos requieren revisión, especialmente con fondos de cámaras fijas; una búsqueda truncada se marca explícitamente como incompleta. Consulta la [metodología](docs/METHODOLOGY.md).

**Auditoría solo del conjunto de datos:** usa `finder-audit scan` para revisar solapamientos y generar una cola de revisión sin modelo. El pHash secundario opcional prioriza candidatos sin eliminar ninguno. `finder-audit review` valida las decisiones humanas, `finder-audit iwildcam` comprueba metadatos WILDS y cada ejecución registra la procedencia local en `run.json`. Consulta [comandos, fuentes y limitaciones](docs/UPSTREAM_DESIGN.md) y la [comparación medida de hashes](experiments/HASH_CHALLENGE.md). Para paquetes locales Camtrap DP 1.0.2, consulta la [verificación de metadatos e importación local revisada](docs/CAMTRAP_DP.md). En microscopía, la [comprobación de metadatos de pocillos](docs/MICROSCOPY_WELLS.md) revisa la división declarada por pocillos, placas y lotes sin abrir imágenes. El [inventario de campos y canales](docs/MICROSCOPY_SITES.md) comprueba la cobertura de archivos por adquisición, pocillo y campo de visión. La [comprobación de TIFF locales](docs/MICROSCOPY_TIFFS.md) verifica canales seleccionados en escala de grises sin reducir la profundidad de bits. El [contrato de entrada explícito](docs/MICROSCOPY_TENSORS.md) prepara canales ordenados en float32 sin conversión RGB ni escalado ajustado a los datos. La [comprobación ONNX local de confianza](docs/MICROSCOPY_ONNX.md) verifica la compatibilidad de entrada y salida del clasificador sin afirmar exactitud. La [auditoría pareada de sustitución de canales](docs/MICROSCOPY_ABLATION.md) mide cambios de probabilidad de un objetivo fijo con referencia explícita y control sin cambios. El [piloto entrenado con placas reservadas para prueba](experiments/CPJUMP1_CELLLINE_RESULTS.md) audita un modelo sencillo de dos canales en imágenes reales y señala la confusión con el orden de adquisición (resultados en inglés). La [verificación del orden de adquisición](docs/MICROSCOPY_ACQUISITION.md) detecta la separación de etiquetas por orden declarado incluso entre placas distintas. Para etiquetas por secuencia, las [métricas de predicción por evento](docs/SEQUENCE_PREDICTIONS.md) evalúan eventos completos sin asumir etiquetas verificadas por fotograma. Usa `finder-audit sequence-scores` para evaluar probabilidades de fotogramas completos con etiquetas por evento y métricas por grupos conocidos/nuevos. La [auditoría de proximidad temporal](docs/EVENT_TEMPORAL.md) cuenta pares de eventos entre particiones con intervalos y relojes explícitamente declarados. Los [componentes temporales](docs/TEMPORAL_COMPONENTS.md) agrupan vecinos de forma transitiva con un intervalo explícito sin reasignar registros. El [soporte de candidatos por evento](docs/CANDIDATE_SUPPORT.md) cuenta pares únicos de eventos de un escaneo verificado sin tratar cada par de fotogramas similares como independiente. La [cronología de prueba fija](docs/EVENT_CHRONOLOGY.md) compara el soporte hipotético de entrenamiento antes de una ventana de prueba futura sin cambios, con intervalos de tiempo explícitos. La [comparación pareada de predicciones](docs/PAIRED_EVENT_PREDICTIONS.md) compara dos conjuntos completos en los mismos eventos de prueba declarados, sin descartar registros sin correspondencia. La opción `--class-support` añade exactitud equilibrada y señala la concentración de predicciones en una sola clase. Para exportaciones completas de probabilidades por fotograma, utilice `finder-audit paired-sequence-scores` con un orden de clases compartido. Añade `--class-support` para obtener sensibilidad anónima por clase y exactitud balanceada en cada ámbito fijo de prueba. En ambos comandos de probabilidades por secuencia, añade `--calibration` para examinar la puntuación de Brier, la pérdida logarítmica y la fiabilidad de la confianza por evento; las muestras pequeñas limitan la interpretación.

[Auditoría controlada de posición](docs/POSITION_AUDIT.md): compare el contenido visual intacto desplazado en un lienzo fijo con relleno, usando probabilidades de eventos completos y un control central repetido. La sensibilidad posicional no demuestra el aprendizaje de atajos.

[Desafío independiente Copydays](experiments/COPYDAYS_RESULTS.md): los hashes fijos no detectaron la mayoría de las copias muy modificadas (solo 8/229 incluso en su unión). Un análisis completo no demuestra ausencia de filtración.

[Revisión visual sin conexión](docs/VISUAL_REVIEW.md) (guía en inglés): compara miniaturas y descarga el CSV completo. El HTML privado contiene imágenes.

La [búsqueda geométrica experimental](docs/GEOMETRY.md) busca regiones locales correspondientes sin prefiltrado por hash.

## Evidencias y estado del proyecto

- [Evaluación sintética controlada](docs/SYNTHETIC_BENCHMARK.es.md): 200 imágenes de entrenamiento, 160 de prueba.
- [Estudio piloto con imágenes reales](experiments/REAL_PILOT.md): 120 fotografías, seis cámaras, dos especies, una imagen seleccionada por evento.
- [Metodología y limitaciones](docs/METHODOLOGY.md): diseño, interpretación y criterios de evidencia.
- [Hoja de ruta](ROADMAP.md): un modelo de referencia más robusto con datos reales, incertidumbre que tiene en cuenta los grupos e integraciones.

## Desarrollo

```bash
python -m unittest discover -s tests -v
```

El código se distribuye bajo la [licencia MIT](LICENSE); esto no modifica las licencias de los datos externos ni de los pesos de los modelos. Este repositorio no incluye imágenes de fauna silvestre ni pesos de modelos procedentes de fuentes externas.

Fundamentos científicos: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
