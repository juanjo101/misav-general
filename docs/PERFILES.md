# Revisión normativa por expediente

## Propósito

El catálogo **1.0.0** organiza controles de trabajo y referencias para revisión humana. Algunos controles son precauciones internas de MISAV. Su inclusión no establece por sí sola una obligación jurídica, una certificación ni vigencia actual. Los estados técnicos expresan lo que documenta el expediente. No prueban el contenido de los archivos, la autoridad de quien los aportó ni la efectividad de las medidas.

MISAV conserva su marco **1.1 de trabajo**, etapas E1–E8, controles C01–C10 y G1–G5. El catálogo es aditivo. No permite restar controles ni editar el núcleo desde la configuración. El recorrido tradicional sigue siendo el predeterminado, también para creación desde cero con requisitos, arquitectura y diseño aprobados antes de implementar. En un proyecto existente el [piloto delegado](PILOTO_DELEGADO.md) admite una autorización inicial acotada para pruebas locales R1/R2. Una aprobación de producción o de una EIED debe venir de la autoridad que corresponda.

## Preparar y fijar el contexto

Copie [el ejemplo sintético](../ejemplos/contexto-normativo.json) fuera del proyecto y ajuste sus campos con el responsable. No incluya nombres, documentos personales, datos de producción ni secretos.

| Campo | Valores |
|---|---|
| jurisdicciones | Lista de códigos de dos letras. DO para República Dominicana y EU para Unión Europea. Se admite UK como alias de GB. |
| sector | personal, academico, privado, gobierno o desconocido |
| uso_ia | ninguno, coding-only, producto, decisiones_derechos o desconocido |
| datos | sinteticos, publicos, internos, personales, sensibles o desconocido |
| impacto_ia | sin_ia, no_alto, alto o desconocido. Lo determina una revisión competente. |
| incidencia_publica | si, no o desconocido, según la incidencia en funciones o actos públicos |
| adicionales | Lista opcional de perfiles que se suman a los automáticos |
| conflictos | Lista opcional de incompatibilidades detectadas para revisión |

Indique el riesgo técnico R1, R2 o R3 por separado. Por ejemplo, R1 con datos sintéticos puede evaluar una aplicación de alto impacto con obligaciones aún pendientes. El uso de IA para escribir código merece revisión de alcance en el sector público. La categoría de desarrollo no dispensa automáticamente de la revisión ni convierte todo proyecto en alto impacto.

La vista previa local solo lee el contexto y el catálogo. El SHA-256 que muestra corresponde a la serialización del perfil resuelto en UTF-8, con claves ordenadas, sangría de dos espacios y salto LF final. La CLI no descarga normas. La huella del catálogo completo se comprueba con la misma serialización. Una corrección de las reglas o sus fuentes requiere revisar el catálogo y publicar una edición identificada del kit. Conserve la edición que originó el expediente para poder reproducirlo.

```text
python tools/flujo.py perfil-prever --perfil contexto.json --riesgo R2
python tools/flujo.py iniciar --proyecto copia --cambio CH-N --titulo "Revisión acotada" --modo simulado --riesgo R2 --confirmar-aislado --perfil contexto.json
```

Esta segunda línea es un ensayo de flujo tradicional. En el registro manual, `python tools/misav.py crear` acepta el mismo argumento `--perfil`. R3 exige gestión independiente y queda fuera de los flujos coordinados R1/R2. Para el delegado use el objeto JSON en `contexto_normativo` de la raíz del plan antes de `piloto-proponer`. La propuesta y la decisión incluyen el perfil y su huella.

Al crear el cambio, la CLI conserva `perfil.json`, su versión y su SHA-256 en el control y los metadatos. Las actas internas referencian esa instantánea. Si se omite el contexto, el núcleo se conserva y la aplicabilidad queda por determinar. Un expediente anterior sin perfil se conserva sin atribuirle ninguna revisión. Si cambia el alcance o el catálogo, prepare un nuevo expediente con la base y el contexto revisados. No modifique un perfil ya registrado.

## Cómo se combinan los perfiles

| Con DO en el contexto | Adiciones automáticas |
|---|---|
| Personal o académico | DO-PERSONAL, con revisión de límites de uso y datos |
| Privado | DO-PRIVATE, con revisión de tratamiento y proveedores |
| Gobierno o incidencia pública confirmada | DO-GOV, con diseño, seguridad, riesgos, IA y transición |
| DO-GOV y alto impacto o decisiones que afectan derechos | DO-GOV-IA-HIGH y todos los controles de DO-GOV |

La inclusión preventiva del perfil reforzado para decisiones que afectan derechos es una regla de este kit. No determina la clasificación legal. Un perfil reforzado indicado manualmente también incorpora DO-GOV. Las coincidencias de ID se cuentan una vez. Los perfiles adicionales nunca sustituyen a los aplicables. Las jurisdicciones sin perfil operativo requieren revisión aparte, aunque exista una referencia internacional informativa. La ausencia de contexto o de revisión, las incompatibilidades y las fuentes insuficientes bloquean la evaluación para una liberación real.

