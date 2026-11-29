# Sectora

Contenido con IA para empresas B2B.

Sitio web estático en HTML5, CSS3 y JavaScript sin dependencias.

## Estructura

- `index.html`: página principal
- `css/styles.css`: estilos, paleta y animaciones
- `css/extras.css`: botón flotante de WhatsApp y bloque de agenda
- `js/config.js`: número de WhatsApp y enlace de agendamiento
- `js/main.js`: efectos, botones de WhatsApp, formulario y agenda

## Configuración

En `js/config.js`:

- `whatsapp`: número con código de país, sin `+` ni espacios.
- `bookingUrl`: enlace de tu página de reservas de Calendly o Google Calendar. Si está vacío, el bloque de agenda ofrece agendar por WhatsApp.

## Paleta

| Rol | Color | Hex |
| --- | --- | --- |
| Dominante | Azul medianoche | `#121A2F` |
| Secundario | Teal | `#1B7F79` |
| Acento | Coral | `#FF5A4E` |
| Neutro claro | Blanco hueso | `#F7F7F5` |
| Neutro oscuro | Carbón | `#18181B` |

## Pendiente

- Pegar el enlace de agendamiento en `bookingUrl`.
- Reemplazar los textos provisionales por el contenido real de la marca.
