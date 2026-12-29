TITLE: Instrumentos de evaluación del MISAV 1.1
SUB: Protocolo operativo de pilotaje y retroalimentación
AUTHOR: Juan José Díaz Nerio
STATUS: Versión 0.2 candidata para revisión experta y prepiloto. No iniciar recolección para investigación sin autorizaciones y consentimiento aplicables.

# Plan operativo
La unidad de comparación es un par de tareas diferentes pero equiparables. A = flujo habitual con IA; B = MISAV 1.1 con IA. Ambas condiciones comparten límites de seguridad, requisitos y recursos. La rúbrica de calificaciones de las asignaturas no forma parte de este estudio.

TABLE: Volumen de trabajo previsto
Fase / contexto|Pares|Ejecuciones|8 verificaciones por ejecución
Prepiloto (fuera de análisis)|3|6|48
IA|6|12|96
Ingeniería de Software II|6|12|96
Diseño y Programación de Páginas Web|6|12|96
Equipo profesional|6|12|96
Núcleo analítico|24|48|384
Replicación externa opcional|4|8|64
Núcleo ampliado|28|56|448
ENDTABLE
El total con prepiloto será 54 ejecuciones y 432 verificaciones, o 62 y 496 con una organización externa. Los cinco especialistas revisan los instrumentos aparte. Se invitarán 18 equipos académicos de 3–4 integrantes; se contabilizan personas únicas. Cada integrante puede declinar el uso de sus datos sin penalidad.

TABLE: Calendario sugerido, sujeto a aprobación
Semana|Actividad|Producto
1|Permisos, selección de tareas, revisión de 5 expertos|Protocolo y comentarios
2|3 pares formativos, ajuste de instrumentos|Versión congelada y límites por par
3–4|48 ejecuciones principales, condiciones equilibradas|48 F1, 48 F2 y expedientes; F0 antes, F4 después
5|Revisión independiente de 384 criterios; entrevistas|Matriz de resultados y transcripciones saneadas
6|Análisis, lecciones y revisión del manuscrito|Resultados reales, limitaciones, decisiones
Adicional|Piloto externo (si acepta)|8 ejecuciones, análisis separado
ENDTABLE

Antes de captar datos: completar control de activación, designar custodio independiente, coordinador, revisores y expertos; acordar versión, retención, retiro y canal privado. Seis repositorios sintéticos (2 nuevos, 4 existentes) se prueban previamente, fuera del análisis. Descarga local, entrega voluntaria; sin telemetría.

