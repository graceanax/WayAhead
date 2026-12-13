# WayAhead — Seguridad y privacidad

> Conoce antes de actuar.

| Elemento | Definición |
|---|---|
| Documento | 04-seguridad.md |
| Versión | 1.0 |
| Fecha | 11 de diciembre de 2026 |
| Referencias internas | 01-proyecto.md, 02-requerimientos.md, 03-diseno-tecnico.md |
| Estado | Especificación propuesta; controles y pruebas pendientes de ejecución |

## 1. Propósito y alcance

Proteger la confidencialidad, integridad y disponibilidad del inventario empresarial, sus dependencias y hallazgos. El inventario revela posibles debilidades de una organización aun cuando no contiene credenciales. Security by Design y Secure SDLC son obligatorios. Se aplica mínimo privilegio, minimización de datos, denegación por defecto y separación de la demostración pública.

El MVP conserva un espacio privado por identidad Cognito; no incorpora equipos, roles empresariales, conexión a servidores ni ejecución de actualizaciones. El usuario declara sus versiones. El CSV se procesa en el navegador y solo se envía JSON. La vigilancia diaria opera sin sesión activa mediante un rol de servicio independiente. Las simulaciones no modifican el inventario.

## 2. Datos y fronteras de confianza

| Clase | Ejemplos | Tratamiento |
|---|---|---|
| Público | CVE, documentación oficial, ciclos de soporte, muestras ficticias | Catálogo S3 privado en acceso; publicación controlada de contenido público |
| Confidencial | Alias, versiones, dependencias, criticidad, alertas, revisiones | DynamoDB; acceso exclusivo del propietario y procesos internos autorizados |
| Identidad | sub de Cognito, correo de cuenta | Cognito; utilizar sub verificado como identificador interno |
| Secreto | Tokens, credenciales AWS, eventual clave NVD | No incluir en Git, frontend ni logs; acceso restringido |
| No recopilado | IP de servidores, dominios reales, contraseñas, SSH, configuraciones | No solicitar ni persistir |
| Temporal | CSV original, JSON en memoria, resultado de simulación | No almacenar CSV; no persistir simulación; limpiar estado al salir |

No confundir las IP de servidores empresariales con metadatos de conexión que los proveedores podrían procesar operativamente. No afirmar anonimato total. Los alias deben ser ficticios o no reveladores; advertir al usuario que no introduzca nombres sensibles en campos libres.

```mermaid
flowchart TD
 B[Navegador no confiable] -->|HTTPS OAuth PKCE| C[Cognito]
 B -->|JSON y access token| G[API Gateway JWT]
 G --> A[Lambda API: autorización y validación]
 A --> D[(DynamoDB privado)]
 A --> S[(S3 catálogo)]
 E[EventBridge Scheduler] --> W[Lambda vigilancia]
 W --> D
 W --> S
 W -->|Productos públicos predefinidos| X[Fuentes externas no confiables]
 A --> L[CloudWatch: metadatos mínimos]
 W --> L
 P[Demo pública] --> F[Fixtures ficticios independientes]
```

Fronteras: navegador/API, proveedor de identidad/API, funciones/almacenamiento, vigilancia/fuentes externas, repositorio/despliegue y demo/entorno privado. La validación en cliente no constituye una frontera de seguridad.

## 3. Modelo de amenazas

Análisis ligero inspirado en STRIDE, orientado a controles comprobables. Prioridades A (alta) y M (media) son estimaciones iniciales, no una auditoría realizada.

