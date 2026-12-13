# WayAhead — Plan de desarrollo, pruebas y entrega

> Conoce antes de actuar.

| Elemento | Definición |
|---|---|
| Documento | 05-desarrollo.md |
| Versión | 1.0 |
| Fecha | 11 de diciembre de 2026 |
| Referencias | 01-proyecto.md, 02-requerimientos.md, 03-diseno-tecnico.md y 04-seguridad.md |
| Modalidad | Individual |
| Reto | 5 – Productividad laboral |
| Estado | Plan propuesto; ejecución pendiente |
| Entrega prevista | 14 de diciembre de 2026; hora de cierre por confirmar |

## 1. Objetivo y estrategia

Construir y publicar un MVP funcional y seguro que conserve inventarios privados, vigile fuentes tecnológicas cada 24 horas, genere alertas relevantes y permita simular cambios sin modificar la infraestructura. El trabajo se organiza en incrementos verificables, no en módulos completos aislados. Primero se demostrará un flujo vertical pequeño con PHP y un sistema dependiente; después se ampliará la cobertura a Moodle, WordPress y MariaDB según las fuentes verificadas.

El alcance P0 se mantiene según 02-requerimientos.md. Si el tiempo obliga a recortarlo, registrar explícitamente los requerimientos pendientes en README y presentación. No sustituir controles críticos por promesas de seguridad.

## 2. Metodología

Combinar Spec-Driven Development, desarrollo incremental, Security by Design y Secure SDLC. Para cada tarea:

1. Leer el requerimiento y criterio de aceptación aplicable.
2. Identificar datos, contratos y amenazas relevantes.
3. Implementar una solución pequeña reutilizable.
4. Ejecutar pruebas unitarias y de integración; revisar seguridad.
5. Registrar evidencia, corregir errores y realizar commit.
6. Actualizar la especificación únicamente cuando cambie una decisión técnica o de alcance.

Definición de terminado: código integrado, criterios de aceptación comprobados, errores controlados, datos ficticios en pruebas, ausencia de secretos y controles críticos verificados. Una pantalla visual sin backend no cuenta como funcionalidad implementada.

## 3. Conocimientos necesarios y recursos

Repasar de forma práctica las clases 2, 4, 5, 6 y 8 del bootcamp (cuenta y costos, cómputo serverless, almacenamiento, frontend y autenticación, despliegue). Esta selección se basa en los títulos compartidos, no en una revisión de todas las grabaciones.

| Tema | Aprender lo indispensable | Resultado práctico |
|---|---|---|
| IAM y cuenta AWS | MFA, roles, políticas, región, credenciales temporales | Identidad de desarrollo y roles separados |
| Lambda | Handler, evento, runtime Python, empaquetado, timeout, memoria | Ejecutar una función de prueba |
| S3 | Bucket, objeto, bloqueo público, cifrado, políticas | Leer un catálogo privado desde Lambda |
| DynamoDB | PK/SK, Query, escritura condicional, transacciones, tamaño de item | Guardar inventario con revisión |
| API Gateway | HTTP API, rutas, JWT, CORS, límites | Petición autenticada y rechazo sin token |
| Cognito | User Pool, cliente público, OAuth Code + PKCE, access token | Login y cierre de sesión |
| EventBridge Scheduler | Programación, rol de invocación y reintentos | Ejecución sin navegador abierto |
| Amplify Hosting | Publicación estática desde GitHub, HTTPS, encabezados | Demo publicada |
| CloudWatch y Budgets | Logs minimizados, retención, métricas, alertas de gasto | Detectar errores y revisar consumo |
| SAM | Plantilla, build, validate, deploy, outputs | Despliegue repetible, si está disponible |

Referencias para consultar durante la implementación (no se ha verificado su disponibilidad actual en esta sesión):
- https://docs.aws.amazon.com/lambda/latest/dg/welcome.html
- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html
- https://docs.aws.amazon.com/apigateway/latest/developerguide/welcome.html
- https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html
- https://docs.aws.amazon.com/scheduler/latest/UserGuide/what-is-scheduler.html
- https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/what-is-sam.html
- https://docs.aws.amazon.com/amplify/latest/userguide/welcome.html
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html

## 4. Preparación local y repositorio

Herramientas: Git, GitHub, editor, Python 3.12 (confirmar runtime AWS), AWS CLI v2, SAM CLI si es viable, navegador y pytest. No se necesita Docker para un paquete ZIP de Python puro; SAM local con emulación sí puede requerirlo, por lo que no es condición para las pruebas iniciales. No se necesita Node.js salvo que el empaquetado frontend elegido lo requiera.

```bash
python3.12 --version
git --version
aws --version
sam --version
```

