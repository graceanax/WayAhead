# Desarrollo y despliegue

## Verificación local

Sigue la [instalación y las pruebas](../README.md#ejecutar-en-tu-computadora). El servidor local permite probar la demo sin iniciar sesión. Para validar Cognito necesitas el entorno privado configurado.

1. Abre la demo completa y comprueba que aparecen dos servidores.
2. Simula una actualización de Moodle y revisa el efecto de cambiar PHP.
3. Cambia a WordPress, selecciona un plugin y comprueba el informe.
4. Vuelve al inventario y verifica que conserva las versiones originales.

Edita la plantilla [private.html](../frontend/private.html) para cambiar el panel compartido. El [empaquetador](../scripts/build_frontend.py) genera la página de demo sin controles privados. Vuelve a compilar después de modificar JavaScript.

## Publicación en AWS

Los scripts usan por defecto el perfil `wayahead` y la región `us-east-2`. Comprueba la cuenta y el origen de Amplify antes de publicar. Estos comandos solo muestran las opciones disponibles.

```bash
python3 -m scripts.deploy_demo --help
python3 -m scripts.deploy_private_api --help
python3 -m scripts.deploy_support_refresh --help
python3 -m scripts.deploy_frontend --help
```

Si cambias las API, publícalas antes de configurar sus URL en el frontend. Para mantener activa la actualización diaria de PHP, especifica `--schedule-state ENABLED` al desplegar el programador. El valor predeterminado es `DISABLED`.

La [plantilla inicial](../infrastructure/poc.yaml) corresponde a la primera prueba de concepto. Se conserva como referencia y queda fuera del despliegue habitual.