| ID | Amenaza | Prioridad | Control principal |
|---|---|---|---|
| AM-01 | Suplantación o robo de sesión | A | Cognito, PKCE, tokens breves, protección XSS |
| AM-02 | Acceso cruzado a inventarios (BOLA/IDOR) | A | Identidad derivada del JWT, partición propia, autorización por recurso |
| AM-03 | Manipulación de campos, IDs, revisiones | A | Esquema estricto, validación referencial y escrituras condicionales |
| AM-04 | CSV o JSON malicioso, agotamiento de recursos | A | Límites de bytes, filas, campos, profundidad; no ejecución de contenido |
| AM-05 | XSS por alias, avisos o enlaces externos | A | Renderizado como texto, CSP y validación de URL |
| AM-06 | Fuga mediante buckets, logs, repositorio o caché | A | Bloqueo público, no-store, redacción y auditoría |
| AM-07 | SSRF mediante URL de fuente manipulada | A | Destinos públicos fijos, HTTPS, redirecciones restringidas |
| AM-08 | Catálogo adulterado o evidencia incorrecta | A | Validación, trazabilidad y publicación de instantáneas controladas |
| AM-09 | Abuso de API y consumo de créditos | A | Registro cerrado, cuotas, throttling, concurrencia y presupuestos |
| AM-10 | Regeneración de alertas después de borrar | A | Estado DELETING, epoch y condiciones transaccionales |
| AM-11 | Dependencias o pipeline comprometidos | A | Versiones fijadas, auditoría, permisos de despliegue mínimos |
| AM-12 | Ausencia de trazabilidad de cambios | M | Metadatos de revisión, identificador de solicitud, actor y fecha sin contenido sensible |
| AM-13 | Pérdida de datos o disponibilidad | M | Escrituras atómicas, control de conflictos, tratamiento explícito de retenciones |
| AM-14 | Demo pública conectada a datos privados | A | Fixtures independientes, sin credenciales compartidas ni rutas privadas anónimas |
| AM-15 | Alertas falsas o recomendaciones inseguras | A | Separar evidencia, aplicabilidad, vigencia y compatibilidad; incertidumbre explícita |

## 4. Identidad, sesiones y autorización

### 4.1 Cognito

- User Pool con registro público deshabilitado; crear usuarios de prueba controlados. No implementar contraseñas propias ni clientes con secreto dentro del navegador.
- Inicio de sesión administrado, Authorization Code + PKCE S256, state aleatorio y validado; validar nonce si se consume ID token. URLs de callback y logout exactas, HTTPS en producción. Callback local separado únicamente durante desarrollo.
- Utilizar biblioteca de autenticación probada; no implementar criptografía ni validación JWT manual. No guardar tokens en localStorage, URLs, logs o archivos. Mantener access token en memoria; si se pierde la sesión, reautenticar. No persistir refresh token en el MVP.
- Propuesta: access token de 15 minutos, sujeto a configuración y prueba; cierre de sesión limpia estado local y cierra sesión administrada. Un token ya emitido puede seguir siendo válido hasta expirar si el autorizador solo verifica firma y vigencia: no prometer revocación instantánea.
- MFA en cuenta administrativa AWS desde el inicio. Evaluar MFA de Cognito para acceso con datos reales; no confundir ambos mecanismos. No compartir una cuenta privada con jueces.

### 4.2 API Gateway y Lambda

Configurar autorizador JWT en cada ruta privada, issuer y audience/client ID correspondientes al pool/cliente, scopes de acceso configurados y uso de access token; verificar `token_use=access` en Lambda como defensa adicional. El propietario se obtiene exclusivamente de `requestContext.authorizer.jwt.claims.sub`. No aceptar `owner_id`, PK, roles o claims provenientes del JSON o cabeceras arbitrarias. No exponer Function URL de Lambda.

```text
validar contexto autenticado y scope
obtener sub verificado y construir PK = USER#<sub>
validar ruta, esquema y limites
consultar exclusivamente particion propia
comprobar estado ACTIVE, epoch, revision y referencias propias
realizar operacion autorizada o rechazar
```

Para IDs ajenos o inexistentes devolver 404 uniforme cuando corresponda; 401 si no hay token válido y 403 si falta permiso. Validar también cursores de paginación, referencias de dependencias, simulaciones, importaciones y eliminación. CORS no es autenticación. Respuestas privadas con `Cache-Control: no-store`; evitar cache de CDN, service worker y almacenamiento local de resultados. Limitar orígenes a frontend exacto; no usar comodín para rutas privadas. Verificar preflight y métodos permitidos.

## 5. Seguridad AWS y permisos

