# Seguridad y datos

**Antes de actualizar, crea un respaldo y prueba que puedas restaurarlo.** Consulta la [guía de uso](02-requerimientos.md) para preparar el cambio. WayAhead simula escenarios y no ejecuta acciones en tus servidores.

## Qué datos usar

- **Demo pública.** Usa el inventario ficticio. Evita incluir nombres reales de clientes, direcciones internas, contraseñas o claves en un CSV.
- **Espacio privado.** Usa datos de prueba. La cuenta puede importar, reemplazar y eliminar su inventario. Conserva una copia antes de reemplazarlo o borrarlo.
- **Investigación.** Envía únicamente documentación pública a esta ruta de la API. El análisis usa Amazon Bedrock y admite hasta tres consultas por cuenta al día.

## Cómo se controla el acceso

Cognito gestiona el inicio de sesión por invitación mediante código de autorización y PKCE. La interfaz mantiene los tokens en memoria. API Gateway valida el JWT y Lambda usa el identificador de usuario del token para determinar a quién pertenece el inventario.

La API comprueba la revisión del inventario para evitar sobrescribir cambios concurrentes. Si hay un conflicto, recarga los datos y revisa la versión guardada antes de repetir la operación.

Cerrar la sesión puede dejar un token ya emitido válido hasta su vencimiento. En equipos compartidos, cierra también el navegador.

Las reglas de compatibilidad cubren escenarios concretos. Antes de aplicar un cambio, verifica las fuentes y prueba la combinación en un entorno separado.
