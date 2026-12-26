# Plan 0010 — Recibir primero, poner servicios después; y el catálogo en manos del administrador

| | |
|---|---|
| **Estado** | ✔️ Implementado |
| **Fecha** | 2026-12-25 |
| **Módulos afectados** | `orders`, `catalog`, `expenses`, `staff`, seeders, APP Kotlin (`APP/native`) |
| **Depende de** | [Plan 0008](../0008-app-nativa-ux/PLAN.md) |

## 1. Contexto

Tres cosas que salieron de usar la app en el negocio:

1. Muchas veces la ropa solo se recibe y se decide después qué se le hace. La app obligaba a elegir
   un servicio para poder guardar la boleta.
2. El precio no se dice al recibir. Se dice cuando la ropa está lista o se entrega.
3. El administrador no podía cambiar los rangos de «Lavado a mano» ni el nombre de una opción: solo
   se podían cambiar en el código.

## 2. Alcance

**Dentro:** boletas sin servicios, dónde encontrarlas y completarlas, los mensajes de WhatsApp, y el
mantenimiento completo de servicios desde la app.

**Fuera:** editar desde la app el texto de los mensajes, las notas rápidas y los motivos de
anulación, que siguen fijos en el código.

## 3. Decisiones

- **D1 — Una boleta puede entrar sin servicios, pero no salir.** Se recibe, se lava y se le abona con
  total Q0. Para marcarla lista o entregarla tiene que decir qué se le hizo; si no, el servidor
  responde 409. Una boleta lista tampoco puede quedarse sin servicios al corregirla.
- **D2 — Se completan donde se buscan.** «Ropa» tiene un buscador por nombre o número sobre todo lo
  que hay en el negocio, un filtro de «las que no tienen servicios» y el botón «Poner servicios» en
  cada una. Tocar «Ya está lista» en una sin servicios los pregunta ahí mismo.
- **D3 — El precio viaja con «ya está lista», no con «recibida».** El comprobante de recepción dice
  prendas, servicios si ya se sabían y lo que dejó a cuenta, nunca precios ni total. El aviso de
  «lista» dice qué se hizo, el total y lo que falta pagar, y se ofrece al momento de marcarla.
- **D4 — El catálogo es del administrador desde el primer día.** Los seeders solo llenan lo que falta
  en una base nueva: volver a correrlos no regresa un nombre, un rango ni un precio. Por lo mismo,
  «Compra de insumos» se reconoce por un código y no por su nombre, que se puede cambiar.
- **D5 — Las opciones se guardan todas juntas.** Mover el final de un rango mueve el principio del
  siguiente. Mandarlas de una en una dejaría, entre una y otra, piezas con dos precios o con ninguno.
- **D6 — Lo que ya no se ofrece no se borra.** La boleta que lo trae lo sigue mostrando y cobrando.
- **D7 — Un precio se puede corregir el mismo día.** Antes, un segundo cambio en el día se rechazaba y
  un error de dedo duraba hasta mañana. Las boletas ya guardadas conservan el precio que copiaron.

## 4. API

`PUT /api/v1/catalog/service-types/{id}/options` (`catalog.manage`) recibe la lista completa, en el
orden en que se muestra. Una opción con `id` se edita, una sin `id` se crea (necesita `price`) y la
que no viene se retira. Rechaza nombres repetidos, rangos al revés o encimados, y un «sin tope» que
no sea el último.

`charges` puede venir vacío en `POST /api/v1/orders` y `PUT /api/v1/orders/{id}`.

## 5. Datos

Migración `20261225_0017`: `expense_categories.code`, único y opcional.

## Historial

| Fecha | Cambio |
|---|---|
| 2026-12-25 | Versión inicial, implementada |
