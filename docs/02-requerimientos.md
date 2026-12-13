# WayAhead — Requerimientos del sistema

> Conoce antes de actuar.

| Elemento | Definición |
|---|---|
| Documento | 02-requerimientos.md |
| Versión | 1.0 |
| Fecha | 11 de diciembre de 2026 |
| Referencia | 01-proyecto.md, versión 1.0 |
| Estado | Especificación inicial; implementación y validación pendientes |
| Reto | 5 – Productividad laboral |

## 1. Propósito y alcance

Definir las capacidades verificables del MVP de WayAhead: conservar un inventario tecnológico privado, vigilar fuentes públicas incluso cuando el usuario no está conectado, identificar hallazgos aplicables y evaluar cambios antes de ejecutarlos. El sistema no escanea ni administra servidores reales.

**P0:** indispensable para el MVP. **P1:** mejora condicionada al tiempo disponible. **P2:** backlog, fuera de la entrega comprometida. Una funcionalidad P0 no se considera terminada hasta superar sus criterios de aceptación y los controles de seguridad correspondientes.

## 2. Actores

| Actor | Responsabilidad |
|---|---|
| Profesional de tecnología | Mantener su inventario, consultar hallazgos y simular cambios. Cada cuenta dispone de un espacio privado. |
| Proceso programado | Recopilar información pública y reevaluar inventarios sin una sesión de usuario activa. |
| Fuentes externas | Proporcionar información de productos, versiones, soporte y avisos. No reciben inventarios completos. |
| Visitante de demostración | Explorar un caso ficticio aislado sin acceder a información privada. |

No se incluyen roles empresariales, equipos ni administración de organizaciones compartidas.

## 3. Requerimientos funcionales

### 3.1. Acceso seguro

| ID | Requerimiento | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-01 | Iniciar y cerrar sesión mediante Cognito. | P0 | Un usuario autorizado entra a su espacio; al cerrar sesión la interfaz elimina su sesión local y no permite nuevas operaciones autenticadas sin credenciales válidas. |
| RF-02 | Autorizar cada operación privada. | P0 | Una petición sin token válido obtiene 401; una identidad ajena no puede leer ni modificar el recurso (403 o 404). |
| RF-03 | Recuperar el inventario persistido. | P0 | Tras cerrar sesión y volver a ingresar, se recuperan los registros propios guardados. |

### 3.2. Mi infraestructura

| ID | Requerimiento | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-04 | Consultar y descargar una plantilla CSV. | P0 | Existe una plantilla con encabezados documentados y ejemplo ficticio importable. |
| RF-05 | Procesar CSV en el navegador y convertirlo a JSON. | P0 | Una carga inicial válida genera registros estructurados; el archivo original no aparece en las solicitudes ni se almacena en AWS. |
| RF-06 | Validar la importación antes de guardar. | P0 | Se rechazan formatos inválidos, registros duplicados, referencias inexistentes y valores fuera de límites, mostrando errores comprensibles. Una importación inválida no deja registros parciales. |
| RF-07 | Registrar servidores por alias. | P0 | Se crea y recupera un servidor sin solicitar IP, dominio ni credenciales. |
| RF-08 | Registrar sistemas asociados a infraestructura. | P0 | Un servidor puede contener varios sistemas; se rechaza asociar un sistema a un servidor ajeno. |
| RF-09 | Registrar componentes manualmente. | P0 | Se incorpora un componente con identidad interna, producto, tipo, versión y asociación válida; no se exige un CSV. |
| RF-10 | Consultar infraestructura y componentes. | P0 | Se visualizan servidores, sistemas, componentes y versiones propios, incluyendo relaciones compartidas si existen. |
| RF-11 | Editar versiones instaladas y datos permitidos. | P0 | Tras confirmar el cambio, la nueva versión persiste sin modificar otros componentes y se solicita reevaluación. |
| RF-12 | Registrar y modificar dependencias y restricciones. | P0 | Se relacionan componentes propios mediante identificadores y se distinguen restricciones conocidas de desconocidas. |
| RF-13 | Retirar componentes, sistemas o servidores de forma controlada. | P0 | Se advierte sobre referencias dependientes; se impide dejar referencias huérfanas. Los elementos retirados no producen alertas activas. |
| RF-14 | Eliminar el inventario privado y sus alertas asociadas. | P0 | Tras confirmación explícita, los datos activos dejan de estar disponibles y el proceso programado no los vuelve a generar. Se documenta cualquier retención técnica residual. |
| RF-15 | Importar cambios masivos con conciliación. | P2 | Una vista previa diferencia altas, modificaciones y conflictos sin eliminar registros ausentes. No se implementa para el MVP. |