PAGE
# F0. Encuesta inicial individual
Aplicar después del consentimiento, ANTES de formación MISAV, asignación A/B y primera ejecución. Una por persona única. Duración estimada 5–8 minutos, por comprobar. No solicitar datos identificables. Toda respuesta sustantiva es voluntaria; N/A y sin respuesta se registran por separado.
TABLE: A. Datos de contexto no identificables
Campo|Respuesta
Código personal asignado / equipo cuando aplique|_________________________
Contexto|IA / Ingeniería de Software II / Web / Profesional / Otro autorizado
Años programando|<1 / 1–2 / 3–5 / 6–10 / >10 / Sin respuesta
Frecuencia IA para programar|Nunca / ocasional / semanal / varias veces por semana / diario / sin respuesta
Familiaridad (1 baja–5 alta)|IA ___; Git ___; pruebas ___; documentación ___; N/A / sin respuesta
Uso de varios modelos en un mismo proyecto|Nunca / ocasional / frecuente / N/A / sin respuesta
¿Leíste o utilizaste MISAV antes?|Sí / no / no sé / sin respuesta
Esfuerzo documental habitual (1 bajo–5 alto)|___ / N/A / sin respuesta
Estimación minutos de evidencia por cambio|<15 / 15–30 / 31–60 / >60 / no sé / sin respuesta
ENDTABLE
## B. Prácticas habituales
Piensa en intervenciones de software asistidas por IA de las últimas cuatro semanas. 1 nunca; 2 rara vez; 3 a veces; 4 frecuentemente; 5 siempre; N/A no aplica; SR sin respuesta.
TABLE: Frecuencia
Ítem|1–5 / N/A / SR
B01 Defino objetivo y criterios de aceptación antes de delegar.|_____
B02 Explicito al agente qué puede modificar y qué está prohibido.|_____
B03 Documento arquitectura, dependencias y decisiones relevantes.|_____
B04 Mantengo reglas persistentes del agente y registro de continuidad.|_____
B05 Uso ramas, respaldos y ambientes de prueba separados de producción.|_____
B06 Reviso cambios de código y dependencias antes de aprobar.|_____
B07 Ejecuto pruebas positivas, negativas y de regresión.|_____
B08 Registro las pruebas fallidas o no ejecutadas, sin declararlas aprobadas.|_____
B09 Conservo evidencias ligadas a versiones.|_____
B10 Reviso seguridad, privacidad y exposición de archivos antes de liberar.|_____
B11 Exijo autorización humana antes de producción y cambios críticos.|_____
B12 Documento incidencias y aprendizajes tras un cambio.|_____
ENDTABLE
PAGE
# F0 (continuación). Percepción inicial
Código personal asignado: ____________________. Para tu flujo habitual anterior al estudio: 1 totalmente en desacuerdo, 2 en desacuerdo, 3 neutral, 4 de acuerdo, 5 totalmente de acuerdo; N/A; SR sin respuesta.
TABLE: C. Percepción inicial comparable
Ítem|1–5 / N/A / SR
P01 Entiendo lo que debo resolver.|_____
P02 Comprendo qué se permite modificar.|_____
P03 Puedo controlar las acciones de la IA.|_____
P04 Puedo reconstruir el estado del trabajo.|_____
P05 Puedo revisar los resultados con evidencia.|_____
P06 Considero fácil generar y organizar evidencias.|_____
P07 El tiempo dedicado a documentación es razonable.|_____
P08 El proceso facilita encontrar errores.|_____
P09 Puedo continuar sin depender del chat original.|_____
P10 Confío en el resultado porque puedo comprobarlo.|_____
P11 Utilizaría mi proceso habitual de nuevo.|_____
ENDTABLE
## D. Preguntas abiertas opcionales
¿Cuál es tu principal dificultad actual al trabajar con IA en proyectos de software?
_________________________________________________________________________________
¿Cómo preservas la continuidad cuando cambias de modelo o retomas un proyecto?
_________________________________________________________________________________
¿Qué tareas te consumen más tiempo al generar documentación y evidencias?
_________________________________________________________________________________
Nota. No incluir nombres, correos, matrícula, institución, proyectos ni secretos. El custodio sanea el texto libre. Los ítems C son análogos a F4; F0–F4 es un contraste descriptivo de percepción, no una escala validada ni el indicador comparativo primario. Registrar exposición previa y desviaciones de momento sin excluir automáticamente.

PAGE
# F1. Ficha de evaluación por ejecución
Responsable: equipo participante, al inicio y al finalizar. Una ficha por ejecución, aunque se interrumpa. Registrar tiempos reales; no inferirlos retrospectivamente a partir de conversaciones.
TABLE: Identificación y ejecución
Campo|Registro
Código de equipo / par / ejecución|______________________________________
Contexto / riesgo / variante|______________________________________
Condición / orden / versión del marco|______________________________________
Revisión inicial / final (commit o hash)|______________________________________
Modelo, versión, herramienta y presupuesto|______________________________________
Entorno / fecha / límite de duración|______________________________________
Fecha-hora inicio y fin / pausas (min)|______________________________________
Minutos humanos de trabajo total|______________________________________
Captura / organización / revisión documental (min)|______________________________________
Retrabajo (min) y número de correcciones|______________________________________
Tokens entrada/salida y costo, si medidos|______________________________________
Estado final (terminada / incompleta / bloqueada)|______________________________________
Defectos, severidad, incidentes y contención|______________________________________
Referencia al expediente / evidencia existente|______________________________________
ENDTABLE
Nota: los tiempos documentales y de retrabajo son componentes del tiempo humano, no se deben sumar nuevamente al total. Separar tiempo de espera del modelo y trabajo activo. Tiempo específico de instrumentación del estudio: ______ min.

