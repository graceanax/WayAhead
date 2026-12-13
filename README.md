# WayAhead

**Conoce antes de actuar.** Una aplicación para explorar el impacto de un cambio de versión antes de actualizar una plataforma. Proyecto del reto de productividad laboral de la hackathon AWS desde Cero 2026.

## El problema y la propuesta

Investigar una actualización suele exigir revisar versiones, dependencias, ciclos de soporte y documentación en varios sitios. WayAhead busca reunir ese contexto para ayudar a planificar el mantenimiento. La aplicación no inspecciona servidores ni ejecuta actualizaciones.

La versión publicada contiene dos servidores ficticios. `demo-lms` mantiene Moodle 4.0.12, PHP 7.4.33, MariaDB 10.6.22, Edumy 4.0.2 y Botones 4.x (versión interna 2022020801). `demo-tienda` contiene WordPress 7.1.5, WooCommerce, Elementor, Wordfence y WP Mail SMTP 4.10.0. La usuaria confirmó que los datos de Moodle están inventados o anonimizados y autorizó mostrarlos; los datos de WordPress se crearon para esta demostración. Para PHP y Moodle, los selectores consultan publicaciones oficiales. Moodle incluye versiones anteriores para simular etapas de migración y las marca como sin soporte. El simulador local consulta WordPress.org para mostrar la versión estable de WordPress y las fichas de WooCommerce, Elementor, Wordfence y WP Mail SMTP. El catálogo se conserva hasta una hora. Si la ficha corresponde a otra versión, queda pendiente verificar la compatibilidad. Una versión superior a la probada por el autor genera una advertencia. La simulación no modifica el inventario ni garantiza que una actualización funcione sin pruebas.

## Probar la demo

