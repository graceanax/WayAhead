# WayAhead

> Conoce antes de actuar.

## 1. Información general

| Elemento | Definición |
|---|---|
| Proyecto | WayAhead |
| Eslogan | Conoce antes de actuar. |
| Eslogan en inglés | Know before you act. |
| Evento | Hackathon AWS desde Cero 2026 |
| Reto | 5 – Productividad laboral |
| Modalidad | Individual |
| Producto | Aplicación web de vigilancia tecnológica preventiva y apoyo a decisiones de mantenimiento |
| Fecha de entrega prevista | 14 de diciembre de 2026 |
| Versión del documento | 1.0 |
| Fecha | 11 de diciembre de 2026 |
| Estado | Alcance funcional acordado; viabilidad técnica pendiente de validación |

## 2. Resumen ejecutivo

WayAhead es una aplicación web que ayuda a profesionales de tecnología a identificar riesgos y novedades relevantes para su infraestructura, comprender las posibles consecuencias de una actualización y evaluar alternativas antes de ejecutar cambios.

La plataforma conserva un inventario privado de servidores, sistemas, tecnologías, versiones y dependencias. Consulta fuentes externas de información tecnológica y relaciona los hallazgos con los componentes registrados, generando alertas personalizadas incluso cuando el usuario no está conectado. Mediante un simulador, permite evaluar restricciones de compatibilidad y presentar rutas de acción fundamentadas en la evidencia disponible.

WayAhead no accede directamente a servidores ni ejecuta cambios en ellos. Su propósito es reducir el tiempo dedicado a investigar, contrastar y organizar información para tomar decisiones de mantenimiento.

## 3. Planteamiento del problema

Los administradores de tecnología deben revisar numerosas fuentes para conocer vulnerabilidades, actualizaciones, cambios de soporte y requisitos de compatibilidad. Un aviso de seguridad por sí solo no responde si una instalación concreta está dentro del rango afectado, qué otros sistemas dependen del componente o qué consecuencias tendría actualizarlo.

En organizaciones con recursos limitados, aplicaciones antiguas, complementos comerciales y desarrollos personalizados, una actualización puede estar condicionada por dependencias que impiden adoptar inmediatamente una versión posterior. La investigación manual y repetitiva retrasa la identificación de riesgos y dificulta priorizar acciones.

### Pregunta central del proyecto

**¿Cómo podemos reducir el tiempo que un profesional de tecnología dedica a identificar riesgos relevantes para su infraestructura y evaluar alternativas de mantenimiento antes de realizar cambios?**

## 4. Justificación y alineación con el reto

WayAhead se orienta al reto de productividad laboral porque automatiza parte de una actividad recurrente del trabajo tecnológico: recopilar información, determinar su relevancia y analizar alternativas de mantenimiento. No se plantea como un antivirus, un escáner activo de infraestructura ni una plataforma de respuesta a incidentes.

Su contribución consiste en convertir información tecnológica dispersa en hallazgos contextualizados y accionables, sin eliminar la necesidad de criterio profesional, pruebas controladas y validación de la documentación original.

El uso de AWS permite publicar la aplicación, proteger y conservar inventarios, procesar información externa y programar revisiones sin que el usuario deba mantener un servidor propio o tener la aplicación abierta.

## 5. Objetivos

### 5.1. Objetivo general

Desarrollar una aplicación web sobre AWS que facilite el mantenimiento tecnológico preventivo mediante vigilancia personalizada, análisis de dependencias y simulación de cambios, reduciendo el esfuerzo manual de investigación y apoyando decisiones fundamentadas.

### 5.2. Objetivos específicos

