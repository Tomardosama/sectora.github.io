# Sectora · sitio web

Sitio web estático de Sectora: contenido B2B creado con inteligencia artificial, estrategia editorial y revisión humana.

## Stack
- HTML5
- CSS3
- JavaScript vanilla
- Sin frameworks ni dependencias de build

## Estructura
- `index.html`: landing page y contenido comercial.
- `css/styles.css`: hoja base adaptada de Spectral by HTML5 UP.
- `css/extras.css`: ajustes visuales y componentes propios de Sectora.
- `css/fontawesome-all.min.css`: iconografía Font Awesome utilizada por la plantilla.
- `css/images/`: recursos SVG de navegación de la plantilla.
- `js/config.js`: configuración de WhatsApp y agenda.
- `js/main.js`: menú, navegación, formulario, enlaces de WhatsApp y agenda.
- `crm.html`: CRM liviano de clientes y agenda; guarda los datos solo en el navegador de quien lo usa.
- `logo/`, `favicon.ico`: logo final de Sectora.

## Configuración
Editar `js/config.js`:

- `whatsapp`: número con código de país, sin signo + ni espacios.
- `bookingUrl`: URL HTTPS de Calendly o de la herramienta de agenda. Si queda vacía, se mantiene el botón para coordinar por WhatsApp.

## Diseño y atribución
La estructura visual y la hoja base utilizan **Spectral**, de HTML5 UP, adaptado para Sectora.
- Autor: AJ (HTML5 UP)
- Plantilla: https://html5up.net/spectral
- Licencia: Creative Commons Attribution 3.0 Unported (CC BY 3.0)
- Texto de licencia: `LICENSE-HTML5UP.txt`

Las adaptaciones específicas de Sectora se encuentran en `css/extras.css`.

## Publicación
No requiere instalación de paquetes ni proceso de compilación. El workflow [`../.github/workflows/pages.yml`](../.github/workflows/pages.yml) publica esta carpeta en la raíz de GitHub Pages.
