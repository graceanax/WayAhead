# WayAhead — Diseño técnico

> Conoce antes de actuar.

| Elemento | Definición |
|---|---|
| Documento | 03-diseno-tecnico.md |
| Versión | 1.0 |
| Fecha | 11 de diciembre de 2026 |
| Referencias internas | 01-proyecto.md y 02-requerimientos.md, versión 1.0 |
| Estado | Diseño propuesto; pruebas de concepto y despliegue pendientes |

## 1. Principios y alcance

Arquitectura serverless, inventario privado persistente, análisis reproducible, separación entre información pública y privada, seguridad por diseño y bajo consumo. El usuario declara las versiones instaladas; WayAhead no inspecciona ni modifica servidores. La simulación es de solo lectura. Se mantiene la cobertura prioritaria de PHP, Moodle, WordPress y MariaDB; otros productos pueden registrarse sin garantía de cobertura.

## 2. Arquitectura AWS

| Servicio | Responsabilidad |
|---|---|
| Amplify Hosting | Publicar frontend estático por HTTPS desde GitHub. |
| Cognito User Pool | Autenticación administrada; cliente público sin secreto, OAuth 2.0 Authorization Code con PKCE. |
| API Gateway HTTP API | Rutas HTTP, autorizador JWT, CORS y límites de solicitudes. |
| Lambda API | Validación, autorización, inventario, hallazgos y simulaciones. |
| Lambda vigilancia | Actualizar catálogo público y reevaluar inventarios sin sesión activa. |
| DynamoDB | Una tabla de espacios privados, inventarios y alertas. |
| S3 | Catálogo público en contenido, privado en acceso; instantáneas normalizadas y reglas de compatibilidad. |
| EventBridge Scheduler | Invocar vigilancia cada 24 horas. |
| IAM | Roles separados para API y vigilancia; permisos mínimos. |
| CloudWatch | Métricas y registros técnicos sin datos sensibles. |
| Budgets | Alertas de consumo; no equivale a un límite de gasto. |

```mermaid
flowchart TD
 U[Usuario] --> F[Frontend Amplify]
 F <-->|OAuth PKCE| C[Cognito]
 F -->|HTTPS y access token| G[HTTP API JWT]
 G --> A[Lambda API]
 A <--> D[(DynamoDB privado)]
 A --> S[(S3 catálogo privado)]
 E[EventBridge Scheduler] --> W[Lambda vigilancia]
 W --> X[Fuentes públicas]
 W <--> S
 W <--> D
 A --> L[CloudWatch]
 W --> L
```

El catálogo no contiene alias, relaciones empresariales ni resultados de afectación privados. La demo pública usa un conjunto ficticio independiente y no tiene acceso a las rutas privadas. No se habilita registro público de cuentas para la hackatón: se crean usuarios de prueba controlados. La disponibilidad de servicios en la cuenta, región y cuotas requiere verificación.

## 3. Tecnologías y organización

Python 3.12 (runtime a confirmar), boto3, biblioteca estándar `json`, `urllib`, `datetime`, `re`, `collections`, pytest. Para grafos pequeños se utiliza BFS/DFS con conjuntos de visitados; NetworkX es opcional. Frontend HTML/CSS/JavaScript, Bootstrap local o versión fijada, analizador CSV probado como Papa Parse con versión fijada; Chart.js opcional. No OpenPyXL, framework backend, Bedrock, EC2 ni RDS.

```text
wayahead/
  README.md
  docs/                         # cinco especificaciones
  frontend/
    index.html
    assets/js/                  # auth, api, csv, inventory, dashboard, simulator
    assets/css/
  backend/
    handlers/                  # api.py, scheduled.py
    services/                  # inventory, alerts, simulation, support
    integrations/              # eol, nvd
    repositories/              # dynamodb, catalog_s3
    models/                    # validation, versions
    requirements.txt
  data/
    samples/                   # exclusivamente ficticios
    catalogs/                  # reglas públicas con referencias
  infrastructure/              # plantilla SAM propuesta
  tests/
```

Separar handlers de lógica pura permite probar localmente sin consumir AWS. No incluir secretos ni inventarios reales en Git. SAM es una propuesta para reproducibilidad; si retrasa la entrega, documentar configuración manual y parámetros efectivos.