Separar identidad de despliegue, ejecución de API y ejecución de vigilancia. Utilizar credenciales temporales para desarrollo y despliegue cuando sea posible; nunca claves root. MFA, alertas de facturación y revisión de recursos desde el inicio.

| Principal | Permisos funcionales previstos | Restricciones |
|---|---|---|
| Lambda API | GetItem, Query y escrituras necesarias en tabla privada; lectura de catálogo S3; logs propios | Sin Scan de espacios, sin escritura del catálogo, sin permisos de administración AWS |
| Lambda vigilancia | Scan paginado de espacios META para MVP, lectura de inventarios y escrituras condicionales de alertas; lectura/escritura de catálogo; logs propios | Sin edición de versiones ni creación de inventarios por lógica de aplicación; acceso transversal explícito y limitado a operación programada |
| EventBridge Scheduler | lambda:InvokeFunction sobre Lambda vigilancia | ARN exacto; trust policy del servicio y condiciones de origen compatibles |
| API Gateway | Invocar Lambda API | Política de recurso restringida al API y stage previstos |
| Despliegue | Crear/actualizar recursos definidos, PassRole restringido cuando sea necesario | Sin credenciales en Git; preferir OIDC con condiciones de repositorio/rama si se automatiza |
| Navegador | Ningún permiso IAM directo a S3 o DynamoDB | Solo API autenticada |

La matriz define intenciones, no políticas IAM listas para copiar. Validar acciones y recursos efectivos al implementar, incluyendo operaciones transaccionales, logs y cifrado. Una Lambda con rol compartido no obtiene aislamiento por usuario automáticamente; la autorización de aplicación sigue siendo obligatoria. IAM no distingue tipos de item de una misma tabla por lógica de negocio de manera automática; el acceso transversal del trabajador constituye un riesgo residual. Probar permisos negativos y revisar Access Analyzer cuando esté disponible.

### 5.1 DynamoDB

- Tabla `wayahead-private`, cifrado en reposo con clave administrada por AWS como propuesta inicial; confirmar configuración efectiva. HTTPS y acceso por SDK mediante rol.
- PK `USER#<sub>`, SK `META`, `INVENTORY` y `ALERT#<epoch>#<hash>` según diseño técnico. Consultas de usuario por PK propia, no Scan.
- Importación inicial atómica; control optimista mediante revisión; transacciones con condición de estado/epoch/revisión para evitar cambios obsoletos. No aceptar escrituras parciales de importación inválida.
- Inventario acotado a 300 KiB como presupuesto inicial de diseño y máximo nominal 500 componentes; medir tamaño real de item, no solo longitud JSON. Si no cabe, reducir límite documentadamente o rediseñar antes de habilitarlo.

### 5.2 S3

Bucket para catálogos públicos en contenido, privado en acceso. Block Public Access, propietario de bucket con ACL deshabilitadas cuando corresponda, cifrado SSE-S3 inicial y política que deniegue transporte sin TLS. Prefijo de catálogo limitado a roles correspondientes; Lambda API solo lectura. No almacenar CSV, inventarios ni alertas personales. No usar enlaces públicos al bucket para la demo. Publicar instantáneas validadas y actualizar puntero `catalog/current.json` solo al completar el proceso previsto. Definir expiración de instantáneas antiguas sin eliminar la vigente.

## 6. Importación CSV y entradas JSON

| Control | Propuesta inicial |
|---|---|
| Formato | CSV UTF-8 estricto, BOM opcional, delimitador coma |
| Tamaño | 500 KB de CSV; JSON limitado independientemente según diseño técnico |
| Volumen | 500 filas por importación y 500 componentes activos como máximos nominales |
| Estructura | Encabezados exactos, sin repetición, columnas y tipos definidos |
| Registros | SERVER, SYSTEM, COMPONENT, DEPENDENCY |
| Persistencia | Solo JSON validado; no guardar archivo original |