1. Centralizar el inventario tecnológico de forma privada, mediante importación inicial CSV y registro manual.
2. Permitir actualizar versiones y agregar servidores, sistemas, componentes y dependencias sin volver a cargar el inventario completo.
3. Recopilar periódicamente información externa sobre vulnerabilidades, versiones y ciclos de soporte para las tecnologías cubiertas.
4. Relacionar hallazgos documentados con las versiones y sistemas registrados.
5. Identificar dependencias directas e indirectas y evaluar restricciones conocidas frente a una versión objetivo.
6. Presentar alternativas de acción con referencias, limitaciones y niveles de incertidumbre explícitos.
7. Proteger la información empresarial mediante autenticación, autorización, minimización de datos y controles de seguridad desde el diseño.
8. Evaluar la utilidad del producto mediante una comparación del esfuerzo requerido para resolver un caso de mantenimiento con y sin WayAhead.

## 6. Público objetivo

- Administradores de sistemas y plataformas web.
- Profesionales y departamentos de informática.
- Consultores y responsables de mantenimiento tecnológico.
- Pequeñas y medianas organizaciones con recursos técnicos limitados.

Para el MVP se utilizará un único perfil funcional: profesional de tecnología con una cuenta y un espacio de trabajo privado. No se implementará administración de organizaciones compartidas, equipos ni roles empresariales avanzados.

## 7. Propuesta de valor

**WayAhead transforma información tecnológica dispersa en alertas relevantes y rutas de acción fundamentadas, considerando el inventario y las dependencias de cada usuario antes de realizar cambios.**

| Pilar | Propósito |
|---|---|
| Detectar | Identificar avisos, riesgos de soporte y novedades relevantes. |
| Comprender | Determinar qué componentes y sistemas podrían verse afectados y por qué. |
| Simular | Evaluar una modificación sin alterar la infraestructura ni el inventario real. |
| Decidir | Presentar restricciones, alternativas y acciones respaldadas por evidencia. |

La diferenciación propuesta está en conectar vigilancia, contexto del inventario y análisis previo al cambio en un mismo flujo de trabajo. No se afirma que estas capacidades sean inéditas en el mercado ni que garanticen una actualización exitosa.

## 8. Alcance del producto mínimo viable (MVP)

### 8.1. Módulos funcionales

| Módulo | Alcance indispensable |
|---|---|
| Acceso seguro | Inicio y cierre de sesión; espacio privado por usuario; autorización de acceso a sus propios datos. |
| Dashboard | Resumen de infraestructura, alertas personalizadas, estado de soporte, evidencia y fecha de revisión. |
| Mi infraestructura | Importación inicial CSV, registro manual de servidores, sistemas y componentes, edición de versiones y registro de dependencias. |
| Inteligencia tecnológica | Consulta de fuentes externas, vigilancia programada, comparación de versiones afectadas y consulta de fuentes originales. |
| Simulador | Selección de componente y versión objetivo, evaluación de dependencias y restricciones, identificación de bloqueos y presentación de acciones sugeridas. |

### 8.2. Inventario y persistencia

El inventario se organiza mediante servidores identificados por alias, sistemas, componentes y relaciones de dependencia. Un servidor puede alojar varios sistemas y un componente puede estar relacionado con más de un sistema. Los registros tendrán identificadores internos estables; una tecnología con el mismo nombre no implica que sea la misma instalación.

La carga CSV es opcional y se utiliza principalmente para el registro inicial. El navegador procesa el archivo y lo convierte en JSON. El backend valida de forma independiente la estructura, los valores, las referencias y la propiedad de los registros antes de persistirlos. El CSV original no se transmite ni almacena en AWS.

Posteriormente, el usuario puede agregar servidores, sistemas y componentes, registrar dependencias y modificar versiones mediante formularios. No necesita volver a cargar el CSV. Una nueva importación no debe sobrescribir ni eliminar registros existentes automáticamente; la actualización masiva y resolución de conflictos quedan fuera del MVP.

La información validada se conserva en DynamoDB para permitir vigilancia personalizada sin conexión del usuario. Una simulación no modifica el inventario; el usuario registra expresamente la nueva versión después de realizar el cambio real fuera de WayAhead.

### 8.3. Vigilancia tecnológica

