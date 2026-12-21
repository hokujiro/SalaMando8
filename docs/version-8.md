# Sala de Mando 8 · Mac

Mantén esta carpeta separada de cualquier proyecto. Requisitos para conversar con Claude Code: Python 3.9 o posterior, navegador Chrome actual, CLI oficial claude actualizada con sesión personal directa de Anthropic iniciada en el Mac. No introduzcas claves en Sala. Si tu equipo aplica políticas gestionadas, proveedores alternativos, proxies o hooks corporativos, utiliza el modo manual hasta verificar la configuración con tu administrador.

## Abrir
Descomprime en una carpeta fija. Haz doble clic en Abrir.command. Si Finder no permite abrir el lanzador, escribe en Terminal cd seguido de un espacio, arrastra la carpeta descomprimida a Terminal y pulsa Intro. Ejecuta `python3 -I -B sala.py`. Usa la dirección http://127.0.0.1:48731 solo cuando el arranque haya funcionado. Si el puerto está ocupado, no abras la dirección. Mantén Terminal abierto y usa Control+C para cerrar.

Para el modo exclusivamente manual abre index.html directamente. Sin servidor o sin claude en PATH puedes seguir guardando mensajes locales e intercambiarlos a mano. La versión web local y el HTML abierto desde Finder tienen almacenamientos distintos. Para recuperar los datos de Sala 2 a 7, cierra su servidor y abre Sala 4 en el mismo navegador, perfil y dirección local. Se conservan los registros de Sala 2. Los datos de archivos abiertos directamente no se migran entre rutas.

## Del grupo al perfil
En Equipo pulsa Ver equipo y elige una ficha. En la cabecera del chat individual abre Editar perfil. Guarda la función, el estilo y las instrucciones propias de esa persona. Cada skill tiene su nombre, identificador y procedimiento en Markdown. Añadir, modificar o quitar una skill solo cambia la copia de ese perfil al guardar. Para Tommy, Editar perfil global exige marcar la confirmación de alcance global. Nunca incluyas secretos ni datos específicos de un proyecto en su perfil compartido.

La vista previa permite descargar perfil.md. Abre cada skill para descargar su SKILL.md por separado. Si organizas los archivos a mano, usa una carpeta por skill. Las descargas son texto de Sala. No hay un skills.md universal y los formatos de configuración nativa dependen del proveedor. No se instalan agentes, no se escriben archivos de configuración nativos y el texto no habilita herramientas.

El botón Claude muestra el contenido antes de transmitir. La función aparece marcada y se puede sustituir por Asistente. Estilo y skills empiezan desmarcados en cada consulta. Revisa también el historial opcional, pues una respuesta anterior podría mencionar contexto previo. Límite de 1800 caracteres para estilo, 4000 por procedimiento y 32 KB para el envío total.

Prioritario es la fase manual antes denominada En curso. Solo Consulta en curso indica que esta pestaña observa una petición pendiente. Sin ejecución activa no indica que haya terminado el encargo.

La carpeta seleccionada se toma como raíz del repo por decisión del usuario. Sala no inspecciona .git ni recorre la carpeta. Un proyecto de Sala puede funcionar sin vincular una carpeta y sin AGENTS.md.

Prueba de perfiles con python3 tests/perfil.py. Usa dos raíces OPFS efímeras y un selector simulado. Verifica relectura sin cambios, navegación desde Equipo, dos skills, descarga, persistencia e identidad global. La CLI de prueba valida el JSON recibido. Las capturas perfil.png y envio.png muestran ejemplos ficticios.

## Tommy Tomato · Coordinación global
Tommy es un único perfil de Sala que reporta a Pilar. El hilo combina los mensajes del puesto de coordinación de cada proyecto por fecha, sin copiarlos. Cada proyecto conserva su propia parte de la conversación, borrador, directrices, encargos y equipo. Los perfiles homónimos añadidos manualmente no se combinan. Si se renombró el puesto original, se mantiene como perfil local independiente.

Elige Proyecto de este encargo antes de escribir. Sala siempre tiene un proyecto seleccionado. El selector cambia también el equipo y el borrador disponibles. Continuar en un mensaje de otro proyecto vuelve a su contexto. Asignar encargo permite cambiar el destino y vuelve a cargar los responsables de ese proyecto. Guardar registra el encargo y abre el chat del responsable, sin iniciar trabajo automático.

Para Tommy, la consulta opcional muestra y envía el nombre del proyecto seleccionado, el rol, la pregunta y la directriz vigente si existe. El historial opcional solo toma la última pareja vigente del mismo proyecto. Ninguna conversación de otro proyecto ni el contenido del editor se incluyen automáticamente. Tommy no es el Dot de ChatGPT.