El navegador comprueba bytes y codificación, rechaza binarios, NUL y caracteres de control no permitidos, usa parser probado con comillas y saltos válidos y muestra errores sin insertar HTML. No interpretar fórmulas, macros ni código. En campos de texto rechazar prefijos de fórmula (`=`, `+`, `-`, `@`) tras espacios o controles iniciales cuando el campo no requiera ese formato; las restricciones de versión deben representarse por campos tipados, no fórmulas. Rechazar etiquetas HTML en campos de inventario; no confiar en esta validación como única defensa XSS. Los CSV no se exportan en MVP; cualquier exportación futura deberá prevenir formula injection al abrir en hojas de cálculo.

Backend: rechazar JSON malformado, claves duplicadas, campos desconocidos, tipos inesperados, valores no finitos, profundidad y longitud excesivas. Limitar tamaño antes de parsear; validar referencias, unicidad, versiones y cardinalidades. Generar IDs opacos internos y traducir referencias locales. No aceptar URLs arbitrarias para consultas de fuentes. Usar operaciones SDK parametrizadas y listas permitidas de campos; nunca `eval`, comandos de shell construidos con entradas ni deserialización ejecutable. Importación solo sobre inventario vacío. Errores por fila sin reproducir contenido sensible en logs.

## 7. Frontend y dependencias

- Renderizar datos no confiables con `textContent` y creación segura de nodos; evitar `innerHTML`, `document.write`, atributos de eventos y construcción de scripts con datos.
- CSP propuesta: `default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'`; añadir únicamente orígenes necesarios de Cognito/API en `connect-src` y ajustar flujos de autenticación probados. No utilizar `unsafe-eval` ni `unsafe-inline` para scripts. Configurar cabeceras en Amplify y verificar respuestas efectivas.
- Añadir `X-Content-Type-Options: nosniff`, política de referrer restrictiva y HSTS tras validar HTTPS. No enviar tokens en parámetros de URL a servicios externos.
- Enlaces de evidencia: permitir HTTPS y dominios revisados cuando sea viable, bloquear esquemas ejecutables, abrir con `noopener noreferrer` si se usa nueva pestaña. No descargar automáticamente contenido de referencias.
- Bootstrap y parser CSV con versiones fijadas y servidos localmente cuando sea posible; no cargar scripts de terceros innecesarios, analítica o publicidad. Revisar dependencias transitivas.
- Validar código con Bandit, dependencias Python con pip-audit, secretos con Gitleaks y dependencias JS con herramientas apropiadas a su gestor; si se vendorizan archivos, documentar versión y origen. Ejecutar OWASP ZAP pasivo en entorno propio de prueba si hay tiempo. No presentar estos análisis como garantía de ausencia de vulnerabilidades.

## 8. Fuentes externas, vigilancia y evidencia

Solo Lambda vigilancia realiza consultas externas centralizadas de productos públicos predefinidos (PHP, Moodle, WordPress, MariaDB). No enviar alias, inventarios, relaciones ni versiones instaladas individualmente. No seguir URLs de usuarios ni descargar referencias automáticamente. Destinos y esquemas permitidos, TLS verificado, redirecciones deshabilitadas o revalidadas, timeout, límites de tamaño/paginación y reintentos acotados. Validar respuesta como dato no confiable. No ejecutar código ni HTML externo.

Si se requiere clave NVD, obtenerla de un mecanismo de secretos aprobado con IAM limitado; evaluar costo y disponibilidad. No colocarla en frontend, Git, URL registrada ni logs. Si no hay mecanismo adecuado, usar acceso sin clave dentro de límites admitidos o reducir cobertura.

El catálogo conserva fuente, fecha, cobertura y rangos documentados. Si falla una fuente, conservar último dato válido marcado como desactualizado (umbral propuesto 48 horas). No cerrar alertas por ausencia de respuesta ni declarar compatibilidad por falta de evidencia. Aplicar claves estables de alertas y condiciones transaccionales de epoch/revisión. No considerar simulación como parche ejecutado.

## 9. Disponibilidad, costos y monitoreo

