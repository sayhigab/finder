<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: una lupa sobre una imagen de una cámara trampa" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <strong>Español</strong> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Descubre en qué se apoya realmente un modelo de visión.</strong></p>
  <p>Auditorías locales y reproducibles del aprendizaje por atajos y las fugas de datos en clasificadores de imágenes.</p>
  <a href="LICENSE">Licencia MIT</a> · <a href="docs/METHODOLOGY.md">Metodología</a> · <a href="experiments/REAL_PILOT.md">Estudio piloto con imágenes reales</a> · <a href="CONTRIBUTING.md">Contribuye</a>
</div>

> **Prototipo de investigación.** Finder mide la sensibilidad ante cambios controlados de las imágenes y comprueba las particiones declaradas del conjunto de datos. No certifica un clasificador, demuestra causalidad ni establece que un modelo preentrenado nunca haya visto una imagen de prueba.

*Los documentos técnicos enlazados y el gráfico siguen estando en inglés.*

## ¿Por qué Finder?

Un clasificador puede reconocer la ubicación de una cámara en lugar del animal que aparece en la imagen. Las puntuaciones altas obtenidas en ubicaciones conocidas pueden desaparecer cuando el modelo se enfrenta a una ubicación nueva. Finder integra las comprobaciones de las particiones, las intervenciones pareadas sobre las imágenes, las métricas por grupo y un informe sin conexión en un solo flujo de trabajo.

![Exactitud observada en la evaluación sintética controlada y en el estudio piloto con imágenes reales](docs/assets/benchmark.svg)

El experimento sintético invierte intencionadamente la correlación del fondo en las cámaras reservadas para prueba. El modelo que utiliza la imagen completa cae del 100 % al 0 %; un modelo de referencia controlado que utiliza solamente el primer plano se mantiene en el 100 %. El pequeño estudio piloto de Caltech confirma que la auditoría funciona con fotografías de fauna silvestre, pero su primer clasificador solo alcanza el 50 % en cámaras nuevas. Ninguno de estos resultados demuestra la eficacia de un modelo en condiciones reales. Otros dos modelos de referencia exploratorios, basados en características extraídas de las imágenes, también mostraron diferencias de rendimiento en la misma partición reducida reutilizada: consulta las notas del estudio piloto para ver todos los resultados.

## Inicio rápido

Requiere Python 3.10 o superior, sin necesidad de GPU ni clave de API.

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
# Activate: source .venv/bin/activate (Linux/macOS)
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[demo]"
finder-audit demo --output runs/demo
```

Abre `runs/demo/report.html` en un navegador. El JSON correspondiente incluye predicciones pareadas. La demostración entrena clasificadores en lugar de reproducir puntuaciones predefinidas.

## Audita tu propio modelo

Crea un CSV en UTF-8 con rutas relativas al manifiesto.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Cada fila representa una única imagen etiquetada y un cuadro delimitador (coordenadas en píxeles, con límite superior exclusivo). Los grupos representan las ubicaciones de las cámaras; las secuencias representan eventos de captura independientes. Utiliza un adaptador Python local, importable y **de confianza**, cuya función devuelva la etiqueta y la confianza de la predicción.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

```bash
finder-audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder informa de solapamientos de grupos y secuencias, duplicados con píxeles decodificados idénticos, métricas por grupo y clase, exactitud con igual peso por cámara y resúmenes de bootstrap por cámara con requisitos mínimos de soporte, cambios pareados de etiquetas, exactitud con el primer plano o el fondo enmascarado y controles de fondo con área equivalente cuando son viables. No copia las imágenes originales ni las rutas locales de archivos en los informes. Los nombres de los grupos y las etiquetas de las clases pueden seguir siendo información sensible.

Opcional: añade `--near-duplicates` al comando de auditoría para señalar similitudes perceptuales entre particiones (hash de diferencias de 64 bits). Los pares candidatos requieren revisión, especialmente con fondos de cámaras fijas; una búsqueda truncada se marca explícitamente como incompleta. Consulta la [metodología](docs/METHODOLOGY.md).

## Evidencias y estado del proyecto

- [Evaluación sintética controlada](docs/SYNTHETIC_BENCHMARK.md): 200 imágenes de entrenamiento, 160 de prueba.
- [Estudio piloto con imágenes reales](experiments/REAL_PILOT.md): 120 fotografías, seis cámaras, dos especies, una imagen seleccionada por evento.
- [Metodología y limitaciones](docs/METHODOLOGY.md): diseño, interpretación y criterios de evidencia.
- [Hoja de ruta](ROADMAP.md): un modelo de referencia más robusto con datos reales, incertidumbre que tiene en cuenta los grupos e integraciones.

## Desarrollo

```bash
python -m unittest discover -s tests -v
```

El código se distribuye bajo la [licencia MIT](LICENSE); esto no modifica las licencias de los datos externos ni de los pesos de los modelos. Este repositorio no incluye imágenes de fauna silvestre ni pesos de modelos procedentes de fuentes externas.

Fundamentos científicos: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