Crear repositorio `wayahead` sin datos reales. Usar `main` estable y ramas breves por tarea si aportan valor. No incluir credenciales en comandos, capturas o archivos versionados. Autenticar AWS CLI con el mecanismo temporal autorizado para la cuenta, nunca con credenciales root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install boto3 pytest bandit pip-audit
aws sts get-caller-identity
```

Los comandos son orientativos; no se han ejecutado. Fijar versiones de dependencias tras comprobar compatibilidad y separar dependencias de ejecución de herramientas de desarrollo.

```text
wayahead/
  README.md
  .gitignore
  .env.example
  docs/                 # cinco especificaciones acordadas
  backend/
    handlers/           # api.py, scheduled.py
    services/           # inventory, alerts, simulation, support
    integrations/       # eol, nvd
    repositories/       # dynamodb, catalog_s3
    models/             # validation, versions
    requirements.txt
  frontend/
    index.html
    assets/js/
    assets/css/
  data/
    samples/            # solo ficticios
    catalogs/           # reglas públicas con referencias
  infrastructure/       # template.yaml propuesto
  tests/
```

Excluir `.venv/`, `.env`, archivos de credenciales, inventarios privados, logs, caches, `.aws-sam/` y archivos temporales. Los ejemplos de configuración no contienen valores secretos. Revisar también el historial Git antes de hacerlo público. Un archivo ignorado no elimina secretos de commits anteriores.

## 5. Fase 0 — Validación de cuenta y costos

- [ ] Confirmar tipo de plan, saldo de créditos, restricciones, región y acceso a Lambda, S3, DynamoDB, HTTP API, Cognito, Scheduler, Amplify, IAM y CloudWatch.
- [ ] Configurar MFA para acceso administrativo, identidad de desarrollo y presupuesto con alertas tempranas.
- [ ] Revisar cuotas de Lambda y costos de hosting, logs, almacenamiento y solicitudes; no activar plan de pago sin decisión explícita.
- [ ] Crear repositorio y entorno local.

Salida: matriz servicio/disponibilidad/costo previsto y una identidad de desarrollo operativa. Si algún servicio P0 no está habilitado, registrar el bloqueo y evaluar alternativa; no asumir que la cuenta permite todos los servicios.

## 6. Fase 1 — Pruebas de concepto

| ID | Prueba | Criterio de salida |
|---|---|---|
| POC-01 | EndOfLife.date con PHP y Moodle | Respuesta real, esquema identificado, fuente y fecha |
| POC-02 | NVD, consulta de un producto público | Aviso identificable, CPE verificado, rangos y referencias cuando existan |
| POC-03 | Comparación de versiones y BFS/DFS | Límites inclusivos/exclusivos, cadena de dependencias, ciclo y restricción desconocida |
| POC-04 | Lambda Python de prueba | Invocación correcta y logs sanitizados |
| POC-05 | DynamoDB y Cognito/HTTP API | Escritura condicional, autenticación correcta y rechazo de petición anónima |
| POC-06 | Scheduler con intervalo temporal de prueba | Invocación real sin sesión activa; restaurar frecuencia diaria |

Usar únicamente productos públicos y fixtures ficticios. Verificar los endpoints candidatos de 03-diseno-tecnico.md antes de programar adaptadores definitivos. Si una fuente falla, conservar la evidencia del fallo, implementar estados desconocidos y distinguir fixtures de información real. No declarar cumplidos RF-16, RF-17 o RF-21 por pruebas simuladas.

### Evidencia de fuentes — PHP y Moodle (12 de diciembre de 2026, Guatemala)

Se ejecutaron consultas HTTP reales a fuentes públicas, sin enviar inventarios ni datos privados. Los resultados siguientes validan las respuestas y el esquema de **POC-01** para PHP y Moodle, y **un caso** de POC-02 (un CVE; integración general pendiente). No prueban todavía el motor, la vigilancia programada ni la aplicación desplegada.

| Fuente y consulta | Resultado observado | Uso y límite |
|---|---|---|
| [PHP: versiones soportadas](https://www.php.net/supported-versions.php) | PHP 8.2 terminó soporte activo el 31-12-2024 y termina soporte de seguridad el 31-12-2026. | Fuente oficial para contrastar el ciclo. En diciembre de 2026 aún recibe correcciones críticas; no etiquetarlo simplemente como «sin soporte». |
| [EndOfLife.date API v1, PHP](https://endoflife.date/api/v1/products/php/) | HTTP exitoso; `schema_version: 1.2.1`; producto `php`; CPE `cpe:2.3:a:php:php`; rama 8.2 con `eoasFrom: 2024-12-31`, `eolFrom: 2026-12-31`, última versión indicada `8.2.36`. | API agregadora. El resultado incluye `generated_at`, `last_modified`, `releases`, `isEoas`, `isEol` y enlaces a la política oficial. Validar el esquema al consumirlo; no usar la última versión como recomendación automática. |
| [EndOfLife.date API v1, Moodle](https://endoflife.date/api/v1/products/moodle/) | HTTP exitoso; `schema_version: 1.2.1`; CPE `cpe:2.3:a:moodle:moodle`; rama 4.5 con soporte de seguridad hasta el 04-10-2027, última versión indicada `4.5.17` y campo `custom.supportedPhpVersions: 8.1 - 8.3`. | La API aporta una regla candidata, pero las reglas de compatibilidad deben contrastarse con Moodle antes de tratarlas como oficiales. |
| [Política oficial de PHP de Moodle](https://moodledev.io/general/development/policies/php) y [requisitos de Moodle 4.5](https://moodledev.io/general/releases/4.5) | Moodle 4.5 admite PHP 8.1, 8.2 y 8.3; PHP 8.4 se admite desde Moodle 5.0. | Regla verificable para simular PHP 8.4 con Moodle 4.5: bloqueo de compatibilidad documentado. La simulación debe revisar versión exacta de Moodle y otros requisitos antes de proponer una ruta. |
| [NVD CVE API 2.0: CVE-2024-4577](https://services.nvd.nist.gov/rest/json/cves/2.0?cveIds=CVE-2024-4577) | HTTP exitoso; un registro analizado. Para PHP 8.2: `versionStartIncluding: 8.2.0`, `versionEndExcluding: 8.2.20`; CPE `cpe:2.3:a:php:php:*:*:*:*:*:*:*:*`. La configuración principal usa `AND` con un CPE de Windows; la descripción añade Apache, PHP-CGI y determinadas páginas de códigos. | Una versión 8.2.19 coincide con el rango, pero **no** basta para afirmar afectación de una instalación. Si no se conocen las condiciones del entorno, clasificar como posible/desconocida. Hay una configuración adicional de Fedora en el registro; procesar el árbol completo o declarar cobertura parcial. |
| [Anuncio de PHP 8.2.20](https://news-web.php.net/php.announce/430) | El equipo de PHP identifica 8.2.20 como versión que aborda CVE-2024-4577 para esa rama. | La corrección está documentada para este CVE; no implica que toda actualización de PHP sea compatible ni libre de otros riesgos. |

Consultas reproducibles (solo productos e identificadores públicos):

```bash
curl -fsSL --max-time 20 'https://endoflife.date/api/v1/products/php/'
curl -fsSL --max-time 20 'https://endoflife.date/api/v1/products/moodle/'
curl -fsSL --max-time 20 'https://services.nvd.nist.gov/rest/json/cves/2.0?cveIds=CVE-2024-4577'
```

**Pendiente para integrar las fuentes:** implementar adaptadores con límite de respuesta, timeout, tratamiento de errores y cuotas; validar rangos y condiciones NVD contra fixtures; guardar fecha efectiva de consulta y estado de vigencia. El CVE de ejemplo corresponde a un contexto de Windows/PHP-CGI; para una demo de Moodle en Linux conviene seleccionar otro aviso verificable o mostrarlo claramente como posible con contexto incompleto. La compatibilidad de Moodle 4.5 con PHP 8.4 es el primer bloqueo documentado para probar POC-03.

### Evidencia de ejecución AWS — POC-04 (12 de diciembre de 2026, Guatemala)

Se creó la pila `wayahead-poc` desde `infrastructure/poc.yaml` en la región `us-east-2` del proyecto WayAhead. Contiene una Lambda Python 3.12 privada, un rol que solo permite escribir en su grupo de logs y un grupo de CloudWatch Logs con retención de 7 días. Una invocación con `{}` devolvió estado HTTP 200 y cuerpo `ok`. Se comprobó mediante CLI que la función tiene **0 URL públicas** y que la retención configurada es **7 días**. No recibe inventarios ni consulta fuentes externas. Esta prueba demuestra acceso y ejecución de Lambda, no el backend final ni la seguridad integral de la aplicación.

### Evidencia de API privada inicial — POC-05 parcial (12 de diciembre de 2026, Guatemala)

Se desplegó `wayahead-private-api` en `us-east-2` con DynamoDB, Cognito, HTTP API y Lambda. La tabla está `ACTIVE`, en modo `PAY_PER_REQUEST` y con cifrado SSE habilitado. Cognito permite crear usuarios solo desde administración. Las tres rutas iniciales (`GET /v1/inventory`, `POST /v1/inventory/import`, `POST /v1/simulations`) tienen autorizador JWT; la Lambda tiene **0 URL públicas**. El flujo de despliegue reproducible empaqueta el código local después de aplicar la plantilla (`python3 -m scripts.deploy_private_api`).

Prueba integral con dos usuarios ficticios temporales: petición anónima e ID token → 401; A importó inventario → 201; B no vio componentes de A y no pudo simular un ID de A → 404; A simuló el bloqueo Moodle/PHP → 200 sin modificar la versión registrada; segunda importación de A → 409. El script retiró los usuarios y datos; se verificaron **0 usuarios** y **0 items** en la tabla al terminar. Las pruebas locales suman 19 casos aprobados. No se enviaron datos reales ni se guardaron contraseñas o tokens en el repositorio.

**Limitación:** este incremento admite solo una importación inicial reducida y simulación; faltan edición, eliminación controlada, dashboard, vigilancia, frontend privado y prueba de sesión normal con PKCE. La prueba de aislamiento A/B cubre estas tres rutas, no todos los endpoints futuros. No habilitar inventarios reales ni cuentas públicas con este resultado parcial.

### Demo local con datos ficticios (12 de diciembre de 2026, Guatemala)

Se añadió una página local para mostrar el inventario ficticio y ejecutar simulaciones con el motor Python existente. El servidor escucha solo en `127.0.0.1`, expone exclusivamente archivos de la demo y dos rutas para datos ficticios, y no usa AWS ni la tabla privada. La página renderiza los datos como texto y muestra el resultado, las relaciones por revisar y la referencia de la regla documentada.

Se comprobó que la página responde, que simular PHP 8.4.0 devuelve un bloqueo con Moodle 4.5 sin modificar el inventario, y que versiones inválidas e IDs inexistentes devuelven 422. Las 19 pruebas existentes pasan. Esta demo aún no es una publicación en línea ni sustituye la autenticación PKCE para el espacio privado.

Para preparar la publicación, se separó la lógica de la demo en un servicio y un handler HTTP independientes. El paquete ZIP de la demo incluye solo el motor de simulación y archivos ficticios; una prueba confirma que no incluye el handler de la API privada ni su servicio de inventario. El servidor local usa el mismo servicio. Pasaron 23 pruebas locales y se repitió el caso PHP 8.4.0 con bloqueo y sin cambios al inventario.

### API de demo pública en AWS (12 de diciembre de 2026, Guatemala)

Se desplegó la pila `wayahead-public-demo` en `us-east-2` con una Lambda y HTTP API independientes de la API privada. Las rutas `GET /demo/inventory` y `POST /demo/simulate` son públicas y usan solo el ejemplo ficticio; la etapa tiene límite de 1 solicitud por segundo y ráfaga de 3. La Lambda no tiene Function URL directa, su rol solo permite `logs:CreateLogStream` y `logs:PutLogEvents` en su grupo de logs, y el grupo retiene registros 7 días. La plantilla se validó con CloudFormation antes de crear los recursos.

Prueba real: GET devolvió 200 y los tres componentes ficticios; POST con PHP 8.4.0 devolvió 200, un bloqueo y `inventory_modified: false`; una versión inválida devolvió 422. Las 23 pruebas locales siguieron pasando. En ese punto la página seguía solo en local, pendiente de configurar CORS y el hosting estático. No conectar esta API pública a la tabla de inventarios privados.

### Página pública en Amplify (12 de diciembre de 2026, Guatemala)

Se creó una aplicación Amplify Hosting de despliegue manual, sin conectar Git, con la rama `demo` y la página `https://demo.d1sb6d4cptbuuo.amplifyapp.com/`. El paquete estático incluye HTML, CSS, JavaScript, configuración con la URL de la API de demo y encabezados de seguridad. La API permite por CORS solo ese origen HTTPS, con métodos GET, POST y OPTIONS y encabezado `content-type`; la página tiene CSP limitada a sus archivos y a la API ficticia. El código y la configuración no incluyen la URL de la API privada ni credenciales.