Se propone una ejecución programada cada 24 horas, con recopilación centralizada y reutilización de información pública. Los hallazgos se contrastan con los inventarios y se conservan como alertas privadas. Las modificaciones de inventario permiten reevaluar los riesgos mediante la información disponible, sin esperar necesariamente al siguiente ciclo.

El usuario consulta las alertas desde su dashboard. Las notificaciones por correo y la vigilancia en tiempo real no forman parte del MVP. La frecuencia diaria no garantiza que todos los avisos sean detectados dentro de 24 horas: depende de la publicación, cobertura, disponibilidad y actualización de las fuentes.

### 8.4. Cobertura tecnológica inicial

Se priorizarán WordPress, Moodle, PHP y MariaDB. El alcance efectivo de cada integración se limitará a los productos, versiones y reglas que puedan verificarse durante las pruebas de concepto.

Se podrán registrar plugins, temas, servidores web, sistemas operativos y otros componentes, incluidos productos comerciales o personalizados. Su registro no implica cobertura automática de vulnerabilidades o compatibilidad. Cuando no exista información suficiente, el sistema deberá indicarlo y permitir utilizar restricciones conocidas registradas por el usuario.

### 8.5. Fuentes y evidencia

| Fuente candidata | Uso previsto |
|---|---|
| EndOfLife.date | Ciclos de soporte y versiones disponibles. |
| NIST NVD | Avisos de vulnerabilidades, rangos afectados y referencias. |
| Documentación oficial de fabricantes y proyectos | Requisitos, versiones corregidas, mitigaciones y compatibilidad. |
| Catálogo inicial de reglas documentadas | Restricciones de compatibilidad verificadas y mantenidas dentro del proyecto. |

EndOfLife.date es una fuente agregadora, no necesariamente la fuente oficial de cada producto. Cuando sea posible, los resultados se contrastarán con la documentación del fabricante. No se deducirá una versión corregida simplemente por ser más reciente. Las fuentes candidatas aún deben probarse.

Los avisos incluirán procedencia y fecha de consulta. Se distinguirán el estado de la evidencia, la aplicabilidad al inventario y el resultado de una simulación. Información insuficiente no equivale a ausencia de riesgo; ausencia de conflictos conocidos no equivale a garantía de compatibilidad. Los reportes no verificados, si se incorporan posteriormente, se identificarán explícitamente como tales.

## 9. Flujo principal de uso

1. El usuario inicia sesión y accede a su espacio privado.
2. Importa un CSV inicial o registra su infraestructura manualmente.
3. WayAhead valida y conserva los datos estructurados.
4. El proceso programado consulta información pública y la relaciona con los componentes registrados.
5. El usuario visualiza alertas relevantes, sistemas relacionados y fuentes.
6. Selecciona un componente y una versión objetivo para simular un cambio.
7. El sistema presenta restricciones conocidas, dependencias afectadas, incertidumbres y posibles acciones documentadas.
8. El usuario decide y ejecuta el mantenimiento fuera de WayAhead, si corresponde.
9. Registra manualmente la versión instalada y el sistema reevalúa los riesgos conocidos.

### Caso ilustrativo

Un administrador registra una plataforma Moodle con PHP y un tema personalizado cuya compatibilidad está limitada a determinadas versiones. WayAhead identifica un aviso relevante o un problema de soporte, muestra la evidencia y permite simular una actualización de PHP. Si la versión objetivo incumple una restricción documentada, el sistema muestra el bloqueo y los componentes relacionados. Si la compatibilidad del tema es desconocida, lo indica sin asumir que funcionará. El administrador puede planificar pruebas y resolver las restricciones antes de ejecutar cambios.

Este caso es conceptual; no representa un aviso real ni una matriz oficial de compatibilidad.

## 10. Seguridad y privacidad como condiciones del alcance

El inventario tecnológico constituye información empresarial sensible. La seguridad es un requisito indispensable del MVP, no una mejora opcional.

