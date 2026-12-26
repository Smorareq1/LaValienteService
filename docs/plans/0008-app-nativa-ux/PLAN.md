# Plan 0008 — App nativa Android: la reinvención de la interfaz

| | |
|---|---|
| **Estado** | ✔️ Implementado (falta publicarla) |
| **Fecha** | 2026-12-23 |
| **Módulos afectados** | APP (`APP/native`, nueva), backend `orders`, `sync`, `inventory`, `expenses`, `daily_close`, `identity` |
| **Depende de** | Planes 0001, 0004, 0005. **Reemplaza** la interfaz del [Plan 0006](../0006-ui-app-fase1/PLAN.md) y retira de la app los planes 0003 y 0007 (escaneo con IA) |

## 1. Qué pidieron

Las funciones están bien; la forma de usarlas no. La app tiene que ser lo más rápida y lo más
a prueba de errores posible, para gente de pie en el mostrador con ropa en las manos. Sin IA:
nadie la usa. Solo teléfonos Android.

## 2. Qué estaba mal en la app anterior

| Hallazgo | Consecuencia |
|---|---|
| Inicio y Pedidos se organizan **por fecha de hoy**. «Listos para entregar» y «Por cobrar» solo miran boletas de hoy | La ropa de ayer —casi toda la que se recoge— no aparece en la pantalla principal |
| La toma de pedido es una boleta de siete secciones en acordeón | Hay que saber dónde está cada cosa; nadie dice qué sigue |
| Editar algo que todavía no subió manda `base_version: 0`, y el servidor exige ≥ 1 | El lote entero responde 422 y el teléfono **deja de sincronizar para siempre** |
| Dos ediciones seguidas de lo mismo sin señal chocan entre sí | Conflicto falso en la cola de revisión |
| El cobro sin señal se guarda con la hora en que *sincronizó* | El dinero de ayer cae en la caja de hoy |
| Una entrega o un cobro equivocado no se puede deshacer | Única salida: anular y recapturar, que en una boleta entregada tampoco se puede |
| El backend acepta anticipos mayores al total y la app los rechaza | El vuelto pendiente no se puede registrar |
| «Olvidé mi contraseña» manda un código que solo se escribe en el log del servidor | El camino no tiene salida para nadie |
| Solo sincroniza con la app abierta | Lo capturado al final del día sube hasta el día siguiente |
| Las letras se bajan de internet la primera vez | Sin señal la app abre con otra tipografía |

## 3. Decisiones

- **D1 — Kotlin y Jetpack Compose.** Solo Android; se gana arranque, peso, subida en segundo
  plano (WorkManager), accesos directos del icono y WhatsApp/teléfono sin intermediarios.
- **D2 — Se instala al lado de la anterior** (`gt.lavaliente.app`), no encima. En cada teléfono la
  vieja se quita cuando ya no tenga nada pendiente de subir. Su código ya se retiró del
  repositorio de la app; la última versión es el commit `77bc35b`.
- **D3 — El protocolo de sincronización no cambia.** Mismo `push`/`pull`, mismas operaciones.
  Las tablas locales usan los nombres del feed, así que un solo espejo genérico las llena todas.
- **D4 — La ropa abierta manda, no la fecha.** Todo lo que sigue en la lavandería se ve siempre.
- **D5 — Una pregunta por pantalla** al recibir ropa: ¿de quién es? · ¿qué trae? · ¿qué se le hace?
  · ¿paga ahora? Tocar avanza; el total está siempre abajo; se puede volver a cualquier paso.
- **D6 — Un botón grande por pantalla**, con el verbo y la cifra: «Cobrar Q75 y entregar».
- **D7 — Todo se puede deshacer ocho segundos.** La operación se guarda al instante pero no sube
  hasta que vence el plazo; deshacer restaura las filas y la saca de la cola.
- **D8 — Nada de jerga.** «Sin subir», «Necesita tu decisión», nunca «outbox» ni «conflicto».
- **D9 — Dinero en centavos enteros** en la base local; se suma en SQL sin convertir texto.
- **D10 — Nada se mueve bajo el dedo.** Los avisos flotan sobre la pantalla en vez de empujarla, y
  un doble toque cuenta como uno: al guardar, la lista se corre y el segundo toque le caería a la
  ropa de otra persona.

## 4. Estructura