- [Demo pública](https://demo.d1sb6d4cptbuuo.amplifyapp.com/): prueba Moodle 4.5 o WP Mail SMTP en los dos servidores. La actualización de SMTP muestra un caso sin bloqueos conocidos y exige respaldo y prueba del correo. No requiere cuenta.
- [Espacio privado de prueba](https://demo.d1sb6d4cptbuuo.amplifyapp.com/private.html): requiere una cuenta creada por administración. Si ya guardaste el ejemplo anterior, usa **Usar el ejemplo de Moodle y WordPress** para sustituirlo después de confirmar. Permite importar el CSV de prueba. No acepta inventarios reales.

El código de la demo está en `frontend/`, el ejemplo público en `data/samples/demo_infra.json` y el motor en `backend/services/`.

## Qué funciona hoy

| Parte | Estado comprobado |
|---|---|
| Demo pública | Página en Amplify, API pública con datos de ejemplo autorizados y simulación sin cambios persistentes. |
| Acceso privado | Inicio de sesión con Cognito mediante código de autorización y PKCE; registro público cerrado. |
| Inventario privado | Importación del ejemplo o de un CSV con varios servidores y aplicaciones, reemplazo confirmado, lectura limitada al propietario y eliminación desde la pantalla. |
| Simulación privada | Evalúa dependencias y restricciones conocidas sin modificar la versión guardada. |
| Ruta de acciones | Para el ejemplo Moodle 4.0 propone una prueba por etapas: Moodle 4.1, revisión de Edumy, PHP temporal, Moodle 4.5 con Botones y PHP final con soporte. Se puede simular por separado Moodle 4.1.22 como paso temporal. Los pasos de respaldo enlazan las guías oficiales de Moodle y WordPress. |
| Investigación asistida | Un resumen del ejemplo Moodle 4.5 se preparó con Bedrock Nova Micro a partir de hechos contrastados en fuentes públicas. Se muestra con fecha y enlaces dentro del impacto; no se ejecuta una invocación nueva por visita. La ruta privada de investigación de fragmentos aportados sigue disponible en la API, pero se retiró de la pantalla para simplificarla. |
| Avisos de soporte | El catálogo de PHP y la ruta de avisos siguen disponibles en la API; los avisos generales se retiraron de la pantalla para centrarla en el cambio seleccionado. |
| Pruebas de aislamiento | Dos usuarios ficticios no pudieron leer ni simular datos del otro; los datos de prueba se eliminaron. |

La actualización programada cubre solo el soporte de PHP mediante EndOfLife.date. La [plantilla CSV reducida](frontend/inventory-template.csv) muestra dos servidores y dos aplicaciones. Se procesa en el navegador y se envía JSON validado; el archivo original no se guarda en AWS. Los campos avanzados del CSV de la especificación, las alertas de vulnerabilidades, el registro y la edición manual y la cobertura de soporte de otros productos siguen pendientes. El aviso de Edumy aclara que el proveedor ofrece actualizaciones por suscripción, pero que la versión instalada no tiene compatibilidad confirmada con el Moodle objetivo; si no existe actualización compatible, propone probar Boost. Un resultado sin bloqueos conocidos no garantiza compatibilidad ni seguridad.

## Arquitectura desplegada

```mermaid
flowchart LR
    A[Visitante] --> B[Amplify Hosting]
    B --> C[API pública]
    C --> D[Lambda de demo]
    D --> E[Ejemplo autorizado y reglas locales]
    F[Usuario de prueba] --> B
    B --> G[Cognito]
    B --> H[API privada con JWT]
    H --> I[Lambda privada]
    I --> J[DynamoDB]
    I --> N[Amazon Bedrock Nova Micro]
    K[EventBridge Scheduler] --> L[Lambda de actualización]
    L --> M[EndOfLife.date: PHP]
    L --> J
```

La demo pública y la API privada usan Lambdas y APIs separadas. La Lambda pública no tiene permisos sobre DynamoDB. La API privada obtiene la identidad del token validado por API Gateway y usa esa identidad para acceder al inventario correspondiente.

| Servicio AWS | Uso actual |
|---|---|
| Amplify Hosting | Publica las páginas estáticas mediante despliegue manual. |
| API Gateway HTTP API | Expone las rutas públicas y privadas; las privadas exigen JWT. |
| Lambda | Ejecuta la demo y la lógica privada en funciones separadas. |
| Cognito | Administra el inicio de sesión de las cuentas de prueba. |
| DynamoDB | Guarda el inventario privado de prueba con cifrado en reposo. |
| Amazon Bedrock | Nova Micro preparó el resumen documentado del ejemplo Moodle; la API privada conserva una ruta limitada para analizar fragmentos aportados por el usuario. |
| CloudWatch Logs | Conserva registros de las funciones con retención configurada de siete días. |
| EventBridge Scheduler | Ejecuta una consulta diaria del soporte público de PHP. |

## Seguridad y alcance de la prueba

La página pública solo usa el ejemplo autorizado. En la parte privada se comprobaron rechazo de solicitudes sin token, aislamiento entre dos identidades, validación del inventario y límites de entrada. La tarea programada consulta una URL fija y no lee inventarios privados; su rol solo puede escribir el registro compartido del catálogo. Los tokens de la pantalla privada se mantienen en memoria; el estado temporal de la redirección se guarda en `sessionStorage`. El acceso desde el navegador se restringe al origen configurado y las respuestas privadas indican `no-store`.

El análisis visible de Bedrock está guardado para el caso ficticio Moodle 4.0.12 → 4.5 y no envía inventarios privados al modelo. Se generó con el script `scripts/generate_demo_insight.py` a partir de hechos de fuentes públicas, se revisó antes de publicarlo y se muestra con fecha. Para otras versiones no se presenta como si la IA las hubiera investigado. La ruta privada de investigación acepta fragmentos pegados por el usuario, exige inicio de sesión y admite tres consultas por cuenta al día; no se invoca desde la pantalla actual. El reemplazo del ejemplo guardado exige una acción y confirmación de la persona; no se realiza automáticamente.

Estas pruebas cubren el flujo actual, no una auditoría completa. La eliminación del inventario de prueba ya funciona y se comprobó con dos identidades, pero faltan pruebas y controles para aceptar infraestructura de una organización. No cargues IP, dominios internos, contraseñas ni datos de una empresa. El cierre de sesión no revoca de inmediato un token ya emitido.

La importación CSV solo aparece cuando el espacio está vacío. La pantalla permite revisar el número de registros antes de confirmar. Si ya cargaste el ejemplo de demostración, puedes eliminarlo desde tu espacio para probar la plantilla; esa acción no borra tu cuenta. Usa únicamente datos inventados durante esta fase.

## Ejecutar en local

Se necesita Python 3. La demo local usa solo la biblioteca estándar y datos ficticios:

```bash
python3 -m scripts.serve_demo
```

Abre `http://127.0.0.1:8765`. Este servidor local muestra la demo pública; la pantalla privada de prueba se usa en el enlace de Amplify.

Para ejecutar las pruebas:

```bash
python3 -m unittest discover -s tests -q
```

Para generar el JavaScript de la pantalla privada se necesita Node.js y npm:

```bash
npm ci
npm run build:private
npm run test:csv
```

El archivo generado `frontend/private.bundle.js` está ignorado por Git. No coloques credenciales AWS ni tokens en el repositorio.

## Despliegue

La infraestructura está descrita en `infrastructure/public-demo.yaml` e `infrastructure/private-api.yaml`. Los scripts `scripts/deploy_demo.py` y `scripts/deploy_private_api.py` empaquetan el backend y despliegan las pilas con AWS CLI. Ambos reciben `--profile`, `--region` y `--origin` para configurar el origen HTTPS permitido. `scripts/deploy_frontend.py` publica en una aplicación y rama de Amplify ya creadas; necesita las URL de ambas APIs y la configuración pública del cliente de Cognito. Consulta `--help` en cada script para ver sus argumentos. El despliegue de Amplify es manual y no se activa al hacer un commit.

`infrastructure/support-refresh.yaml` y `scripts/deploy_support_refresh.py` describen la Lambda de consulta y su horario. El horario se crea desactivado por defecto; tras probar una ejecución manual se activa con `--schedule-state ENABLED`. La tarea guarda solo las fechas de soporte de PHP en un registro compartido de DynamoDB. EndOfLife.date es una fuente agregadora: usa también la política oficial enlazada en los avisos.

Antes de desplegar en otra cuenta, revisa las plantillas, cuotas, permisos y costos de cada servicio. No hay una medición consolidada de costos de esta prueba; los créditos de la cuenta gratuita no son un límite de gasto técnico.

## Fuentes y documentación

La regla del caso se contrastó con la [política de PHP de Moodle](https://moodledev.io/general/development/policies/php) y los [requisitos de Moodle 4.0](https://moodledev.io/general/releases/4.0). Las versiones disponibles se consultan en las [publicaciones oficiales de PHP](https://www.php.net/releases/) y las [descargas de Moodle 4.5 LTS](https://download.moodle.org/releases/security/); el estado de soporte de PHP se consulta mediante la [API v1 de EndOfLife.date](https://endoflife.date/api/v1/products/php/) y se enlaza con la [política oficial de PHP](https://www.php.net/supported-versions.php). La compatibilidad de la versión interna de [Botones](https://marketplace.moodle.com/plugins/format_buttons/versions) se obtuvo de Moodle Marketplace. La [documentación de Edumy](https://demo.createdbycocoon.com/moodle/edumy/documentation/) no confirma la combinación futura de versiones. También se estudió un registro de ejemplo de [NVD](https://nvd.nist.gov/vuln/detail/CVE-2024-4577), pero no hay vigilancia automática de vulnerabilidades.

La especificación, decisiones de seguridad y evidencia de las pruebas están en [`docs/`](docs/). Los datos de la demo son inventados y sus resultados deben confirmarse con la documentación original antes de tomar una decisión de mantenimiento.