## Revisar la evidencia

```text
python tools/flujo.py perfil-evaluar --proyecto copia --cambio CH-N
python tools/flujo.py perfil-evaluar --proyecto copia --cambio CH-N --archivo revision-01.json
python tools/flujo.py perfil-informe --proyecto copia --cambio CH-N
python tools/flujo.py perfil-g4 --proyecto copia --cambio CH-N
```

Sin archivo, evaluar solo consulta. Con un nombre JSON simple, deja una plantilla nueva en `.misav/expedientes/CH-N/artefactos/`. El informe se puede obtener sin revisión para ver los pendientes. El HTML y el PDF opcional son internos, usan la configuración local de identidad y conservan el pie de marco. Cada emisión crea una carpeta distinta con JSON e integridad. Los agregados saneados no incorporan perfil, jurisdicciones, marcas de organización, constancias, roles ni rutas de este proceso.

1. Conserve intacto `ambito`. Identifica expediente, revisión Git, modo, versión y huella. Revise las fuentes oficiales y su edición. Documente `revisor`, `fecha` y `vence` con fechas AAAA-MM-DD. Para cada fuente complete responsable, fecha y vencimiento de la revisión. Estas fechas expresan un plazo interno de revisión, no la caducidad de una ley.
2. Para cada control evalúe la condición de aplicación, la obligación propuesta, el responsable y la evidencia prevista. Registre `pendiente`, `desconocido`, `fallido`, `no_aplica_justificado` con responsable y motivo o `satisfecho_tecnicamente` con referencia y evidencia verificable. Si se ignora la aplicabilidad, consérvela desconocida. La mera existencia de una plantilla o una prueba verde no satisface una obligación normativa.
3. Puede vincular una EV del mismo expediente con tipo `perfil-ID`, estado cumple, misma revisión y SHA-256 comprobado. Para no interferir en un flujo coordinado, use anexos separados. En la carpeta artefactos prepare `AN-ID.json` de hasta 64 KiB, con `ambito` copiado de la plantilla, `control` igual al ID, `estado` igual a cumple solo si está justificado, `responsable`, `referencia` y `constancia` revisada y saneada. En la entrada del control ponga el mismo responsable y referencia, `ev` igual a AN-ID y `sha256` del archivo exacto. Calcule la huella sobre los bytes del archivo final. Por ejemplo, en PowerShell use `Get-FileHash -Algorithm SHA256 AN-EIED.json` y copie la huella en minúsculas. En Linux use `sha256sum AN-EIED.json` y en macOS `shasum -a 256 AN-EIED.json`.
4. Para alto impacto, REGISTRO, EIED y DIGEIG exigen anexos propios y responsable real. No admiten exclusión ni simulación. La constancia de DIGEIG y el control correspondiente deben incluir `autoridad` igual a DIGEIG, `decision` igual a aprobado, `eied_sha256` de la evaluación específica, `fecha` y `vence` de su verificación vigente. Conserve el original oficial bajo custodia independiente. Solo registre esa declaración después de contrastar la decisión externa, la versión, las condiciones y la autoridad. La CLI no autentica ni emite esa aprobación.
5. Solo después de una revisión humana específica registre la plantilla completada. Una simulación de prueba se identifica como tal. La decisión del piloto no sustituye este paso externo.

```text
python tools/flujo.py perfil-registrar --proyecto copia --cambio CH-N --archivo revision-01.json --confirmar-humano
python tools/flujo.py perfil-g4 --proyecto copia --cambio CH-N
python tools/flujo.py perfil-informe --proyecto copia --cambio CH-N
```

La revisión, sus anexos en base64 y el resultado quedan localmente en un registro numerado con huella. Una nueva revisión usa otro archivo. El evaluador verifica de nuevo el ámbito, la fecha, las fuentes y los archivos de evidencia. El cambio de revisión Git deja la anterior como antecedente y exige revisión actual. Un cambio de archivos, versiones o huellas puede invalidar la evidencia o impedir la lectura. Conserve siempre los originales. Las huellas no protegen de alguien que pueda sustituir todos los registros.

`perfil-g4` devuelve código 1 ante bloqueo. Un diagnóstico sin pendientes solo deriva la decisión a revisión humana externa. **La herramienta nunca autoriza producción.** El G4 del flujo normal continúa siendo solo local o simulado. No se introducen trámites de producción en el piloto técnico ni se activa investigación.

## Alcance de las referencias