Cuatro pestañas: **Inicio** (buscar, recibir, entregar, gasto, vender) · **Ropa** (sin lavar,
lavando, lista) · **Caja** (cuánto debe haber, qué entró, qué salió, cerrar) · **Más**.

Funciones nuevas: calculadora de vuelto, contador de billetes al cerrar, quién debe, ropa
olvidada, aviso «ya está lista» por WhatsApp, «igual que la última vez», número de boleta
sugerido, borrador que no se pierde, cómo vamos (semana y mes), corregir una entrega
equivocada, contraseña nueva puesta por la encargada.

## 5. Lenguaje visual

**Bento con minimalismo suave**: bloques blancos de distinto tamaño sobre un fondo casi blanco, cada
uno con un solo dato o una sola acción, y el tamaño dice qué importa más. El fucsia de la marca es
el único color fuerte y se reserva para lo que sigue. Los demás colores solo informan:

| Color | Significa |
|---|---|
| Fucsia `#C70F75` | La acción principal y lo que está elegido |
| Azul `#0B6A99` | Lavándose, en camino |
| Verde `#0B7046` | Dinero que entra, listo, pagado |
| Ámbar `#8F4A00` | Debe, falta algo |
| Rojo `#B8291E` | Dinero que sale, anular |

La **etiqueta de ropa** es el elemento propio: cada boleta se dibuja como una etiqueta con su número,
porque así la nombra todo el mundo. Los iconos son dibujos de trazo fino en dos tintas, las del
logo. La limpieza aparece en movimiento y con discreción: agua que se mueve en la lavadora mientras
hay algo lavándose y el **bloque de agua**, fucsia con el agua en un tono más hondo y burbujas finas.
Está en la entrada, en los dos botones grandes de Inicio, en todas las hojas que suben desde abajo
(en rojo si lo que se pregunta borra algo) y en los pasos de recibir ropa, donde el agua sube con
cada paso. Se queda quieta a los pocos segundos y, si el teléfono tiene las animaciones apagadas,
no se mueve nada.

**Ninguna búsqueda termina en un callejón.** Si algo no aparece, la misma pantalla dice qué hacer y
trae el botón: registrar al cliente con el nombre que ya se escribió, buscar entre las boletas
entregadas, vender sin anotar a nadie, o contar en «Mixtos» una prenda que no tiene su cuadro.

Una sola familia, **Manrope**, incluida en la app. Texto base 17, botones de 64 de alto, nada
tocable por debajo de 50. Todos los textos pasan de 4.5:1 de contraste.

Se probaron y descartaron dos versiones: colores planos y sólidos (se veía dura) y pasteles con
personajes (se veía infantil para un negocio).

## 6. Cambios en el backend

1. Los cobros, entregas y anulaciones que llegan por sync usan la hora en que ocurrieron
   (`client_ts`), salvo que ese día ya esté cerrado o el reloj del teléfono no sea creíble.
2. `order.reopen`: revierte una entrega cuyo día siga abierto y, si se pide, el cobro que la acompañó.
3. `order_payment.void`: quita un cobro equivocado de un día abierto.
4. `PUT /authorization/users/{id}/password`: la encargada pone una contraseña nueva.
5. Las escrituras del feed se numeran en el orden en que se confirman, para que un teléfono nunca
   se salte un cambio.

6. Las ventas de insumos que llegan por sync, y sus anulaciones, también usan la hora en que ocurrieron.
7. **Gastos que se pagan después** (`expenses.paid_on`): un gasto sigue siendo del día en que se
   anotó, y el dinero sale de la caja del día en que de verdad se pagó. Antes no había forma de
   pagar un gasto de un día ya cerrado. Lleva la migración `20261224_0016`.

No hay permisos nuevos.

## Historial

| Fecha | Cambio |
|---|---|
| 2026-12-23 | Versión inicial |
| 2026-12-24 | Implementada. Lenguaje visual nuevo (sección 5), D10 y cambios 6 y 7 del backend |
| 2026-12-24 | Bloque de agua en la entrada, Inicio, las hojas y los pasos de recibir ropa; salidas en las búsquedas vacías |
| 2026-12-24 | «Bajar todo otra vez» deja el teléfono igual que el servidor: también quita lo que allá ya no existe |
| 2026-12-24 | «Recordarme» en la entrada: contraseña cifrada en el teléfono, de una sola persona; se borra al quitar la marca, si la cambian o si dan de baja el teléfono |
| 2026-12-24 | Se retira el código de la app en Flutter (D2) |