## Grupo Equipo
Cada proyecto tiene su propio chat Equipo. Pulsa Editar AGENTS.md en la cabecera para abrir el editor de ese proyecto. Escribe el avance y pulsa @ o Publicar. Elige encargo, emisor declarado y destinatario por nombre, rol y número. Al cambiar emisor se propone su responsable. El mensaje queda marcado como manual. Toca una mención para abrir el chat local de esa persona. Esto no envía una consulta.

Antes de confirmar una consulta de un perfil con responsable, puedes activar Registrar inicio y resultado y elegir su encargo. El grupo verá quién consulta, a quién reporta, el encargo si lo eliges, hora, estado y duración. No se comparte el texto privado. Los eventos registran actividad de Sala, no avances creativos inferidos. Si cierras la pestaña durante la consulta puede quedar solo el registro inicial.

Prueba adicional con python3 tests/global.py. Las capturas grupo.png y tommy.png usan perfiles y consultas de prueba con una CLI simulada.

## Editar el AGENTS.md del proyecto
Abre Sala con Abrir.command en Chrome de escritorio y elige el proyecto. En el chat pulsa ••• y Editar AGENTS.md. Elige la carpeta raíz. Chrome da permiso sobre la carpeta, pero el editor solo accede al archivo AGENTS.md de su raíz. Comprueba el nombre de la carpeta antes de guardar. El servidor no recibe rutas ni contenido del editor.

Sala recuerda el vínculo por identificador del proyecto en IndexedDB cuando está disponible. Chrome puede solicitar autorización de nuevo. Para cambiarlo pulsa Desvincular y selecciona otra carpeta. Esto no borra archivos. Para retirar el permiso del navegador revisa los permisos del sitio. No vincules carpetas compartidas por varios proyectos.

Se admite texto UTF-8 hasta 2 MiB, con o sin BOM. Los saltos se conservan por posición y los nuevos usan el primer estilo encontrado. Solo Guardar cambios o Crear AGENTS.md solicitan escritura. No hay guardado automático. El borrador queda en memoria mientras el diálogo está abierto. Si hay conflicto, copia o descarga tu versión antes de recargar el archivo. El editor comprueba cambios antes de escribir y antes de cerrar la escritura, pero no puede bloquear otro editor externo en el último instante. Una creación interrumpida podría dejar el archivo vacío.

Sin selector compatible, Copiar y Descargar borrador permiten recuperar el texto. La descarga genera AGENTS-borrador.md y no actualiza el original. Sala trata el Markdown como texto, sin interpretarlo ni enviarlo al proveedor. Otras herramientas que usen AGENTS.md podrían leer tus cambios.

Prueba adicional con python3 tests/editor.py. Usa dos carpetas privadas OPFS de Chromium en un perfil temporal, con selector simulado y operaciones reales de archivo. El selector nativo de escritorio, el sistema de permisos de macOS y la conexión real a Claude no se validaron.

## Todo ocurre en el chat
1. Selecciona una empresa y un chat. En móvil usa la flecha para volver a la lista. El menú ••• permite gestionar perfiles, ver el organigrama, crear encargos, redactar el balance y exportar el informe Markdown. Pulsa el encargo fijado para actualizar su estado y último avance público. El indicador de consulta en curso corresponde a esta pestaña.
2. Consulta a IRIS y elige Compartir en su respuesta para dirigirla a LENTE. Guarda tras revisar el contenido. Equipo y los dos chats muestran el mensaje compartido. Los nombres del mensaje abren los chats. También puedes escribir en Equipo y registrar un mensaje manual asociado a un encargo.
3. Consultar a LENTE requiere confirmar el texto. La respuesta permanece en su chat hasta que la compartas. Proponer decisión permite registrar autor declarado, destinatario y motivo. Confirmar, Rechazar y Cambiar rumbo abren la directriz para revisarla antes de guardar. Ninguna decisión ejecuta una tarea.
4. Cada directriz sustituye la anterior para ese perfil en toda la empresa y llega en la siguiente consulta. Las respuestas anteriores quedan marcadas y fuera del contexto opcional. Puedes redirigir durante una consulta. No se cancela el proceso y su resultado no modifica estados ni decisiones. Durante la espera el selector de empresa queda bloqueado. Si recargas en vuelo la respuesta se pierde.
5. Las conversaciones muestran únicamente actividad registrada en Sala. Las capturas usan datos de ejemplo. El informe recoge tarjetas y balance. Las decisiones detalladas permanecen en el chat.

