# Plan 0009 — La app se actualiza sola: el botón «Actualizar»

| | |
|---|---|
| **Estado** | ✔️ Implementado |
| **Fecha** | 2026-12-24 |
| **Módulos afectados** | `app_releases` (nuevo), `identity` (un permiso), APP (`APP/native`, `APP/publicar.ps1`) |
| **Depende de** | [Plan 0008](../0008-app-nativa-ux/PLAN.md) |

## 1. Contexto

La app no está en Play Store: se instala con un archivo. Sin este plan, cada arreglo obliga a
juntar los teléfonos, conectarlos con cable e instalar a mano.

## 2. Alcance

**Dentro:** publicar una versión con un comando, que cada teléfono se entere, la baje y la instale
con un botón, y un enlace para instalarla la primera vez.

**Fuera:** actualizar sin que nadie toque nada (Android no lo permite a una app normal), obligar a
actualizar, y volver a una versión anterior (Android no la acepta encima de una más nueva: un error
se corrige publicando otra).

## 3. Decisiones

- **D1 — El archivo lo guarda nuestro servidor.** GitHub Releases es gratis, pero el repositorio de
  la app es público y el APK lleva adentro la dirección de producción, que a propósito no se
  publica ahí. Play Store pide cuenta, revisión y días de espera para una app de una sola tienda.
- **D2 — Archivos y no una tabla.** Hay una versión vigente por app y nada más que consultar. Vive en
  `MEDIA_DIR/app`, el mismo volumen que ya tienen las fotos, sin migración.
- **D3 — Preguntar y bajar no piden sesión.** El teléfono con la sesión vencida, o con una versión
  tan vieja que ya no puede entrar, es justo el que necesita actualizarse. A cambio, quien conozca
  la dirección del servidor puede bajar la app; sin usuario no le sirve de nada.
- **D4 — Publicar pide `app_releases.publish`**, que solo tienen los administradores.
- **D5 — La firma es la que protege a los teléfonos.** Android solo instala encima una versión
  firmada con la misma llave, así que un archivo ajeno subido al servidor no entra en ningún
  teléfono. El servidor revisa que sea un APK, no de quién es.
- **D6 — El número de versión siempre crece.** Uno igual o menor recibe 409: sería una actualización
  que ningún teléfono puede tomar.
- **D7 — La app revisa antes de instalar** que la descarga llegó completa (SHA-256), que es la misma
  app, más nueva y con la misma firma. El instalador de Android también lo revisa, pero su mensaje
  no lo entiende nadie.
- **D8 — El permiso se pide una vez y con dibujos.** Android exige autorizar que una app instale
  otras. La app explica los pasos, abre la pantalla exacta y, al volver, sigue sola.
- **D9 — Avisa, no interrumpe.** Sale una tarjeta en Inicio, en Ajustes y en la pantalla de entrar.
  Nunca tapa lo que se está haciendo ni bloquea el mostrador.

## 4. Cómo se publica

`APP/publicar.ps1`: revisa que esté la llave, pregunta al servidor qué versión tiene, sube el
número, compila, firma y manda el archivo. Si algo falla no se publica nada y se vuelve a correr.

## 5. API

| Ruta | Permiso | |
|---|---|---|
| `GET /api/v1/app/releases/latest?package=` | público | versión, notas, tamaño y SHA-256 |
| `GET /api/v1/app/releases/latest/apk?package=` | público | el archivo |
| `POST /api/v1/app/releases` | `app_releases.publish` | `file`, `package`, `version_code`, `version_name`, `notes` |
| `GET /app` | público | el enlace corto para la primera instalación |

`package` distingue la app del negocio de la de prueba: cada una tiene su propia versión vigente.
`APP_RELEASE_MAX_MB` (60) limita el tamaño.

## 6. La llave

`lavaliente.jks` y `keystore.properties`, en `APP/native`, fuera de git. **Si se pierden no hay
forma de actualizar los teléfonos ya instalados**: habría que desinstalar la app en cada uno. Tiene
que haber dos copias fuera de la computadora.

## 7. Preguntas abiertas

- Google anunció que Android va a exigir que quien reparte apps fuera de Play Store verifique su
  identidad, y que se extiende a más países durante 2027. Cuando llegue a Guatemala hay que
  registrar la llave; hasta entonces no cambia nada.

## Historial

| Fecha | Cambio |
|---|---|
| 2026-12-24 | Versión inicial, implementada |
| 2026-12-26 | Primera publicación en producción: 2.0.0 |