## 4. Modelo de dominio

| Entidad | Campos principales |
|---|---|
| Espacio | owner_id (sub de Cognito), revision, estado, timestamps |
| Servidor | id, alias, tipo opcional |
| Sistema | id, alias, server_id, criticidad opcional |
| Componente | id, product_key opcional, nombre, tipo, version, precision_version, server_id, system_ids, procedencia |
| Dependencia | id, source_id, target_id, restricción, procedencia, referencia opcional |
| Hallazgo | id estable, component_id, evidence_id, aplicabilidad, severidad publicada, estado, fechas, motivo |
| Evidencia pública | id, producto, fuente, URL, fecha de consulta, rangos, condiciones, corrección si documentada |

Un servidor aloja varios sistemas. Un componente instalado se identifica por ID, no por producto: dos PHP de versiones distintas en un servidor son dos componentes. Un componente compartido puede asociarse a varios sistemas del mismo servidor. Un componente remoto puede modelarse como componente de otro servidor y enlazarse mediante dependencia. No duplicar la versión de la plataforma en el sistema: su componente de tipo plataforma es la fuente de verdad. El sistema operativo se representa como componente del servidor, con lista de sistemas vacía si aplica a toda su infraestructura.

```mermaid
erDiagram
 SERVIDOR ||--o{ SISTEMA : aloja
 SERVIDOR ||--o{ COMPONENTE : contiene
 SISTEMA }o--o{ COMPONENTE : utiliza
 COMPONENTE ||--o{ DEPENDENCIA : origen
 COMPONENTE ||--o{ DEPENDENCIA : destino
 COMPONENTE ||--o{ HALLAZGO : genera
 EVIDENCIA ||--o{ HALLAZGO : respalda
```

## 5. Persistencia en DynamoDB

Tabla `wayahead-private`, capacidad bajo demanda propuesta. Claves PK y SK de texto. Para simplificar importación atómica y modificaciones del MVP, almacenar el inventario completo de cada espacio en un único item acotado, no en cientos de escrituras independientes. Las alertas se guardan individualmente. El límite de DynamoDB por item obliga a limitar el tamaño serializado; se propone máximo 300 KiB para el inventario, incluyendo margen para atributos y claves. Los 500 componentes son un máximo nominal, condicionado a este presupuesto de bytes; medir con datos representativos. Si no cabe el caso de 500 componentes, dividir inventario en generaciones/chunks antes de aceptar ese volumen o documentar la reducción del límite en los requerimientos.

| PK | SK | Contenido |
|---|---|---|
| USER#<sub> | META | Estado ACTIVE/DELETING, revisión del inventario, fechas, epoch de espacio |
| USER#<sub> | INVENTORY | Mapas/listas de servidores, sistemas, componentes y dependencias, revision, epoch |
| USER#<sub> | ALERT#<epoch>#<hash> | Hallazgo, revisión evaluada, estado y evidencia |

Accesos: GetItem para inventario, Query por PK y prefijo de alerta, actualización condicional por revisión, sin Scan en rutas de usuario. En vigilancia, para pocos usuarios de prueba se permite Scan paginado filtrando META; no es estrategia escalable. No crear índices adicionales inicialmente. Si crece el uso, adoptar índice de espacios activos y procesamiento por lotes.

Importación: validar documento completo antes de escribir; TransactWriteItems con condición de espacio activo, inventario vacío y revisión esperada, actualizando META e INVENTORY juntos. Edición: leer, validar grafo y referencias, escribir nueva revisión con condición optimista; responder 409 si cambió concurrentemente. La actualización de alertas ocurre después; si falla, informar reevaluación pendiente. Todas las escrituras de vigilancia sobre alertas condicionan existencia, epoch y revisión activa de META mediante transacción (ConditionCheck + Put/Update). Así una ejecución antigua no restaura hallazgos tras borrar datos ni sobrescribe resultados de una revisión nueva. La UI no muestra alertas de una revisión distinta como vigentes.