## Conversar
Elige una empresa o crea una con ＋. En ••• puedes añadir perfiles y elegir responsables. Los estados describen roles organizativos. Tommy y los demás son perfiles locales. Todos los botones Claude consultan al mismo proveedor, incluido el perfil llamado Codex. No acceden a ChatGPT ni a proyectos.

Escribe en Chats y pulsa Claude ↗. Revisa el JSON. Se comparte la función y la pregunta (máximo 3000 caracteres). Puedes incluir la última pareja de pregunta y respuesta de Claude de ese perfil, truncada a 800 caracteres por texto. Solo al pulsar Enviar a Claude se inicia una consulta. Puede consumir cuota de tu cuenta. El botón Local guarda sin transmitir. No cierres la página hasta obtener respuesta. Si falla, el borrador permanece y no hay reenvío automático de la app. Un error de transporte no permite garantizar que el proveedor no recibió la pregunta.

La detección solo comprueba la existencia de claude en PATH. Para validar tu sesión real comprueba en Terminal `claude --version` y `claude auth status` sin compartir su salida. Abre la app y pide a LUZ una idea breve sin datos privados. Confirma que aparece una respuesta rotulada Claude Code, recarga y comprueba el hilo. Si falla, revisa compatibilidad con los argumentos de sala.py, sesión y conectividad. No desactives las restricciones.

## Datos e informe
Usa una pestaña y un perfil personal. Cada empresa tiene un UUID y un registro independiente en localStorage. El perfil se identifica por su posición estable dentro del registro. No hay sesiones remotas reanudables. El almacenamiento no está cifrado y se comparte con quienes accedan a ese perfil u otros servidores que ocupen el mismo origen. Borrar datos o usar navegación privada puede perderlos.

Encargos admite una tarjeta en curso por producto. Para cerrar documenta cambio y evidencia. En Informe añade tu valoración citando E1, E2, etc. Exporta el Markdown para revisarlo y compartirlo manualmente. No incluye chats ni constituye una copia de seguridad.

## Alcance técnico y pruebas
Servidor Python estándar en IPv4 loopback, Host y Origin exactos para POST, token aleatorio por arranque, sin CORS, sin rutas de archivos. Una consulta simultánea, 32 KB de entrada, 90 segundos de proceso, respuesta de hasta 16000 caracteres. Cada confirmación inicia un proceso por argv sin shell, con stdin JSON, entorno reducido, carpeta temporal vacía, sin herramientas, MCP, comandos ni persistencia de sesión solicitada. La aplicación no reintenta. Claude Code controla su autenticación, metadatos, tráfico interno y políticas de proveedor. No es un sandbox del sistema operativo. Confía solo en un PATH personal con la CLI oficial. Nunca añadas tests al PATH normal.

Referencia oficial de argumentos https://code.claude.com/docs/en/cli-reference y modo seguro https://code.claude.com/docs/en/troubleshooting .

Pruebas opcionales con Python Playwright y Chromium instalado mediante python3 -m playwright install chromium. Ejecuta python3 prueba.py para el HTML y python3 tests/e2e.py para el servidor con simulación. Esta última antepone tests al PATH solo del subproceso, reemplaza claude y abre el navegador de pruebas. En Mac puede abrir además el navegador del sistema. No envía consultas reales. Las pruebas se realizaron en Linux y no validan la cuenta, facturación, el binario oficial ni el llavero de macOS.

Para verificar el traspaso y las directrices con la CLI simulada ejecuta python3 tests/centro.py.

## Equipo de cada proyecto
Selecciona el proyecto, entra en Equipo y pulsa Ver equipo. También está en ••• dentro de cada chat. Toca un nombre para abrir su conversación. El rol y el proyecto aparecen sobre el estado de la consulta. El encargo fijado muestra el trabajo registrado manualmente. Tommy es un perfil sin ejecución autónoma.

Los perfiles y sus responsables se guardan con el proyecto en el navegador. En ••• puedes añadir perfiles y editar el perfil abierto. Un miembro puede quedar sin responsable. Si ves Revisar ciclo, edita el responsable de ese perfil. Los registros antiguos no se reescriben al abrir la vista.

Exportar equipo en Markdown descarga equipo.md con nombres, funciones y relaciones de dependencia. No incluye conversaciones ni otorga permisos. El organigrama funciona sin AGENTS.md y no usa su contenido.

La prueba python3 tests/equipo.py usa Abrir.command y un navegador efímero. No consulta al proveedor. Comprueba jerarquía, exportación, navegación, recarga, aislamiento y registros antiguos. Las capturas muestran el proyecto de ejemplo en modo manual.