- API: propuesta inicial 2 solicitudes/s, ráfaga 5; medir y ajustar. Throttling es protección parcial, no cuota estricta por usuario. Limitar reevaluaciones por propietario mediante estado/condición persistente; no permitir que cada clic dispare consultas externas.
- Lambda API: 256–512 MB, timeout inicial 15 s. Vigilancia: 512 MB, timeout inicial 120 s; ejecución diaria, reintentos limitados, evitar ejecuciones superpuestas mediante control de concurrencia y/o bloqueo con vencimiento. Validar concurrencia reservada disponible y no bloquear indebidamente ejecución legítima.
- Limitar cantidad de usuarios de prueba, tamaño de catálogo, ventanas y páginas; marcar cobertura parcial. Presupuestos y alertas tempranas de gasto. Budgets no es un límite automático; definir procedimiento de desactivar Scheduler y restringir API si hay abuso.
- CloudWatch: retención inicial 7 días; registrar request_id, operación, código de resultado, duración, métricas agregadas, errores sanitizados. No registrar cuerpos, tokens, cabeceras Authorization, correos, alias ni inventarios completos. Revisar también logs de API Gateway, Amplify y SDK. No activar tracing que capture datos privados sin revisión.
- Alertar o revisar fallos consecutivos, falta de ejecución diaria, errores 5xx, 429 y consumo anómalo. No enviar información empresarial a canales públicos.

## 10. Eliminación y retención

Eliminar inventario requiere confirmación explícita y sesión válida. Marcar META como DELETING antes de borrar; bloquear lectura activa, mutaciones y análisis; borrar INVENTORY y alertas mediante paginación, reintentar hasta completar. Mantener marcador mínimo sin inventario hasta finalizar; reinicializar solo explícitamente con epoch nuevo. Trabajador programado condiciona escrituras a META ACTIVE y epoch/revisión correspondientes. Verificar carrera de borrado contra vigilancia. La eliminación del inventario no equivale a eliminación de la cuenta Cognito.

| Dato | Retención propuesta |
|---|---|
| CSV original | Ninguna en AWS |
| Inventario y alertas | Mientras el usuario los conserve; eliminación controlada |
| Simulaciones | Sin persistencia |
| Logs técnicos | 7 días inicialmente |
| Instantáneas públicas | Política acotada, pendiente de confirmar |
| Backups/versiones/PITR | No habilitar copias adicionales sin decisión explícita; verificar configuración y retención efectiva |

No prometer eliminación física instantánea de copias gestionadas por el proveedor. Documentar cualquier retención residual, incluyendo backups habilitados, antes de aceptar datos reales. La ausencia de backups adicionales limita recuperación de borrado accidental; comunicarlo. Definir proceso administrativo para eliminación de cuenta y recursos asociados antes de uso empresarial fuera de la demo.

## 11. Pruebas de seguridad y criterios de aceptación

Todos los casos siguientes están **pendientes**. Ejecutar con dos identidades ficticias A/B y un entorno propio autorizado. Conservar evidencia sanitizada: fecha, versión/commit, escenario, resultado, responsable y referencia de corrección.