**Simplificación:** una misma sección de infraestructura y formularios reutilizables. La primera importación se habilita únicamente cuando el inventario está vacío; para el MVP, los cambios posteriores son individuales. No se exige implementar un editor gráfico de dependencias.

### 3.3. Inteligencia tecnológica y vigilancia

| ID | Requerimiento | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-16 | Consultar información de soporte y versiones. | P0 | Se obtiene al menos un resultado real verificable para una tecnología cubierta, con fuente y fecha de consulta. |
| RF-17 | Consultar avisos de vulnerabilidades. | P0 | Se recupera al menos un aviso verificable con identificador, producto y referencia original. |
| RF-18 | Normalizar y conservar información pública. | P0 | Los resultados se reutilizan en diferentes inventarios y preservan su procedencia; los datos privados no se incluyen en el catálogo público. |
| RF-19 | Relacionar avisos con productos y versiones registradas. | P0 | Se distingue coincidencia documentada, posible afectación, exclusión documentada y afectación desconocida. No se utiliza únicamente coincidencia textual del nombre para declarar afectación confirmada. |
| RF-20 | Identificar estado de soporte. | P0 | Se distingue soporte vigente, próximo fin de soporte, fin de soporte y estado desconocido, según evidencia y fecha. |
| RF-21 | Ejecutar vigilancia programada cada 24 horas. | P0 | Una ejecución real del proceso programado, sin sesión activa, consulta o reutiliza información pública vigente y genera o actualiza hallazgos privados. |
| RF-22 | Reevaluar tras cambios del inventario. | P0 | Una modificación válida permite recalcular hallazgos con la información disponible; si no es posible, se informa que la reevaluación está pendiente. |
| RF-23 | Conservar alertas sin duplicación. | P0 | Repetir un análisis con el mismo aviso, componente y condición no crea alertas duplicadas; el resultado se actualiza. |
| RF-24 | Gestionar fallos de fuentes. | P0 | Si una consulta falla, se conserva el último resultado válido, si existe, indicando su antigüedad; no se presenta ausencia de hallazgos como ausencia de riesgo. |
| RF-25 | Mostrar cobertura por producto. | P0 | Un plugin personalizado o producto no cubierto se identifica como cobertura limitada o desconocida. |
| RF-26 | Mostrar correcciones o mitigaciones documentadas. | P0 | Si la fuente proporciona una versión corregida o mitigación, se muestra con referencia; si no, se indica que no está determinada. |

Cobertura prioritaria: WordPress, Moodle, PHP y MariaDB. Fuentes candidatas: EndOfLife.date, NVD y documentación oficial de los productos. La cobertura efectiva y los mecanismos de consulta se validarán en el diseño técnico y las pruebas de concepto. Registrar otros productos no garantiza vigilancia específica de ellos.

### 3.4. Dashboard y alertas