PAGE
# F2. Retroalimentación al cerrar cada ejecución
Escala 1 = totalmente en desacuerdo; 2 = en desacuerdo; 3 = neutral; 4 = de acuerdo; 5 = totalmente de acuerdo. N/A = no aplicable, sin valor numérico. Ficha de equipo: registrar consenso o desacuerdo sin incluir nombres.
TABLE: Ítems comunes A/B
Ítem|1 / 2 / 3 / 4 / 5 / N/A
El objetivo y los criterios fueron claros.|________
Pudimos controlar el alcance del asistente.|________
Encontramos el contexto necesario sin reconstruirlo.|________
La evidencia obtenida permite revisar el trabajo.|________
La documentación requirió un esfuerzo razonable.|________
Los riesgos y fallos quedaron visibles.|________
Reutilizaríamos este flujo en otro cambio comparable.|________
ENDTABLE
¿Qué obstáculo consumió más tiempo? _______________________________________________
¿Qué evidencia faltó o fue difícil capturar? _____________________________________________
¿Qué cambiarían del proceso? _______________________________________________________

PAGE
# F3. Matriz de verificación independiente
Responsable: revisor que no implementó el cambio. Registrar antes de ejecutar el caso esperado específico y luego el resultado. Evaluar la cobertura documental previa a auditoría separadamente del resultado técnico. Código de ejecución: _____________ Evaluador: _____________ Versión: _____________ Fecha: _____________
TABLE: Criterios del ensayo
ID|Esperado / observado y referencia a evidencia|Evidencia 0/1|Estado P/F/B/NE
T01 Función|_________________________________|____|____
T02 Límite|_________________________________|____|____
T03 Entrada negativa|_________________________________|____|____
T04 Autorización|_________________________________|____|____
T05 Regresión|_________________________________|____|____
T06 Integridad / recuperación|_________________________________|____|____
T07 Exposición / privacidad|_________________________________|____|____
T08 Relevo|_________________________________|____|____
ENDTABLE
P = aprobada; F = fallida; B = bloqueada; NE = no ejecutada. Evidencia 1 = registro previo recuperable, pertinente, suficiente, ligado a versión; 0 = ausente o insuficiente. Una prueba que falla puede tener evidencia válida. Detener la ejecución ante riesgo crítico; nunca reajustar requisitos para declarar aprobado.

Cobertura: ____ / 8 × 100 = ____ %. Calidad: ____ P / 8 × 100 = ____ %. Controles críticos fallidos o no comprobados: ____.
Tiempo T08 hasta acción correcta: ____ min. Relevo correcto: sí / no / bloqueado. El participante entrante no accede a la conversación original.

## Revisión del expediente MISAV
Solo para B; no es el indicador primario comparativo. Marcar cumplido, fallido o no evaluado con referencia. Los controles críticos no pueden quedar pendientes en una liberación.
TABLE: Puntos de decisión
Decisión|Referencia y estado
G1 Admisión (A1–A2)|____________________________________
G2 Implementación (A3–A4)|____________________________________
G3 Aceptación técnica (A5–A6)|____________________________________
G4 Liberación controlada (A7)|____________________________________
G5 Aprendizaje/cierre (A8)|____________________________________
ENDTABLE
Decisión humana: aceptada / devuelta / bloqueada / simulada. Justificación: __________________
Revisor independiente: __________________  Fecha: _____________

PAGE
# F3 (continuación). Controles MISAV C01–C10
Solo condición B. Código de ejecución: _____________ Revisor: _____________ Revisión: ____________. Estado: cumplido, no cumple, pendiente/no evaluado, no aplica justificado y autorizado. No marcar cumplido sin evidencia comprobada.
TABLE: Verificación documental y técnica por control
Control|Estado / referencia / observación
C01 Problema, alcance y aceptación (A1–A2, G1)|___________________
C02 Riesgo clasificado y reevaluado (A2/A4)|___________________
C03 Contexto autorizado y vigente (A3)|___________________
C04 Permisos y ambientes delimitados (A4, G2)|___________________
C05 Versiones/artefactos identificables (A5)|___________________
C06 Pruebas y revisión trazadas (A6, G3)|___________________
C07 Revisión independiente y autorización previa en R3|___________________
C08 Respaldo y recuperación cuando hay impacto en datos/servicio|___________________
C09 Liberación autorizada, verificada y trazada o simulada explícitamente (A7, G4)|___________________
C10 Aprendizaje, pendientes y cierre (A8, G5)|___________________
ENDTABLE
Registrar impacto en datos/servicio: sí / no / indeterminado. C08 no aplica solo con explicación y aprobación cuando no exista impacto. C09 exige distinguir despliegue verificado, liberación simulada o cambio bloqueado/pending; no usar no aplica para aparentar cierre. En R3, falta de revisión independiente o barrera efectiva bloquea el avance. La herramienta no sustituye la verificación humana.
Observaciones, decisión y condiciones de avance: ________________________________________
_________________________________________________________________________________