Eliminación: marcar DELETING e impedir operaciones y análisis; borrar inventario y alertas paginadamente; mantener un marcador mínimo sin datos del inventario hasta terminar y reinicializar con epoch nuevo solo por acción explícita. Reintentar eliminación incompleta. No habilitar copias o retenciones adicionales sin documentar su tratamiento; las retenciones efectivas se detallarán en seguridad.

## 6. CSV inicial y JSON

Una plantilla CSV plana de texto UTF-8, encabezados exactos y delimitador coma. No se carga el archivo a AWS. Se usa `record_type` para distinguir SERVER, SYSTEM, COMPONENT y DEPENDENCY; campos no aplicables vacíos. IDs de importación son referencias locales, se convierten a IDs opacos generados en backend. `system_ids` admite IDs separados por `|`. No se permite importar sobre inventario no vacío.

**Estado de implementación:** la pantalla de prueba usa una plantilla reducida con `record_type,id,alias,server_id,system_ids,product_key,component_type,version,internal_version,source_id,target_id`. Los campos `version_precision`, `criticality` y restricciones de dependencia descritos abajo todavía no se importan. No utilizar la plantilla completa de esta sección en la pantalla hasta ampliar el contrato y las validaciones del backend. `component_type` distingue sistema operativo, plataforma, base de datos, entorno, tema y plugin; `internal_version` conserva un identificador adicional sin convertir una rama como `4.x` en versión exacta.

```csv
record_type,id,alias,server_id,system_ids,product_key,component_type,version,version_precision,criticality,source_id,target_id,min_version,max_version,rule_source
SERVER,s1,Servidor demo,,,,,,,,,,,,
SYSTEM,a1,Campus demo,s1,,,,,,alta,,,,,
COMPONENT,c1,Moodle,s1,a1,moodle,platform,3.11.18,exact,,,,,,
COMPONENT,c2,PHP,s1,a1,php,runtime,7.4.33,exact,,,,,,
COMPONENT,c3,Tema demo,s1,a1,,theme,2.0,exact,,,,,,
DEPENDENCY,d1,,,,,,,,,c3,c1,3.9,3.11,user
```

Ejemplo ficticio: los rangos de compatibilidad declarados no representan requisitos oficiales. En CSV min/max son inclusivos y se interpretan solo si tienen precisión comparable; para el ejemplo 3.11 significa rama 3.11, no un parche exacto. Una restricción vacía indica desconocida, no ausencia de restricciones. El formulario avanzado permite límites exclusivos y referencias oficiales en el modelo JSON.

Flujo: comprobar tamaño y UTF-8 estricto; parsear con soporte de comillas y saltos de línea válidos; exigir encabezados únicos, columnas exactas y tipos; presentar errores por fila; construir JSON; confirmar; enviar a API autenticada. Backend vuelve a validar, incluyendo referencias y propiedad. Nunca usar `eval`, renderizar HTML ingresado ni interpretar fórmulas. El CSV no se conserva en localStorage ni se adjunta a registros de errores.

```json
{
  "schema_version": 1,
  "servers": [{"id":"s1","alias":"Servidor demo"}],
  "systems": [{"id":"a1","alias":"Campus demo","server_id":"s1","criticality":"alta"}],
  "components": [
    {"id":"c1","name":"Moodle","server_id":"s1","system_ids":["a1"],"product_key":"moodle","type":"platform","version":"3.11.18","version_precision":"exact"},
    {"id":"c2","name":"PHP","server_id":"s1","system_ids":["a1"],"product_key":"php","type":"runtime","version":"7.4.33","version_precision":"exact"},
    {"id":"c3","name":"Tema demo","server_id":"s1","system_ids":["a1"],"product_key":null,"type":"theme","version":"2.0","version_precision":"exact"}
  ],
  "dependencies": [{"id":"d1","source_id":"c3","target_id":"c1","constraint":{"min":"3.9","max":"3.11","max_precision":"branch","min_inclusive":true,"max_inclusive":true},"provenance":"user"}]
}
```

