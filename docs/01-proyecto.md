# WayAhead · Proyecto y productividad

[Volver al README](../README.md) · [Abrir la demo](https://demo.d1sb6d4cptbuuo.amplifyapp.com/demo.html)

En una pyme, una misma persona puede mantener el campus virtual, la tienda y los servidores. Una actualización obliga a cruzar varias fuentes para resolver una sola pregunta. ¿Qué necesita cambiar primero para que las aplicaciones sigan funcionando?

WayAhead reúne el inventario, las versiones publicadas y las relaciones entre componentes. El administrador puede ensayar una combinación, identificar qué requisito falla y preparar una prueba en una copia.

## Dos decisiones que ilustra la demo

- **Campus Moodle.** Cambiar PHP y el plugin Botones puede resolver dependencias sin resolver el salto de versión de Moodle. El plan separa la migración en etapas.
- **Tienda WordPress.** Un plugin al día puede declarar pruebas solo hasta una versión anterior de WordPress. La matriz distingue esa incertidumbre de un requisito incumplido.

## Cómo medir el ahorro de tiempo

Resuelve el mismo caso con y sin WayAhead. Parte de Moodle 4.0.12 y determina cómo llegar a 4.5. En ambos recorridos registra el salto mínimo, PHP, MariaDB, Botones, Edumy y las fuentes consultadas.

Cronometra hasta obtener un plan comparable. Calcula el porcentaje de reducción con `100 × (tiempo manual − tiempo con WayAhead) / tiempo manual`. Registra también los requisitos omitidos. Una respuesta incompleta no equivale a un ahorro.

El repositorio aún no contiene una medición cronometrada. Los ejemplos demuestran el flujo de trabajo, sin atribuirle un porcentaje de mejora.