| ID | Requerimiento | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-27 | Mostrar resumen de infraestructura. | P0 | Los totales corresponden al inventario activo del usuario. |
| RF-28 | Mostrar hallazgos relevantes y su detalle. | P0 | Se identifica producto, versión registrada, sistemas relacionados, motivo, severidad publicada cuando exista y referencia original. |
| RF-29 | Mostrar estado de revisión y cobertura. | P0 | Se diferencia última ejecución, última consulta exitosa y datos desactualizados o no disponibles. |
| RF-30 | Solicitar revisión manual. | P0 | El usuario puede reevaluar su inventario contra información disponible, con límites de solicitudes y sin forzar una consulta externa por cada clic. |
| RF-31 | Filtrar hallazgos por sistema, producto o estado. | P1 | El filtro modifica únicamente los hallazgos mostrados y mantiene los datos originales. |

### 3.5. Simulador y ruta de acción

| ID | Requerimiento | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-32 | Seleccionar componente y versión objetivo. | P0 | El usuario elige un componente propio y una versión válida; si la disponibilidad de la versión no está verificada, se indica. |
| RF-33 | Identificar dependencias directas e indirectas. | P0 | Un caso con cadena A → B → C devuelve las relaciones pertinentes sin duplicación ni bucles infinitos. |
| RF-34 | Evaluar restricciones conocidas. | P0 | Una versión objetivo que incumple un rango documentado produce un bloqueo identificado y explica la restricción. |
| RF-35 | Mostrar incertidumbre de compatibilidad. | P0 | Una dependencia sin regla verificable aparece como desconocida, no como compatible. |
| RF-36 | Presentar sistemas y componentes potencialmente afectados. | P0 | El informe diferencia dependencia relacionada de incompatibilidad comprobada. |
| RF-37 | Presentar ruta de acción básica. | P0 | Se enumeran bloqueos, verificaciones pendientes y acciones sugeridas vinculadas a evidencia cuando exista. No se inventan versiones correctivas ni rutas oficiales de migración. |
| RF-38 | Mantener simulaciones sin efectos sobre el inventario. | P0 | Después de simular, la versión instalada y las relaciones persistidas permanecen intactas. |
| RF-39 | Comparar dos alternativas de actualización. | P1 | Se presentan resultados separados con los mismos criterios y evidencias. |
| RF-40 | Visualizar dependencias como grafo interactivo. | P1 | El grafo representa las relaciones registradas; una lista de dependencias es suficiente para P0. |

### 3.6. Demostración

| ID | Requerimiento | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-41 | Proporcionar un caso de prueba ficticio. | P0 | Los jueces pueden explorar el flujo con datos ficticios, sin acceder a inventarios privados. Los ejemplos simulados están identificados. |
| RF-42 | Publicar una aplicación funcional en AWS. | P0 | La URL de demostración es accesible por HTTPS y permite completar el caso previsto. |

## 4. Reglas de negocio