Límites propuestos: 500 KB CSV (500 000 bytes), 500 filas por importación, 500 componentes activos, 100 servidores, 200 sistemas, 1000 dependencias, 1 MiB JSON HTTP, 300 KiB inventario persistido, alias/nombre 100 caracteres, versión 64, ID temporal 64, máximo 30 asociaciones por componente. Los límites simultáneos pueden reducir el volumen admitido. Rechazar claves desconocidas, IDs repetidos, referencias inexistentes, caracteres de control, campos que comiencen por indicadores de fórmula tras espacios, HTML y esquemas de versión no válidos para productos cubiertos. Para otros productos conservar versión textual validada y clasificar comparación desconocida. No aceptar owner_id enviado por cliente. Los límites se comprueban también después de cada edición.

## 7. API HTTP v1

Todas las rutas de inventario y simulación requieren access token válido; verificar scopes configurados y derivar propietario del sub verificado. Para el MVP una Lambda despacha rutas con una tabla explícita de métodos, no nombres de funciones provenientes del cliente.

| Método y ruta | Operación | Resultado |
|---|---|---|
| GET /v1/inventory | Obtener inventario y revisión | 200 |
| POST /v1/inventory/import | Importación inicial atómica | 201 |
| POST /v1/servers | Registrar servidor | 201 |
| POST /v1/systems | Registrar sistema | 201 |
| POST /v1/components | Registrar componente | 201 |
| PATCH /v1/components/{id} | Editar datos/versión | 200 |
| PATCH /v1/servers/{id} | Editar alias/tipo | 200 |
| PATCH /v1/systems/{id} | Editar datos permitidos | 200 |
| POST /v1/dependencies | Crear relación | 201 |
| PATCH /v1/dependencies/{id} | Editar restricción | 200 |
| DELETE /v1/{collection}/{id} | Retirar entidad autorizada sin referencias pendientes | 200 |
| DELETE /v1/inventory | Eliminar inventario y alertas, confirmación explícita | 200/202 |
| GET /v1/dashboard | Resumen, cobertura y estado de revisión | 200 |
| GET /v1/alerts | Hallazgos paginados propios | 200 |
| GET /v1/alerts/{id} | Detalle y evidencia | 200 |
| POST /v1/review | Reevaluar con catálogo disponible, sujeto a cuota | 200 |
| POST /v1/simulations | Evaluar cambio sin persistirlo | 200 |

`collection` se limita a servidores, sistemas, componentes y dependencias. Mutaciones incluyen `expected_revision` o If-Match para evitar sobrescrituras concurrentes. DELETE de inventario requiere confirmación en cuerpo o contrato equivalente explícito. Cursores opacos se validan contra partición del propietario; no aceptar claves DynamoDB arbitrarias. Respuestas privadas `Cache-Control: no-store`. Paginación inicial 50 alertas. Errores 400/422 estructura o datos inválidos, 401 token faltante/inválido, 403 acceso denegado, 404 recurso no visible, 409 conflicto, 413 exceso de tamaño, 429 cuota, 503 catálogo indisponible cuando la operación no puede completarse. No retornar trazas internas.

```json
{"component_id":"c2-id-opaco","target_version":"8.3.15"}
```

```json
{"inventory_revision":7,"catalog_revision":"snapshot-id","result":"unknown_or_blocked","findings":[{"component_id":"c3-id-opaco","status":"unknown","reason":"No existe evidencia suficiente de compatibilidad"}],"actions":["Verificar requisitos oficiales y probar en entorno controlado"],"inventory_modified":false}
```

Ejemplos ilustrativos; no afirman compatibilidad real. Usar códigos de estado estables y traducción de mensajes en español. Respuesta de error: `{"error":{"code":"INVALID_REFERENCE","message":"Referencia inválida","request_id":"..."}}`.

## 8. Fuentes externas y catálogo S3

| Fuente candidata | Uso | Restricción |
|---|---|---|
| https://endoflife.date/ | Ciclos, soporte, releases | Agregador; conservar fuente original cuando disponible; validar versión de API y esquema en PoC. |
| https://nvd.nist.gov/developers/vulnerabilities | CVE, CVSS, CPE y rangos | No inferir afectación solo por texto; respetar cuotas y paginación. |
| https://www.php.net/supported-versions.php | Evidencia oficial de soporte PHP | Contrastar reglas, no extrapolar. |
| https://moodledev.io/ | Requisitos y compatibilidad Moodle | Registrar versión específica y URL de la página consultada. |
| https://wordpress.org/ y https://mariadb.org/ | Evidencias de producto | Identificar documentación específica antes de cargar reglas. |

