# Sala de Mando para Mac

Aplicación de escritorio para dirigir proyectos, consultar agentes y seguir cómo se reparten las tareas entre Codex, Claude Code y Gemini CLI. El ejecutable de Rust controla la ventana de macOS, el servidor local y el archivo de proyectos. La interfaz utiliza WebKit con HTML, CSS y JavaScript. El motor de agentes se incluye en el paquete y requiere Python 3.9 o posterior. Los proveedores utilizan las herramientas y sesiones de tu Mac.

![Sala de Mando con la galería de agentes](docs/escritorio.png)

## Primera sesión

1. Abre **Sala.app** con doble clic. Con la aplicación en marcha puedes entrar también en [la vista web de Sala](http://127.0.0.1:48731). **Abrir.command** abre el mismo ejecutable desde Terminal. Para usar solo el servidor ejecuta `./Abrir.command --server`. Cierra esa instancia antes de abrir la aplicación de escritorio. Los encargos pendientes se recuperan al volver a abrirla.
2. En **Conexiones** comprueba las sesiones. **Conectar** abre Terminal con el acceso oficial. Completa la identificación en la herramienta o navegador del proveedor, vuelve a Sala y pulsa **Volver a comprobar**. En Gemini elige el acceso con Google y sal de la interfaz con `/quit` cuando termines. Para hacerlo a mano puedes usar `codex login`, `claude auth login` o `gemini`. Elige siempre una instalación de confianza. No pegues secretos en la web.
3. Pulsa **+** junto al proyecto para crear uno. Escribe su idea, el nombre de la jefatura y su proveedor. Si lo dejas sin jefatura puedes elegir una después desde **Equipo → Ver equipo → Editar proyecto y jefatura**.
4. Abre **Biblioteca de skills** y crea procedimientos Markdown reutilizables para tus roles. Pulsa **+** junto a Agentes y define nombre, función, proveedor, modelo, instrucciones, skill y responsable. Deja el modelo en blanco para usar la selección de la CLI. Las sugerencias de modelo no garantizan acceso con tu cuenta. En el perfil también puedes añadir varias skills privadas y descargar cada SKILL.md.
5. En el chat de Tommy escribe un objetivo, por ejemplo «Prepara un plan de lanzamiento y delega la revisión técnica en el equipo». Pulsa **Equipo actual**, revisa el árbol de participantes y el máximo de consultas, y confirma con **Iniciar encargo**. Puedes desmarcar la delegación. Para una primera comprobación basta un solo agente conectado.

La instalación de macOS da preferencia al ejecutable incluido en ChatGPT frente al de Homebrew para evitar diferencias de catálogo. Un ejecutable propio situado antes en PATH puede cambiar esta elección. Sala comprueba el estado local al arrancar. Si Codex tiene sesión y Claude aparece sin sesión o sin instalar, Tommy usa Codex mientras no se le haya asignado un proveedor explícitamente. Comprueba el nombre del proveedor en el chat antes de enviar. Sala nunca cambia de proveedor tras un error.

## Un encargo abierto para Tommy

Desde el chat de Tommy pulsa **Nuevo proyecto**, con o sin borrador. También puedes arrastrar archivos directamente al cuadro de mensaje o entrar en **Encargos de Tommy → Nuevo encargo**. **Equipo actual** conserva la delegación a un equipo que ya tienes.

1. Escribe el resultado que buscas, los requisitos, ejemplos y restricciones. Puedes dejar que Tommy decida el método. Un vídeo de referencia puede servir para diseñar una identidad gráfica, redactar una campaña o analizar un proceso. El formato del adjunto no determina la entrega.
2. Añade tantos grupos de referencias como necesites. Puedes mezclar imágenes, vídeos, PDF, texto UTF-8, fragmentos de código, enlaces, notas y pines. Indica qué tomar o evitar de cada ejemplo. Los enlaces aportan la URL y tus instrucciones. Si necesitas analizar su contenido, adjunta un PDF o una captura.
3. Pulsa **Enviar a Tommy**. El perfil local de Tommy analiza el encargo y propone las personas, sus skills, la jerarquía, los pasos, sus dependencias, el resultado y los criterios para revisarlo. Si marcas la casilla de tableros, verás una propuesta visual antes de aprobar el proyecto.
4. Abre cada perfil y paso para editarlo. Puedes añadir o quitar agentes, reasignar pasos, cambiar la jerarquía y los modelos, ordenar el trabajo y elegir dependencias. Al retirar un agente sus tareas y subordinados pasan a su responsable. Al eliminar un paso se eliminan sus dependencias. Para cambiar el enfoque de raíz, pide otro plan antes de crear el equipo. Las ediciones del formulario se confirman al aprobar y se pierden al cerrarlo.
5. Ajusta la concurrencia y el presupuesto si lo necesitas. Puedes conceder permisos individuales para trabajar sobre copias de una carpeta. La lectura comparte contenidos con los proveedores, la edición genera cambios revisables y las pruebas y comandos requieren recetas explícitas. Ningún agente puede concederse permisos en su respuesta.
6. **Aprobar equipo e iniciar trabajo** crea el proyecto y su flujo. La primera persona dirige el equipo y reporta a Tommy. Cada paso espera a todas sus dependencias. Varias personas pueden trabajar en paralelo y una misma persona puede aparecer en distintos momentos. La ejecución usa el plan que aprobaste. La copia del flujo en el editor permite adaptarlo para futuros trabajos.
7. En **Encargos de Tommy** puedes consultar el avance, abrir el proyecto, detener el trabajo, revisar los tableros y descargar los archivos. El seguimiento del equipo permite ver informes y revisar los cambios sobre la carpeta. Tommy integra las entregas y explica qué verificó y qué queda pendiente. Si pides una versión revisada, reutiliza los informes. Guarda primero los archivos que quieras conservar.

### Decisiones, métodos y vueltas

En **Info y flujo** del chat de Tommy puedes explorar el mapa general. Las flechas muestran dependencias y el retorno verde señala un control que admite más de una vuelta. Pulsa una tarea o el nombre de una persona para ver su proceso. Antes de aprobar puedes editar las estimaciones de tokens de Tommy y del equipo, las preguntas de control y los máximos de cada paso. Un máximo de tres significa un intento inicial y hasta dos correcciones. El trabajo avanza en cuanto se cumple el control. Si se agotan los intentos sin éxito, Sala registra la incidencia y detiene la entrega.

Con **Aprobar equipo e iniciar trabajo**, cada agente propone acciones, decisiones y pruebas para sus pasos. Tommy revisa las propuestas, puede pedir una corrección y decide si da paso al trabajo. Si encuentra un impedimento tras la segunda revisión, deja el motivo en el chat. Las propuestas aprobadas y sus condiciones se incorporan a las tareas. Los presupuestos sugeridos generan avisos. Un tope de proyecto configurado expresamente sí puede pausar la ejecución.

En el chat de cada agente verás su propuesta, las revisiones, la actividad por paso y sus decisiones públicas. **Dar indicación** envía una instrucción para las próximas consultas. Si la envías a Tommy, se comparte con todo el equipo. Las consultas en curso conservan la información con la que empezaron. Los mensajes normales siguen siendo consultas independientes. La revisión de piloto es automática salvo que marques la opción de aprobarlo tú. Publicar en Pinterest o aplicar cambios a la carpeta original sigue siendo una acción separada.

### Dirección visual con tu visto bueno

Tommy designa en el plan a quien dirige la parte visual, normalmente la jefatura o quien dirige arte o 3D. Puedes cambiarlo en **Dirección visual** o elegir **Sin dirección visual**. Al aprobar el equipo, esa persona busca en la web ejemplos parecidos a lo que quiere hacer en Pinterest, Google, TikTok, YouTube o Vimeo y te presenta el concepto, la paleta, las formas, los materiales, la luz, la cámara y lo que hay que evitar. Nadie produce nada hasta tu respuesta.

- Desmarca los ejemplos que no encajan y pulsa **Dar el OK e iniciar el trabajo**. Puedes añadir una nota, que será vinculante. **Pedir otra propuesta** repite la búsqueda con tus cambios y consume cuota.
- Los ejemplos aceptados pasan a ser referencias numeradas del proyecto. Sala guarda una miniatura cuando la página la publica. **Abrir en el navegador** muestra la página original en tu navegador.
- La dirección aprobada acompaña cada tarea, cada propuesta de método y cada revisión. El jefe directo de cada autor rechaza lo que se desvíe y Tommy la aplica en la integración y en el piloto. Los encargos, flujos y reuniones que lances después en ese proyecto la reciben como memoria visual junto con las fichas de las referencias.
- La búsqueda la hace el proveedor de esa persona con su propia herramienta web. Es la única consulta con acceso a internet. El resto del equipo sigue sin navegación. Sala solo descarga miniaturas por HTTPS desde direcciones públicas.

**Quién da el OK**. En los proyectos de Tommy, cada vuelta termina con el visto bueno o el rechazo del jefe directo del autor, y Tommy revisa a la jefatura. En un paso de Blender el autor ejecuta su código, ve el render y lo corrige él mismo hasta tres veces por pase antes de entregarlo. Un error de ejecución también vuelve al autor dentro del mismo pase. En los **Flujos de trabajo** manuales el loop no espera a ningún jefe. Lo cierra la condición de **Repetir hasta**.

**Modelos y ahorro**. Tommy propone un modelo por agente y lo justifica. El desplegable marca su propuesta y puedes cambiarla antes de aprobar. Para gastar menos, cada referencia tiene una ficha de texto que sustituye a la imagen en la mayoría de consultas, los pasos visuales adjuntan solo las referencias clave, el código de los módulos anteriores se resume en un inventario de objetos y el responsable revisa las vistas sin recibir el código.

### Alcance y privacidad

- El encargo admite hasta 12.000 caracteres. Cada archivo puede ocupar hasta 256 MiB. No hay un número fijo de adjuntos. El manifiesto de nombres, enlaces y notas tiene un límite de 3 MB. Los vídeos MP4, MOV y WebM admiten de 0,5 a 600 segundos. El análisis local extrae 16 fotogramas, estima cortes y estima el pulso del audio. El archivo completo y el audio quedan en el Mac. Para PDF se usa Poppler de Homebrew. Se toman hasta 30 páginas y 16.000 caracteres, o la primera página de un escaneo sin texto. Los archivos de texto aportan los primeros 16.000 bytes.
- Para un encargo de texto basta la sesión del proveedor asignado a Tommy. El material visual requiere Codex con visión. Las imágenes y hojas de fotogramas se envían a Codex. Las referencias grandes se reparten en lotes y se resumen. La planificación y sus cambios consumen cuota del proyecto de origen. Revisa los datos privados antes de enviar. Tras aprobar, el equipo recibe el encargo, la interpretación de Tommy, extractos y notas, junto con las entregas necesarias. El límite nuevo de tokens aplica al proyecto creado. Cero lo desactiva.
- Cada plan admite de 1 a 10 perfiles y hasta 32 pasos con un máximo de 4 agentes en paralelo. Las entregas generales pueden incluir hasta 12 archivos de texto, como Markdown, CSV, JSON, HTML y código. Los archivos se muestran como texto y se descargan sin ejecutarlos. Las acciones reales requieren herramientas de Sala y permisos compatibles. Los modelos no pueden desplegar servicios, instalar aplicaciones ni publicar libremente.
- Los materiales se guardan bajo `.sala/estudio-48731/`. Descartar una propuesta elimina las copias locales de esa propuesta. Tras reiniciar se recupera la fase guardada. Si se interrumpió una consulta de coordinación, Sala pide confirmación antes de repetirla.

### Pinterest y tableros

Los tableros locales funcionan sin Pinterest. Los agentes pueden combinar pines seleccionados, miniaturas de referencias, paletas, bocetos geométricos y notas. Cada tablero identifica a su autor.

**Conectar Pinterest** admite un token de acceso de la [API oficial v5](https://github.com/pinterest/api-description). Introduce el token en el campo de conexión de la aplicación. Nunca lo pongas en un mensaje. Se conserva solo en memoria hasta desconectar o cerrar Sala. La cuenta necesita los permisos `user_accounts:read`, `boards:read` y `pins:read`. Para contenido secreto y escritura se requieren además los permisos correspondientes de la API, incluidos `boards:read_secret`, `pins:read_secret`, `boards:write`, `pins:write`, `boards:write_secret` y `pins:write_secret`. La disponibilidad depende del acceso de la aplicación de Pinterest.

Elige un tablero propio o compartido con tu cuenta. Puedes añadir pines sueltos o importar todos los que tengan una imagen accesible. Se toma una copia para el encargo. Los cambios posteriores no se sincronizan. Para crear un tablero externo, revisa la propuesta y pulsa **Crear tablero secreto en Pinterest** cuando la entrega o el piloto esté disponible. La confirmación identifica la cuenta, el tablero y las tarjetas. Los pines existentes se guardan por identificador. Los bocetos originales se envían como JPEG con su texto. Las fotos y los vídeos locales originales quedan excluidos de esa publicación. Si hay una respuesta incierta, comprueba el estado en Pinterest. Sala evita reintentos automáticos para impedir duplicados.

### Cuando el encargo pide un vídeo

Tommy puede proponer un render de animación 3D de baja poligonización. Puedes desmarcarlo o configurar la salida al revisar la propuesta. El motor combina escenarios procedurales, objetos, rótulos, personaje articulado, música electrónica generada y locución sintética opcional. Blender usa un script fijo y FFmpeg monta el resultado. Codex analiza un piloto de hasta 12 segundos con una muestra de siete planos como máximo. Si el primer piloto falla, Tommy puede corregirlo una vez. Si sigue fallando o si has elegido revisión manual, Sala se detiene antes del render final.

El MP4 usa H.264 y AAC a 24 fps, con una duración de 4 a 180 segundos y lado corto de 360 a 1080 píxeles. La instalación probada utiliza Blender 5 en `/Applications/Blender.app`, FFmpeg y FFprobe en `/opt/homebrew/bin` y la voz Mónica de macOS.

[Vídeo de demostración](docs/piloto-manuel-teruel.mp4) · [Proyecto Blender](docs/piloto-manuel-teruel.blend) · [Montaje de prueba](tests/montaje-demo.json)

Las pruebas `tests/iniciativa_visual.py` y `tests/produccion_visual.py` usan puertos temporales, Playwright y proveedores simulados. La primera intercepta las solicitudes a Pinterest. La segunda utiliza Blender y FFmpeg. Con `SALA_AUTOMATICO=1` comprueba la entrega sin revisión manual.

## Personajes y fotos de perfil

Entra en **Personajes** en la barra lateral y elige un miembro del equipo. También puedes pulsar su imagen en la cabecera del chat. Al crear un perfil o editarlo desde el organigrama, pulsa **Personalizar imagen** y después **Usar imagen**. En ese caso recuerda guardar también el perfil.

![Editor de personajes con vista previa y opciones de forma](docs/personaje.png)

- Personaliza la forma, los ojos, la boca y los accesorios. En **Colores** elige el tono del cuerpo y de la expresión. En **Fondo** combina un color con un patrón. Puedes probar combinaciones aleatorias, deshacer, rehacer o restablecer la apariencia inicial.
- En **Foto** selecciona un JPG, PNG o WebP de hasta 12 MB y 50 megapíxeles. Ajusta la ampliación y la posición. Se guarda un recorte JPEG de 320 × 320. La foto queda fuera de las peticiones a modelos y de las plantillas. Para volver a la ilustración elige **Volver al personaje**.
- **Guardar imagen** actualiza las vistas del agente en su proyecto. La apariencia de Tommy Tomato es global. Las plantillas reutilizan las piezas y colores de los demás agentes.

## Editor visual del organigrama

Entra en **Equipo → Ver equipo** o pulsa el icono del organigrama junto a **Agentes**. El editor guarda los cambios en el proyecto seleccionado. No hace falta editar archivos ni consultar a un modelo.

- **Mover una rama**. Arrastra la ficha de un agente sobre la de su nuevo responsable. En el móvil arrastra desde los seis puntos. También puedes pulsar **••• → Cambiar responsable**. La rama completa conserva sus relaciones internas. Pulsa **Deshacer** para revertir el último movimiento.
- **Crear un subordinado**. Pulsa el **+** de la ficha del jefe. El campo **Reporta a** ya estará seleccionado. Completa el perfil y guarda.
- **Retirar un puesto**. Abre **••• → Archivar agente** o **Eliminar agente**. Revisa los nuevos responsables antes de confirmar. Puedes aplicar un destino común y después ajustar cada subordinado directo. Sus propios equipos se desplazan con ellos. Si hay encargos manuales pendientes, elige también quién los recibe.
- **Relevar a la jefatura**. En el mismo formulario puedes nombrar a otro agente del proyecto, incluso a un subordinado, o dejar el puesto vacante. La jefatura designada siempre reporta a Tommy. Para mover al titular sin retirarlo, cambia primero la jefatura desde **Editar proyecto y jefatura**.
- **Recuperar un perfil**. En **Archivados** pulsa **Restaurar** y elige su responsable. Se mantienen los cambios de equipo posteriores al archivo. Eliminar un perfil borra definitivamente su configuración, sus skills propias y su borrador. El nombre, los chats, los informes y el consumo permanecen como historial. Las conversaciones con participantes retirados se conservan en modo de lectura.
- **Navegar**. Pulsa un nombre para abrir su chat. Usa los controles inferiores para ampliar, reducir, centrar el árbol y exportar el equipo actual.

La dirección y Tommy son puestos fijos. El editor rechaza ciclos y bloquea la retirada de un agente mientras participa en una ejecución. Los cambios de responsable se aplican al siguiente encargo.

## Plantillas de equipo

1. Abre **Equipo → Ver equipo → Guardar como plantilla**. Escribe un nombre y revisa los perfiles. Puedes desplegar cada skill para comprobar su contenido. En móvil también puedes entrar por **Plantillas → Guardar como plantilla**.
2. Pulsa **+** junto al nombre de tu proyecto y elige una **Plantilla de equipo**, o usa **Plantillas → Nuevo proyecto**. Asígnale una idea propia y guarda.
3. Para incorporar el equipo a un proyecto ya creado, abre su organigrama y elige **Plantillas → Aplicar aquí**. Revisa los perfiles antes de confirmar. Los nombres repetidos reciben un número. Cuando ambas estructuras tienen jefatura, puedes mantener la actual o nombrar a la nueva. Ambas ramas conservan sus relaciones internas y los responsables que reportaban a Tommy siguen reportándole.

La plantilla guarda nombres, funciones, responsables, jefatura, proveedores, modelos y los procedimientos de las skills. La dirección del proyecto y Tommy conservan su identidad. Los perfiles archivados y eliminados quedan fuera. Los demás empiezan activos, incluso si estaban en pausa. Crear un equipo no ejecuta tareas ni consulta proveedores.

Los agentes nuevos reciben identificadores propios y empiezan con el historial vacío. La plantilla excluye estilo e instrucciones personales, directrices, mensajes, borradores, resúmenes, tokens, estados de trabajo, archivos, carpeta, permisos, comandos e idea del proyecto. Los textos de las skills se copian tal como están. Si una skill de la biblioteca sigue siendo idéntica al aplicar la plantilla, el perfil conserva el vínculo. Si se ha modificado o eliminado, recibe la versión guardada como skill propia.

Cada plantilla queda en el almacenamiento local de ese perfil de navegador. Desde **Plantillas** puedes cambiarle el nombre o eliminarla sin afectar a los equipos ya creados. Las modificaciones del equipo original no cambian la plantilla guardada.

## Jerarquía y memoria

La dirección corresponde al primer perfil, Pilar en el ejemplo. Tommy Tomato reporta a dirección y tiene un único perfil global. Las jefaturas designadas reportan a Tommy. Los agentes nuevos dependen inicialmente de la jefatura del proyecto, si existe. Puedes cambiar el responsable de cada agente desde su perfil. Al sustituir a la jefatura, revisa las dependencias de los miembros existentes. Sala conserva los vínculos anteriores que no hayas editado. El organigrama señala ciclos y responsables ausentes en datos heredados.

El chat de Tommy permite agrupar sus intervenciones e informes de todos los proyectos. En un proyecto nuevo creado con plantilla, la casilla **Solo este proyecto** está marcada inicialmente. Desmárcala para recuperar la vista global. El filtro afecta solo a la visualización. El selector del chat fija el proyecto para el siguiente objetivo. Cada proyecto conserva su propio borrador, directriz y resumen. **Traspaso a Dot** prepara hasta cinco informes recientes por proyecto para que puedas revisarlos, copiarlos y pegarlos en [tu Dot de ChatGPT](https://chatgpt.com/dots). El perfil usa el proveedor seleccionado en Sala y carece de acceso directo a la identidad, memoria y conversaciones de tu Dot.

## Consumo y presupuestos

Abre **Consumo y presupuestos** en la barra lateral. Selecciona **Todo el historial** o **Este mes** y cambia de proyecto sin salir del panel. **Proyectos** permite comparar equipos y ver la suma de su actividad. En **Agentes** pulsa un nombre para ver las tareas y modelos utilizados. En **Tareas** pulsa una ejecución para ver los participantes y pasos. También puedes abrir el desglose desde los tokens del chat o desde **Seguimiento → Ver coste y presupuesto**.

![Panel de consumo con un presupuesto de ejemplo](docs/consumo.png)

- **Fijar presupuesto** admite tokens, dólares estadounidenses o ambos. Elige un presupuesto acumulado o por mes natural del Mac para el proyecto o para un agente dentro del proyecto. Tommy tiene un consumo independiente en cada proyecto. El límite de una tarea cubre toda la ejecución, incluidas delegaciones, búsquedas, conversaciones, correcciones y revisiones. Puedes fijarlo antes de iniciar el encargo. Los presupuestos incluyen lo consumido en su periodo antes de crearlos.
- **Avisos** reúne las alertas de todos los proyectos. Elige un umbral del 1 al 99 %, con un valor inicial del 80 %. Al registrar una consulta, Sala avisa si el gasto conocido entra en la zona de aviso o alcanza el límite. Si una sola consulta supera el límite directamente, verás el aviso de agotamiento. Cada umbral se comunica una vez por presupuesto, métrica y periodo. Cambiar las condiciones crea un nuevo presupuesto. Puedes marcar los avisos como leídos y consultar los últimos 100 en el panel. Con el navegador cerrado se conservan para la siguiente sesión.
- Por defecto solo hay avisos. **Pausar** impide iniciar otra consulta de la tarea afectada cuando se agota cualquiera de sus límites o faltan datos para comprobarlo. Las peticiones que ya están en curso pueden terminar por encima del límite. Las consultas directas afectadas quedan bloqueadas. Revisa las tarifas, ajusta el presupuesto o desactiva la pausa y pulsa **Reanudar** en Seguimiento. Tras un reinicio se respeta la pausa.
- Las métricas se guardan en la base de Sala al mismo tiempo que el progreso. Se contabiliza a quien realiza cada consulta, incluido un invitado que contesta a otro agente. Una consulta directa figura como una tarea individual. Al abrir el panel se incorpora el historial disponible a partir de los contadores de uso, sin copiar conversaciones al registro de consumo. Las plantillas empiezan sin gasto ni presupuestos.

### Cómo se calcula el coste

El importe comunicado por la herramienta tiene prioridad. Si falta, Sala usa la tarifa personalizada del proyecto o, en su defecto, una referencia de API de texto en USD por millón de tokens. Se separan entrada normal, lectura y escritura de caché y salida. El razonamiento adicional de Gemini cuenta como salida. Con las referencias de Claude se diferencia la escritura de una hora si la herramienta la detalla. La información histórica puede carecer de ese desglose. Las estimaciones no incluyen otras operaciones facturables, impuestos, descuentos, créditos, cuotas de suscripción ni actividad fuera de Sala.

En **Tarifas** puedes asignar cuatro precios por proveedor y modelo. Deja el modelo en blanco para las consultas que no indiquen cuál se utilizó y para las que tampoco se configuró uno. Una tarifa personalizada es fija para todas las longitudes. Se aplica a las siguientes consultas y permite valorar las pendientes que tengan datos suficientes. Los costes ya calculados se conservan. **Sin valorar** señala la falta de precio o de desglose. **Sin datos** indica que faltan tokens. Una cancelación, interrupción o error puede consumir cuota aunque la herramienta no devuelva métricas. El asterisco identifica sumas parciales.

Las referencias incorporadas proceden de [OpenAI](https://developers.openai.com/api/docs/pricing), [GPT-5.3-Codex](https://developers.openai.com/api/docs/models/gpt-5.3-codex), [GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4), [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) y [Google](https://aistudio.google.com/docs/pricing). Se aplica el tramo largo a partir de 272 001 tokens de entrada en los GPT-6 incluidos y GPT-5.4, y de 200 001 en Gemini 3.1 Pro Preview. Las tarifas se incluyen con la aplicación y pueden cambiar en origen. Revisa los precios de tu cuenta antes de tomar decisiones de gasto.

## Memoria del proyecto

En la barra lateral abre **Memoria del proyecto**. En el chat de un agente, **Memoria** filtra sus notas. Los recuerdos se guardan en la base SQLite del Mac, separados por proyecto y por la identidad del agente. Tommy tiene una memoria distinta en cada proyecto aunque su perfil sea global. Cambiar de modelo, de responsable o de nombre conserva los recuerdos del agente. Un agente nuevo empieza sin recuerdos propios.

![Biblioteca de recuerdos de un proyecto de prueba](docs/memoria.png)

### Qué aprende el equipo

Al finalizar un encargo, flujo o reunión sin incidencias, Sala guarda el último resumen válido de cada tarea como recuerdo privado de su autor. En una corrección conserva la versión final. Cada agente puede añadir hasta dos notas breves de 500 caracteres sobre aprendizajes, decisiones, tecnología o limitaciones. Puede marcar una nota para todo el equipo si el modo elegido lo permite. Las notas del modelo pueden contener errores. Revisa la tarea original antes de tomar una decisión importante.

Los trabajos con incidencias, detenidos o aún pendientes siguen en el historial y no alimentan automáticamente la memoria. Al abrir la biblioteca o usar la memoria, Sala recupera una sola vez los resúmenes de encargos anteriores completados correctamente que sigan vinculados a este proyecto en el navegador y en SQLite. El resto de sus mensajes, entregas completas y resultados de herramientas quedan fuera del índice.

| Opción antes de iniciar | Qué recupera el agente | Qué guarda Sala |
| --- | --- | --- |
| **Personal y del equipo** | Sus propios recuerdos y los compartidos del proyecto | Resúmenes privados y notas personales o para el equipo |
| **Solo personal** | Los recuerdos del propio agente | Resúmenes y notas privados |
| **Sin memoria** | Ningún recuerdo de encargos anteriores | Solo el historial normal de la ejecución |

El modo inicial es **Personal y del equipo**. Otros proveedores pueden recibir los recuerdos compartidos y el proveedor actual del agente puede recibir sus notas personales. Privado limita la recuperación directa por otros agentes. Dirección puede gestionar todas las notas y el agente sigue enviando sus entregas, informes y mensajes según lo autorizado. Los invitados que solo responden consultas no reciben recuerdos. Los participantes asignados que contestan a otro agente pueden consultar fragmentos relevantes para la pregunta.

### Cómo se elige el contexto

Cada tarea recibe el último resumen personal activo de hasta 1500 caracteres y hasta tres fragmentos adicionales de 600 caracteres cada uno. Sala busca por palabras del objetivo y la tarea, sin distinguir acentos ni mayúsculas. Prioriza las notas fijadas y las coincidencias en el título. No hace falta conectar otro proveedor para buscar. Los pasos de un flujo y las correcciones conservan el relevo de la ejecución actual. Los límites de memoria se aplican aparte de las entradas del propio trabajo, como las entregas que debe revisar un jefe.

En **Búsquedas y vista previa** puedes revisar la selección para el objetivo inicial. Sala vuelve a seleccionar según cada subtarea y las notas activas en ese momento. Los agentes pueden pedir búsquedas adicionales por palabras clave. Elige entre cero y cuatro por ejecución. Se proponen dos cuando ya hay encargos anteriores con memoria y cero en un proyecto nuevo. Cada búsqueda adicional implica una nueva consulta al modelo y cuenta para el presupuesto. El espacio de tres fragmentos se reutiliza sin acumular un historial de consultas.

En **Tareas → Ver seguimiento** puedes abrir los recuerdos utilizados y los guardados por cada agente. Los enlaces muestran la versión actual. La consulta puntual de un chat solo incluye recuerdos si marcas **Incluir recuerdos del proyecto**. Comprueba los textos en la vista previa. Para conservar una conclusión de esa respuesta, pulsa **Guardar en memoria** y edita el fragmento antes de guardarlo.

### Mantener la biblioteca

- **Nuevo recuerdo** permite aportar conocimiento directamente. Las notas de Dirección se comparten con el proyecto. Si eliges a un agente, la nota empieza como privada.
- Filtra por agente, tipo y visibilidad. **Ver tarea** abre el seguimiento del encargo de origen. **Editar** permite corregir el texto y **Fijar** le da prioridad.
- **Compartir** pone la nota a disposición del proyecto. **Hacer privado** restringe las búsquedas futuras a su responsable. **Archivar** retira temporalmente la nota del contexto y **Restaurar** vuelve a habilitarla.
- **Eliminar** borra el recuerdo y su índice. No borra el informe, el historial original ni los datos ya enviados a un proveedor. Un resumen eliminado no se vuelve a importar desde el mismo encargo.

## Carpeta de trabajo y permisos

1. En el proyecto seleccionado, abre **Carpeta y permisos** en la barra lateral. Desde un chat individual, **Permisos** destaca la fila del agente. En macOS puedes elegir una carpeta con el selector del sistema o pegar su ruta absoluta.
2. Activa los permisos que necesita cada agente. Todos empiezan desactivados. Los accesos de Tommy también se definen por proyecto. Las plantillas no conceden permisos.
3. En **Comandos y pruebas permitidos**, escribe cada orden completa en una línea de su categoría. Guarda con **Guardar permisos**. Para cambiar los permisos de una carpeta que está en uso, termina o detén antes los encargos que la utilizan.
4. Abre un chat y pulsa **Encargar**. Revisa la carpeta, los agentes autorizados, el número de operaciones y el máximo de consultas. Desmarca **Usar carpeta de trabajo** para este encargo si prefieres trabajar solo con texto. Las consultas rápidas y las reuniones nunca ejecutan herramientas.
5. En **Tareas → Ver seguimiento** revisa las operaciones, el código de salida de cada programa y sus resultados. Al finalizar, usa **Revisar cambios** para abrir las diferencias por archivo.

| Permiso | Acceso en este proyecto |
| --- | --- |
| Leer | Listar y buscar archivos y consultar texto UTF-8. El proveedor puede recibir contenido de esos archivos. |
| Editar | Crear archivos, sustituir contenido o cambiar un fragmento único en la copia del agente. Requiere lectura. |
| Comandos | Ejecutar las órdenes de la lista de comandos, por ejemplo `ls -la`. |
| Pruebas | Ejecutar solo las órdenes de la lista de pruebas, por ejemplo `python3 -m unittest discover -s tests`, `node --test` o `npm test`. Se puede conceder sin Comandos. |
| Git | Ver el estado, el historial y las diferencias de la rama local de trabajo. |
| Commit | Registrar los cambios de la copia en su rama. Requiere Git y edición. |

Cada agente puede pedir una operación por intervención. Sala comprueba en el servidor los permisos guardados y los argumentos antes de ejecutarla. El resultado pasa a otra consulta del mismo agente. El límite inicial es de ocho operaciones por agente y encargo, incluidas las correcciones. Puedes elegir hasta 24. Cada consulta adicional cuenta para el máximo total. Si una prueba falla, debe superarse al volver a ejecutarla para poder aprobar la entrega.

### Copias, revisiones y Git

La primera operación prepara una instantánea del contenido actual de la carpeta, incluidos los cambios locales sin confirmar. Cada agente trabaja en su propia copia y conserva sus archivos al corregir. En la fase de revisión, un jefe con lectura puede inspeccionar las entregas de sus subordinados directos. Con permiso de pruebas también puede ejecutar las pruebas configuradas en esas copias. Las distintas ramas se revisan de manera independiente.

Con Git habilitado se necesita `/usr/bin/git` en el Mac. Sala crea un repositorio privado con la instantánea inicial y un worktree por agente autorizado. El historial y los commits son los de esa copia. El índice, las ramas, los hooks y los remotos del repositorio original quedan fuera. No se realiza push. Puedes descargar la serie de commits como parche de Git o el diff de la entrega completa, incluidos los cambios sin commit.

**Aplicar en la carpeta** pide confirmación para cada archivo y comprueba su contenido anterior. Si tú u otro agente ya habéis cambiado el original, aparece un conflicto y se mantiene tu versión. Puedes descargar el archivo o el parche para integrarlo manualmente. La aplicación de cambios conserva el historial de Git original y deja los archivos sin preparar para commit. También puedes conservar la entrega sin aplicarla. Desvincular una carpeta retira los permisos, conserva el historial y permite descargar las entregas anteriores.

### Límites de las herramientas

- Selecciona una carpeta de proyecto de confianza sin secretos. Sala omite los archivos ocultos, enlaces, algunos nombres sensibles, carpetas de dependencias y compilación como `node_modules`, `vendor` y `build`, y archivos de más de 2 MiB. El filtro no detecta secretos dentro de archivos ordinarios ni interpreta `.gitignore`. La copia admite hasta 12 000 archivos y 128 MiB. Las ediciones admiten texto UTF-8 de hasta 256 KiB y las respuestas del proveedor tienen sus propios límites.
- Registra solo órdenes de confianza, sin claves ni datos personales. El agente elige el número de una orden predefinida. Sala separa argumentos sin evaluar una línea de shell. Una orden puede ejecutar código del proyecto, incluidos sus scripts de prueba y cambios del agente.
- Los comandos y pruebas usan `sandbox-exec` de macOS en una copia desechable, sin red, sin credenciales heredadas y con directorios de usuario y temporales separados. Las escrituras de esos procesos se descartan. Si falta el aislamiento, Sala bloquea la ejecución. El límite es de 90 segundos y el panel muestra hasta 12 000 caracteres de salida. Los programas deben estar instalados en el Mac. Los proyectos que requieran servicios, red o dependencias locales excluidas pueden necesitar pruebas específicas adaptadas a este entorno.
- El servidor conserva en SQLite los resultados de herramientas, salidas, entregas, versiones originales de archivos editados y parches. Las copias de ejecución viven en `.sala` mientras haya trabajo y se retiran tras su cierre. Si se interrumpe una operación sin recibo, se puede repetir en la copia al reanudar. Las escrituras en el original solo se realizan a petición tuya.

## Encargos autónomos

1. Abre el chat de Tommy o de la jefatura. Escribe el resultado que buscas, los requisitos y cómo comprobarlos. Por ejemplo, «Reparte el análisis de costes y el calendario entre dos especialistas. Revisa la coherencia de las cifras y pide correcciones si faltan plazos».
2. Pulsa **Encargar**. Mantén activada la delegación para que cada jefe decida qué partes asignar a sus subordinados directos. Si encargas una tarea directamente a un agente, puedes marcar **Pedir a … que revise la entrega final** para que intervenga su responsable. Sin esa opción, el responsable externo al encargo recibe el informe en su chat sin consumir otra consulta.
3. Revisa los participantes, los modelos y los datos que pueden recibir. Si hay revisión, las entregas completas de texto pasan al proveedor del jefe directo, junto con el resumen, la tarea y la última indicación. Una respuesta sin resumen queda como incidencia privada.
4. Ajusta los límites y pulsa **Iniciar encargo**. La instantánea aprobada fija equipo, instrucciones y límites durante toda la ejecución.
5. Abre **Seguimiento** en el chat o **Tareas → Ver seguimiento**. Verás quién está trabajando, qué espera cada responsable, el consumo registrado y la actividad de cada ronda. Pulsa un agente para ver su chat. Las indicaciones y los informes también aparecen en el hilo entre responsable y subordinado.

### Paralelismo y revisión

El planificador reparte cuatro plazas entre los encargos abiertos. Puedes limitar un encargo a entre una y cuatro consultas simultáneas. Cada jefe puede asignar una tarea independiente a cada subordinado directo. Las ramas pueden delegar a su vez. Una jefatura en espera libera su plaza. Las reuniones conservan los turnos para que cada participante reciba los resúmenes de los anteriores.

Cuando llegan todas las entregas de una rama, el jefe las contrasta con sus tareas y el objetivo. Puede aprobar e integrar, solicitar cambios concretos a uno o más autores, o señalar un bloqueo. Solo los autores seleccionados vuelven a trabajar. Cada uno recibe la indicación, su entrega anterior y su resumen en una sesión nueva. Si el autor es a su vez jefe, corrige su síntesis sin reiniciar su equipo. El revisor recibe las últimas versiones y conserva las entregas sin cambios. Una incidencia, una decisión inválida o un límite agotado impiden aprobar la rama. El estado **Con incidencias** permite localizar el fallo en el seguimiento.

- **Correcciones por jefe** admite de cero a tres rondas, dos por defecto. Con **Solo revisar**, el jefe puede aprobar o escalar el problema.
- **Máximo total** limita el número de consultas iniciadas, incluidas las revisiones, correcciones y repeticiones por reinicio. El valor inicial cubre el árbol completo y reserva hasta cuatro repeticiones adicionales. Puedes reducirlo. Es un límite de llamadas, independiente del número de tokens y del coste real. Con un máximo muy bajo puede faltar margen para la revisión final.
- **Pausar** permite terminar las consultas que ya comenzaron e impide iniciar las siguientes. **Reanudar** libera el trabajo pendiente. **Detener** cancela de forma definitiva y conserva lo recibido. El consumo ya realizado no se revierte.

Cada intervención abre un proceso nuevo en una carpeta temporal sin reanudar sesiones. La siguiente tarea recibe el perfil y las skills, la directriz vigente, el proyecto y su idea, el objetivo y los recuerdos que permita el modo elegido. La CLI puede incluir sus propias instrucciones y metadatos. El reinicio de contexto conserva el historial visible y no controla la retención del proveedor.

## Flujos de trabajo

1. En la barra lateral, junto a **Tareas**, abre **Flujos de trabajo**. Empieza con **Nuevo flujo**, **En paralelo**, **Revisión con decisión** o **Revisión en loop**.
2. Pon nombre al flujo y selecciona cada tarjeta para elegir un agente activo y escribir sus instrucciones. **Añadir paso** crea una tarea independiente. **Añadir paso siguiente** la conecta con la seleccionada. Puedes mover las tarjetas, pulsar **Ordenar** o ajustar el zoom con el porcentaje.
3. Arrastra el punto **+** de una tarjeta a otra, o púlsalo y elige el destino. También puedes usar **Añadir dependencia** en el paso de destino. Cambia la condición junto al nombre de la entrada. La pregunta de decisión corresponde al paso de origen y se comparte entre sus salidas de sí y de no.
4. Pulsa **Guardar** para conservar el flujo en este proyecto. **Ejecutar** guarda los cambios y abre una vista previa. Escribe el objetivo de esta ejecución, revisa los participantes, conversaciones, carpeta y presupuesto y confirma con **Iniciar encargo**.
5. En **Tareas → Ver seguimiento** puedes abrir las entregas, ver qué ramas se omitieron, consultar los chats y pausar o detener el trabajo. Cada ejecución conserva su propio plan aunque cambies o elimines el flujo guardado.

![Editor con dos ramas de decisión](docs/flujos.png)

| Condición de entrada | Cuándo se activa |
| --- | --- |
| Si termina bien | El paso anterior entregó un resultado y un resumen válidos. Una decisión negativa también puede ser válida. |
| Si falla | Hubo una incidencia, como un bloqueo, un error del proveedor o una decisión inválida. El flujo conserva la incidencia aunque ejecute una alternativa. |
| Al terminar | El paso anterior se ejecutó y terminó con éxito o fallo. |
| Si decide sí / Si decide no | El agente contestó expresamente a la pregunta indicada. Sala usa la decisión estructurada del modelo. |

Un paso omitido no activa ninguna salida. Con varias entradas, Sala espera a que se resuelvan todas y evalúa **Todas las condiciones** o **Al menos una condición**. Por ejemplo, para volver a unir las ramas de sí y de no, conecta ambas a un paso final y selecciona **Al menos una condición**.

Se admiten hasta 32 pasos y cuatro consultas paralelas. Las dependencias normales deben ser acíclicas. Para repetir pasos, configura un retorno explícito con **↻ Loop**. El mismo agente resuelve sus pasos de uno en uno. El flujo fija el reparto, incluidas las revisiones que definas como pasos. Cada agente recibe el objetivo general y los resúmenes, decisiones o errores de las entradas activas. Conserva su último resumen y su propia copia de trabajo con un límite de operaciones para toda la ejecución. Las ramas no transfieren archivos automáticamente. Para delegación abierta y rondas de corrección dirigidas por la jefatura utiliza **Encargar**.

### Loops de ejecución

1. Abre **Flujos de trabajo → Revisión en loop**. Selecciona **Revisar → Editar loop**. En un flujo propio, selecciona el último paso del tramo y pulsa **↻ Loop**. También puedes arrastrar su salida hacia un paso anterior y confirmar **Crear loop** en el pie del lienzo.
2. En **Volver a** elige el primer paso que se repetirá. Puedes elegir el propio paso. La línea discontinua muestra el retorno. Se repiten todos los pasos que hay en los caminos entre ambos extremos, incluidas las ramas paralelas. El resto del flujo espera si depende de ese tramo. Admite varios loops independientes o consecutivos. Evita solaparlos, anidarlos o hacer que dos loops esperen mutuamente sus resultados.
3. En **Repetir hasta** elige una condición. Una decisión de sí o no la toma el agente de cierre a partir de la pregunta y los informes. **El tramo termine sin errores** reintenta los fallos. **Completar todas las vueltas** fija el número de intentos. **Yo apruebe la entrega** espera tu respuesta en **Tareas → Seguimiento**. Puedes aprobar, rechazar o pedir otra vuelta con una indicación si queda margen.
4. Para **Pasen todas las pruebas**, activa la carpeta de trabajo, configura las pruebas y asigna permiso de pruebas al agente del cierre. Sala ejecuta las órdenes autorizadas sobre la copia de ese agente al recibir la entrega. Pon al autor de los cambios en el paso de cierre, ya que cada agente trabaja en su propia copia. Las salidas de error vuelven al autor de la copia. Cada prueba consume una operación del límite compartido por agente durante toda la ejecución.
5. Pulsa **Ejecutar** y revisa el objetivo, los agentes, las consultas máximas y los permisos antes de iniciar. El seguimiento guarda el número de vuelta, las respuestas, el consumo y las decisiones pendientes incluso si cierras Sala. Las plantillas conservan los retornos y límites, sin los resultados ni los asesores concretos.

![Ejemplo de un loop de propuesta y revisión](docs/loops.png)

**Límites y salida**. El máximo de 2 a 32 vueltas incluye la primera. El tiempo cuenta desde la activación del tramo, incluidas las pausas. Los topes opcionales en minutos, tokens y USD se comprueban antes de cada operación. El cero los desactiva. Las consultas en curso pueden terminar por encima del límite. Si falta el dato necesario para verificar un tope, se impide continuar el loop. Los límites de la tarea, del proyecto y de cada agente siguen vigentes. Si se agotan las vueltas sin éxito o rechazas una entrega, el cierre genera una incidencia. Conecta una salida **Si falla** para atenderla.

**Estancamiento**. Sala compara decisiones y resúmenes o conjuntos de pruebas fallidas consecutivos. No interpreta si dos redacciones distintas significan lo mismo. Puedes cerrar con incidencia, pedir intervención o consultar primero al jefe directo del agente inicial y después a Tommy, si están activos. Si no pueden orientar al equipo o el bloqueo se repite, Sala espera tu indicación. Cada asesor recibe el objetivo y el último resumen o error, sin herramientas en esa consulta. Nunca se amplía automáticamente el máximo de vueltas.

**Contexto**. Puedes pasar un resumen y errores, limitar el relevo a errores y decisiones o suprimirlo. Las indicaciones de Dirección y de los asesores, las entradas activas, la copia de trabajo y la memoria del proyecto se gestionan por separado. Solo las versiones finales de los pasos aceptados pueden generar recuerdos al completar el flujo. En **Equipo, subflujo y memoria** puedes desactivar la recuperación de recuerdos en un paso, añadir la rama activa de un responsable con revisión conjunta o insertar una copia editable de otro flujo del proyecto. Los cambios posteriores en el organigrama o en el flujo de origen no actualizan esas copias.

### Plantillas de flujos

**Guardar como plantilla** guarda las instrucciones, posiciones, dependencias, preguntas y roles en la biblioteca local de Sala. Revisa los textos que escribiste antes de compartir la plantilla entre proyectos. Se excluyen el objetivo de la ejecución, las identidades, el historial, la memoria, la carpeta y los permisos. En otro proyecto, pulsa **Usar**. Se asignan los roles con una sola coincidencia activa y puedes cambiar cualquier asignación antes de guardar. Si hay varias coincidencias o falta un rol, elige el agente manualmente. El proveedor, el modelo y las skills proceden del perfil de destino.

### Conversaciones autónomas

En la vista previa de un flujo o de **Encargar**, elige entre cero y seis intercambios en **Conversaciones autónomas**. Los flujos con varios agentes proponen dos. Los encargos ordinarios y los flujos de un agente empiezan con las conversaciones desactivadas. Puedes **Invitar a otros agentes a responder** sin asignarles pasos ni concederles permisos de carpeta.

Un agente puede elegir a un participante del proyecto y hacerle una pregunta. El destinatario recibe su perfil, la idea del proyecto y los mensajes entre ambos para esa tarea. Puede responder aunque su propio paso se omita. La respuesta se produce sin herramientas ni delegación. El autor recibe el mensaje y continúa trabajando. El diálogo puede cruzar proveedores y los agentes pueden incluir información de la tarea en sus preguntas. Sala abre o reutiliza el chat de esa pareja en **Canales** y registra cada intervención en el seguimiento.

El límite de intercambios se comparte entre todas las ramas. Cada intercambio añade hasta dos consultas al presupuesto y cada proveedor registra su propio consumo. Se conservan las preguntas y respuestas confirmadas al reiniciar Sala. Las conversaciones se inician dentro de ejecuciones autorizadas.

### Reiniciar Sala

Al volver a abrir **Abrir.command** en la misma carpeta y puerto, el servidor continúa automáticamente los encargos pendientes. La pestaña vuelve a conectarse. Las pausas se mantienen y los trabajos cancelados o terminados permanecen cerrados. No hace falta enviar otra vez el objetivo.

SQLite guarda cada resultado, su consumo y el siguiente paso en una misma transacción. Si al cerrar el proceso una consulta no tenía respuesta confirmada en disco, Sala puede repetirla desde el inicio de ese paso. Es posible que el proveedor ya la hubiera cobrado. El intento anterior se marca sin métricas y la recuperación aparece en el seguimiento. Hay un máximo de cuatro recuperaciones por encargo, siempre dentro del máximo total. Las consultas rápidas de **Proveedor ↗** son puntuales y quedan fuera de esta recuperación.

## Qué hace cada botón

- **Local** guarda una nota en este Mac. Abrir index.html directamente permite trabajar en modo manual, con almacenamiento independiente del servidor.
- **Proveedor ↗** o Intro en un chat individual prepara una consulta puntual. Elige estilo, skills e historial opcional y revisa el contenido antes de enviar. Se mantiene la opción de compartir la respuesta o registrar una decisión. Durante la consulta no cambies de proyecto ni recargues la página.
- **Encargar** o ⌘+Intro prepara una ejecución con informe. Los agentes pueden anunciar novedades en **Equipo**. Los participantes posteriores en la ejecución ven esos anuncios. Se pueden incluir explícitamente hasta cinco anuncios recientes del canal al comenzar una tarea.
- **Tareas** lista encargos, responsables, estados y controles para detener la ejecución. El botón **+** del redactor abre una tarea. **••• → ＋ Encargo** mantiene las tarjetas manuales de la versión anterior. En el chat del responsable, **Ejecutar** permite transformar el título de una tarjeta en un objetivo. La tarjeta conserva su seguimiento manual.
- **+** junto a Canales crea conversaciones con dos o más agentes. **Consultar grupo** pide una ronda de intervenciones, en la que cada agente recibe los resúmenes anteriores de la ronda. Las delegaciones y los informes abren sus propios hilos. Cada conversación pertenece a un proyecto.
- **Equipo** reúne anuncios y mensajes públicos del proyecto. **Ver equipo** abre la idea, participantes, organigrama y exportación. La opción de mencionar permite asociar un avance manual a una tarjeta.
- **Consumo y presupuestos** muestra el uso por agente, tarea y proyecto. Permite fijar límites y consultar avisos y tarifas.

## Archivos, datos y límites

El organigrama de Sala es un registro estructurado independiente de AGENTS.md. El editor de **AGENTS.md** sirve para las instrucciones comunes de un repositorio. Usa Chrome de escritorio para seleccionar una carpeta y guarda expresamente los cambios. La web vuelve a leer el archivo para detectar conflictos, conserva BOM y saltos de línea y admite hasta 2 MiB de UTF-8. Sin selector compatible puedes copiar o descargar un borrador. Este editor manual usa permisos propios del navegador. La carpeta de trabajo se vincula por separado. Los agentes con permiso de lectura pueden consultar AGENTS.md si está en ella.

El servicio en Rust guarda proyectos, perfiles, fotos, plantillas, mensajes y referencias a los encargos en `.sala/estado-48731.json`. En el primer acceso importa las claves de Sala del navegador que abre la vista web en el puerto original. El navegador conserva una copia local. Evita editar el mismo proyecto en dos ventanas a la vez. Ante un conflicto de escritura se recargará la vista. Los permisos del editor manual de AGENTS.md siguen en el navegador que los concedió y requieren un navegador con selector de directorios.

Mantén **Sala.app** en la carpeta del proyecto para seguir utilizando sus datos. Si copias el paquete fuera de la carpeta de desarrollo, utilizará `~/Library/Application Support/Sala/.sala`. Para trasladar los datos, cierra Sala y copia la carpeta `.sala` completa. No compartas esa carpeta. Incluye conversaciones y fotos sin cifrado propio.

Los eventos, informes y puntos de recuperación nuevos se guardan en `.sala/encargos-48731.sqlite3` junto a la aplicación. La carpeta es privada para el usuario del Mac. La base de datos y el almacenamiento del navegador carecen de cifrado propio. Conserva ambos y evita compartir la carpeta de datos. El servidor retira la instantánea de perfiles del registro al terminar el encargo y conserva la actividad. Para mover la base de datos cierra Sala primero y conserva la carpeta completa. Cada puerto utiliza su propia base.

El servidor escucha en IPv4 local y valida Host, Origin y un identificador de arranque. Solo se exponen los recursos de la aplicación. Las consultas rápidas duran hasta 90 segundos y cada intervención de un encargo hasta 180 segundos. Se admiten cuatro encargos abiertos, incluidas las pausas, hasta 40 agentes por árbol y 12 por conversación.

Los procesos se lanzan sin shell de comandos, con entorno reducido, modelos validados y opciones para limitar herramientas. Las CLI siguen usando sus propias credenciales y políticas. Revisa las configuraciones administradas y extensiones antes de usar información sensible. Una aprobación puede transmitir el contenido indicado entre varios proveedores. Los cambios de perfil, skills o instrucciones se aplican en el siguiente encargo.

## Compilar en macOS

`./compilar.command` compila en modo release con Cargo.lock, empaqueta el motor y firma localmente **Sala.app**. Requiere las herramientas de compilación de Apple y Rust estable. Usa primero la instalación del proyecto en `.rust-local` si existe. El paquete contiene los recursos de la interfaz, por lo que hay que recompilar después de modificar el código. La aplicación está preparada para uso local en Apple Silicon y carece de firma de distribución de Apple.

## Verificación

`cargo test --release` comprueba las rutas y el guardado con control de conflictos. `python3 -B tests/personajes.py` prueba el editor, una foto local de prueba, el aislamiento de las plantillas, el diseño móvil y la persistencia tras reiniciar en el puerto 48748. Utiliza Chromium con Playwright.

La prueba `python3 -B tests/gasto.py` usa Chromium y proveedores simulados en el puerto 48747. Comprueba los desgloses, la valoración de consultas pendientes, avisos, pausa, reanudación, recarga y móvil. Las pruebas de `tests/consumo_test.py` cubren los cálculos de caché y razonamiento, el aislamiento, la ejecución paralela, la importación, los límites y la persistencia tras reiniciar.

La prueba `python3 -B tests/recuerdos.py` verifica la biblioteca en escritorio y móvil, la recuperación tras reiniciar, los controles de privacidad y el intercambio entre proveedores simulados en el puerto 48746. Las pruebas de `tests/memoria_test.py` cubren el aislamiento entre agentes y proyectos, la selección de fragmentos, las correcciones, el presupuesto, la importación y la recuperación de una búsqueda interrumpida.

La prueba `python3 -B tests/loops_visual.py` recorre el editor de loops, el seguimiento y las decisiones humanas con un proyecto temporal en el puerto 48749. `tests/bucles_test.py` incluye pruebas locales en la copia aislada de macOS.

La prueba `python3 -B tests/flujos.py` utiliza Chromium, el puerto 48745 y tres proveedores simulados para comprobar el editor, las condiciones, las conversaciones, los invitados, el consumo y la reutilización entre proyectos. Las pruebas de `tests/procesos_test.py` también cubren la recuperación de una respuesta interrumpida, el aislamiento de la carpeta y los límites compartidos.

Ejecuta `python3 -B -m unittest discover -s tests -p '*_test.py'` para comprobar el motor, la recuperación, el paralelismo, los límites y los contadores sin red. `tests/direccion_test.py` cubre la dirección visual con visto bueno, la autocorrección en Blender y la memoria visual con proveedores simulados. `python3 -B tests/taller_real.py` usa Blender real en la copia aislada. `python3 -B tests/reinicio.py` reinicia dos veces un servidor de prueba en el puerto 48739, durante una pausa y durante una corrección, con proveedores simulados. Las pruebas de navegador requieren Playwright para Python y Chromium. En macOS, `python3 -B tests/carpeta.py` verifica un encargo temporal en el puerto 48742 con un simulador de modelo, Git, comandos y pruebas locales reales. Usa `python3 tests/plantillas.py` para comprobar los perfiles guardados, el aislamiento de memoria y la aplicación a equipos existentes en el puerto 48735. Ejecuta `python3 tests/organigrama.py` para probar la edición con ratón, tacto y formularios en un perfil temporal. `python3 tests/flujo.py` levanta una instancia temporal en el puerto 48734 con tres ejecutables simulados. Las pruebas históricas de servidor requieren el puerto 48731 libre. Ejecútalas con la instancia de uso diario cerrada y desde una copia temporal si quieres conservar las capturas antiguas. No añadas tests al PATH del usuario.

Referencias de los adaptadores en [Codex](https://developers.openai.com/codex/noninteractive/), [Claude Code](https://code.claude.com/docs/en/cli-reference) y [Gemini CLI](https://geminicli.com/docs/cli/headless/). La guía histórica se conserva en [docs/version-8.md](docs/version-8.md).