- Autenticación administrada mediante Cognito y autorización del backend basada en identidad verificada.
- Aislamiento de inventarios, dependencias y alertas por propietario, incluyendo pruebas con dos identidades diferentes.
- Cifrado en tránsito y en reposo; almacenamiento privado y permisos mínimos de IAM.
- Minimización de datos: alias, tecnologías, versiones y relaciones; no se solicitan IP, dominios reales, contraseñas, claves SSH ni credenciales de servidores.
- Validación estricta de CSV en el navegador y de JSON en el backend, límites de tamaño y registros y tratamiento seguro del contenido no confiable.
- No almacenar el archivo CSV original, ni incluir inventarios completos o secretos en registros de monitoreo o en el repositorio público.
- Consultas externas limitadas a datos tecnológicos necesarios; no enviar nombres internos, relaciones privadas o inventarios completos a proveedores de información.
- Límites de solicitudes y procesamiento para reducir abuso y consumo no previsto.
- Definir mecanismos seguros de eliminación de datos, incluyendo el tratamiento de alertas asociadas.

La demostración pública utilizará datos ficticios. Si los controles de autenticación, autorización y aislamiento no pueden implementarse y verificarse, no se habilitará la carga o persistencia pública de inventarios reales. Se utilizará una demostración aislada con datos ficticios como alternativa de entrega, identificando las funcionalidades no disponibles.

## 11. Arquitectura tecnológica propuesta

| Servicio AWS | Responsabilidad |
|---|---|
| Amplify Hosting | Publicación de la interfaz web. |
| Cognito | Identidad y autenticación. |
| API Gateway | API HTTP, validación de tokens y control de solicitudes. |
| Lambda | Validación, autorización, persistencia, recopilación y análisis. |
| DynamoDB | Inventarios privados y alertas personalizadas. |
| S3 | Catálogos y evidencias de carácter público, almacenados con acceso controlado. |
| EventBridge Scheduler | Ejecución periódica de vigilancia. |
| IAM | Permisos mínimos entre servicios. |
| CloudWatch | Registros y monitoreo sin exponer datos sensibles. |
| AWS Budgets | Seguimiento y alertas de consumo; no constituye un límite automático de gasto. |

Frontend: HTML, CSS, JavaScript y Bootstrap. Backend: Python. Intercambio de datos: JSON. La arquitectura serverless propuesta evita administrar servidores permanentes y no requiere inteligencia artificial generativa.

La disponibilidad de los servicios, las cuotas, los créditos, los costos y el diseño definitivo de persistencia deberán verificarse antes del despliegue. La selección de servicios es una decisión de diseño, no evidencia de que ya estén configurados o funcionando.

## 12. Exclusiones del MVP y backlog

| Funcionalidad excluida | Motivo |
|---|---|
| Equipos, organizaciones compartidas y roles avanzados | Complejidad de autorización y administración. |
| Notificaciones por correo, SMS o mensajería | El dashboard cubre la necesidad inicial de consulta. |
| Conexión a servidores, agentes y descubrimiento automático | Riesgo y alcance técnico adicionales. |
| Ejecución automática de parches o actualizaciones | WayAhead apoya decisiones; no modifica infraestructura. |
| Inteligencia artificial generativa | No es necesaria para el motor inicial. |
| Actualizaciones masivas mediante CSV y conciliación de conflictos | Se priorizan formularios individuales. |
| Historial avanzado, exportaciones e informes | Funcionalidades posteriores al núcleo. |
| Noticias generales y reportes preliminares automatizados | Se prioriza evidencia verificable relacionada con el inventario. |
| Aplicación móvil e integraciones empresariales | Fuera del objetivo de la hackatón. |
| Cobertura universal de tecnologías y dependencias | Requiere fuentes y reglas específicas por producto. |

No se incorporarán nuevas funcionalidades al MVP salvo que sean indispensables para su funcionamiento o seguridad.