| ID | Prueba | Resultado esperado | Trazabilidad |
|---|---|---|---|
| SEC-01 | Token ausente, alterado, vencido, issuer/audience incorrectos, ID token en API | Rechazo sin datos | RF-01/02, RNF-02 |
| SEC-02 | A consulta, edita, borra o simula con IDs de B | Sin exposición ni cambio ajeno | CA-09 |
| SEC-03 | Manipular owner_id, PK, cursor y referencias cruzadas | Rechazo o aislamiento efectivo | RNF-02/06 |
| SEC-04 | Cierre de sesión y recarga | Sin datos privados en UI/caché; documentar ventana de token | RF-01 |
| SEC-05 | CSV binario, fórmula, HTML, encabezados duplicados, exceso de filas | Rechazo local sin transmisión del archivo | CA-10 |
| SEC-06 | JSON directo manipulado, duplicados, anidamiento y tamaño excesivo | Rechazo sin escritura parcial | CA-10 |
| SEC-07 | Dos modificaciones con misma revisión | Una operación válida, otra 409; sin pérdida silenciosa | RF-11 |
| SEC-08 | Alias y aviso con contenido XSS; enlace con esquema no permitido | Texto inerte; sin ejecución o navegación peligrosa | RNF-08 |
| SEC-09 | Acceso anónimo a S3 y llamada directa a Lambda | Denegado | RNF-03/04 |
| SEC-10 | API intenta escribir catálogo; rol Scheduler invoca función distinta | Denegado por IAM | RNF-04 |
| SEC-11 | Fuente inválida, timeout, 429, redirección o tamaño excesivo | Rechazo acotado; dato previo marcado; no falsos cierres | CA-08 |
| SEC-12 | Repetir vigilancia y cambiar versión durante ejecución | Sin duplicación ni resultados viejos vigentes | CA-03/04 |
| SEC-13 | Borrar inventario durante vigilancia; reinicializar | Datos anteriores no reaparecen | CA-11, RNF-17 |
| SEC-14 | Inspección de red y logs | Sin CSV, tokens en logs, ni datos privados enviados a fuentes | RNF-05/09 |
| SEC-15 | Revisar cifrado, HTTPS, CORS, CSP y no-store | Configuración efectiva comprobada | RNF-01/03/08 |
| SEC-16 | Bandit, pip-audit, auditoría JS y Gitleaks | Sin hallazgos bloqueantes sin resolver | RNF-16 |
| SEC-17 | Solicitudes repetidas, inventario máximo y timeout | Límites aplicados y consumo observado | RNF-11/18 |
| SEC-18 | Demo pública sin cuenta | Solo datos ficticios; sin acceso anónimo privado | CA-12 |
| SEC-19 | Simular cambio y comparar estado persistido | Inventario intacto; incertidumbre explícita | CA-06/07 |

Comandos orientativos para entorno de desarrollo (ajustar rutas y herramientas instaladas):

```bash
python -m pytest -q
bandit -r backend
pip-audit -r backend/requirements.txt
gitleaks git --redact
```

Verificar sintaxis de herramientas según versiones instaladas. Revisar resultados manualmente; no silenciar hallazgos sin justificación. Priorizar autorización, aislamiento, secretos, entrada maliciosa y demo sobre herramientas adicionales si el tiempo es limitado.

## 12. Puerta de publicación y respuesta a incidentes

**Bloqueantes para aceptar inventarios reales:** autenticación no verificada, acceso cruzado, recursos privados públicos, fuga de tokens o secretos, ejecución de contenido no confiable, errores de eliminación que regeneren datos, ausencia de límites básicos o vulnerabilidades explotables relevantes sin corregir. Una prueba pendiente de un control crítico no equivale a aprobación.

Si no se supera la puerta, publicar únicamente demo aislada con fixtures ficticios, sin registro público ni carga privada real; explicar limitaciones en README y video. No usar infraestructura real de la empresa en capturas o video. No afirmar certificación ni cumplimiento normativo formal.

En caso de sospecha de incidente: restringir acceso, desactivar vigilancia si procede, revocar/rotar credenciales comprometidas, preservar evidencia técnica minimizada, determinar alcance, corregir y repetir pruebas antes de reactivar. Evaluar obligaciones de comunicación aplicables al contexto real; no asumir jurisdicciones ni requisitos legales no estudiados.

## 13. Referencias de implementación y decisiones pendientes

Recursos oficiales para consulta durante implementación (no constituyen verificación de la configuración actual):

- OWASP Input Validation Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- OWASP CSV Injection: https://owasp.org/www-community/attacks/CSV_Injection
- OWASP API Security: https://owasp.org/www-project-api-security/
- AWS HTTP API JWT authorizers: https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html
- AWS DynamoDB encryption: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/EncryptionAtRest.html
- AWS S3 Block Public Access: https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html
- AWS IAM best practices: https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html

Pendiente: disponibilidad y costos de servicios, scopes y configuración Cognito efectiva, tamaño JSON definitivo, políticas IAM y CSP desplegadas, límites medidos, retenciones y recuperación, mecanismo de secretos si aplica y ejecución de SEC-01 a SEC-19. Los tiempos, cuotas y configuraciones propuestos deben validarse. No se ha ejecutado una auditoría ni se ha comprobado seguridad de una aplicación desplegada. Las tareas y evidencias se incorporarán a `05-desarrollo.md`.
