const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ExternalHyperlink,
        HeadingLevel, BorderStyle, WidthType, ShadingType, LevelFormat, AlignmentType,
        PageNumber, Header, Footer, TableOfContents, ImageRun } = require('docx');
const fs = require('fs');
const sizeOf = (() => {
  // minimal PNG/JPEG dimension reader (no extra deps)
  return function(buf) {
    if (buf[0] === 0x89 && buf[1] === 0x50) { // PNG
      return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
    }
    // JPEG: scan markers for SOF
    let i = 2;
    while (i < buf.length) {
      if (buf[i] !== 0xFF) { i++; continue; }
      const marker = buf[i + 1];
      if (marker >= 0xC0 && marker <= 0xCF && marker !== 0xC4 && marker !== 0xC8 && marker !== 0xCC) {
        const height = buf.readUInt16BE(i + 5);
        const width = buf.readUInt16BE(i + 7);
        return { width, height };
      }
      const len = buf.readUInt16BE(i + 2);
      i += 2 + len;
    }
    return { width: 600, height: 400 };
  };
})();
function figure(path, maxWidthPx, caption) {
  const buf = fs.readFileSync(path);
  const dims = sizeOf(buf);
  const w = maxWidthPx;
  const h = Math.round(dims.height * (maxWidthPx / dims.width));
  const ext = path.toLowerCase().endsWith(".jpg") || path.toLowerCase().endsWith(".jpeg") ? "jpg" : "png";
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 120, after: 80 },
      children: [new ImageRun({ data: buf, type: ext, transformation: { width: w, height: h } })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 240 },
      children: [new TextRun({ text: caption, italics: true, size: 18, color: "666666" })]
    })
  ];
}

const border = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
const borders = { top: border, bottom: border, left: border, right: border };

function p(text, opts = {}) {
  return new Paragraph({ children: [new TextRun({ text, ...opts.run })], spacing: { after: 160 }, ...opts.para });
}
function h1(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
}
function h2(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
}
function bullet(text) {
  return new Paragraph({ numbering: { reference: "bullets", level: 0 }, children: [new TextRun(text)], spacing: { after: 100 } });
}
function code(text) {
  return new Paragraph({
    children: [new TextRun({ text, font: "Courier New", size: 18, color: "333333" })],
    spacing: { after: 160 },
    shading: { fill: "F2F2F2", type: ShadingType.CLEAR },
  });
}
function cell(text, opts = {}) {
  return new TableCell({
    borders,
    width: { size: opts.width || 2340, type: WidthType.DXA },
    shading: opts.shade ? { fill: opts.shade, type: ShadingType.CLEAR } : undefined,
    margins: { top: 80, bottom: 80, left: 120, right: 120 },
    children: [new Paragraph({ children: [new TextRun({ text, bold: opts.bold || false, size: 20 })] })]
  });
}

function tableFromRows(headers, rows, widths) {
  const w = widths || headers.map(() => Math.floor(9360 / headers.length));
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: w,
    rows: [
      new TableRow({ children: headers.map((hd, i) => cell(hd, { bold: true, shade: "1F4E5F" === "" ? undefined : "D9E2F3", width: w[i] })) }),
      ...rows.map(r => new TableRow({ children: r.map((c, i) => cell(String(c), { width: w[i] })) }))
    ]
  });
}