| ID | Regla |
|---|---|
| RN-01 | La identidad propietaria se determina en el backend a partir de la autenticación verificada, nunca por un identificador de propietario elegido por el cliente. |
| RN-02 | Cada servidor, sistema y componente tiene un identificador estable; el nombre de un producto no identifica una instalación única. |
| RN-03 | Un servidor puede alojar varios sistemas y un componente compartido puede relacionarse con varios sistemas. |
| RN-04 | Las relaciones de dependencia deben referenciar componentes existentes del mismo propietario. |
| RN-05 | La versión se conserva como texto; no se interpreta como número decimal. La comparación depende del esquema de versiones del producto. Si no se puede comparar con certeza, el resultado es desconocido. |
| RN-06 | El CSV original nunca se transmite ni se almacena en AWS. Solo se envían campos JSON necesarios. |
| RN-07 | No se sobrescribe un inventario existente mediante la carga inicial ni se elimina por omisión de filas. |
| RN-08 | Una simulación representa un escenario hipotético; solo una edición expresamente confirmada modifica la versión instalada registrada. |
| RN-09 | Un aviso confirmado no implica que todas las instalaciones del producto estén afectadas. Deben considerarse versiones y condiciones documentadas. |
| RN-10 | La severidad publicada se distingue de la criticidad interna del sistema y no se inventa una puntuación cuando falta información. |
| RN-11 | Una dependencia relacionada no equivale automáticamente a una incompatibilidad. |
| RN-12 | La ausencia de evidencia no prueba ausencia de riesgo; una regla desconocida no se interpreta como compatibilidad. |
| RN-13 | Una versión más nueva no es necesariamente la alternativa recomendada ni garantiza corregir un aviso. |
| RN-14 | Los avisos y reglas externas incluyen referencia y fecha de consulta; las restricciones declaradas por el usuario se identifican como tales. |
| RN-15 | Los riesgos de fin de soporte son independientes de los avisos de vulnerabilidad. |
| RN-16 | Una alerta solo se considera fuera del alcance o mitigada según evidencia suficiente; si faltan datos, queda pendiente de evaluación. |
| RN-17 | Los fallos de fuentes se comunican y no provocan el cierre masivo de alertas ni sustituyen resultados por falsos negativos. |
| RN-18 | Las consultas externas se limitan a información tecnológica pública necesaria; no incluyen alias internos, relaciones ni credenciales. |
| RN-19 | Retirar un componente exige resolver o retirar sus relaciones de manera explícita. |
| RN-20 | Las recomendaciones no sustituyen respaldos, pruebas en entornos controlados ni decisiones del administrador. |
| RN-21 | El proceso programado debe ser idempotente y respetar límites de consulta de las fuentes. |
| RN-22 | El catálogo público y los inventarios privados son conjuntos separados; no se publican hallazgos personalizados. |

## 5. Clasificación de resultados

Se mantienen dimensiones independientes:

| Dimensión | Estados |
|---|---|
| Evidencia | Documentada/verificada; insuficiente. Reportes preliminares quedan fuera del MVP. |
| Aplicabilidad | Afectada según rango y condiciones documentadas; posiblemente afectada; fuera del alcance documentado; desconocida. |
| Soporte | Vigente; próximo fin; finalizado; desconocido. |
| Simulación | Sin conflictos conocidos dentro de cobertura; incompatibilidad conocida; dependencia relacionada; compatibilidad desconocida. |
| Vigencia de datos | Actualizados según política de consulta; desactualizados; no disponibles. |

La propuesta inicial para «próximo fin de soporte» es 90 días, configurable en el motor; deberá confirmarse en el diseño técnico. Una simulación puede presentar varios estados a la vez por componente. Ninguna etiqueta equivale a garantía de seguridad.

## 6. Requerimientos de datos e interfaces

### 6.1. Datos mínimos

| Entidad | Datos funcionales mínimos |
|---|---|
| Servidor | ID interno, alias, tipo opcional. |
| Sistema | ID interno, alias, servidor asociado, criticidad opcional. |
| Componente | ID interno, nombre/producto, tipo, versión instalada, asociaciones, identificador de producto externo si se conoce. |
| Dependencia | Componente origen y requerido, restricción conocida o desconocida, procedencia. |
| Evidencia | Fuente, referencia, fecha de consulta, identificador público y datos de aplicabilidad. |
| Alerta | Propietario, componente, referencia al hallazgo, estado, fecha de evaluación. |

La versión exacta se solicita cuando esté disponible; si solo se conoce una rama o una versión incompleta, se registra esa limitación y se evita afirmar afectación precisa. El esquema CSV, los campos JSON, claves y contratos API se definirán en `03-diseno-tecnico.md`.

### 6.2. Pantallas mínimas

| Pantalla | Contenido y acciones |
|---|---|
| Acceso | Inicio de sesión administrado, acceso al espacio privado y opción de demo. |
| Dashboard | Resumen, hallazgos, cobertura, fechas de revisión y acceso a detalles. |
| Mi infraestructura | Importar CSV inicial, consultar y mantener servidores, sistemas, componentes y dependencias. |
| Inteligencia tecnológica | Detalle del hallazgo, evidencia, aplicabilidad y acciones documentadas. Puede reutilizar el dashboard. |
| Simulador | Selección de componente y versión objetivo, bloqueos, dependencias, incertidumbres y ruta de acción. |

