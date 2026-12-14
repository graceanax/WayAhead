# Guía de uso y alcance

[Volver al README](../README.md) · [Plantilla CSV](../frontend/inventory-template.csv)

| Función | Demo sin cuenta | Espacio privado |
|---|---|---|
| Inventario | Dos servidores ficticios incluidos | Ejemplo o CSV de la cuenta |
| CSV | Validación local | Validación, importación y reemplazo confirmado |
| Alertas | Copia calculada al empaquetar | Evaluación del inventario con el catálogo de PHP |
| Simulación | Sobre el ejemplo público | Sobre una copia del inventario guardado |
| Eliminar inventario | No disponible | Requiere confirmación |

## Cómo interpretar el informe

1. Selecciona el servidor y la aplicación. Puedes proponer hasta nueve cambios de versión del mismo servidor. Cambiar el sistema operativo afecta a todas sus aplicaciones.
2. Pulsa **Probar**. La matriz compara las versiones propuestas con los requisitos conocidos. El mapa muestra las dependencias en ambos sentidos.
3. Si una fila indica **No cumple**, corrige el requisito. Si aparece **Fuera del rango probado**, ensaya la función indicada. **Sin datos** significa que falta evidencia para esa versión.
4. Revisa las fuentes y el plan. [Haz un respaldo](https://www.incibe.es/sites/default/files/contenidos/guias/guia-copias-de-seguridad.pdf) y verifica la restauración antes de probar fuera de WayAhead.

## Preparar el CSV

Usa UTF-8, comas y el encabezado exacto de la plantilla. Relaciona las filas `SERVER`, `SYSTEM`, `COMPONENT` y `DEPENDENCY` mediante sus identificadores. En una dependencia, `source_id` necesita a `target_id`.

El navegador admite hasta 500 filas de datos y 500 000 bytes. En la demo, revisar otro archivo conserva el inventario de ejemplo. En la cuenta privada, reemplazar sustituye todo el inventario.

La cobertura depende de los catálogos disponibles. No hay detección automática de vulnerabilidades, edición individual persistente ni instalación de actualizaciones.