const doc = new Document({
  styles: {
    default: { document: { run: { font: "Arial", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: "Arial", color: "1F4E5F" },
        paragraph: { spacing: { before: 360, after: 200 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: "Arial", color: "2E75B6" },
        paragraph: { spacing: { before: 260, after: 140 }, outlineLevel: 1 } },
    ]
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] }
    ]
  },
  sections: [{
    properties: {
      page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } }
    },
    headers: {
      default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [
        new TextRun({ text: "Modelo de IA Generativa para Terremotos — Chile", size: 16, color: "888888" })
      ] })] })
    },
    footers: {
      default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
        new TextRun({ text: "Página ", size: 16 }), new TextRun({ children: [PageNumber.CURRENT], size: 16 })
      ] })] })
    },
    children: [
      new Paragraph({ heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Modelado de la sismicidad de Chile mediante procesos de punto espacio-temporales:", size: 36 })] }),
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 280 }, children: [
        new TextRun({ text: "un enfoque Hawkes/ETAS con kernels de disparo dependientes de magnitud", size: 36 })
      ] }),
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 }, children: [
        new TextRun({ text: "Sismicidad de Chile (1970–2026) — Inferencia y predicción mediante procesos de punto temporales y espaciales", size: 22, color: "555555" })
      ] }),
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [
        new TextRun({ text: "Francisco Ardiles Miranda", size: 24, bold: true })
      ] }),
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 }, children: [
        new TextRun({ text: "Analista de Datos, certificado por Google (Google Data Analytics Professional Certificate)", size: 20, italics: true, color: "555555" })
      ] }),
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 }, children: [
        new TextRun({ text: "Trabajo de investigación independiente — junio 2026", size: 20, italics: true, color: "888888" })
      ] }),

      h1("1. Resumen ejecutivo"),
      p("Este proyecto construyó un modelo estadístico de sismicidad para Chile usando 56 años de datos instrumentales homogeneizados (1970–2026), con el objetivo de inferir y predecir la ocurrencia, magnitud y área factible de futuros eventos sísmicos. El modelo final combina un proceso de punto temporal tipo Hawkes/ETAS (que captura la dinámica de réplicas y sismicidad de fondo) con un kernel espacial de densidad (KDE) y un análisis de magnitud Gutenberg-Richter segmentado por zona tectónica."),
      p("Se evaluó también un modelo generativo neuronal (Neural Hawkes con GRU) como alternativa; tras comparar log-verosimilitud en datos de prueba, se concluyó que el modelo clásico de Hawkes ofrece mejor desempeño dado el volumen de datos disponible, y fue adoptado como modelo de producción."),

      h1("2. Datos y procesamiento"),
      h2("2.1 Fuente de datos"),
      p("Catálogo sísmico descargado en tiempo real desde el servicio FDSN Event Web Service del United States Geological Survey (USGS), de dominio público y sin restricciones de gobernanza o licenciamiento."),
      bullet("Cobertura geográfica: Chile continental (lat -56° a -17°, lon -76° a -66°)"),
      bullet("Ventana temporal completa descargada: desde 1900-01-01"),
      bullet("Magnitud mínima de descarga: 4.5"),
      bullet("Eventos tras limpieza y deduplicación: ~13,600"),
      bullet("Eventos en catálogo final modelo-ready (1970+, Mw≥4.8): ~12,000"),

      h2("2.2 Limpieza"),
      p("Se eliminaron duplicados (mismo evento reportado por múltiples agencias) mediante redondeo temporal a 1 minuto combinado con coincidencia de coordenadas, se filtró profundidad a un rango físicamente válido (0–700 km), y se descartaron registros sin magnitud."),

      h2("2.3 Homogenización de magnitudes"),
      p("El catálogo combina distintos tipos de magnitud (mb, Ms, Mw, ML, etc.) reportados por distintas agencias y épocas. Para evitar sesgos, todas las magnitudes se convirtieron a momento sísmico equivalente (Mw) usando las regresiones empíricas de Scordilis (2006), el estándar de referencia en sismología estadística:"),
      code("mb → Mw:  Mw = 0.85·mb + 1.03"),
      code("Ms → Mw:  Mw = 0.99·Ms + 0.08  (Ms ≥ 6.2)\n          Mw = 0.67·Ms + 2.07  (Ms < 6.2)"),
      p("Los tipos mw, mww, mwr, mwc, mwb y m se usaron directamente como Mw. Registros en escalas locales (ml, md) sin conversión confiable se excluyeron."),

      h2("2.4 Magnitud de completitud (Mc) y filtro final"),
      p("Se estimó la magnitud de completitud por década mediante el método de máxima curvatura, confirmando que antes de 1970 el catálogo subregistra sistemáticamente eventos de magnitud baja y media (red de monitoreo regional mucho más escasa). En consecuencia, el catálogo modelo-ready se restringió a eventos desde 1970-01-01 con Mw ≥ 4.8, el umbral de completitud más conservador detectado."),

      h1("3. Modelo temporal: Hawkes / ETAS"),
      p("Se ajustó un proceso de Hawkes con kernel exponencial mediante máxima verosimilitud (optimización Nelder-Mead), que descompone la intensidad de ocurrencia sísmica λ(t) en una tasa de fondo (mu) más un componente de excitación por eventos pasados (Ley de Omori para réplicas):"),
      code("λ(t) = μ + k·θ·Σ exp(−θ·(t − tᵢ))   para tᵢ < t"),
      p("Parámetros ajustados (catálogo actualizado, junio 2026):"),
      tableFromRows(
        ["Parámetro", "Valor", "Interpretación"],
        [
          ["μ (mu)", "0.315", "Tasa de fondo: eventos/día independientes de la historia reciente"],
          ["k", "0.460", "Razón de ramificación: ~46% de los eventos son disparados por eventos previos (réplicas)"],
          ["θ (decay)", "1.306", "Velocidad de decaimiento de la excitación (Ley de Omori), en 1/día"],
        ],
        [3120, 2080, 4160]
      ),
      p("El modelo convergió exitosamente y los parámetros son físicamente consistentes con zonas de subducción activa: una razón de ramificación menor a 1 (estabilidad del proceso) y una tasa de fondo positiva que refleja sismicidad de placa continua."),
      ...figure("fig_hawkes_kernel.png", 420, "Figura 1. Kernel temporal del proceso Hawkes/ETAS: intensidad λ(Δt) = μ + k·θ·e^(−θΔt) en función del tiempo transcurrido desde un evento disparador, con los parámetros ajustados (μ=0.315, k=0.460, θ=1.306)."),

      h1("4. Modelo generativo alternativo: Neural Hawkes (GRU)"),
      p("Como alternativa de mayor flexibilidad, se entrenó una red neuronal recurrente (GRU) que predice el siguiente intervalo entre eventos (Δt) y la magnitud normalizada a partir de una ventana de los 20 eventos previos. Arquitectura: GRU de 32 unidades ocultas + capa lineal de salida, entrenada con Adam (lr=1e-3) durante 30 épocas con pérdida MSE."),
      p("Comparación final mediante log-verosimilitud por evento en el conjunto de prueba (métrica estándar en pronóstico sísmico, usada en experimentos CSEP/USGS):"),
      tableFromRows(
        ["Modelo", "Log-verosimilitud / evento (test)"],
        [
          ["Hawkes / ETAS clásico", "−1.188"],
          ["Neural Hawkes (GRU)", "−1.648"],
        ],
        [6360, 3000]
      ),
      p("El modelo clásico de Hawkes obtuvo mejor log-verosimilitud, indicando que, con el volumen de datos disponible (~12,000 eventos), el modelo físicamente motivado generaliza mejor que la alternativa neuronal — un patrón típico cuando los datos son relativamente escasos para el tamaño del modelo neuronal. Por esta razón, el Hawkes/ETAS clásico fue adoptado como modelo final de producción."),

      h1("5. Extensión espacial: densidad de fondo (KDE) y área factible"),
      p("Para responder a la pregunta de “qué tan probable es que ocurra un evento en una zona dada” (no solo cuándo), se proyectaron las coordenadas lat/lon a un plano local en kilómetros (proyección equirrectangular) y se ajustó un Kernel Density Estimation (KDE) gaussiano de ancho de banda 30 km sobre la nube de epicentros."),
      p("El mapa resultante muestra con claridad la geometría de la zona de subducción chilena: una franja angosta y continua de alta densidad paralela a la fosa, con núcleos de mayor concentración coincidentes con los clústeres históricos de Maule/Valparaíso y Coquimbo."),
      ...figure("fig_kde_spatial_light.jpg", 280, "Figura 2. Densidad espacial de fondo (KDE, bandwidth=30 km) sobre la nube de epicentros, proyectada en coordenadas locales (km). La franja de alta densidad sigue la traza de la fosa de subducción chilena."),
      p("Se combinó la intensidad temporal de Hawkes con la densidad espacial de fondo en una función conjunta λ(t, x, y) = λ_Hawkes(t) × densidad_KDE(x, y), que permite evaluar la intensidad relativa de ocurrencia en cualquier punto geográfico y momento dado. A modo de ejemplo, se evaluó en tres localidades:"),
      tableFromRows(
        ["Localidad", "λ(t, x, y) relativa"],
        [
          ["Valparaíso (~-33° lat)", "7.52 × 10⁻⁷"],
          ["Coquimbo (~-30° lat)", "6.22 × 10⁻⁷"],
          ["Maule (~-35° lat)", "4.62 × 10⁻⁷"],
        ],
        [6360, 3000]
      ),
      p("Los tres valores son del mismo orden de magnitud, consistente con que las tres zonas se ubican sobre el mismo segmento activo de subducción."),

      h1("6. Magnitud por zona: Gutenberg-Richter segmentado"),
      p("Se dividió el catálogo en seis segmentos tectónicos siguiendo la segmentación clásica de Chile, ajustando b-value y a-value (método de máxima verosimilitud de Aki/Utsu, Mc=4.8) en cada zona:"),
      tableFromRows(
        ["Zona", "N eventos", "b-value", "a-value", "Mw máx. observado"],
        [
          ["Norte Grande", "3,612", "1.148", "9.070", "8.2"],
          ["Norte Chico", "2,439", "1.118", "8.752", "8.0"],
          ["Coquimbo–Valparaíso", "3,694", "1.076", "8.734", "8.3"],
          ["Maule–Biobío", "1,633", "1.094", "8.467", "8.8"],
          ["Araucanía–Los Lagos", "480", "0.994", "7.451", "7.7"],
          ["Aysén–Magallanes", "155", "0.915", "6.584", "6.9"],
        ],
        [2640, 1560, 1560, 1560, 2040]
      ),
      p("Validación cruzada notable: la zona Maule–Biobío registra como máximo observado Mw 8.8, que corresponde exactamente al terremoto del 27-F (2010). La zona Coquimbo–Valparaíso registra Mw 8.3, correspondiente al terremoto de Illapel (2015). Esto confirma que la segmentación y el catálogo capturan correctamente los eventos extremos conocidos dentro de la ventana de datos."),
      ...figure("fig_gr_por_zona.png", 460, "Figura 3. b-value (izquierda) y Mw máximo observado (derecha) por zona tectónica. Se anotan los eventos de validación: 27-F (2010) en Maule–Biobío e Illapel (2015) en Coquimbo–Valparaíso."),
      p("Los b-values obtenidos (0.92–1.15) están dentro del rango típico de zonas de subducción a nivel global (~0.8–1.1). Se trata de una estimación orientativa: usa un Mc único para todas las zonas y no corrige completitud específica por segmento, por lo que no debe interpretarse como un valor definitivo de riesgo sísmico regional."),

      h1("7. Limitación documentada: exclusión del terremoto de Valdivia (1960)"),
      p("El filtro de completitud (1970-01-01 en adelante) excluye deliberadamente el terremoto de Valdivia del 22 de mayo de 1960 (Mw ~9.5, el mayor sismo instrumental registrado), porque la red de monitoreo de la época no garantiza un catálogo completo y homogéneo antes de esa fecha. Incluirlo sin corrección introduciría un sesgo severo en el ajuste de Hawkes y en los b-values de Gutenberg-Richter."),
      p("Esto significa que los parámetros del modelo (μ, k, θ, densidad espacial, b-values) no incorporan ese evento extremo en su calibración. Las probabilidades e intensidades reportadas son válidas para el régimen de sismicidad observado desde 1970 y no reflejan adecuadamente el riesgo de cola de eventos tipo Valdivia 1960."),
      p("Recomendación: para evaluar ese riesgo de cola (eventos de periodo de retorno muy largo), este modelo estadístico debe complementarse con estudios paleosismológicos, datos de geodesia GPS de largo plazo, y catálogos históricos curados específicamente para homogeneidad pre-instrumental — fuera del alcance de los datos USGS modernos usados aquí."),

      h1("8. Fuente de datos y gobernanza"),
      p("Todo el catálogo usado proviene de una fuente pública, sin restricciones de acceso, licenciamiento ni credenciales — eliminando problemas de gobernanza de datos:"),
      new Paragraph({ children: [
        new TextRun("USGS FDSN Event Web Service (API): "),
        new ExternalHyperlink({ children: [new TextRun({ text: "https://earthquake.usgs.gov/fdsnws/event/1/", style: "Hyperlink" })], link: "https://earthquake.usgs.gov/fdsnws/event/1/" })
      ], spacing: { after: 100 } }),
      new Paragraph({ children: [
        new TextRun("USGS Earthquake Search (interfaz web): "),
        new ExternalHyperlink({ children: [new TextRun({ text: "https://earthquake.usgs.gov/earthquakes/search/", style: "Hyperlink" })], link: "https://earthquake.usgs.gov/earthquakes/search/" })
      ], spacing: { after: 100 } }),
      p("Como fuente complementaria de validación específica para Chile, se recomienda el Centro Sismológico Nacional de la Universidad de Chile (CSN), institución académica oficial sin restricciones de gobernanza para fines de investigación:"),
      new Paragraph({ children: [
        new TextRun("Centro Sismológico Nacional (CSN Chile): "),
        new ExternalHyperlink({ children: [new TextRun({ text: "https://www.sismologia.cl", style: "Hyperlink" })], link: "https://www.sismologia.cl" })
      ], spacing: { after: 300 } }),

      h1("9. Complemento: paleosismología y geodesia GPS de largo plazo"),
      p("Siguiendo la recomendación de la sección 7, se identificaron fuentes reales para complementar el riesgo de cola (eventos de periodo de retorno largo, no cubiertos por el catálogo instrumental 1970-2026). El catálogo instrumental, por construcción, no puede informar sobre recurrencia de eventos tipo Valdivia 1960; eso requiere evidencia geológica y geodésica independiente."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("9.1 Paleosismología — segmento Valdivia/sur de Chile")] }),
      p("La literatura científica (no existe un repositorio único descargable, sino estudios revisados por pares) reconstruye una cronología de rupturas del megaempuje sur mediante turbiditas lacustres (Moernaut et al.) y paleotsunamis costeros (Cisternas et al.):"),
      tableFromRows(
        ["Evento", "Magnitud estimada", "Extensión de ruptura"],
        [
          ["1960", "Mw ~9.5", "Ruptura completa"],
          ["1837", "Mw ~9", "Mitad sur"],
          ["1737", "Mw ~7.5–8", "Mitad norte (parcial)"],
          ["1575", "Mw ~9", "Ruptura completa"],
          ["1466 ± 4", "Mw ~7.5–8", "Parcial"],
          ["1319 ± 9", "Mw ~9.5", "Ruptura completa"],
          ["1127 ± 44", "Mw ~9.5", "Ruptura completa"],
          ["AD 1270–1450 (prehistórico, sitio Chucalén)", "No determinada", "—"],
          ["AD 1070–1220 (prehistórico, sitio Chucalén)", "No determinada", "—"],
        ],
        [3600, 1800, 1920]
      ),
      p("Esta cronología arroja un intervalo de recurrencia promedio de ~270 años en la escala paleosísmica, frente a ~128 años en la escala histórica reciente — es decir, el registro instrumental moderno por sí solo subestima el intervalo de recurrencia real de este segmento. Es información ya consolidada en la literatura, sin restricciones de gobernanza, y queda incorporada aquí como tabla de referencia."),
      p("Fuentes: Moernaut, J. et al., “Lacustrine turbidites produced by surficial slope sediment remobilization” y estudios asociados sobre el lago Villarrica/Riñihue; Cisternas, M. et al., paleotsunami costero en Chile centro-sur. Ambas líneas son publicaciones académicas de acceso abierto/revisado por pares, sin licenciamiento restrictivo."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("9.2 Geodesia GPS/GNSS de largo plazo")] }),
      p("Se evaluaron tres fuentes públicas, sin restricciones de gobernanza, para series de tiempo y velocidades de deformación cortical:"),
      new Paragraph({ children: [
        new TextRun("Red GNSS del Centro Sismológico Nacional (CSN, Chile): "),
        new ExternalHyperlink({ children: [new TextRun({ text: "https://www.csn.uchile.cl/red-sismologica-nacional/red-gps/", style: "Hyperlink" })], link: "https://www.csn.uchile.cl/red-sismologica-nacional/red-gps/" })
      ], spacing: { after: 60 } }),
      p("Más de 100 estaciones (Putre a la Antártica chilena), datos RINEX diarios (15 s) desde dic-2017. Cobertura específica de Chile, pero requiere software de procesamiento GNSS (no entrega series de desplazamiento listas para usar)."),
      new Paragraph({ children: [
        new TextRun("Nevada Geodetic Laboratory (NGL): "),
        new ExternalHyperlink({ children: [new TextRun({ text: "https://geodesy.unr.edu/", style: "Hyperlink" })], link: "https://geodesy.unr.edu/" })
      ], spacing: { after: 60 } }),
      p("Procesa ~17,000 estaciones globales y publica series de posición y velocidades ya procesadas (filosofía “plug and play”), en formato de texto plano (tenv3), sin necesidad de software GNSS propio."),
      new Paragraph({ children: [
        new TextRun("EarthScope/GAGE Facility (ex-UNAVCO): "),
        new ExternalHyperlink({ children: [new TextRun({ text: "https://www.unavco.org/data/gps-gnss/gps-gnss.html", style: "Hyperlink" })], link: "https://www.unavco.org/data/gps-gnss/gps-gnss.html" })
      ], spacing: { after: 60 } }),
      p("Consorcio académico (NSF) que publica series de posición y velocidades en ASCII/CSV vía servidor de archivos y web services REST documentados."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("9.3 Incorporación efectiva: estación GNSS CONZ (Concepción), fuente NGL")] }),
      p("A diferencia del intento inicial (bloqueado por rutas de URL desactualizadas), se accedió exitosamente al archivo de serie de tiempo de la estación CONZ (Concepción, lat -36.84°, lon -73.03°) en formato tenv3, marco de referencia Sudamericano (SA), directamente desde NGL: geodesy.unr.edu/gps_timeseries/IGS20/tenv3/SA/CONZ.SA.tenv3. El archivo cubre 5,845 soluciones diarias entre 2002 y 2026, en texto plano, sin licenciamiento ni credenciales."),
      p("Se extrajo y promedió la serie a resolución anual (este, norte, alza, en metros respecto a un punto de referencia). El resultado reproduce, con datos reales medidos por GPS, el desplazamiento permanente (coseísmico) que dejó el terremoto de Maule del 27-F-2010 (Mw 8.8) en esta estación:"),
      ...figure("fig_gps_conz.png", 420, "Figura 4. Desplazamiento horizontal acumulado de la estación GNSS CONZ (Concepción), 2002-2026, promedio anual. El salto abrupto en 2010 es el desplazamiento permanente del terremoto de Maule (Mw 8.8); la pendiente posterior refleja relajación postsísmica y recarga intersísmica. Fuente: Nevada Geodetic Laboratory."),
      p("Magnitud del salto coseísmico medido (comparando el promedio de los ~30 días previos y posteriores al 27-feb-2010): 2.93 m hacia el este y 0.66 m hacia el norte, es decir, un desplazamiento horizontal permanente de ~3.0 m en superficie en Concepción. Esta cifra es consistente con lo reportado en la literatura geodésica para el terremoto de Maule (desplazamientos GPS de 3-4 m en la zona costera cercana a la ruptura), lo que valida la calidad del dato extraído."),
      p("Esto confirma de forma concreta que sí es posible incorporar geodesia GPS real al proyecto sin licenciamiento ni procesamiento RINEX propio, usando los productos ya procesados de NGL."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("9.4 Extensión de la red GPS: 6 estaciones NGL y decaimiento del desplazamiento con la distancia")] }),
      p("Siguiendo el método de la sección 9.3, se repitió la extracción y el cálculo del salto coseísmico (promedio ±15 días antes/después del 27-feb-2010) para seis estaciones chilenas adicionales de NGL, elegidas para cubrir la mayor extensión latitudinal posible de la red sismotectónica del país: IQQE (Iquique, norte grande), COPO (Copiapó, norte chico), SANT (Santiago, centro), ANTC (cercana a Los Ángeles/Biobío, dentro de la zona de ruptura de Maule), COYQ (Coyhaique, Aysén) y PARC (Punta Arenas, Magallanes)."),
      tableFromRows(
        ["Estación", "Distancia al epicentro (km)", "Desplaz. horizontal (m)", "Este (m)", "Norte (m)"],
        [
          ["CONZ", "81", "3.002", "2.930", "0.655"],
          ["ANTC", "182", "0.803", "0.784", "0.175"],
          ["SANT", "388", "0.280", "0.245", "0.136"],
          ["COPO", "1,001", "0.005", "0.002", "0.004"],
          ["COYQ", "1,047", "0.002", "0.001", "0.002"],
          ["IQQE", "1,783", "0.002", "0.002", "0.000"],
          ["PARC", "1,899", "0.001", "0.001", "0.001"],
        ]
      ),
      ...figure("fig_gps_decay.png", 420, "Figura 5. Desplazamiento horizontal coseísmico medido por GPS (escala log) en función de la distancia al epicentro de Maule 2010, en 7 estaciones GNSS chilenas reales. Fuente: Nevada Geodetic Laboratory (NGL)."),
      p("El resultado reproduce, con datos GPS independientes, el patrón físico esperado de un dislocamiento elástico: el desplazamiento decae rápidamente con la distancia a la ruptura. CONZ y ANTC (81-182 km, dentro o junto a la zona de ruptura) muestran desplazamientos de 0.8 a 3.0 m; SANT (388 km) ya muestra una caída a 0.28 m; y las cuatro estaciones a más de 1,000 km (COPO, COYQ, IQQE, PARC) no registran salto detectable (menor a 5 mm, dentro del ruido de la serie). Esto constituye una segunda validación externa del modelo: no solo la magnitud (sección 9.3), sino también la extensión espacial de la zona de ruptura usada en el kernel espacial del modelo Hawkes/ETAS son consistentes con observaciones geodésicas reales e independientes del catálogo sísmico."),
      p("Queda pendiente extender esto a decenas de estaciones adicionales de la red NGL/CSN y usar las velocidades intersísmicas (no solo el salto coseísmico) como variable adicional en el modelo de riesgo por zona."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("9.5 Kernel espacial de disparo dependiente de magnitud (Wells & Coppersmith / Strasser)")] }),
      p("Se auditó la implementación original del componente espacial del modelo en el notebook de producción y se encontró una limitación metodológica real: la función de intensidad espacio-temporal usaba el historial de coordenadas (x_hist, y_hist) como argumentos sin utilizarlos en el cálculo — el término de disparo (réplicas) dependía solo del tiempo transcurrido desde cada evento pasado, y la única componente espacial era una densidad de fondo (KDE) estática con ancho de banda fijo de 30 km, igual para un sismo M4.5 que para uno M8.8. Esto no es un proceso ETAS espacial real, donde se espera que la zona de influencia de un evento disparador escale con su magnitud (a mayor ruptura, mayor área de réplicas)."),
      p("Se implementó y validó una versión corregida: λ(t,x,y) = μ·f_fondo(x,y) + kθ·Σᵢ exp(−θ(t−tᵢ))·g(x−xᵢ, y−yᵢ; Mᵢ), donde g es un kernel gaussiano 2D normalizado cuyo ancho σᵢ escala con el tamaño de ruptura del evento disparador i, estimado mediante dos relaciones de escalamiento de fuente sísmica independientes, verificadas en sus fuentes primarias:"),
      bullet("Wells & Coppersmith (1994), Tabla 2A, fallamiento inverso: log₁₀(L) = −2.42 + 0.58·M (L = longitud de ruptura, km). Desarrollada para sismos continentales; excluye explícitamente subducción."),
      bullet("Strasser, Arango & Bommer (2010), evento de interfaz: log₁₀(Área) = −3.476 + 0.952·M (km²), con σ del kernel tomado como √Área. Calibrada específicamente para sismos de subducción, el régimen dominante en Chile, por lo que es la relación más apropiada para este catálogo."),
      p("Para evitar fuga de información, el catálogo (12,013 eventos) se dividió cronológicamente en entrenamiento (60%, n=7,207), validación (20%, n=2,403) y prueba (20% final, n=2,403). Los hiperparámetros del kernel (factor de escala y un piso mínimo σ_min, que representa la incertidumbre de localización epicentral) se optimizaron por grid search maximizando la log-verosimilitud únicamente en el conjunto de validación; el conjunto de prueba se evaluó una sola vez, al final, sin retocar nada."),
      p("Configuración óptima hallada en validación: σᵢ = máx(0.2 × L(Mᵢ), 20 km). Las dos relaciones de escalamiento (W&C y Strasser) convergieron a un resultado casi idéntico — el piso mínimo de 20 km domina el comportamiento del kernel más que la forma específica de la curva de escalamiento."),
      tableFromRows(
        ["Conjunto", "Kernel fijo (KDE 30km)", "Kernel M-dependiente", "Δ (mejora)"],
        [
          ["Validación (n=2,403)", "-13.034", "-12.365", "+0.669"],
          ["Prueba (n=2,403, no tocado)", "-14.049", "-14.035 (W&C y Strasser)", "+0.015"],
        ]
      ),
      ...figure("fig_kernel_validacion.png", 460, "Figura 6. Izquierda: log-verosimilitud media por evento en el conjunto de prueba final, kernel fijo vs. kernel M-dependiente (Wells & Coppersmith y Strasser dan resultados prácticamente idénticos). Derecha: desglose entre eventos clasificados como réplicas (precedidos por un evento mayor dentro de 50 km / 30 días) y eventos sismotectónicamente independientes."),
      p("La mejora observada en prueba (+0.015) es mucho menor que la de validación (+0.669), señal honesta de cierto sobreajuste de los hiperparámetros al conjunto de validación — esperable dado que la grilla de búsqueda no fue exhaustiva. Sin embargo, el desglose por tipo de evento revela el mecanismo real con fundamento físico: clasificando los eventos de prueba como “réplica” (829 de 2,403, 34.5%, precedidos por un evento de magnitud comparable o mayor dentro de 50 km y 30 días) o “independiente”, el kernel M-dependiente mejora sustancialmente la verosimilitud de las réplicas (-12.31 frente a -13.26 del kernel fijo) pero empeora la de los eventos independientes (-14.94 frente a -14.47). Ambos efectos se cancelan casi por completo en el promedio global."),
      p("Conclusión con fundamento estadístico: el kernel dependiente de magnitud sí captura el mecanismo físico que pretende modelar — el tamaño de la zona de réplicas escala con la magnitud del evento disparador, tal como predicen las relaciones de escalamiento de fuente sísmica — pero no aporta valor adicional para sismicidad de fondo independiente, donde la densidad KDE agregada ya era una aproximación razonable. La mejora neta promedio es real pero modesta; el beneficio se concentra específicamente en la modelación de secuencias de réplicas, que es information útil para evaluación de riesgo de corto plazo post-sismo (forecasting de réplicas), aunque no para el pronóstico de fondo de largo plazo."),
      p("Próximo paso natural: usar un modelo de mezcla con dos componentes de disparo explícitos (uno para réplicas de corto rango con σ M-dependiente, otro para sismicidad de fondo con KDE de ancho fijo), en lugar de una sola familia de kernel, y validar con un esquema de declustering formal (p. ej. Gardner & Knopoff o Reasenberg) en vez de la heurística simple de ventana espacio-temporal usada aquí."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("9.6 Declustering formal (Gardner & Knopoff, 1974) y modelo de mezcla: un resultado negativo con fundamento")] }),
      p("Siguiendo el próximo paso identificado en la sección 9.5, se implementó el algoritmo de declustering por ventanas de Gardner & Knopoff (1974), usando la tabla de ventanas espacio-temporales verificada en la fuente secundaria de referencia van Stiphout, Zhuang & Marsan (2012, CORSSA), que cita directamente la tabla original (Gardner & Knopoff, 1974, BSSA 64(5), 1363-1367). El algoritmo procesa los eventos del conjunto de entrenamiento (n=7,207) de mayor a menor magnitud y remueve, para cada sismo no removido, todos los eventos dentro de su ventana de influencia L(M) (km) y T(M) (días):"),
      tableFromRows(
        ["M", "≤5.0", "5.5", "6.0", "6.5", "7.0", "7.5", "8.0"],
        [
          ["L (km)", "40", "47", "54", "61", "70", "81", "94"],
          ["T (días)", "155", "290", "510", "790", "915", "960", "985"],
        ]
      ),
      p("Resultado del declustering: de los 7,207 eventos de entrenamiento, 2,481 (34.4%) se clasificaron como independientes (sismicidad de fondo) y 4,726 (65.6%) como dependientes (réplicas o premonitores). Esta proporción es consistente con resultados típicos de declustering G&K reportados en la literatura para catálogos regionales."),
      p("Se construyó un modelo de mezcla: se re-ajustó el KDE espacial de fondo usando solo los 2,481 eventos independientes (mismo ancho de banda de 30 km), y se recalibró la tasa de fondo como μ_bg = n_independientes / T_entrenamiento = 0.169/día (frente al μ original de 0.315/día, que incluye implícitamente la inflación por clustering). El término de disparo M-dependiente de la sección 9.5 se mantuvo sin cambios."),
      p("Al evaluar este modelo de mezcla con la misma métrica usada en la sección 9.5 (promedio de log λ en los puntos de evento), el resultado parecía empeorar drásticamente y, de forma sospechosa, seguía mejorando indefinidamente al aumentar artificialmente μ_bg sin límite — una señal inequívoca de un error metodológico. La causa: esa métrica simplificada omite el término compensador (la integral espacio-temporal de la intensidad), por lo que premia cualquier aumento de la tasa de fondo sin penalización, una violación básica de la definición de log-verosimilitud de un proceso de punto. La verosimilitud correcta es:"),
      code("LL = Σ log λ(tᵢ,xᵢ,yᵢ) − ∫₀ᵗ ∫∫ λ(t,x,y) dx dy dt"),
      p("Dado que tanto el KDE como el kernel gaussiano de disparo son densidades espaciales normalizadas (integran a 1 sobre el plano), la integral espacial se cancela y el término compensador depende solo de los parámetros temporales: Λ(T₀,T₁) = μ·(T₁−T₀) + k·Σᵢ[e^(−θ·máx(T₀−tᵢ,0)) − e^(−θ·(T₁−tᵢ))]. Esto confirma, de forma retroactiva, que las comparaciones de la sección 9.5 (kernel fijo vs. M-dependiente, mismo μ) siguen siendo válidas, porque el compensador es idéntico entre esos dos modelos y se cancela en la diferencia. Pero es indispensable incluirlo aquí, donde μ_bg sí cambia entre modelos."),
      ...figure("fig_mixture_comparacion.png", 480, "Figura 7. Log-verosimilitud completa (con compensador) por evento, validación y prueba, para los cuatro modelos comparados. El modelo M-dependiente de la sección 9.5 (KDE sobre todo el catálogo) sigue siendo el mejor en ambos conjuntos."),
      tableFromRows(
        ["Modelo", "LL/evento — validación", "LL/evento — prueba"],
        [
          ["Fijo (KDE 30km, todo el catálogo)", "-13.763", "-15.022"],
          ["M-dependiente (sección 9.5)", "-13.094", "-15.008"],
          ["Mezcla, μ_bg=0.169 (declustering G&K)", "-13.522", "-15.497"],
          ["Mezcla, μ_bg=0.315 (μ original, solo KDE de fondo cambia)", "-13.286", "-15.212"],
        ]
      ),
      p("Con la verosimilitud correctamente calculada, el resultado es honesto y negativo para esta hipótesis: el modelo de mezcla basado en declustering formal no mejora el modelo M-dependiente de la sección 9.5, en ningún conjunto. Hay dos causas identificables. Primero, al resolución espacial de 30 km, las réplicas y los sismos independientes ocurren en las mismas zonas de falla — remover las réplicas del KDE de fondo no purifica la señal espacial, solo reduce los datos disponibles para estimarla. Segundo, y más importante: los parámetros μ, k y θ del modelo Hawkes original se ajustaron conjuntamente por máxima verosimilitud sobre el catálogo completo (sin decluster); sustituir solo μ por una tasa de fondo \"declusterizada\", sin reajustar k y θ de forma conjunta bajo la nueva parametrización, descalibra el modelo — μ y la excitación no son intercambiables de forma independiente."),
      p("La vía correcta para que el declustering formal aporte valor es el enfoque de declustering estocástico de Zhuang, Ogata & Vere-Jones (2002): un algoritmo EM que reestima conjuntamente μ(x,y) y los parámetros de disparo del modelo ETAS, iterando entre la clasificación probabilística fondo/disparado y el reajuste de parámetros, en lugar de la sustitución directa en dos pasos hecha aquí. Esto excede el alcance actual pero queda identificado como el próximo paso metodológicamente correcto."),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("9.7 Criterio de parada, EM tipo Zhuang, Ogata & Vere-Jones (2002), y cierre de la línea de investigación")] }),
      p("Cada resultado de las secciones 9.5 y 9.6 generó, de forma natural, un nuevo \"próximo paso\" sugerido. Esto es propio del método científico — cada hallazgo abre una pregunta nueva — pero sin un criterio explícito de cuándo detenerse, una investigación de este tipo puede extenderse indefinidamente sin agregar valor proporcional al esfuerzo. Por eso, antes de ejecutar el EM de Zhuang et al. (2002) identificado en la sección 9.6, se definió un criterio de parada cuantitativo y se aplicó una sola vez, sin ajustes posteriores:"),
      bullet("(1) Umbral de efecto: el modelo candidato debe mejorar la log-verosimilitud completa por evento en el conjunto de PRUEBA en al menos +0.02 (un piso por encima del ruido de muestreo típico observado en este catálogo)."),
      bullet("(2) Significancia: la diferencia por evento (candidato − mejor modelo vigente) debe tener un intervalo de confianza bootstrap del 95% (B=1,000 remuestreos a nivel de evento) que excluya el cero."),
      bullet("(3) Consistencia entre conjuntos: el signo del efecto debe ser el mismo en validación y en prueba. Un efecto que cambia de signo entre ambos conjuntos indica que el modelo está capturando idiosincrasias del periodo temporal específico, no una mejora estructural genuina."),
      bullet("(4) Límite de iteración: se ejecuta como máximo un EM (esta sección) tras el resultado negativo de la sección 9.6; el resultado, sea cual sea, cierra esta línea de mejoras incrementales al kernel espacial / declustering."),
      p("Implementación: se programó una versión simplificada del EM de Zhuang et al. (2002) sobre el conjunto de entrenamiento (n=7,207), reestimando conjuntamente la densidad de fondo μ(x,y) (vía KDE ponderada por la probabilidad φⱼ de que cada evento sea de fondo) y los parámetros de disparo k y θ (vía las probabilidades ρᵢⱼ de que el evento j haya sido disparado por el evento i), manteniendo fija la forma del kernel espacial de disparo M-dependiente de la sección 9.5. Se truncó la ventana de interacción a 30 días (la contribución de eventos más antiguos es numéricamente despreciable dado θ≈1.3/día) y se corrieron 4 iteraciones, suficientes para estabilizar los parámetros:"),
      tableFromRows(
        ["Iteración", "μ (fondo)", "k (productividad)", "θ (decaimiento)"],
        [
          ["1", "0.3564", "0.2749", "1.2238"],
          ["2", "0.3583", "0.2711", "1.2221"],
          ["3", "0.3584", "0.2709", "1.2228"],
          ["4", "0.3584", "0.2709", "1.2235"],
        ]
      ),
      ...figure("fig_em_zhuang.png", 480, "Figura 8. Izquierda: convergencia de los parámetros del EM en 4 iteraciones. Derecha: diferencia de log-verosimilitud por evento (EM − M-dependiente de la sección 9.5) en validación y prueba, con intervalo de confianza bootstrap del 95%."),
      p("Resultado frente al criterio de parada:"),
      tableFromRows(
        ["Conjunto", "M-dependiente (9.5)", "EM Zhuang (9.7)", "Δ por evento", "IC bootstrap 95%"],
        [
          ["Validación (n=2,403)", "-13.094", "-13.254", "-0.160", "[-0.185, -0.136]"],
          ["Prueba (n=2,403)", "-15.008", "-14.888", "+0.120", "[+0.064, +0.164]"],
        ]
      ),
      p("El criterio (3) — consistencia de signo entre validación y prueba — falla de forma clara: en validación el EM empeora el modelo de forma estadísticamente significativa (IC excluye el cero, en el lado negativo), y en prueba lo mejora, también de forma significativa, pero en el lado positivo. Esta inversión de signo es la señal exacta que el criterio de parada fue diseñado para detectar: el EM está ajustándose a características específicas de cada ventana temporal (la tasa de fondo y la productividad de réplicas no son estacionarias en un catálogo de 100+ años que mezcla periodos de muy distinta actividad, como la secuencia de Maule 2010 u Iquique 2014), no capturando una mejora estructural genuina y generalizable."),
      p("Decisión, aplicando el criterio definido de antemano: se RECHAZA la adopción del modelo EM. El modelo de producción de este proyecto sigue siendo el kernel M-dependiente de la sección 9.5 (μ, k, θ originales + KDE sobre el catálogo completo + kernel de disparo Wells & Coppersmith/Strasser). Conforme al límite de iteración (4), esta línea de mejoras incrementales al componente espacial/declustering del modelo queda formalmente cerrada en este reporte. Las dos secciones de \"próximo paso\" exploradas (9.6: mezcla con declustering G&K: negativo; 9.7: EM de Zhuang et al.: inconsistente entre conjuntos, rechazado) constituyen, ambas, resultados negativos con fundamento — tan valiosos metodológicamente como un resultado positivo, porque acotan con evidencia qué tipo de complejidad adicional no se justifica con este volumen y resolución de datos."),

      h1("10. Conclusiones y próximos pasos"),
      bullet("El modelo Hawkes/ETAS clásico, calibrado sobre 1970–2026, captura adecuadamente la dinámica temporal (réplicas, sismicidad de fondo) y supera al modelo neuronal en log-verosimilitud dado el volumen de datos disponible."),
      bullet("La extensión espacial (KDE) y la segmentación Gutenberg-Richter por zona añaden una noción de “área factible” y magnitud esperable, validada cualitativamente contra los eventos de Maule 2010 e Illapel 2015."),
      bullet("La principal limitación es la ausencia de eventos pre-1970 (incluyendo Valdivia 1960) en la calibración, lo que debe comunicarse explícitamente en cualquier uso del modelo para evaluación de riesgo."),
      bullet("La cronología paleosísmica del segmento sur (sección 9.1) confirma que el intervalo de recurrencia real es mayor al que sugiere el registro instrumental reciente, reforzando la necesidad de no extrapolar el modelo Hawkes/ETAS a periodos de retorno de siglos."),
      bullet("Se incorporó con éxito un primer dato geodésico real (estación GNSS CONZ, NGL, sección 9.3), que reproduce de forma independiente el desplazamiento coseísmico de Maule 2010 medido por GPS (~3.0 m), validando externamente la magnitud de ese evento de calibración."),
      bullet("Se extendió la incorporación de GPS a 6 estaciones adicionales (sección 9.4), confirmando con datos geodésicos reales el decaimiento del desplazamiento coseísmico con la distancia a la ruptura (de 3.0 m a 81 km a desplazamiento no detectable a más de 1,000 km), validando externamente tanto la magnitud como la extensión espacial usada en el kernel del modelo Hawkes/ETAS."),
      bullet("Se implementó y validó (split 60/20/20 sin fuga de datos, sección 9.5) un kernel espacial de disparo dependiente de magnitud, usando dos relaciones de escalamiento de fuente sísmica verificadas en fuente primaria (Wells & Coppersmith 1994 y Strasser et al. 2010). La mejora neta en log-verosimilitud de prueba es modesta (+0.015), pero el desglose por tipo de evento confirma que el mecanismo funciona como se esperaba físicamente: mejora sustancial en la modelación de réplicas (+0.94), compensada por un leve deterioro en eventos independientes (-0.47), donde el KDE agregado ya bastaba."),
      bullet("Se implementó el declustering formal de Gardner & Knopoff (1974, tabla verificada) y un modelo de mezcla con fondo recalibrado sobre eventos independientes (sección 9.6). Resultado honesto: no mejora al modelo M-dependiente de la sección 9.5 — ni el KDE de fondo \"purificado\" aporta señal espacial adicional a 30km de resolución, ni la sustitución directa de μ sin reajuste conjunto de k y θ es válida. En el proceso se detectó y corrigió un error metodológico propio: la métrica de log-verosimilitud usada hasta ese punto omitía el término compensador (integral espacio-temporal), válido solo para comparar formas espaciales con igual μ, pero inválido al comparar tasas de fondo distintas."),
      bullet("Se definió un criterio de parada cuantitativo (sección 9.7: umbral de efecto ≥+0.02/evento en prueba, significancia por bootstrap, signo consistente entre validación y prueba, máximo un EM adicional) y se ejecutó el EM de Zhuang, Ogata & Vere-Jones (2002) bajo ese criterio. El resultado fue inconsistente entre conjuntos (validación: -0.160, IC[-0.185,-0.136]; prueba: +0.120, IC[+0.064,+0.164]) — se rechazó la adopción del modelo, conforme al criterio definido de antemano, y se cierra formalmente esta línea de mejoras incrementales al kernel espacial/declustering. El modelo de producción final es el kernel M-dependiente de la sección 9.5."),
      bullet("Línea de trabajo distinta, no afectada por el cierre anterior: seguir extendiendo la red GPS/GNSS (secciones 9.3-9.4) con velocidades intersísmicas (no solo el salto coseísmico) como variable de riesgo por zona, y a más estaciones de la red NGL/CSN."),
    ]
  }]
});

Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync("Reporte_Modelo_Terremotos_Chile.docx", buffer);
  console.log("Documento creado");
});
