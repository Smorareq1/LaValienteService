# Planes de Implementación

Este directorio contiene los planes de diseño e implementación del backend, numerados en orden
cronológico. Cada plan vive en su propio subdirectorio y su documento principal es `PLAN.md`;
material de apoyo (diagramas, notas, decisiones posteriores) se agrega como archivos hermanos
dentro del mismo subdirectorio.

## Convención

```
docs/plans/
├── README.md                     # Este índice (mantener actualizado)
├── TEMPLATE.md                   # Plantilla para nuevos planes
└── NNNN-slug-descriptivo/
    └── PLAN.md                   # Documento principal del plan
```

- **`NNNN`**: correlativo de 4 dígitos (`0001`, `0002`, …). Nunca se reutiliza ni se renumera.
- **`slug`**: nombre corto en kebab-case que describe la capacidad de negocio, no la tabla ni el
  endpoint (ej. `pedidos-diarios`, no `tabla-orders`).
- Todo plan inicia como **Borrador** y avanza de estado conforme se revisa e implementa.
- Un plan aprobado es el contrato de diseño: si durante la implementación algo cambia, se
  actualiza el `PLAN.md` (con una nota en su historial) en el mismo PR que introduce el cambio.

## Estados

| Estado | Significado |
|---|---|
| 📝 Borrador | En redacción o pendiente de revisión |
| ✅ Aprobado | Revisado; listo para implementarse |
| 🚧 En progreso | Implementación en curso |
| ✔️ Implementado | Todo el alcance del plan está en `main` |
| 🗄️ Archivado | Descartado o reemplazado por otro plan (indicar cuál) |

## Índice

| # | Plan | Estado | Módulos | Última actualización |
|---|---|---|---|---|
| [0001](0001-pedidos-diarios/PLAN.md) | Pedidos diarios (toma de pedido) | 🚧 En progreso | `customers`, `catalog`, `orders`, `promotions` | 2026-08-02 |
| [0002](0002-ui-toma-pedido/PLAN.md) | UI de toma de pedido (campos de captura) | 🗄️ Archivado, reemplazado por el 0008 | APP Flutter | 2026-12-24 |
| [0003](0003-escaneo-boleta-ia/PLAN.md) | Escaneo de boleta con IA (⚠️ temporal) | ✔️ Implementado (falta el set dorado) | `intake_scan`, APP Flutter | 2026-08-08 |
| [0004](0004-sincronizacion-offline/PLAN.md) | Offline-first y sincronización (fundacional — precede a 0001) | 🚧 En progreso | `sync`, APP Flutter | 2026-08-05 |
| [0005](0005-registro-diario-cierre/PLAN.md) | Registro diario: personal, inventario, gastos y cierre (+ orden consolidado de migraciones de la fase 1) | ✔️ Implementado | `staff`, `inventory`, `expenses`, `daily_close` | 2026-08-05 |
| [0006](0006-ui-app-fase1/PLAN.md) | PRD de UI: módulos y pantallas de la app (fase 1) | 🗄️ Archivado, reemplazado por el 0008 | APP Flutter, `design_system` | 2026-12-24 |
| [0007](0007-escaneo-hoja-caja/PLAN.md) | Escanear la hoja de caja e importar el día; compartir desde WhatsApp | ✔️ Implementado (falta iOS y el set dorado) | `intake_scan`, `orders`, `identity`, APP Flutter | 2026-08-09 |
| [0008](0008-app-nativa-ux/PLAN.md) | App nativa Android: la reinvención de la interfaz | ✔️ Implementado (falta publicarla) | APP Kotlin (`APP/native`), `orders`, `sync`, `inventory`, `expenses`, `daily_close`, `identity` | 2026-12-24 |
| [0009](0009-actualizar-app/PLAN.md) | La app se actualiza sola: el botón «Actualizar» | ✔️ Implementado (falta la primera publicación) | `app_releases`, `identity`, APP Kotlin (`APP/native`) | 2026-12-24 |
| [0010](0010-recibir-sin-servicios/PLAN.md) | Recibir primero, poner servicios después; el catálogo en manos del administrador | ✔️ Implementado | `orders`, `catalog`, `expenses`, `staff`, APP Kotlin (`APP/native`) | 2026-12-25 |

### Planes previstos (aún sin documento)

- Nómina / planilla completa (el plan 0005 solo cubre asistencia y horas extra).
- Facturación / NIT ante SAT (hoy solo se registra el NIT del cliente).
