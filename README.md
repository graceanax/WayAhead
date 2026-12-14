# WayAhead

**¿Qué se puede romper si actualizas hoy?** WayAhead ayuda a quienes administran sistemas en pymes a comparar versiones, detectar incompatibilidades y ordenar una actualización antes de tocar el servidor.

**[Explorar la demo completa sin cuenta →](https://demo.d1sb6d4cptbuuo.amplifyapp.com/demo.html)** · [Simulador rápido](https://demo.d1sb6d4cptbuuo.amplifyapp.com/) · [Espacio privado por invitación](https://demo.d1sb6d4cptbuuo.amplifyapp.com/private.html)

Hackathon AWS desde Cero 2026 · Reto 5 · Productividad laboral

![Panel de WayAhead con dos servidores de ejemplo y una alerta por fin de soporte de PHP](docs/img/panel.png)

## Prueba una actualización en tres pasos

1. Abre la demo y entra en **Simulador**. Elige el servidor `demo-lms` y la aplicación **Campus Moodle**.
2. En la fila de Moodle, selecciona una versión **4.5.x** y pulsa **Probar**. Revisa la matriz y explora las conexiones de Moodle en el mapa.
3. Pulsa **Ajustar versiones**. Combina Moodle 4.5 con PHP 8.3 y Botones 4.5. Vuelve a probar y compara los bloqueos.

¿Por qué sigue apareciendo un bloqueo? Aunque cambies PHP y Botones, el campus parte de Moodle 4.0.12. [Moodle 4.5 exige partir de 4.1.2 o posterior](https://moodledev.io/general/releases/4.5). El plan explica cómo ensayar el paso intermedio después de respaldar y restaurar una copia.

## Qué puedes investigar

| Pregunta | Dónde encontrar la respuesta |
|---|---|
| ¿Qué necesita atención hoy? | **Alertas** muestra el estado de soporte de PHP y las fechas de consulta. |
| ¿Qué aplicaciones comparten un servidor? | **Mi infraestructura** agrupa las aplicaciones y sus componentes por servidor. |
| ¿Qué pasa si actualizo WordPress? | En **Simulador**, elige `demo-tienda` y compara los requisitos de los plugins con las versiones propuestas. |
| ¿Cómo preparo mi inventario? | Descarga la [plantilla CSV](frontend/inventory-template.csv) y pruébala en **Revisar CSV**. La demo valida el archivo en el navegador. |

**Fuera del rango probado** significa que la versión elegida supera la que el autor declara haber probado. Es una señal para ensayar una función concreta, como completar un pedido en la tienda. **No cumple** indica que una regla documentada impide la combinación.

## Cómo funciona en AWS

```mermaid
flowchart LR
  A[Administrador] --> B[Amplify]
  B --> C[API Gateway pública]
  C --> D[Lambda de demo]
  B --> E[Cognito]
  B -->|JWT| F[API Gateway privada]
  F --> G[Lambda privada]
  G --> H[(DynamoDB)]
  I[EventBridge Scheduler] --> J[Lambda de soporte PHP]
  J --> H
  D --> K[Fuentes de versiones]
  G --> K
  G -->|Investigación por API| L[Amazon Bedrock]
```

El motor evalúa reglas y dependencias sobre una copia del inventario. El ejemplo de Moodle 4.5 incluye un análisis preparado con **Amazon Nova Micro en Bedrock**, con fecha y fuentes. Se reutiliza en ese escenario sin invocar el modelo en cada visita.

> Usa solo datos ficticios. WayAhead no accede a servidores ni instala actualizaciones. El espacio privado permite guardar un inventario de prueba. La demo pública siempre trabaja con el ejemplo incluido.

## Ejecutar en tu computadora

Desde la raíz del repositorio, con Python 3, Node.js 18 o superior y npm. La demo local funciona sin credenciales AWS. Necesitas internet para instalar dependencias y consultar las versiones publicadas.

```bash
npm ci
npm run build:private
python3 -m scripts.serve_demo
```

Abre [la demo completa local](http://127.0.0.1:8765/demo.html). El comando de compilación genera los archivos JavaScript de la demo y del espacio privado. Para detener el servidor, pulsa **Ctrl+C**.

Para ejecutar las pruebas después de compilar, usa otra terminal en la misma carpeta.

```bash
python3 -m unittest discover -s tests -q
npm run test:csv
```

## Mapa del repositorio

```text
frontend/         Panel, simulador, informes y lectura de CSV
backend/          Funciones Lambda, validaciones y reglas de compatibilidad
data/             Inventarios ficticios, catálogos y análisis de ejemplo
infrastructure/   Plantillas de AWS CloudFormation
scripts/          Demo local, empaquetado y despliegue
tests/            Pruebas de Python y JavaScript
docs/             Guías de uso y mantenimiento
```

[Proyecto y productividad](docs/01-proyecto.md) · [Guía de uso](docs/02-requerimientos.md) · [Arquitectura](docs/03-diseno-tecnico.md) · [Seguridad](docs/04-seguridad.md) · [Desarrollo y despliegue](docs/05-desarrollo.md)