No se requiere una página separada por cada entidad. Se priorizan formularios reutilizables, navegación corta, mensajes claros, estados vacíos y errores recuperables.

## 7. Requerimientos no funcionales

| ID | Requerimiento | Verificación |
|---|---|---|
| RNF-01 | HTTPS en las comunicaciones. | Acceso a frontend y API por HTTPS. |
| RNF-02 | Autenticación y autorización de todas las rutas privadas. | Pruebas sin token, token inválido y acceso cruzado entre dos identidades. |
| RNF-03 | Cifrado en reposo y almacenamiento con acceso controlado. | Revisar configuración DynamoDB y S3; ningún bucket privado accesible anónimamente. |
| RNF-04 | IAM de mínimo privilegio. | Revisar permisos de cada función y del proceso programado. |
| RNF-05 | Minimización de datos. | No solicitar IP, dominios reales, contraseñas, claves SSH ni credenciales de servidores. |
| RNF-06 | Validación de entradas y límites. | Pruebas con campos desconocidos, tipos incorrectos, datos excesivos, referencias ajenas y contenido no confiable. |
| RNF-07 | Manejo seguro de CSV y JSON. | Rechazar binarios, codificación inválida, fórmulas en campos de inventario y estructuras malformadas; no ejecutar contenido. |
| RNF-08 | Prevención de XSS y exposición de secretos. | Mostrar entradas como texto seguro, revisar código y repositorio; no incluir secretos en frontend. |
| RNF-09 | Registros de monitoreo minimizados. | CloudWatch registra errores y métricas sin tokens, inventarios completos ni cuerpos sensibles. |
| RNF-10 | Resiliencia frente a APIs externas. | Simular timeout, error y límites de cuota; mostrar estado de fuente sin perder inventario. |
| RNF-11 | Control de consumo. | Configurar presupuestos, límites de solicitudes, tiempo de ejecución y tamaño de entrada; las alertas de presupuesto no son un tope automático. |
| RNF-12 | Trazabilidad de evidencia. | Cada hallazgo externo permite consultar fuente, fecha y motivo del resultado. |
| RNF-13 | Mantenibilidad. | Separar integración de fuentes, lógica de negocio, persistencia y presentación; probar el motor independientemente. |
| RNF-14 | Usabilidad. | El caso de demostración se completa sin editar código ni manipular directamente AWS. |
| RNF-15 | Privacidad de la demo. | Solo datos ficticios; si no se verifica aislamiento, deshabilitar carga y persistencia de inventarios reales en la demo. |
| RNF-16 | Seguridad de dependencias. | Ejecutar auditoría de dependencias, análisis de código y detección de secretos antes de publicar. |
| RNF-17 | Eliminación controlada. | Verificar que datos eliminados no se regeneran y documentar retenciones o copias aplicables. |
| RNF-18 | Rendimiento acotado. | Probar un inventario de hasta 500 componentes dentro de los límites configurados, registrando tiempos reales; no prometer latencias sin medición. |

### 7.1. Límites iniciales propuestos

- CSV UTF-8 (se permite BOM), máximo 500 KB, texto plano, encabezados definidos, máximo 500 registros por importación y 500 componentes activos por espacio.
- JSON con esquema estricto, campos y longitudes acotados, tamaño máximo de solicitud definido en diseño técnico considerando que la conversión puede aumentar el tamaño.
- Sin fórmulas en campos del inventario; contenido HTML no admitido en campos de texto del inventario. La salida siempre debe tratarse como texto no confiable.
- Validación independiente en Lambda; la validación del navegador es una comodidad, no una frontera de confianza.
- Frecuencia programada inicial de 24 horas; límites, reintentos y tiempos de espera explícitos para fuentes externas.

Estos límites son propuestas de ingeniería para mantener el MVP controlable y deberán comprobarse. El detalle de amenazas, permisos, sesiones y pruebas se desarrolla en `04-seguridad.md`.