Se verificó por HTTPS que la página y su configuración responden 200, que la CSP se entrega, que el preflight del origen permitido devuelve 204 con `Access-Control-Allow-Origin` exacto y que otro origen no recibe ese encabezado. En navegador se cargaron los tres componentes y una simulación mostró el resultado esperado para PHP 8.3.0. Se corrigieron textos que todavía decían «local» y se volvió a publicar. Pasaron 24 pruebas locales. El hosting estático aún no incorpora inicio de sesión ni inventarios privados; solo muestra el caso ficticio.

### Preparación del acceso privado con Cognito (12 de diciembre de 2026, Guatemala)

Se añadió al mismo User Pool un cliente de navegador separado del cliente de pruebas CLI, sin secreto, con flujo OAuth de código, retorno exacto a `/private.html` en el dominio Amplify y cierre de sesión hacia la página principal. Se creó un dominio Cognito con estilo predeterminado para el inicio de sesión administrado. El registro público permanece cerrado (`AllowAdminCreateUserOnly: true`). La API privada admite tokens de acceso de los dos clientes conocidos, conserva sus tres rutas con JWT y permite CORS solo desde el origen exacto de Amplify. La Lambda sigue sin Function URL pública.

La plantilla pasó la validación de CloudFormation y se desplegó. El endpoint de autorización con parámetros de código y PKCE respondió 200 en la página `/login` de Cognito, sin ingresar credenciales. Pasaron 25 pruebas locales. Se repitió la prueba real con usuarios ficticios A/B: petición sin token e ID token rechazados, inventario de A oculto a B, simulación ajena 404, bloqueo Moodle/PHP sin modificar inventario y segunda importación 409. El script retiró los usuarios y datos de prueba. En ese punto faltaba la pantalla privada y la prueba de sesión desde navegador; no se habían aceptado inventarios reales.