Los controles del catálogo son propuestas de documentación. Antes de decidir hay que comprobar las fuentes, actualizaciones, excepciones, entidad y hechos aplicables. Para RD, el [Decreto 787-26](https://ogtic.gob.do/wp-content/uploads/2026/11/Decreto-No-787-26-que-aprueba-Codigo-de-Etica-de-la-IA_compressed.pdf) exige revisar la incidencia de las herramientas en funciones o actos públicos según sus arts. 2 y 3. El art. 7 identifica la aprobación por DIGEIG para EIED de alto impacto. El art. 11 orienta el registro, responsables, supervisión, transparencia, revisión humana, corrección e incidentes. El art. 14 establece la adecuación en 180 días calendario desde la publicación. La fecha de firma del 2 de noviembre de 2026 no basta para computarlo. Verifique la Gaceta y los plazos particulares de DIGEIG para sistemas existentes. El kit no calcula ese vencimiento.

Para el Reglamento europeo revise el [ámbito del art. 2](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2) y las [fases del art. 113](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113) en el texto aplicable. Considere rol, puesta en el mercado, ubicación del operador y uso de resultados en la Unión. Hay hitos escalonados desde 2025, aplicación general en 2026 y fechas diferenciadas para alto riesgo. Antes de aplicar una fecha contraste las modificaciones vigentes y el [calendario de la Comisión](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai). No se impone una obligación europea global.

| Fuente oficial y edición | Jurisdicción y tipo | Uso para revisión |
|---|---|---|
| [787-26 · 02/11/2026](https://ogtic.gob.do/wp-content/uploads/2026/11/Decreto-No-787-26-que-aprueba-Codigo-de-Etica-de-la-IA_compressed.pdf) | DO · decreto | Sector público e incidencia sobre funciones públicas o actos administrativos, arts. 2 y 3. |
| [NORTIC A6:2016](https://ogtic.gob.do/wp-content/uploads/2026/06/NORTIC-A6-2016-1.pdf) | DO · norma | Desarrollo de software público. §2.02.4 y capítulos III a V. |
| [NORTIC A7:2025](https://ogtic.gob.do/herramientas/nortic-a7-2025/) | DO · norma | Gobernanza de seguridad de información y SASI. |
| [NORTIC A8:2025](https://ogtic.gob.do/herramientas/nortic-a8-2025/) | DO · norma | Controles de ciberseguridad y respuesta a incidentes. |
| [NORTIC A9:2025](https://ogtic.gob.do/herramientas/nortic-a9-2025/) | DO · norma | Riesgos tecnológicos en instituciones públicas. |
| [172-13 · 2013](https://presidencia.gob.do/sites/default/files/statics/transparencia/marco-legal/leyes/Ley-172-13.pdf) | DO · ley | Protección de datos personales. Verificar alcance, tratamiento y excepciones. |
| [NIST AI RMF 1.0 · 2023](https://www.nist.gov/itl/ai-risk-management-framework) | US · guía | Gestión voluntaria de riesgos de IA. |
| [NIST SP 800-218 v1.1 · 2022](https://csrc.nist.gov/pubs/sp/800/218/final) | US · guía | Desarrollo seguro voluntario, salvo incorporación contractual o normativa. |
| [UE 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) | EU · reglamento | Revisar rol, territorio, destino de resultados y excepciones del art. 2. Aplicación por fases según art. 113 y modificaciones. |
| [AI Playbook · 2025](https://www.gov.uk/government/publications/ai-playbook-for-the-uk-government/artificial-intelligence-playbook-for-the-uk-government-html) | GB · guía | Uso gubernamental de IA en Reino Unido. |
| [AIA · página federal canadiense, 2026-09-15](https://www.canada.ca/en/government/system/digital-government/digital-government-innovations/responsible-use-ai/automated-decision-making/algorithmic-impact-assessment.html) | CA · guía | Evaluación en el ámbito de decisiones administrativas federales sujetas a la directiva canadiense. |
| [DS 115-2025-PCM](https://www.gob.pe/institucion/pcm/normas-legales/7133522-115-2025-pcm) | PE · decreto | Reglamento de la Ley 31814. Evaluar el uso y alcance en Perú. |
| [CONPES 4144 · 2025](https://normograma.mintic.gov.co/mintic/compilacion/docs/CONPES_DNP_4144_2025.htm) | CO · estrategia | Política nacional colombiana de IA. |
| [Estrategia IA 2024–2030](https://www.gub.uy/agencia-gobierno-electronico-sociedad-informacion-conocimiento/comunicacion/publicaciones/estrategia-nacional-inteligencia-artificial-2024-2030) | UY · estrategia | Lineamientos nacionales de Uruguay. |
| [ISO/IEC 42001:2023](https://www.iso.org/standard/42001) | INT · norma | Sistema de gestión de IA. Referencia informativa sin certificación. |
| [ISO/IEC 23894:2023](https://www.iso.org/standard/77304.html) | INT · guía | Gestión de riesgos de IA. Referencia informativa. |

El [catálogo legible por máquina](../perfiles/catalogo-1.0.0.json) conserva la edición y el origen de cada regla. Las referencias internacionales son informativas y no sustituyen la interpretación de la entidad competente. ISO se cita como orientación sin afirmar certificación ni reproducir normas.
