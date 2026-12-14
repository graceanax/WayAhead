# Arquitectura

[Volver al README y al diagrama](../README.md#cómo-funciona-en-aws)

## De la selección al informe

1. Amplify sirve la interfaz. El navegador carga el inventario de ejemplo o solicita el inventario de la cuenta a la API privada.
2. Al elegir versiones, la interfaz reúne un cambio principal y hasta ocho cambios adicionales del mismo servidor.
3. API Gateway dirige la solicitud a Lambda. El motor aplica los cambios sobre una copia y revisa las dependencias con las reglas del [catálogo](../data/catalogs/compatibility.json).
4. El panel muestra los hallazgos y el orden recomendado. Una simulación conserva intacto el inventario original.

## Rutas principales

| Operación | Demo | Cuenta autenticada |
| --- | --- | --- |
| Leer inventario | GET /demo/inventory | GET /v1/inventory |
| Simular | POST /demo/simulate | POST /v1/simulations |
| Leer alertas de la cuenta | — | GET /v1/alerts |
| Investigar documentación con Bedrock | — | POST /v1/research |

## Actualización de datos

La API consulta PHP.net, Moodle y WordPress.org para ofrecer versiones. El análisis de Moodle 4.5 incluido en la demo se genera por separado con [este script](../scripts/generate_demo_insight.py).

EventBridge Scheduler programa la consulta diaria a endoflife.date a las 12:00 UTC con una ventana de 15 minutos. Lambda actualiza el catálogo de soporte de PHP en DynamoDB. Las alertas privadas se calculan al consultarlas. El ejemplo público se prepara al empaquetar la demo.

## Actualizar el diagrama

Para actualizar la imagen del README, exporta el diagrama de Eraser en PNG y reemplaza [arquitectura.png](img/arquitectura.png).