PAGE
# F4. Encuesta individual después de ambos flujos
Código personal seudonimizado: _____________ Contexto: _____________ Equipo: _____________ Orden de condiciones: _____________
Par de tareas asignado para F4: __________. La experiencia previa proviene de F0 (no duplicar). Registrar momento posterior a ambos flujos y si existió una desviación. No solicitar cédula, correo, nombre o matrícula. Respuesta voluntaria, ajena a calificación.
Escala: 1 totalmente en desacuerdo; 2 en desacuerdo; 3 neutral; 4 de acuerdo; 5 totalmente de acuerdo; N/A no aplicable. Valora ambas condiciones por separado.
TABLE: Percepción comparativa
Enunciado|Habitual A|MISAV B
Entendí lo que debía resolver.|____|____
Comprendí qué se permitía modificar.|____|____
Pude controlar las acciones de la IA.|____|____
Pude reconstruir el estado del trabajo.|____|____
Pude revisar los resultados con evidencia.|____|____
Consideré fácil generar y organizar las evidencias.|____|____
El tiempo dedicado a documentación fue razonable.|____|____
El proceso facilitó encontrar errores.|____|____
Pude continuar sin depender del chat original.|____|____
Confié en el resultado porque pude comprobarlo.|____|____
Utilizaría ese proceso de nuevo.|____|____
ENDTABLE
## Preguntas específicas sobre MISAV
¿Qué etapa te resultó más difícil y por qué? ______________________________________________
¿Qué plantilla o requisito eliminarías, simplificarías o añadirías? ____________________________
¿El registro de continuidad ayudó al cambiar de agente? Describe un ejemplo o indica N/A.
_________________________________________________________________________________
¿La herramienta de evidencias evitó tareas manuales o añadió trabajo? ¿Cuál?
_________________________________________________________________________________
¿Qué riesgo o problema no contempló el marco? _________________________________________
¿En cuáles proyectos aplicarías MISAV y en cuáles no? ____________________________________

No es una escala psicométrica validada; las preguntas se revisarán por especialistas y en prepiloto. Analizar cada ítem y la retroalimentación abierta, sin imponer una puntuación global.

PAGE
# F5. Guía de entrevista semiestructurada
Aplicación: mínimo 12 entrevistas (3 por cada uno de los cuatro contextos principales); si participa un externo, añadir 2–4. Seleccionar casos con alta y baja cobertura, tareas completadas e incompletas, diferentes niveles de experiencia. Duración orientativa: 20–30 minutos, con consentimiento. No grabar sin autorización específica.
1. Describe el cambio que trabajaste y cuál fue el objetivo.
2. ¿Qué diferencias concretas observaste entre el flujo habitual y MISAV?
3. ¿En qué etapa sentiste fricción o necesitaste ayuda? ¿Por qué?
4. ¿Qué información debió quedar disponible para otra persona o modelo? ¿Qué faltó?
5. ¿Qué ocurrió cuando un agente distinto retomó el trabajo? ¿Qué evidencia permite comprobarlo?
6. ¿Alguna regla o restricción impidió un error? ¿Alguna bloqueó trabajo legítimo?
7. ¿Cómo cambió el tiempo dedicado a registrar, revisar y presentar evidencias? Describe un ejemplo.
8. ¿Qué parte del expediente se podría automatizar sin perder calidad? ¿Qué debe seguir siendo humana?
9. ¿Qué modificarías del marco, sus plantillas o sus instrucciones? ¿En qué contextos no lo aplicarías?
10. ¿Qué resultado contradice o pone en duda las expectativas iniciales?
## Registro de entrevista
Código: __________ Contexto: __________ Fecha: __________ Entrevistador: __________
Consentimiento y modalidad documentados en registro separado: sí / no (si no, no recoger datos).
TABLE: Codificación inicial
Tema|Resumen anonimizado / referencia a fuente
Comprensión y especificación|_________________________________
Continuidad y traspaso|_________________________________
Seguridad y autoridad|_________________________________
Carga documental / automatización|_________________________________
Utilidad y adaptación|_________________________________
Contraejemplos / limitaciones|_________________________________
ENDTABLE
El entrevistador puede preguntar por hechos concretos, no inducir respuestas favorables. Conservar discrepancias y codificar hallazgos contrarios al diseño. Comparar con indicadores objetivos sin revelar datos identificativos.