### Pantalla privada de prueba (12 de diciembre de 2026, Guatemala)

Se publicó `/private.html` en Amplify con una biblioteca OIDC fijada en `package-lock.json`. Usa Authorization Code con PKCE, guarda el estado temporal de la redirección en `sessionStorage` y conserva el usuario y sus tokens solo en memoria. La pantalla permite consultar el inventario propio, cargar únicamente el ejemplo ficticio y simular cambios sin almacenar datos en el navegador. El cierre de sesión limpia el estado local y redirige al endpoint de Cognito; un access token emitido puede seguir siendo válido hasta su vencimiento.

La página, su configuración y la biblioteca respondieron 200 por HTTPS. La API privada continuó respondiendo 401 sin sesión. Pasaron 25 pruebas locales y `npm audit` no reportó vulnerabilidades conocidas. En Chrome, el botón de ingreso redirigió a Cognito con `response_type=code`, `code_challenge_method=S256` y `state`. Se corrigió una CSP que bloqueaba la consulta de descubrimiento OIDC y se volvió a publicar.

Con autorización de la usuaria, se creó una cuenta ficticia temporal para probar el flujo completo en Chrome. Cognito devolvió a `/private.html`; la pantalla consultó el espacio vacío con su access token, importó solo el ejemplo ficticio, mostró los tres componentes y simuló PHP 8.4.0. El resultado fue «Cambio bloqueado» por Moodle y declaró que el inventario no se modificó. El cierre de sesión regresó a la demo pública. Se rechazaron las sugerencias de guardar la contraseña en el navegador. Después se eliminaron los dos items del espacio, la cuenta y el archivo temporal de credenciales; se verificaron **0 usuarios** en el pool, **0 items** en la tabla y ausencia del archivo. Aún faltan eliminación desde la aplicación, controles de operación para datos reales y pruebas de seguridad más amplias; no usar inventarios reales.