## 13. Criterios de éxito y evaluación

| Criterio | Evidencia esperada |
|---|---|
| Inventario funcional | Importación CSV a JSON, registro manual, edición de versiones y recuperación tras cerrar sesión. |
| Vigilancia personalizada | Una ejecución programada comprobable que analiza datos externos y genera o actualiza hallazgos del inventario de prueba sin una sesión activa. |
| Información verificable | Al menos un caso de riesgo de soporte y un aviso de vulnerabilidad relevante respaldados por fuentes consultables. |
| Análisis previo al cambio | Una simulación que identifica una restricción incumplida y distingue una compatibilidad desconocida. |
| Integridad | La simulación no cambia la versión instalada; una edición confirmada sí actualiza el inventario y permite reevaluar hallazgos. |
| Seguridad | Pruebas de acceso no autenticado, acceso cruzado entre usuarios, validación de entradas y ausencia de datos sensibles en la demo pública. |
| Uso de AWS | Aplicación publicada y evidencia del funcionamiento de los servicios implementados. |
| Productividad | Comparación documentada del tiempo y pasos necesarios para resolver un mismo caso manualmente y utilizando WayAhead. |

Para medir productividad se propone utilizar un caso controlado, registrar tiempos y pasos de ambos métodos y calcular la reducción porcentual: `(tiempo manual - tiempo con WayAhead) / tiempo manual × 100`, siempre que el tiempo manual sea mayor que cero. No se establece un ahorro porcentual como resultado comprobado antes de realizar las pruebas.

Los criterios describen objetivos de aceptación, no funcionalidades ya desarrolladas. Si un servicio o fuente impide cumplir alguno, deberá registrarse la limitación y ajustar la demostración sin simular resultados reales.

## 14. Metodología y entregables

El desarrollo combinará Spec-Driven Development, desarrollo incremental, Security by Design y Secure SDLC. Cada incremento partirá de una especificación, se implementará, probará y documentará antes de considerarse terminado.

La documentación se concentrará en cinco archivos:

1. `01-proyecto.md`: definición, objetivos y alcance (este documento).
2. `02-requerimientos.md`: requisitos, reglas de negocio y criterios de aceptación detallados.
3. `03-diseno-tecnico.md`: arquitectura, modelo de datos, APIs, fuentes, algoritmos e interfaces.
4. `04-seguridad.md`: amenazas, privacidad, controles y pruebas de seguridad.
5. `05-desarrollo.md`: planificación, implementación, pruebas, despliegue y control de costos.

Entregables previstos de la hackatón: repositorio público con README, aplicación funcional publicada, documentación de arquitectura y uso de AWS, y video de demostración de máximo cinco minutos. Se deberá contrastar la lista y el horario exacto de cierre con las instrucciones oficiales del evento antes de entregar.

## 15. Decisiones pendientes y control del alcance

| Aspecto | Estado |
|---|---|
| Nombre y eslogan | Acordados; disponibilidad comercial del nombre no verificada. |
| Reto y propuesta de valor | Acordados. |
| Persistencia, CSV a JSON y edición individual | Acordados. |
| Vigilancia diaria y alertas en dashboard | Acordados como objetivo del MVP. |
| Servicios AWS | Propuestos; acceso y costos pendientes de validación. |
| Fuentes externas y reglas de compatibilidad | Pendientes de pruebas de concepto y verificación. |
| Seguridad y aislamiento | Controles definidos a nivel de alcance; implementación y pruebas pendientes. |
| Modelo de datos, contratos API y diseño visual | Pendientes de especificación detallada. |
| Resultados de productividad | Pendientes de medición. |

El alcance establecido en este documento sustituye las propuestas anteriores de importación Excel, almacenamiento del archivo original y funcionamiento exclusivamente local. Los cambios posteriores deberán documentar su impacto en seguridad, tiempo de desarrollo, costos y criterios de aceptación.

---

**WayAhead — Conoce antes de actuar.**
