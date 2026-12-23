# Validación del prototipo (2026-12-22)

Entorno utilizado: Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, scikit-learn 1.8.0. Solo CPU, semilla 42. 200 imágenes sintéticas de entrenamiento; 160 de prueba: 80 de las cámaras declaradas de entrenamiento y 80 de una cámara simulada distinta, con la asociación entre fondo y etiqueta deliberadamente invertida.

| Clasificador | Exactitud en cámaras conocidas | Exactitud en la cámara reservada para prueba |
|---|---:|---:|
| Regresión logística con la imagen completa | 100 % | 0 % |
| Control del primer plano con umbralización | 100 % | 100 % |

Solapamientos de grupos: 2; de eventos y de píxeles decodificados idénticos entre particiones: 0. El clasificador de imagen completa mantiene el 100 % al enmascarar el primer plano en cámaras conocidas; baja al 82,5 % al enmascarar el fondo. En la cámara reservada, eliminar el fondo recupera el 50 %, no el 100 %. El control pierde 50 puntos porcentuales con el primer plano enmascarado y mantiene el 100 % con el fondo enmascarado. Son resultados sintéticos medidos, no resultados sobre fauna silvestre. La correlación exagerada evalúa el método; el control no es un modelo de propósito general.

En ese momento se superaron nueve comprobaciones unittest: geometría, área de control y reproducibilidad, solapamientos entre particiones, ausencia de metadatos de entrenamiento, controles pareados ausentes, validación del manifiesto y del predictor, macro-F1 y benchmark controlado.

Requisitos de publicación definidos entonces: validación independiente con imágenes reales y particiones conocidas, permisos de datos y modelos, mejor estimación de incertidumbre, licencia pública, verificación del nombre, revisión de código y seguridad y estudio de caso reproducible con datos reales.