Endpoints candidatos a verificar: API v1 de EndOfLife.date `/api/v1/products/{product}` y NVD `https://services.nvd.nist.gov/rest/json/cves/2.0`. No se garantiza que estén disponibles o que la respuesta coincida con el esquema esperado. Mapa de productos fijo y revisado: `php`, `moodle`, `wordpress`, `mariadb`; cada entrada tendrá identificadores CPE verificados, alias y estrategia de versiones. No construir consultas externas a partir de alias empresariales ni permitir URL arbitraria del usuario. Complementos no cubiertos quedan con cobertura limitada.

S3 privado: `catalog/snapshots/<revision>/manifest.json`, `support.json`, `advisories.json`, `compatibility.json`; puntero `catalog/current.json` se actualiza solo tras validar instantánea completa. Manifest por fuente: fecha último intento, último éxito, estado, cobertura, ventana consultada y revisión; si falla una fuente, conservar su porción anterior marcada desactualizada. Nunca borrar avisos por un fallo o una consulta incremental vacía. Mantener unión de resultados incrementales y procesar revisiones/rechazos explícitos. Propuesta de vigencia: 48 horas desde último éxito; próximo fin de soporte: 90 días. Todas las fechas UTC; mostrar zona del usuario en interfaz.

Vigilancia diaria: consultar productos públicos predefinidos (no inventarios individuales), descargar resultados en páginas con límite, utilizar ventana de modificación y solapamiento para NVD, guardar cursor solo al completar consulta. Inicializar con ventana acotada documentada (p. ej. 90 días); advertir que no cubre avisos anteriores si no se realizó carga histórica. Reintentos limitados con backoff, respeto a 429 y timeout explícito. Validar JSON externo, tamaño, campos y URL HTTPS antes de usar; nunca ejecutar contenido externo. Una fuente parcialmente consultada no se marca completa.

## 9. Motor de análisis de seguridad y soporte

1. Identificar producto mediante mapa validado, no coincidencia de nombre solamente.
2. Seleccionar evidencia por producto y ciclo; conservar condiciones publicadas.
3. Comparar versiones como secuencias de enteros cuando el esquema lo permita (8.10 > 8.2); no usar float ni comparación lexicográfica. Pre-releases, versiones de distribución y rangos no interpretables resultan desconocidos, salvo comparador específico probado.
4. Para NVD, evaluar configuración CPE y operadores AND/OR, negaciones y límites inclusivos/exclusivos; si el motor MVP no admite una estructura, marcar posible/desconocida, nunca afectación confirmada. Un CPE vulnerable puede depender de otras condiciones de entorno no registradas. Considerar parches backport de distribuciones como incertidumbre cuando corresponda.
5. Clasificar aplicabilidad: afectada según rango y condiciones documentadas, posiblemente afectada, fuera del alcance documentado, desconocida. Separar CVSS publicado de criticidad local.
6. Clasificar soporte por ciclo de versión y fecha: vigente, próximo fin (90 días), finalizado, desconocido. Distinguir soporte general y de seguridad cuando la fuente lo permita. Si la fecha no se conoce, no inventarla.
7. Crear hallazgo con clave estable hash de tipo + component_id + evidence_id (para soporte, identificador de ciclo/condición); la versión evaluada se guarda como atributo, no en clave, para evitar duplicados. Repetir evaluación actualiza fechas y estado. Un cambio de versión solo cierra alerta si existe evidencia suficiente; fallo de fuente conserva alerta previa marcada no reevaluada.

Pseudocódigo:

```python
for component in inventory.components:
    evidence = catalog.lookup(component.product_key)
    if not evidence.covered:
        emit_coverage_unknown(component)
    for advisory in evidence.advisories:
        result = evaluate_applicability(component, advisory, inventory)
        upsert_finding(component, advisory, result, inventory.revision)
    evaluate_support(component, evidence.support)
```

Mostrar cobertura incluso sin alertas. No generar una falsa lista de software seguro por ausencia de CVE. Registrar identificador de evidencia, referencia, fecha y razón de clasificación.

## 10. Motor de dependencias y simulación