### Avisos de soporte privados (13 de diciembre de 2026, Guatemala)

Se agregó `GET /v1/alerts` con JWT a la API privada y una sección de avisos en la pantalla de Amplify. La Lambda lee el inventario del propietario y evalúa el soporte de PHP con la copia local de la política consultada el 12 de diciembre. Para Moodle y el tema ficticio indica cobertura desconocida. Cada resultado muestra la fecha de evaluación y, cuando corresponde, la fuente y su fecha de consulta. Este flujo se calcula al abrir la pantalla; no es vigilancia programada ni consulta en vivo.

Pasaron 26 pruebas locales, la compilación del frontend y la validación de CloudFormation. Tras el despliegue, la prueba real con dos cuentas ficticias confirmó 401 sin token, aviso de PHP para A, ausencia de avisos de A en el espacio de B y simulación sin modificar el inventario. La pantalla publicada respondió 200 con la nueva sección. Se retiraron las cuentas y registros de prueba y se verificaron 0 usuarios y 0 items. Sigue pendiente actualizar el catálogo desde fuentes externas de forma programada y evaluar vulnerabilidades con sus condiciones de aplicabilidad.

### Consulta programada de soporte PHP (13 de diciembre de 2026, Guatemala)

Se añadió una Lambda separada que consulta únicamente la API v1 pública de PHP en EndOfLife.date. Valida esquema, producto, enlace a la política oficial, ramas y fechas antes de guardar un catálogo reducido bajo una clave compartida de DynamoDB. Su rol permite escribir solo esa clave y sus propios logs; no lee inventarios. La API privada usa el último catálogo guardado y muestra fecha de consulta y advertencia después de dos días sin actualización. Si la fuente falla o devuelve datos inválidos, la Lambda no reemplaza el catálogo anterior.

La plantilla de EventBridge Scheduler se validó y se desplegó primero con el horario desactivado. Una invocación manual consultó 24 ramas y guardó fecha 2026-12-13. Pasaron 31 pruebas locales y la prueba real con dos usuarios confirmó que la API lee el catálogo actualizado sin exponer avisos entre cuentas. Los usuarios y sus registros ficticios se retiraron. Después se activó el horario `cron(0 12 * * ? *)` en UTC y se verificó su estado `ENABLED`. La primera ejecución automática aún no se ha observado; la cobertura de NVD y de otros productos sigue fuera de este incremento.

### Eliminación del inventario de prueba (13 de diciembre de 2026, Guatemala)

Se añadió `DELETE /v1/inventory` con JWT, revisión esperada y borrado atómico de META e INVENTORY. La pantalla pide confirmación antes de llamar la ruta y conserva la cuenta Cognito. El permiso de escritura de la Lambda API se limitó a claves `USER#*`; no puede modificar la clave del catálogo compartido. La ruta permite reiniciar el ejemplo ficticio tras eliminarlo. No existen alertas personales persistidas en este incremento, y la Lambda programada solo modifica el catálogo compartido, por lo que no puede regenerar el inventario borrado.

Pasaron 32 pruebas locales y la plantilla de CloudFormation se validó. En AWS se comprobó que B no puede eliminar el inventario de A (404), que una revisión incorrecta se rechaza (409), que A sí puede eliminarlo y después ve su espacio vacío. Las cuentas temporales se retiraron. La cuenta `prueba-wayahead` de la usuaria permaneció confirmada y su inventario ficticio no se modificó. La pantalla publicada incluye el botón de eliminación. Este control es necesario, pero aún no basta para recibir inventarios reales de organizaciones.

### Importación CSV reducida con datos ficticios (13 de diciembre de 2026, Guatemala)