## 8. Escenarios integrales de aceptación

| ID | Escenario | Resultado esperado |
|---|---|---|
| CA-01 | Importar CSV ficticio inicial, cerrar sesión y regresar. | Inventario recuperado, sin archivo original almacenado. |
| CA-02 | Agregar un servidor, un sistema y un plugin desde formularios. | Registros relacionados y persistidos; no se requiere otro CSV. |
| CA-03 | Cambiar una versión instalada. | Nueva versión persistida y reevaluación realizada o pendiente identificada. |
| CA-04 | Ejecutar vigilancia programada sin usuario conectado. | Evidencia de ejecución real y hallazgos privados consultables; sin duplicados al repetir. |
| CA-05 | Consultar un aviso real y un estado de soporte real. | Referencias verificables y clasificación de aplicabilidad explicada. |
| CA-06 | Simular una versión objetivo que incumple una dependencia. | Bloqueo identificado, relaciones indirectas visibles e inventario intacto. |
| CA-07 | Simular un cambio con un plugin de compatibilidad desconocida. | Incertidumbre explícita; no se declara actualización segura. |
| CA-08 | Interrumpir una fuente externa. | Último resultado válido marcado con su fecha o estado no disponible; sin falsos cierres de alertas. |
| CA-09 | Intentar consultar o modificar un recurso de otro usuario. | Operación denegada en todos los endpoints privados pertinentes. |
| CA-10 | Enviar CSV inválido y JSON manipulado directamente a la API. | Rechazo sin persistencia parcial ni ejecución de contenido. |
| CA-11 | Retirar componente con dependencias y eliminar inventario. | Se exige resolver relaciones; datos y alertas activos se retiran sin regenerarse. |
| CA-12 | Acceder a demo pública. | Solo datos ficticios y ninguna exposición de información privada. |
| CA-13 | Comparar resolución manual y asistida del mismo caso. | Registrar pasos y tiempos, calcular reducción porcentual según 01-proyecto.md, sin inventar resultados. |

### Definición de terminado

Un incremento P0 se considera terminado cuando funciona, supera su criterio de aceptación, pasa las pruebas pertinentes, no introduce fallos conocidos de seguridad bloqueantes y cuenta con documentación suficiente para reproducirlo. Las pruebas se registrarán como pendientes, aprobadas, fallidas o bloqueadas; no se marcarán como aprobadas sin ejecutarlas.

## 9. Exclusiones y control del alcance

Quedan fuera del MVP: actualización masiva mediante CSV, equipos y roles avanzados, correos y SMS, conexión directa a servidores, ejecución de parches, IA generativa, historial avanzado, exportaciones, noticias generales no verificadas, aplicación móvil y cobertura universal. Las mejoras P1 solo se abordan cuando el núcleo P0 y la seguridad estén verificados.

Si Cognito, las fuentes, el aislamiento o el despliegue impiden habilitar inventarios reales de forma segura, se utilizará una demo aislada ficticia y se documentarán las funciones no disponibles. No se presentará una simulación como ejecución programada real ni se ocultarán limitaciones.

## 10. Decisiones pendientes

- Validar disponibilidad, cuotas y costos de AWS en la cuenta de la participante.
- Verificar fuentes, identificadores de producto, rangos de versiones y reglas de compatibilidad.
- Confirmar esquema CSV/JSON, modelo de persistencia, estrategia de importación sin escrituras parciales y límites de solicitudes.
- Definir política de vigencia de fuentes, reintentos y umbral de próximo fin de soporte.
- Definir configuración de autenticación, retención y eliminación, y pruebas de seguridad detalladas.
- Medir rendimiento y productividad mediante casos reproducibles.

Estas especificaciones no acreditan funcionalidades implementadas ni controles auditados. Los cambios al alcance se documentarán conjuntamente con `01-proyecto.md`.

---
**WayAhead — Conoce antes de actuar.**
