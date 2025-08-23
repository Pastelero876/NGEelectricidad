# NGEelectricidad

Aplicación de escritorio escrita en Python para gestionar una sociedad
limitada dedicada a reparaciones e instalaciones eléctricas.

Incluye las siguientes funcionalidades:

- Registro, búsqueda, edición y eliminación de clientes.
- Registro, búsqueda, edición y eliminación de trabajos asociados a clientes.
- Generación de facturas en texto y PDF.
- Persistencia de datos mediante una base de datos SQLite.
- Pestaña de resumen con estadísticas de clientes, trabajos y facturación.

## Requisitos

- Python 3 con el módulo `tkinter` disponible.
- [ReportLab](https://www.reportlab.com/dev/docs/) para generar facturas en PDF.
- No se requieren servidores externos, SQLite se usa como motor embebido.

## Uso

Ejecute la aplicación desde la línea de comandos:

```bash
python app.py
```

Se abrirá una ventana con pestañas para gestionar clientes y trabajos y otra de
resumen. Desde cada pestaña puede añadir, editar, eliminar y buscar registros.
La pestaña de resumen muestra estadísticas básicas de facturación y permite
actualizarlas en cualquier momento. Las facturas generadas se guardan en
archivos `factura_<id>.txt` y `factura_<id>.pdf`.