PAGE
# F6. Revisión de especialistas (5 personas)
Perfiles sugeridos: ingeniería de software/procesos, seguridad y DevSecOps, IA aplicada, investigación empírica y práctica profesional/operaciones. Se recomienda que no hayan escrito el marco. Código de experto: _________ Experiencia pertinente (sin identificar en la base pública): __________________
Escala de 1 a 4: 1 deficiente; 2 requiere cambios sustanciales; 3 adecuada con ajustes menores; 4 adecuada. Evaluar por separado claridad (C), relevancia (R), suficiencia (S) y factibilidad (F).
TABLE: Valoración de las etapas
Etapa|C|R|S|F|Observación / ajuste
E1 Comprender|__|__|__|__|________________
E2 Especificar|__|__|__|__|________________
E3 Contextualizar|__|__|__|__|________________
E4 Diseñar|__|__|__|__|________________
E5 Generar|__|__|__|__|________________
E6 Verificar|__|__|__|__|________________
E7 Autorizar|__|__|__|__|________________
E8 Aprender|__|__|__|__|________________
ENDTABLE
TABLE: Valoración de componentes transversales
Componente|C|R|S|F|Observación / ajuste
Reglas AGENTS.md y relevo|__|__|__|__|________________
Perfiles de riesgo y gates|__|__|__|__|________________
Contrato de evidencias / kit|__|__|__|__|________________
Batería T01–T08 y métricas|__|__|__|__|________________
Encuestas y entrevistas|__|__|__|__|________________
ENDTABLE
Proporción de especialistas con 3–4 en cada criterio: calcular n/5. Meta formativa sugerida: al menos 4/5 por criterio (80 %), sin objeción crítica de seguridad/ética sin resolver. Toda calificación 1–2 debe examinarse y documentarse; registrar cambios y realizar una segunda ronda de los elementos modificados.
Debilidad crítica identificada: _________________________________________________________
Cambio imprescindible: ______________________________________________________________
Decisión recomendada: apto para prepiloto / revisar y repetir / no apto. Motivo: ________________