Se añadió una plantilla de nueve columnas y un parser local fijado en `papaparse@5.7.1`. El navegador limita el archivo a 500 000 bytes, exige UTF-8, encabezados exactos y hasta 500 filas, y rechaza valores de fórmula y caracteres de control. Muestra cantidades antes de confirmar y envía únicamente JSON a la ruta de importación existente. El backend vuelve a validar estructura, IDs y relaciones. La plantilla se convirtió y pasó el validador Python con 1 servidor, 1 sistema, 3 componentes y 2 dependencias. Pasaron 32 pruebas Python, cuatro pruebas JavaScript y `npm audit` no reportó vulnerabilidades conocidas. En AWS, dos cuentas ficticias temporales probaron el JSON obtenido del CSV: A importó y simuló, B no vio ni eliminó los datos de A, y ambas cuentas se retiraron. Amplify publicó el formulario y sirvió la plantilla con HTTP 200 y `text/csv`; la cuenta de prueba de la usuaria siguió confirmada e intacta. La pantalla sigue indicando que solo se usen datos ficticios. El CSV completo de la especificación y la entrada de infraestructura organizacional continúan pendientes de controles adicionales.

### Ejemplo demo-lms anonimizado (13 de diciembre de 2026, Guatemala)

La usuaria autorizó mostrar públicamente un ejemplo ficticio o anonimizado con Ubuntu 22.04.5 LTS, Moodle 4.0.12, MariaDB 10.6.22, PHP 7.4.33, Edumy 4.0.2 como tema y Botones como plugin de rama 4.x con versión interna 2022020801. Se preparó `data/samples/demo_lms.json` y la plantilla CSV de once columnas. El modelo conserva el tipo y la versión interna; admite versiones textuales para componentes sin cobertura y evita convertir `4.x` en una versión exacta. Las dependencias de Edumy y Botones se muestran como relaciones sin afirmar compatibilidad.

La regla Moodle 4.0.12/PHP se contrastó con la documentación oficial de Moodle: PHP 8.0 se admite desde Moodle 4.0.2, mientras PHP 8.1 requiere Moodle 4.1.2 o posterior. La simulación de PHP 8.1.0 da un bloqueo documentado y dos relaciones indirectas con compatibilidad por verificar. PHP 7.4 está fuera de soporte según la página oficial de ramas retiradas de PHP. Se mantuvo la versión interna de Botones separada de su rama `4.x` y se añadió el tipo de Edumy y Botones sin afirmar compatibilidad. Pasaron 36 pruebas Python y cuatro de CSV.

La API pública desplegada devolvió los seis componentes anonimizados y la simulación PHP 8.1.0 respondió `blocked` con un bloqueo de Moodle y dos relaciones desconocidas. La prueba privada con dos cuentas ficticias importó el JSON convertido desde la nueva plantilla, comprobó aislamiento, simulación y eliminación; las cuentas temporales se retiraron. Amplify publicó la página y la plantilla de once columnas, ambas comprobadas por HTTPS. La cuenta `prueba-wayahead` de la usuaria permaneció confirmada y su inventario previo no se modificó.

## 7. Fase 2 — Motor local e inventario

- [ ] Implementar validadores de dominio y JSON, IDs internos, referencias y límites.
- [ ] Crear plantilla CSV de tipos SERVER, SYSTEM, COMPONENT y DEPENDENCY conforme al diseño técnico; parser en navegador y conversión a JSON.
- [ ] Implementar importación inicial únicamente en inventario vacío, altas, ediciones, retiro y eliminación controlada.
- [ ] Implementar normalizadores de soporte y avisos con trazabilidad y cobertura.
- [ ] Implementar comparadores por producto, estados de afectación y soporte, deduplicación de hallazgos.
- [ ] Implementar BFS/DFS, reglas de compatibilidad y simulación de solo lectura.
- [ ] Preparar catálogo mínimo de reglas verificadas con URL, alcance, versión y fecha; distinguir restricciones declaradas por usuario de documentación oficial.

Salida: pruebas locales de importación válida/inválida, identificación de un riesgo, simulación de un bloqueo y cambio de versión que produce reevaluación. Usar librería estándar Python para grafos y JSON; NetworkX y Chart.js quedan opcionales. No incorporar OpenPyXL.

## 8. Fase 3 — Infraestructura y backend seguro

Orden de provisión propuesto:

1. Crear roles IAM separados y grupos de logs con retención limitada.
2. Crear tabla DynamoDB bajo demanda y bucket S3 privado con cifrado y bloqueo público.
3. Crear Cognito User Pool, cliente público sin secreto, usuarios de prueba y URLs exactas de callback/logout.
4. Desplegar Lambda API y Lambda vigilancia, sin URL pública directa.
5. Configurar HTTP API con autorizador JWT y rutas privadas, CORS restringido y límites.
6. Configurar Scheduler con rol que solo invoque la función de vigilancia. Mantenerlo desactivado hasta completar pruebas.
7. Configurar Amplify Hosting y actualizar callbacks y origen permitido con URL definitiva.

Usar una plantilla SAM versionada cuando sea posible, complementando por consola las configuraciones que no convenga automatizar durante la hackatón. Documentar toda configuración manual reproducible. Evitar VPC/NAT, EC2 y recursos permanentes no necesarios.