Arista A → B significa «A depende de B». Construir índices de adyacencia directa e inversa. Dado componente objetivo, recorrer grafo inverso con BFS y conjunto de visitados para hallar dependientes directos e indirectos; recorrer también dependencias salientes pertinentes para verificar requisitos del componente objetivo en su nueva versión. Ciclos se reportan como relaciones revisables, no generan bucles. Para 500 componentes y 1000 aristas el recorrido es O(V+E), sin incluir evaluación de reglas.

Reglas tienen `source_product`, rango de versiones origen, `target_product`, restricción destino, procedencia y evidencia; una regla oficial solo se aplica al rango origen para el cual está documentada. Ejemplo de estructura ficticia:

```json
{"id":"demo-rule-1","source_product":"demo-platform","source_version_range":{"min":"2.0","max":"2.9"},"target_product":"demo-runtime","target_version_range":{"min":"7.4","max":"8.1"},"provenance":"fixture","reference":null}
```

Simulación: copiar inventario en memoria; sustituir únicamente versión objetivo en la copia; evaluar aristas afectadas usando reglas aplicables a las versiones hipotéticas; si reglas de usuario y fuente oficial entran en conflicto, mostrar ambas y no resolver silenciosamente. Las restricciones declaradas por el usuario se distinguen de evidencia oficial. Las relaciones indirectas no se clasifican como incompatibles sin comprobar su propia regla. Si falta cobertura de reglas, mostrar desconocido. No inferir que se admite una migración directa entre versiones mayores.

Salida: versión inicial y objetivo, disponibilidad documentada o desconocida, dependientes directos/indirectos, sistemas potencialmente impactados, bloqueos y motivo, incertidumbres, fuentes, acciones sugeridas. Priorizar resolver bloqueos conocidos, verificar desconocidos, revisar ruta oficial, hacer respaldo y probar en staging. No inventar comandos, mitigaciones ni versiones correctivas. La ruta de acción básica es una lista de verificaciones, no un plan automático garantizado.

## 11. Ejecución programada y reevaluación

Scheduler invoca Lambda de vigilancia cada 24 h. Para el MVP una función realiza recopilación y análisis en secuencia, con presupuesto de ejecución explícito y número de espacios de prueba acotado; si no cabe en una ejecución, separar trabajos antes de aumentar volumen. Usar concurrencia reservada 1 para vigilancia si la cuenta lo permite. Cada ejecución tiene run_id; actualizaciones de catálogo y hallazgos idempotentes. Registrar última ejecución, último éxito por fuente y última revisión por espacio. Si se interrumpe un lote, los espacios pendientes conservan revisión anterior y se reintentan. No declarar vigilancia exitosa hasta completar análisis previsto.

Edición de inventario solicita reevaluación contra catálogo vigente, sin nuevas consultas externas por cada clic. Si excede el tiempo disponible se marca pendiente y el usuario puede solicitar revisión manual o esperar la ejecución programada. Aplicar cuota por espacio (propuesta: una revisión manual por minuto mediante actualización condicional en META) y límites globales en API Gateway. Una revisión concurrente no debe cerrar hallazgos de una revisión más nueva; usar condiciones de epoch/revision y fecha de evaluación o versión monotónica del catálogo.

## 12. Interfaces y experiencia

| Pantalla | Implementación |
|---|---|
| Acceso | Login administrado Cognito; botón demo ficticia aislada. |
| Dashboard | Totales, riesgos, estado de fuentes, cobertura, hallazgos y revisión manual. |
| Mi infraestructura | Selector servidor/sistema, tabla de componentes, formularios reutilizados, importación solo si vacío. |
| Detalle de hallazgo | Producto, versión, evidencia, aplicabilidad, severidad, mitigación documentada, acceso al simulador. |
| Simulador | Componente, versión objetivo, bloqueos, dependencias y pasos de revisión. |

Sin datos privados persistidos en almacenamiento del navegador. Tokens en memoria con flujo de renovación/reauth según SDK elegido; no guardar tokens en localStorage por defecto. Cerrar sesión elimina estado local y ejecuta cierre administrado. Las solicitudes privadas siempre autorizadas. Renderizar texto con `textContent`, construir enlaces solo HTTPS validados y aplicar CSP. No insertar HTML de fuentes. Demo separada con fixture identificado y sin escritura en tabla privada; utilizar el mismo motor puro o un endpoint demo de entrada fija y sin permisos de acceso a datos privados.

