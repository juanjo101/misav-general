# Cambios en MISAV General

Antes de intervenir, lea README.md, prompts/11-flujo-unico.md y las reglas locales aplicables. Para aplicar MISAV al propio kit, use una copia externa de confianza fijada a una revisión conocida como coordinador. Trabaje en otra copia aislada del código que se va a modificar. Registre ambas revisiones, la rama y la base exacta antes de iniciar el cambio.

Revise primero los expedientes existentes y la continuidad. Conserve las reglas y evidencias previas. No inicialice de nuevo un proyecto incorporado. Para una continuación revise docs/INCREMENTAL.md y explicite la relación entre cambios, las dependencias y las pruebas de impacto.

El flujo tradicional es el predeterminado. El piloto delegado requiere petición expresa, proyecto existente, riesgo R1/R2 y una decisión real para el alcance presentado. Las simulaciones se limitan a fixtures sintéticos. Mantenga separadas la revisión del kit, la aprobación del cambio y la decisión de publicar. No cree decisiones ni expedientes retroactivos.

Pruebe la CLI en repositorios sintéticos. Conserve comandos, códigos de salida, omisiones, tiempos y límites observados. Después de la autorización pertinente, ejecute la regresión con `python -m unittest discover -s tests -v`. Documente cualquier complemento opcional ausente y las plataformas pendientes de CI. No use datos reales, red, producción ni artefactos de investigación como fixtures.