Implementar repositorios y endpoints de 03-diseno-tecnico.md. Mantener inventario agregado y META con revision/epoch, condiciones optimistas, importación atómica y hallazgos condicionados a revisión vigente. No aceptar owner_id del cliente; derivarlo de sub verificado. Aplicar Cache-Control: no-store en datos privados. Probar dos identidades A/B antes de conectar formularios reales.

Comandos orientativos, solo tras crear y revisar plantilla y confirmar costos:

```bash
sam validate --template-file infrastructure/template.yaml
sam build --template-file infrastructure/template.yaml
sam deploy --guided
```

Salida: API autorizada, persistencia comprobada tras nueva sesión, operaciones cruzadas rechazadas y recursos privados. Registrar región, stack y outputs no sensibles.

## 9. Fase 4 — Frontend e integración

| Pantalla | Implementación mínima |
|---|---|
| Acceso | Login/logout administrado Cognito con PKCE, acceso a demo aislada |
| Dashboard | Resumen, alertas, cobertura, última revisión y estado de fuentes |
| Mi infraestructura | Lista jerárquica, plantilla CSV, importación inicial y formularios reutilizables |
| Inteligencia tecnológica | Hallazgos, evidencia, estado de afectación, corrección documentada cuando exista |
| Simulador | Selección de componente y versión objetivo, bloqueos, incertidumbre y pasos de revisión |

Priorizar texto legible y navegación clara. No usar HTML de fuentes directamente; renderizar con textContent, validar enlaces HTTPS, aplicar CSP y revisar sesiones según 04-seguridad.md. No almacenar inventario ni tokens en localStorage por defecto. Demo con fixtures aislados sin acceso a tabla privada; si necesita backend, usar entrada fija y permisos independientes.

Salida: flujo completo en navegador, incluidos errores y estados vacíos. No dedicar tiempo a gráficas avanzadas antes de comprobar el flujo.

## 10. Fase 5 — Vigilancia automática

- [ ] Consultar catálogo centralizado por productos predefinidos, no por inventario empresarial.
- [ ] Guardar instantáneas y manifiesto S3; preservar datos válidos ante fallos y declarar antigüedad/cobertura.
- [ ] Reevaluar inventarios con revisión vigente, idempotencia y límite de ejecución.
- [ ] Comprobar que un cambio de versión permite reevaluación manual sin consulta externa redundante.
- [ ] Probar invocación real de Scheduler con frecuencia temporal corta, luego configurar 24 horas.
- [ ] Repetir ejecución: sin duplicados, sin alertas obsoletas vigentes, sin restaurar datos eliminados.

Salida: evidencia de hallazgo generado o actualizado sin sesión de usuario. Si falla la programación, mantener revisión manual como contingencia y declarar RF-21 pendiente; no presentarla como vigilancia automática funcional.

## 11. Fase 6 — Pruebas y puerta de publicación

Ejecutar T01–T10 del diseño técnico, CA-01–CA-13 de requerimientos y SEC-01–SEC-19 de seguridad. Priorizar pruebas críticas desde cada incremento, no solo al final. Registrar resultados en README o evidencia técnica sanitizada, evitando crear nuevas especificaciones dispersas.

| Grupo | Comprobación indispensable |
|---|---|
| Funcional | Importación inicial atómica, registro manual, persistencia, versión actualizada, alerta, simulación sin cambios |
| Fuentes | Aviso y soporte verificables, cobertura desconocida, timeout y catálogo antiguo |
| Seguridad | Tokens inválidos, usuario A/B, IDs manipulados, XSS, JSON/CSV inválidos, eliminación durante vigilancia |
| AWS | S3 privado, cifrado, IAM mínimo, HTTPS, CORS, logs sin datos sensibles, límites y consumo |
| Entrega | Demo aislada y accesible, repositorio sin secretos, links y video |

```bash
python -m pytest -q
bandit -r backend
pip-audit -r backend/requirements.txt
gitleaks git --redact
```

Instalar Gitleaks por un mecanismo oficial y verificar sintaxis según versión. Revisar dependencias JavaScript, IAM Access Analyzer y, si hay tiempo, OWASP ZAP sobre entorno propio autorizado. No interpretar un escaneo limpio como certificación de seguridad.

**Puerta obligatoria:** si autenticación, aislamiento, permisos, protección de entradas, eliminación o límites críticos no se comprueban, publicar solo demo ficticia aislada; no habilitar registro público ni inventarios reales. Si la demo misma tiene un fallo crítico, corregirlo antes de publicar.

Registro mínimo de evidencia:

| Fecha UTC | Commit | Caso | Resultado | Evidencia sanitizada | Acción pendiente |
|---|---|---|---|---|---|
| Pendiente | — | POC-01 | No ejecutado | — | Consultar fuente |

## 12. Cronograma y prioridades

Plan ajustado a la noche del viernes 11 de diciembre, aproximadamente 23:07 en Guatemala. Los bloques son orientativos, no estimaciones garantizadas. Reservar margen y descanso; confirmar hora exacta de entrega.

