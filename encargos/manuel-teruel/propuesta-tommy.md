# Soldadores Manuel y Quesería Teruel

**Del tubo a la rueda** · Propuesta inicial de Tommy Tomato · Pendiente de aprobación

[Abrir el encargo en Sala](http://127.0.0.1:48731/#encargo=704409c5-d2f0-47b6-a69d-451092207219)

## Concepto

Concepto creativo: «Del tubo a la rueda». Manuel presenta sus muebles con orgullo, hace un gesto de soldar y, al levantar el brazo, cambia el negocio entero. La esquina, el escaparate, la puerta y la pose permanecen. Un tubo curvado enlaza con una rueda de queso. En el estribillo reaparecen la silla cromada, el arco de soldadura y el banco de trabajo convertido en mostrador. Humor seco, actuación convencida y acabados deliberadamente modestos. Producción procedural de baja poligonización mediante el render de Sala, con personajes originales, cámara vertical, baile, rótulos y música sintética. Dos modeladores trabajan en paralelo sobre una arquitectura común. Un especialista de animación integra el movimiento y otro compone el anuncio musical. La dirección audiovisual coordina guion, montaje y continuidad. Tras la aprobación inicial revisaré y aprobaré personalmente los métodos, comunicaré decisiones y límites en los chats y reuniré los resultados. No se requieren servicios externos ni acceso a una carpeta para el diseño. La voz cantada o hablada y la exportación del archivo editable dependerán de las capacidades efectivas del render.

## Lectura del vídeo

Objetivo: crear un videoclip publicitario de barrio con identidad propia, una transformación comercial imposible y un estribillo que haga memorable el vínculo entre soldar y madurar queso. Observaciones de la referencia 1: formato vertical 576 × 1024, duración 105,349 s, 57 cortes detectados y estimación de 176 BPM. El mosaico muestra fachadas blancas, cielo cian, rótulos saturados, mobiliario geométrico, figuras humanas con texturas relativamente realistas, iluminación sencilla, contrapicados, vistas altas de mostradores, aproximaciones extremas y un bailarín diminuto sobre un producto gigantesco. Alterna publicidad literal con situaciones absurdas. Hay intervalos muy breves y otros superiores a nueve segundos. Hipótesis: evoca infografía comercial doméstica de finales de los 90 y primeros 2000, con ecos de videojuegos de esa época. El contraste entre solemnidad comercial y baile desproporcionado sostiene el humor. La época de producción, el software, los movimientos exactos y el contenido musical no se pueden determinar por el mosaico. El tempo procede de los metadatos. No se presupone haber escuchado la pista.

## Equipo y presupuesto

Cinco especialistas, dos de ellos modeladores. Separar espacio permanente y producto alimentario permite avanzar simultáneamente y concentrar detalle en la vitrina. Dirección combina guion y montaje. Animación combina rig, cámara e integración procedural. Música reúne composición y escritura vocal. Codex es el único proveedor disponible y todos usarán el modelo predeterminado de la cuenta. Estimo 150000 tokens del equipo más 32000 de coordinación, incluyendo contexto, propuestas de método y repeticiones probables. Reservo más capacidad para integración y animación por las dependencias entre geometría, escala y tiempo. Mis tokens cubren revisión de métodos, decisiones visuales, integración documental, preparación del render y control audiovisual. Cada paso se detiene al cumplir su control. Una vuelta basta para registrar especificaciones estables, dos permiten corregir contenidos y tres se reservan para continuidad, integración y render. Riesgos principales: exceso de detalle para el motor, legibilidad vertical, voz no disponible y persistencia del proyecto editable. Priorizaré la transformación, el baile y la claridad del anuncio. Los permisos de lectura, edición, Git, comandos y pruebas permanecen desactivados salvo activación de Dirección. La alternativa es trabajar con especificaciones y código textual y el render integrado disponible.

| Perfil | Función | Reporta a | Tareas | Pases máximos | Tokens estimados |
|---|---|---|---|---:|---:|
| Tommy Tomato | Coordinación, revisión e integración | Dirección | Supervisión | — | 32.000 |
| Clara Vidal | Dirección audiovisual, guion y montaje | Tommy Tomato | 1, 2, 7, 9, 11 | 10 | 30.000 |
| Óscar Ferrer | Modelado de arquitectura y taller | Clara Vidal | 4 | 2 | 24.000 |
| Inés Pastor | Modelado de quesería, producto y rotulación | Clara Vidal | 5 | 2 | 27.000 |
| Leo Santos | Animación 3D, cámara e integración Blender | Clara Vidal | 6, 8, 10 | 9 | 44.000 |
| Alba Ríos | Composición musical, letra y dirección vocal | Clara Vidal | 3 | 2 | 25.000 |

**182.000 tokens estimados** para la ejecución. La primera consulta ya realizada a Codex registró 13.229 tokens de entrada y 6.563 de salida en el proyecto de origen. El número de pases incluye el primer intento por tarea. Los 25 pases máximos se refieren a las tareas del equipo. Las consultas de propuesta, revisión e integración se contabilizan aparte.

## Dependencias

```mermaid
flowchart TD
  S1["1 · Clara · hasta 2 pases<br/>Tablero inicial y lectura de la referencia"]
  S2["2 · Clara · hasta 2 pases<br/>Fijar la estructura narrativa y el espacio común"]
  S3["3 · Alba · hasta 2 pases<br/>Componer el anuncio y escribir la voz"]
  S4["4 · Óscar · hasta 2 pases<br/>Construir la esquina y los muebles de Manuel"]
  S5["5 · Inés · hasta 2 pases<br/>Diseñar la vitrina y los quesos de Teruel"]
  S6["6 · Leo · hasta 3 pases<br/>Crear bailarín y gesto de transformación"]
  S7["7 · Clara · hasta 2 pases<br/>Cerrar el plan de planos con la música"]
  S8["8 · Leo · hasta 3 pases<br/>Integrar los módulos y preparar el proyecto editable"]
  S9["9 · Clara · hasta 2 pases<br/>Revisar continuidad, lectura y viabilidad del render"]
  S10["10 · Leo · hasta 3 pases<br/>Corregir e integrar la versión para render final"]
  S11["11 · Clara · hasta 2 pases<br/>Control final de montaje, sonido y entregables"]
  S1 --> S2
  S2 --> S3
  S2 --> S4
  S2 --> S5
  S2 --> S6
  S2 --> S7
  S3 --> S7
  S6 --> S7
  S3 --> S8
  S4 --> S8
  S5 --> S8
  S6 --> S8
  S7 --> S8
  S8 --> S9
  S9 --> S10
  S10 --> S11
```

## Decisiones de equipo

**Clara Vidal** · Una misma responsable puede mantener la intención cómica, el lenguaje visual y la estructura temporal desde el tablero hasta el montaje.

**Óscar Ferrer** · Primer modelador. La esquina compartida es el principal mecanismo de continuidad y requiere una geometría estable durante toda la transformación.

**Inés Pastor** · Segunda modeladora. La vitrina debe resistir primeros planos y comunicar un mercado español reconocible. Puede producirse en paralelo al taller.

**Leo Santos** · El baile, el cambio de escala y el relevo de escenarios comparten coordenadas y fotogramas. Concentrarlos reduce errores de integración y justifica la mayor estimación.

**Alba Ríos** · Unificar ritmo, melodía, eslóganes y prosodia facilita que el anuncio funcione incluso si la herramienta solo puede sintetizar instrumentos.

## Tablero local de Tommy

**01 · La esquina del barrio** · La referencia 1 inspira la fachada blanca recortada contra el cielo cian y la frontalidad del anuncio. La nueva esquina llevará carpintería azul industrial, un rótulo amarillo y mobiliario de tubo a la vista.

**02 · Manuel vende la silla** · Contrapicado publicitario. El bailarín demuestra la resistencia de una silla cromada con la solemnidad de quien presenta un coche de lujo. El brazo levantado prepara el cambio de negocio.

**03 · El tubo se convierte en queso** · Un primerísimo plano alinea el círculo del tubo con la corteza de una rueda. Un destello breve enlaza las superficies. La mano sigue su recorrido mientras cambia el rótulo.

**04 · Vitrina de mercado español** · Vista alta de cristal, perfiles metálicos, azulejo crema y balanza. Tres familias cromáticas separan los quesos. Las tarjetas blancas se reservan para variedad, curación y precio en euros por kilo.

**05 · El baile sobre la rueda** · El queso ocupa casi todo el cuadro. Manuel, diminuto y completamente convencido, marca el estribillo sobre la pasta. Una sombra de contacto y un leve desplazamiento de cámara revelan el tamaño.

**06 · El estribillo recuerda el taller** · Cierre con el nuevo rótulo sobre la misma puerta. Una rueda descansa en la silla de tubo que vimos al principio. El azul industrial sobrevive entre los tonos de corteza y enlaza las dos identidades.

## Tareas y controles

### 1. Tablero inicial y lectura de la referencia

Clara Vidal · 2 pases como máximo · Inicio

Entregar al principio un tablero propio y una ficha de evidencias. La referencia 1 muestra esquina blanca, cielo cian, rótulos intensos, bailarín de rojo, vistas altas de mostrador, contrapicados y producto gigantesco. Estudiar su contraste de escalas y modestia gráfica. Diferenciar época evocada y fecha real desconocida. Proponer composiciones originales para taller, cambio, vitrina y baile. No reproducir personajes, logotipos ni encuadres exactos.

**Control** · ¿El tablero permite reconocer cuatro situaciones originales y distingue las observaciones de la referencia 1 de las hipótesis?

### 2. Fijar la estructura narrativa y el espacio común

Clara Vidal · 2 pases como máximo · Después de 1

Escribir guion y contrato de escena. Reservar 0–12 s para el reclamo, 12–32 para muebles y baile, 32–40 para la transformación, 40–62 para la quesería, 62–80 para el bailarín diminuto, 80–99 para el estribillo con recuerdos del taller y 99–105 para el cierre. Definir esquina, ejes, medidas, plano del suelo, posición del rótulo, gesto compartido y convenciones de nombres. Documentar la propuesta para el render de Sala y sus límites conocidos.

**Control** · ¿La escaleta cubre los 2520 fotogramas y establece un único sistema de coordenadas para los dos negocios?

### 3. Componer el anuncio y escribir la voz

Alba Ríos · 2 pases como máximo · Después de 2

Crear música y letra originales sobre la escaleta. Tomar los 176 BPM estimados de la referencia 1 como indicio de energía. Proponer 176 BPM en 4/4, que permite 77 compases en 105 segundos, con sensación de medio tiempo en algunas frases. Diseñar percusión sintética, bajo, teclado festivo y golpes metálicos propios. Probar como gancho «Manuel, dale al metal. Teruel, qué bien sabe al final». Entregar melodía, eventos temporizados, letra, acentos, guía vocal y alternativa instrumental.

**Control** · ¿Los 77 compases completan 105 segundos y los nombres de ambos negocios se entienden en la guía rítmica?

### 4. Construir la esquina y los muebles de Manuel

Óscar Ferrer · 2 pases como máximo · Después de 2

Producir especificación y código procedural de fachada, acera, puerta, escaparate, persiana, banco de soldar, tubos, juntas, sillas y mesas. La referencia 1 aporta el volumen blanco de esquina, el cielo plano y los rótulos frontales. Crear una silueta y gráfica propias en azul industrial y amarillo. Organizar colecciones fijas y sustituibles. Conservar una silla y un tramo de tubo como motivos recurrentes. Entregar dimensiones y puntos de anclaje.

**Control** · ¿Se pueden sustituir los rótulos y el mobiliario sin mover la arquitectura, la puerta ni los anclajes del bailarín?

### 5. Diseñar la vitrina y los quesos de Teruel

Inés Pastor · 2 pases como máximo · Después de 2

Producir módulo procedural de vitrina con base, cristal, perfiles, bandejas, azulejos, báscula y una rueda grande apta para baile. En la referencia 1 se ven mostradores geométricos grises, producto agrupado y vistas elevadas. Reinterpretarlos como mercado español con cortezas, interiores y cuñas diferenciados. Preparar carteles originales de oveja curado 24,90 €/kg, cabra semicurado 21,50 €/kg y mezcla tierno 14,80 €/kg. Marcar los precios como ficticios en la documentación. Diseñar rótulo Quesería Teruel.

**Control** · ¿Hay tres variedades con curación y precio legibles, una báscula, azulejos y una rueda con superficie de apoyo definida?

### 6. Crear bailarín y gesto de transformación

Leo Santos · 3 pases como máximo · Después de 2

Diseñar personaje adulto original de baja poligonización con ropa de trabajo azul y camiseta coral, manos articuladas y calzado reconocible. La referencia 1 muestra posturas enérgicas, contrapicados y un bailarín miniaturizado. Crear pasos propios, balanceo, giro y gesto de levantar el brazo como si trazara un cordón de soldadura. Especificar poses y apoyos a 24 fps. Hacer que la mano marque el cambio de rótulo y que la trayectoria continúe después. Preparar una variante de escala para el queso.

**Control** · ¿Las poses anterior y posterior al cambio conservan la trayectoria de la mano, el apoyo de los pies y la orientación corporal?

### 7. Cerrar el plan de planos con la música

Clara Vidal · 2 pases como máximo · Después de 2, 3, 6

Entregar planos.csv con identificador, inicio y fin en fotogramas, duración, óptica, posición de cámara, movimiento, acción, texto y acento musical. La referencia 1 contiene 57 cortes detectados, ráfagas cortas y pausas largas. Diseñar un montaje propio de aproximadamente 45–60 planos, con pausas para precios, contrapicados, detalles de soldadura, transición circular tubo-queso, vista alta de vitrina y revelación de escala. Ajustar los bloques a compases y fijar los fotogramas del gesto y los retornos del taller.

**Control** · ¿El CSV cubre de 1 a 2520 sin huecos ni solapamientos y sincroniza los cambios principales con acentos musicales identificados?

### 8. Integrar los módulos y preparar el proyecto editable

Leo Santos · 3 pases como máximo · Después de 3, 4, 5, 6, 7

Unir arquitectura, vitrina, mobiliario, bailarín, cámaras y eventos musicales. Entregar código Blender modular, parámetros de ejecución, colecciones con nombres comprensibles, materiales originales, pistas de animación y escenas.json. Preparar la transformación por continuidad de pose, el baile sobre la rueda y las reapariciones del taller. Evitar dependencias de recursos externos. Adaptar la propuesta al formato de entrada admitido por el render de Sala. Documentar cualquier función que el motor no admita.

**Control** · ¿La integración define todas las escenas, conserva los módulos editables y asigna una cámara y una acción válidas a cada tramo?

### 9. Revisar continuidad, lectura y viabilidad del render

Clara Vidal · 2 pases como máximo · Después de 8

Auditar guion, CSV y escena integrada. Preparar para Tommy una selección de fotogramas de control de fachada, soldadura, gesto antes y después, carteles, vitrina, miniatura y cierre. Evaluar las previsualizaciones que Sala permita obtener. Comparar con la referencia 1 únicamente en energía, contraste de escala y carácter comercial. Localizar errores, priorizar correcciones y registrar qué comprobaciones solo se han podido hacer sobre el código o la especificación.

**Control** · ¿Existe una revisión trazable de los momentos críticos y una lista explícita de fallos o verificaciones todavía pendientes?

### 10. Corregir e integrar la versión para render final

Leo Santos · 3 pases como máximo · Después de 9

Resolver las incidencias de la revisión. Preparar para Tommy la solicitud final del render integrado de Sala con 2520 fotogramas, cámara 9:16, música sintética y rótulos. Incorporar voz únicamente si existe soporte real. Solicitar conservación del .blend si está disponible. Si los límites obligan a dividir, definir segmentos contiguos con tiempo musical global. Entregar fuente definitiva y registrar los cambios de fidelidad necesarios. Tommy gestionará el render disponible y trasladará los resultados para revisión.

**Control** · ¿Se han corregido las incidencias críticas y queda especificada una versión renderizable con los límites de exportación identificados?

### 11. Control final de montaje, sonido y entregables

Clara Vidal · 2 pases como máximo · Después de 10

Revisar los resultados efectivamente devueltos por Sala junto con la documentación final. Comprobar duración, orientación, continuidad del gesto, lectura de carteles, regreso de los muebles, escala del bailarín, sincronía, presencia o ausencia de voz y cierre comercial. Contrastar el inventario de MP4, .blend y fuentes con los archivos disponibles. Entregar informe de conformidad, correcciones posibles y pendientes concretos para que Tommy reúna el paquete final sin atribuir pruebas no realizadas.

**Control** · ¿Cada entrega solicitada figura como verificada, disponible sin verificar o pendiente con una causa concreta?

## Criterios de Tommy

Duración objetivo de 105 s exactos, 2520 fotogramas a 24 fps, vertical 9:16 y resolución objetivo 576 × 1024 o superior si Sala lo admite. Verificar continuidad de fachada y gesto mediante fotogramas consecutivos del cambio. Ambos nombres completos deben leerse en pantalla. El taller incluirá tubos, soldaduras visibles, banco, sillas y mesas. La quesería tendrá vitrina acristalada, ruedas enteras, cortezas diferenciadas, cuñas, azulejos, báscula y al menos tres carteles legibles con variedad, curación y €/kg. Comprobar planos generales, contrapicados, primeros planos, vista superior y baile diminuto con contacto estable sobre el queso. En cada retorno del estribillo aparecerá un elemento reconocible del taller. Revisar sincronía musical, comprensión de los eslóganes, ausencia de marcas de agua, textos truncados, penetraciones graves, imágenes o sonidos extraídos de la referencia y fotogramas vacíos. Distinguir las comprobaciones realizadas de las pendientes por limitaciones de Sala.

## Entregables previstos

Ahora se entrega exclusivamente este plan y su tablero local. Tras aprobarlo, reuniré guion.md, direccion-visual.md, planos.csv con fotogramas de entrada y salida, continuidad.md, letra-y-musica.md, escenas.json, código procedural de Blender en Python, instrucciones de reconstrucción y control-de-calidad.md. Se solicitarán al render de Sala el MP4 final con música sintética y el proyecto .blend editable. Si el motor no devuelve el .blend, se entregará el código fuente organizado y quedará pendiente generar y comprobar ese archivo en Blender. Si no admite voz, se entregarán la letra original, la guía rítmica y los subtítulos temporizados junto a la versión instrumental, identificando la locución como pendiente. Si hay límites de duración o exportación se identificarán los segmentos obtenidos y el montaje pendiente. No se prometerán archivos audiovisuales que el motor no haya producido.

## Cómo se ejecuta en Sala

Solo se ha solicitado la propuesta inicial. Al aprobarla, los especialistas propondrán sus métodos y Tommy podrá pedir una corrección por agente. Los controles de las tareas se basan en lo que cada agente comunica. Si se agotan los pases o Tommy rechaza un método corregido, el proyecto se detiene y registra el motivo.

Los pasos de los especialistas, incluido el 11, se ejecutan antes del render. Las verificaciones que dependan del MP4 deberán quedar pendientes en ese informe. Sala usa un generador fijo de Blender y entrega como texto el código que propongan los agentes. Tommy revisa fotogramas de un piloto de hasta 12 segundos. En el MP4 final se comprueban automáticamente la resolución, la duración y la presencia de audio. La revisión completa de la sincronía y de cada fotograma queda fuera de ese control técnico.