## 13. Configuración operativa inicial propuesta

| Parámetro | Propuesta a medir |
|---|---|
| Región | Una sola región compatible con la cuenta y servicios |
| Lambda API | 256–512 MB, timeout inicial 15 s; ajustar por medición |
| Lambda vigilancia | 512 MB, timeout inicial 120 s; ajustar por paginación |
| API | 2 solicitudes/s y ráfaga 5 como punto de partida, sujeto a cuotas y prueba de interfaz |
| CloudWatch | Retención inicial 7 días, sin cuerpos ni tokens |
| S3 | Bloqueo público, cifrado, política TLS, expiración de instantáneas antiguas según política definida |
| DynamoDB | On-demand, cifrado, sin acceso público desde frontend |
| Presupuesto | Alertas tempranas de consumo; validar créditos y cuenta antes de desplegar |

No usar VPC/NAT Gateway ni infraestructura permanente para el MVP si no son necesarios. Los roles AWS, políticas JWT y controles concretos serán detallados en 04-seguridad.md. Los valores anteriores no constituyen garantía de costo ni rendimiento. Configurar variables de entorno con nombres de recursos, no credenciales AWS; si NVD requiere clave, guardarla fuera del repositorio mediante mecanismo de secretos aprobado y revisar costo.

## 14. Pruebas técnicas y trazabilidad

| Caso | Validación | Requerimientos relacionados |
|---|---|---|
| T01 | CSV válido, inválido, referencias y escritura atómica | RF-04–06, CA-01/10 |
| T02 | CRUD individual, versiones y conflictos concurrentes | RF-07–15, CA-02/03/11 |
| T03 | API de soporte y NVD reales, rangos límite y formatos desconocidos | RF-16–20, CA-05 |
| T04 | Scheduler real, repetición sin duplicados, fuentes caídas | RF-21–26, CA-04/08 |
| T05 | Grafo con cadenas, ciclos, dependientes compartidos, reglas desconocidas | RF-32–40, CA-06/07 |
| T06 | Simular y comprobar revisión/inventario sin cambios | RF-38 |
| T07 | Identidades A/B, token inválido, manipulación de IDs y borrado durante vigilancia | RF-01–03/14, CA-09/11 |
| T08 | Demo aislada y despliegue HTTPS | RF-41/42, CA-12 |
| T09 | Carga máxima, latencia, límites y tamaño DynamoDB | RNF-11/18 |
| T10 | Comparación de tiempos manual vs asistido | CA-13 |

Pruebas unitarias para comparadores, normalizadores y BFS; integración con repositorios simulados y luego AWS de prueba; pruebas E2E con dos usuarios ficticios. Registrar evidencia y resultados reales. Usar fixtures claramente identificados; no presentar un fixture como aviso actual. Auditar dependencias y código antes de publicación.

## 15. Orden técnico y decisiones pendientes

Primero validar cuenta AWS y fuentes, después modelo y motor local, persistencia/API con autorización, frontend, vigilancia programada y prueba integral. Probar un flujo vertical pequeño antes de ampliar cobertura: importar inventario ficticio, recuperar sesión, obtener soporte real, detectar aviso documentado, simular bloqueo, cambiar versión y reevaluar.

Pendiente: comprobar endpoints y esquemas externos, mapa CPE, reglas oficiales con referencias exactas, límite real de tamaño DynamoDB y tiempo de Lambda, cuotas, disponibilidad Cognito/Amplify/Scheduler, costos, configuración OAuth y aislamiento. El formato CSV plano, inventario agregado, dos Lambdas, umbral 90 días y límites son decisiones de ingeniería propuestas para reducir complejidad; cualquier cambio a compromisos P0 debe reflejarse en los documentos anteriores. No se han ejecutado pruebas ni verificado recursos AWS en este documento. Si no se demuestra seguridad, publicar solo demo ficticia aislada y declarar capacidades pendientes.

---
**WayAhead — Conoce antes de actuar.**