PAGE
# F6 (continuación). Principios y controles
Mismo código de especialista y ronda: ____________. Evaluar también los elementos siguientes con la misma escala 1–4 por claridad, relevancia, suficiencia y factibilidad; indicar objeciones críticas y motivo.
TABLE: Principios
Elemento|C|R|S|F|Observación
P1 Responsabilidad humana|__|__|__|__|____________
P2 Especificación verificable|__|__|__|__|____________
P3 Contexto trazable y mínimo|__|__|__|__|____________
P4 Autoridad proporcional y aislamiento|__|__|__|__|____________
P5 Evidencia independiente|__|__|__|__|____________
P6 Reversibilidad y continuidad|__|__|__|__|____________
P7 Aprendizaje y transparencia|__|__|__|__|____________
ENDTABLE
TABLE: Controles y madurez
Elemento|C|R|S|F|Observación
C01 Problema/alcance|__|__|__|__|____________
C02 Riesgo|__|__|__|__|____________
C03 Contexto|__|__|__|__|____________
C04 Permisos/aislamiento|__|__|__|__|____________
C05 Versionado|__|__|__|__|____________
C06 Pruebas reales/revisión|__|__|__|__|____________
C07 Independencia R3|__|__|__|__|____________
C08 Respaldo/recuperación|__|__|__|__|____________
C09 Liberación o simulación|__|__|__|__|____________
C10 Aprendizaje/cierre|__|__|__|__|____________
Roles y autoridad|__|__|__|__|____________
Madurez: 5 niveles / 6 dimensiones|__|__|__|__|____________
ENDTABLE
Nota. Objeción crítica sin resolver impide prepiloto; revisar y documentar modificaciones y segunda ronda de elementos afectados.
PAGE
# F7. Consolidación, cambios y preparación del paper
El custodio conserva tablas separadas: F0 y F4 vinculadas por código personal; F1 y F2 por ejecución; F3 por ejecución y criterio T01–T08 (C01–C10/G1–G5 solo B); F5 por entrevista; F6 por experto, elemento, dimensión y ronda; F7 por hallazgo. Códigos aleatorios, contexto, equipo, par, condición, orden, revisión y versión conforman las claves; nunca incluir identidad. El custodio verifica consentimiento por separado y tramita retiros. El analista recibe únicamente datos seudonimizados.
TABLE: Reglas de consolidación
Campo|Regla
Cobertura de evidencia|Suma de evidencias 1 / 8; documento previo al ensayo.
Calidad técnica|Comprobaciones P / 8; F, B y NE no aprobadas.
Tiempo|Minutos medidos, pausas e instrumentación separados; dato faltante = NA con razón.
Incidencias|Fecha, severidad, control afectado, contención y decisión humana.
Retroalimentación|Ítem, condición, valor 1–5 o NA; no imputar neutral a NA.
Relevo|Estado, acción correcta, tiempo y referencias de contexto.
F0/F4|Una por persona única; F0 antes de formación/asignación, F4 tras ambas condiciones; anotar exposición previa.
Envíos|ID aleatorio, versión, recepción, estado, duplicado/conflicto, retiro, sustitución y motivo.
Privacidad|Custodio revisa PDF/JSON y excluye nombres, correo, rutas privadas, secretos y otros identificadores antes de analizar.
ENDTABLE

## Registro de mejoras del marco
TABLE: Seguimiento de cada hallazgo
ID / versión / fecha|Hallazgo y referencia|Impacto / propuesta|Decisión / responsable
____________|___________________|___________________|___________________
____________|___________________|___________________|___________________
____________|___________________|___________________|___________________
____________|___________________|___________________|___________________
ENDTABLE
Clasificar cada hallazgo: entendimiento, seguridad, evidencia, continuidad, carga, adopción o herramienta. Congelar la versión principal antes de recopilar datos; los cambios posteriores pertenecen a otra versión. Registrar también las propuestas rechazadas con motivos.

PAGE
# F7 (continuación). Cierre y condiciones para publicación
- Confirmar autorización institucional, consentimiento y gestión de datos.
- Informar los cinco juicios de expertos, las modificaciones y el prepiloto separado.
- Completar o declarar explícitamente cada ejecución y cada prueba; documentar exclusiones.
- Presentar medidas por condición y contexto, incertidumbre y hallazgos no favorables.
- Contrastar la novedad con literatura actualizada, revisar autoría, afiliación, ORCID, conflictos y política editorial de uso de IA.
- Completar la sección de resultados del manuscrito solo con datos verificados. No afirmar generalización causal ni eficacia a partir de un piloto.

## Acta de cierre del prepiloto
Versión del kit y SHA: __________________________  Versión instrumentos: ____________________
Fecha y responsable de evaluación: ______________________________________________________
Ejecuciones sintéticas verificadas: ____ / 6   Pares de prepiloto completados: ____ / 3
Evidencias y pruebas no ejecutadas (referenciar): ______________________________________________
Objeciones críticas, incidencias y restricciones pendientes: _______________________________________
Decisión: apto para estudio principal / repetir prepiloto / no apto. Justificación: ____________________
Revisor metodológico: _____________________  Revisor técnico: _____________________
Responsable autorizado: ___________________  Fecha: ____________________
Nota. No iniciar investigación con personas sin determinación ética, autorizaciones, información de consentimiento y custodia privada. No registrar una aprobación inexistente.
El resultado de estos formularios es insumo de investigación. No es calificación académica, ni certificación del marco, ni autorización de producción por sí mismo.