| Día | Trabajo prioritario | Puerta de salida |
|---|---|---|
| Viernes 11, noche | Entorno, cuenta AWS, presupuesto, repositorio; primeras consultas si es viable | Bloqueos identificados |
| Sábado 12, mañana | PoC, fixtures, validadores, comparadores y grafo | Motor local probado |
| Sábado 12, tarde | Persistencia, Cognito, API y autorización | Flujo privado mínimo |
| Sábado 12, noche | Frontend funcional básico e integración | Inventario persistido y editable |
| Domingo 13, mañana | Fuentes reales, alertas, simulador y Scheduler | Flujo vertical completo |
| Domingo 13, tarde | Pruebas integrales, seguridad, despliegue y medición | Demo segura publicada |
| Domingo 13, noche | README, arquitectura, video y revisión de enlaces | Entregables preparados |
| Lunes 14 | Margen para correcciones y envío antes del cierre oficial | Confirmación de entrega |

P0: seguridad, inventario, fuentes verificadas, alertas, simulación, vigilancia y demo online. P1/P2 solo tras superar P0: mejoras visuales, cobertura adicional, historial y otras mejoras según 02-requerimientos.md. No incorporar conciliación masiva CSV, notificaciones por correo, roles empresariales ni IA generativa durante este fin de semana.

Si el tiempo es insuficiente, conservar un flujo demostrable con cobertura reducida antes que intentar todos los productos. Registrar cada incumplimiento P0 explícitamente. La planificación no constituye confirmación de que todo podrá implementarse.

## 13. Control de costos y operación

Configurar alertas de presupuesto según créditos disponibles. AWS Budgets no es un límite duro. Mantener una región, tabla on-demand, dos Lambdas, catálogo compartido y Scheduler diario; usar límites iniciales de 03-diseno-tecnico.md (API 2 solicitudes/s y ráfaga 5, Lambda API 15 s, vigilancia 120 s, logs 7 días), ajustando por pruebas y cuotas. Evitar sondeos frecuentes y consultas externas por usuario. Revisar consumo al terminar cada bloque, especialmente durante pruebas del Scheduler.

Antes de entregar, comprobar que el sitio permanece accesible durante la evaluación. Después de que termine la evaluación, desactivar Scheduler y retirar recursos que no se necesiten; revisar stacks, buckets y logs retenidos y confirmar que no quedan costos inesperados. No eliminar recursos necesarios mientras la evaluación esté pendiente.

## 14. README y entrega

El README será el punto de entrada público: problema, reto, propuesta de valor, enlace demo, instrucciones reproducibles, arquitectura, servicios AWS y su función, fuentes y cobertura, controles comprobados, pruebas, limitaciones y costos observados. Los cinco documentos permanecen como especificación interna del repositorio público, sin datos sensibles.

Entregables previstos según 01-proyecto.md: repositorio público con README, aplicación funcional publicada, explicación de arquitectura/uso AWS y video de máximo cinco minutos. Confirmar formulario, horario y requisitos oficiales antes del envío.

### Guion propuesto del video (4 min 40 s)

| Tiempo | Contenido |
|---|---|
| 0:00–0:35 | Problema cotidiano y propuesta de valor |
| 0:35–1:20 | Importación CSV y registro de infraestructura ficticia |
| 1:20–2:10 | Alerta personalizada, fuente y evidencia de vigilancia programada |
| 2:10–3:05 | Simulación, incompatibilidad y ruta de acción |
| 3:05–3:40 | Actualización de versión y reevaluación |
| 3:40–4:20 | Arquitectura AWS y seguridad |
| 4:20–4:40 | Impacto medido, limitaciones y cierre |

Mostrar solo funcionalidades efectivamente implementadas. Identificar fixtures, datos reales de fuentes públicas y resultados de pruebas. No mostrar tokens, inventario real ni identificadores sensibles. Comprobar duración final, audio, enlaces y permisos de visualización.

## 15. Medición de productividad

Seleccionar un caso ficticio reproducible y comparar la investigación manual frente a WayAhead: identificar si una versión está afectada, encontrar evidencia y evaluar una dependencia. Medir con cronómetro los mismos pasos y registrar fuentes, duración, condiciones y resultado. Calcular reducción porcentual = (tiempo manual − tiempo asistido) / tiempo manual × 100, si tiempo manual > 0. No generalizar una medición individual a todas las empresas ni inventar resultados. Esta prueba corresponde a CA-13/T10.

## 16. Decisiones y pendientes

La planificación, uso de SAM, orden de implementación, bloques horarios y guion son propuestas de ejecución. No se han ejecutado PoC, auditorías ni despliegues; tampoco se han confirmado costos, disponibilidad de servicios, endpoints, cuotas ni hora oficial de cierre. Validar estos puntos primero. Las especificaciones 01–04 prevalecen sobre simplificaciones accidentales del plan; cualquier ajuste de alcance debe quedar documentado.

**Siguiente acción:** validar cuenta AWS y presupuesto, crear entorno local y ejecutar POC-01 a POC-04; avanzar a persistencia y autenticación solo con resultados registrados.
