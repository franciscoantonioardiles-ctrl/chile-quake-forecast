# chile-quake-forecast

Modelado de la sismicidad de Chile mediante procesos de punto espacio-temporales: un enfoque Hawkes/ETAS con kernels de disparo dependientes de magnitud.

**Autor:** Francisco Ardiles Miranda — Analista de Datos, certificado por Google (Google Data Analytics Professional Certificate)
**Trabajo de investigación independiente — junio 2026**

## Resumen

Catálogo sísmico de Chile (USGS, 1900–2026, 12,013 eventos tras limpieza) modelado con un proceso de Hawkes/ETAS: tasa de fondo + componente de disparo (réplicas) con kernel espacial dependiente de magnitud, calibrado y validado con un split cronológico 60/20/20 sin fuga de datos, y comparado con un modelo generativo neuronal (Transformer point process). Se complementa con segmentación Gutenberg-Richter por zona, datos geodésicos GPS/GNSS reales (NGL) y un componente de declustering formal.

Reporte completo (metodología, fórmulas, resultados y discusión honesta de límites): [`report/Reporte_Modelo_Terremotos_Chile.pdf`](report/Reporte_Modelo_Terremotos_Chile.pdf).

## Hallazgos principales

- **Kernel espacial dependiente de magnitud** (Wells & Coppersmith 1994 / Strasser et al. 2010): mejora la log-verosimilitud de prueba en +0.015/evento frente a un KDE de ancho fijo; el beneficio se concentra en la modelación de réplicas (+0.94), compensado por un leve deterioro en eventos independientes (-0.47).
- **Declustering formal (Gardner & Knopoff, 1974) + modelo de mezcla:** resultado negativo, documentado con fundamento — no mejora el modelo anterior. En el proceso se detectó y corrigió un error metodológico propio (término compensador faltante en la log-verosimilitud de un proceso de punto).
- **EM tipo Zhuang, Ogata & Vere-Jones (2002):** evaluado bajo un criterio de parada pre-registrado (umbral de efecto, significancia bootstrap, consistencia de signo validación/prueba). El resultado fue inconsistente entre conjuntos → se rechazó, cerrando formalmente esta línea de mejoras incrementales.
- **Validación geodésica externa:** el desplazamiento coseísmico de Maule 2010 medido en estaciones GNSS reales (NGL) es consistente con la magnitud y la extensión espacial usadas en el modelo.

## Estructura del repositorio

```
data/        catálogo sísmico procesado (features de point process)
notebooks/   notebook principal de desarrollo y exploración
code/        scripts de ajuste, validación, declustering y EM
models/      artefactos entrenados (modelo Hawkes, KDE de fondo)
results/     resultados numéricos (JSON/CSV) de cada experimento
figures/     gráficos generados para el reporte
report/      reporte final (PDF + Word) y script generador (build_report.js)
```

## Fuentes de datos (sin restricciones de gobernanza)

- USGS Earthquake Catalog API: https://earthquake.usgs.gov/fdsnws/event/1/
- Centro Sismológico Nacional, Chile: https://www.sismologia.cl
- Nevada Geodetic Laboratory (GPS/GNSS): https://geodesy.unr.edu/

## Reproducir

```bash
pip install -r requirements.txt
python code/full_study.py        # ajuste y validación del kernel espacial
python code/gk_decluster.py      # declustering Gardner & Knopoff
python code/build_mixture.py     # modelo de mezcla
python code/em_zhuang.py         # EM tipo Zhuang et al. (2002)
python code/em_evaluate.py       # evaluación contra el criterio de parada
```

## Limitaciones conocidas (documentadas en el reporte)

- El catálogo de calibración no incluye eventos pre-1970 (excluye Valdivia 1960, Mw 9.5).
- El kernel de Strasser et al. (2010) usa √Área como proxy de longitud característica (los coeficientes RLD originales de ese paper no se pudieron verificar en fuente primaria abierta).
- El EM de Zhuang et al. implementado aquí es una versión simplificada (ventana de interacción truncada a 30 días, número fijo de iteraciones), no la versión completa con corrección de efectos de borde.
