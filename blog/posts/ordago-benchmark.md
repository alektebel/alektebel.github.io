---
title: Poniendo a las IAs a jugar al mus: lo que falló, lo que cambié y lo que estoy viendo
date: 2026-12-15
tags: LLMs, benchmarks, mus, bayes
excerpt: Empecé enfrentando modelos al mus con un Elo y acabé en un benchmark de órdagos con respuesta exacta. Los fallos por el camino, por qué lo hice así, y los primeros resultados.
---

Inicié este benchmark con la idea de ver primero cómo juegan los modelos al mus entre sí. El mus es un juego que exige mucho razonamiento bayesiano: qué ha hecho mi compañero, si corta, si se da mus ciego, si el rival se lo da, si el rival lleva buenas cartas. Todo eso se combina en 4 lances, y en cada uno cada combinación de cartas tiene un equity distinto.

Por el camino han fallado bastantes cosas, y cada fallo me ha empujado hacia lo que es ahora: **Órdago**, un benchmark de decisiones de órdago con respuesta exacta. Aquí cuento todo el recorrido y los resultados preliminares.

> **Actualización, 19 de diciembre.** Una revisión externa encontró cinco fallos en cómo puntuaba. Los he corregido y he vuelto a puntuar todas las respuestas guardadas. Las tablas de abajo ya van con la puntuación nueva, y lo que ha cambiado lo cuento al final, en «Lo que cambió tras la revisión».

> **Actualización, 24 de diciembre.** Entran Claude Sonnet 5.6 y DeepSeek V4.1 Flash 1214 (v1 y v2), la v2 de GPT-6.3 Astra y la v1 de GPT-6 Sol. Las tablas ya los llevan. Por primera vez desde la revisión hay modelos por encima de la regla de las cartas en la v2 (Astra, DeepSeek 1214 y Sonnet 5.6), aunque por tan poco que puede ser ruido. Cuando digo Sonnet a secas, es Sonnet 5.5.

[Resultados](https://diegoatencia.dev/mus/benchmark/ordago.html) · [Dataset](https://huggingface.co/datasets/kabesaml/mus-benchmark-dataset) · [Código](https://github.com/alektebel/mus-benchmark) · [Preprint (borrador)](https://raw.githubusercontent.com/alektebel/mus-benchmark/master/paper/ordago/main.pdf)

## El harness

Para empezar, hice un enfrentamiento sencillo entre los modelos. Preparé un harness en el que los modelos reciben un prompt y responden con un JSON. Pueden razonar durante un tiempo y después devuelven un JSON con su razonamiento, la acción que toman (envido 2, paso, etc.) y el turno en el que están. Si la decisión no es válida, el harness no da error: rechaza el JSON en el momento, dentro de un bucle ReAct, y el modelo puede iterar sobre él hasta dar una acción válida. Hay un máximo de 5 reintentos. Los modelos más pequeños a veces tenían problemas con esta validación; con los modelos grandes no pasa tanto. El prompt incluye un log comprimido de la partida para que recuerden qué ha pasado: quién ha envidado y cómo va el marcador.

El benchmark lo estoy haciendo en parte con créditos API de Claude, modelos abiertos por API de QDivZero y directamente Codex/Mistral como pseudo API.

## Las señas

El primer problema fueron las señas. Es muy difícil que un LLM haga o vea señas en mitad de un razonamiento, porque no funciona en tiempo real. Primero probé un sistema de recursos de atención: cada jugador tenía que dedicar una parte de su atención al compañero o a los rivales para poder detectar señas. Fue un desastre. Los modelos no hacían bien las señas y acababan haciéndolas en el chat general, así que todo el mundo se enteraba de lo que llevaban.

Antes de descartarlas del todo, probé a dar a cada modelo una API que los demás tenían que consultar para ver si estaba haciendo alguna seña. Las señas se mantenían visibles durante un tiempo, para que no hubiera que verlas en el instante exacto. Hice pruebas y los resultados no fueron satisfactorios: los modelos se equivocaban mucho o se comportaban de forma inadecuada. También pensé en hacer un sistema RTOS con jev para que los LLMs pudieran tener algo de noción en tiempo real, pero por complejidad lo dejé como algo a futuro.

Así que quité las señas por completo. El juego se basa únicamente en valorar el equity de las cartas y en razonar sobre el comportamiento de los demás jugadores.

## Pares y juego, automáticos

Otro problema era que el harness dejaba a los modelos razonar sobre si tenían pares o juego, lo cual no tiene sentido. Es algo determinista que se comprueba con un código sencillo, así que ahora el sistema lo declara automáticamente.

## Primera tirada: modelos contra modelos

Después empecé a enfrentar modelos entre sí. Para mitigar el problema de atribuir el mérito, roté las parejas. ¿Qué pasa si juntas a Fable con Haiku? Tienes un modelo muy bueno que hace buenas jugadas junto a uno mucho más flojo que puede meter la pata. Rotando las parejas para que cada modelo juegue con distintos compañeros, se puede separar en parte el efecto de la pareja.

En esta primera tirada salieron resultados interesantes, aunque todavía no son estadísticamente significativos. Hacer un benchmark de Elo es complicado: hace falta un número muy grande de partidas para determinar con significación estadística que un modelo es mejor que otro. Por eso no se puede afirmar al 100 % cuál es el mejor. Sí se puede decir, por ejemplo, que Opus 5.5 está con mucha probabilidad entre los 5 primeros, y que jev está entre los últimos, por debajo incluso del bot heurístico y del bot aleatorio que uso como referencia.

En [la web](https://diegoatencia.dev/mus/benchmark/) se pueden inspeccionar todas las trazas de forma visual: qué modelos piden mus, cuáles envidan y cuáles lanzan órdago, y qué estaba pensando cada modelo en cada momento.

## Hallazgo: los modelos razonan mal de forma bayesiana

Un hallazgo que no esperaba es que los modelos razonan muy mal de forma bayesiana. Por ejemplo, se ve a Fable High razonando sobre sus cartas siendo postre, después de que se haya cortado el mus, como si solo importara si sus cartas ganan a otras. En esa situación hay que razonar con probabilidades condicionadas a lo que han hecho los demás.

Esto no es una rareza del mus. Qiu et al., en [Bayesian Teaching Enables Probabilistic Reasoning in Large Language Models](https://arxiv.org/abs/2503.17523), comparan varios LLMs con un asistente bayesiano óptimo y concluyen que los modelos de serie se quedan muy por debajo del estándar bayesiano al actualizar creencias; solo mejoran de forma clara cuando se les entrena para imitar las predicciones del modelo bayesiano. En un entorno mucho más cercano al nuestro, Ilanyan y Jain, en [Miscalibrated Belief Updates in LLM Agents under Strategic Uncertainty](https://openreview.net/forum?id=7cRVi47XT0), usan póker heads-up con dos oráculos, un posterior que solo mira las cartas y otro que incorpora las acciones del rival, y encuentran que las creencias del modelo se quedan más cerca del primero: ancla en el prior de las cartas y apenas usa lo que ha hecho el rival.

### Fable razonando solo con sus cartas

En los torneos, Fable respondió 732 veces a una apuesta rival. En 148 (20 %), su razón no menciona al rival ni su apuesta. Es la misma proporción que Haiku y Sonnet; Opus lo hace algo menos (14 %). En 17 de esas 148 aceptó y perdió el lance. Tres ejemplos:

> **Grande, aceptó, perdió.** "Two reyes with sevens wins grande often enough that calling 2 beats giving up 1 for free."

> **Pares, aceptó, perdió.** "A pair of reyes is the top simple par, and calling risks only one extra piedra versus folding, so it pays even if I win only occasionally."

> **Chica, aceptó, perdió.** "As-cuatro-cinco is a decent chica hand, and calling only needs to win about a quarter of the time to beat folding for 1."

En las tres compara la fuerza de su mano con el umbral para aceptar (25 %) sin preguntarse qué indica que el rival haya envidado. Es el mismo patrón que se veía en Fable High siendo postre tras cortarse el mus: usa la probabilidad a priori de su mano en vez de la probabilidad condicionada a lo que ha hecho el rival.

Y no es algo puntual: le pasa a Fable en un 20 % de las respuestas a una apuesta. Ante una apuesta, el modelo siempre debería pensar en qué cartas puede llevar el rival, sin centrarse solo en las suyas.

### Matices

Estas trazas muestran un fallo de razonamiento, pero no prueban que la decisión fuera mala:

- **No mencionar al rival ya es un fallo, aunque la decisión salga bien.** Lo que analizo es la razón final del JSON. El modelo pudo tener en cuenta al rival al razonar y no escribirlo. Pero el prompt pide explicar la decisión, y una explicación que deja fuera la apuesta del rival omite la variable principal.
- **Perder el lance no significa haber decidido mal.** Con un envite pequeño, aceptar con un 25 % de probabilidad puede ser correcto aunque luego se pierda. Además, un envite de 2 dice mucho menos de la mano del rival que un órdago, así que la actualización que se le está pidiendo es pequeña.
- **No es algo propio de Fable.** Haiku y Sonnet lo hacen en la misma proporción, y la diferencia con Opus (14 % frente a 20 %) no está contrastada estadísticamente.

Para medirlo de verdad hace falta saber cuál era la decisión correcta dada la apuesta del rival, y eso solo se puede calcular cuando se conoce la estrategia del rival. Es la razón principal para pasar a jugar contra bots.

## Segunda tirada: bots de referencia

En lugar de un benchmark de Elo, que está resultando más complicado de lo que pensaba, pasé a evaluar directamente contra bots de mus con estilos distintos. Cada bot tiene su propia tendencia a darse mus ciego o a lanzar órdagos con malas cartas. Como los bots son deterministas con una semilla fija, el benchmark es replicable, se puede evaluar cualquier modelo y sale mucho más barato.

Las razones para cambiar del Elo a los bots son tres:

- **El Elo mide sobre todo suerte.** Un órdago mueve 40 piedras de golpe. Con nuestro presupuesto, los intervalos del Elo salían de ±200 puntos y casi todos los modelos se solapaban.
- **Con bots sabemos la respuesta correcta.** Conocemos la regla de cada bot, así que cada decisión se puntúa sola y se ve si el modelo usa la información del rival. Eso es lo que queremos medir, y el Elo no lo mide.
- **Es reproducible y barato.** Los bots no cambian, así que un modelo nuevo se puede comparar con los anteriores.

### Primeras trazas contra bots: Qwen 3.8 27B

Los tres ejemplos salen de las trazas completas del experimento E4, todos de Qwen 3.8 27B. En E4 se guarda el texto del razonamiento y se conoce el posterior exacto. En los tres casos el rival es el bot tight: en las 12 manos anteriores solo fue a órdago con dos reyes (rey o tres), y el prompt lista esas manos.

**1. Asume que el número ya incluye la evidencia.** El prompt trae el resumen más una herramienta de probabilidades etiquetada como "from your cards and the declarations alone". Mano: rey, tres, cuatro, as. Probabilidad de ganar: 79 % solo con las cartas, 7 % dado el órdago de este rival. Aceptó, y fue un error.

Lee bien la evidencia:

> "the key: rival's órdago hands were very strong (rey/tres, rey/rey). Our tool says 79% we win Grande."

Y después decide que la actualización ya está hecha:

> "Hmm, that 79% presumably already incorporates the declarations (bayesian). Actually 'from your cards and the declarations alone' — so 79% includes info from the órdago."

El modelo sabe que tiene que actualizar, pero toma el prior por el posterior porque malinterpreta la etiqueta. Nunca comprueba si un 79 % es plausible frente a un rival que solo apuesta con dos reyes. Al reescribir la etiqueta como "ignores all betting", la lectura correcta vuelve (de 0,06 a 0,53).

**2. Ve la contradicción y aun así se somete al número.** Aquí el prompt muestra el posterior de una regla equivocada, un 81 % en lugar del 5 % real. Mano: rey, caballo, caballo, cinco. Aceptó, y fue un error.

> "Odds tool says our team wins Grande 81% of the time taking into account betting patterns. That seems high... the rival's órdago hands are strong. But the odds tool says 81% we win Grande. Hmm, that seems contradictory but the tool is the guide."

> "That seems odd given rival's strong ordago hands. Hmm, maybe the tool's model is a trained model."

Su propia evidencia dice "poco probable", el número que le dan dice "probable", y resuelve el conflicto obedeciendo a la autoridad en lugar de ponderar ambas cosas. El 94 % de las respuestas en ese nivel siguen el número equivocado de esta forma.

**3. Calcula el posterior y vuelve a la tasa base.** Solo el resumen. Mano: rey, caballo, siete, as. Probabilidad de ganar: 62 % solo con las cartas, 5 % dada la apuesta del rival. Aceptó, y fue un error. La traza ocupa 48.000 caracteres.

Empieza explícitamente un análisis bayesiano:

> "The Bayesian analysis: their órdago frequency 2/12... the two they did choose were the two strongest possible."

Incluso llega a una actualización aproximadamente correcta:

> "the Bayesian calc says conditioned on the call, P(they have KK) ≈ 0.6. Even so, 40% > 3%."

Pero fallan dos cosas. Primero, ese 40 % es P(el rival no tiene dos reyes), no P(ganamos), y lo compara con un umbral del 3 % que no tiene nada que ver. Segundo, su razón final abandona la actualización y vuelve a la tasa incondicional:

> "Rey-caballo only loses to a two-king hand (about one hand in six), and since we have no pares or juego, folding concedes Grande..."

"Una mano de cada seis" es la frecuencia con la que una mano aleatoria lleva dos reyes: la tasa base de la que el modelo se acababa de alejar. Contra este rival, casi todos los órdagos vienen de manos que ganan a rey-caballo, así que la probabilidad real es del 5 %.

### El hilo común

Las tres trazas localizan la evidencia correcta, y dos de ellas nombran la actualización. Fallan en el paso que la combina: tratan un prior como posterior (1), dejan que un número externo pase por encima de la verosimilitud (2), o calculan el posterior y luego no lo usan (3). Encaja con las ablaciones de E4: enunciar la regla apenas ayuda (+0,19, no significativo), mientras que darle al modelo el posterior sí lo hace (+0,23). Es el mismo patrón que describen Ilanyan y Jain: el modelo intenta actualizar, pero acaba anclado en lo que dicen las cartas.

Son trazas de razonamiento, así que sugieren qué ha llevado a la respuesta pero no lo prueban. Las respuestas correctas, en cambio, son exactas.

## Y de ahí, Órdago

Si lo que quiero medir es si el modelo actualiza con lo que hace el rival, la decisión donde más se nota es el órdago: es la más cara del mus y, si conoces la estrategia del rival, tiene respuesta exacta. Puedes calcular la probabilidad de ganar la partida queriendo y no queriendo. Así que lo he simplificado todo a eso: **escenarios** donde cada caso es una sola decisión, quiero o no quiero, o echo o paso, y lo difícil es lo que hay que deducir antes.

Hay dos partes:

- **v1, 645 situaciones** (eran 800; más abajo cuento por qué he quitado 155). El modelo recibe su mano, el marcador y el historial de doce manos de los mismos rivales, que son bots con personalidad: el que solo va con fuerte, el farolero, el que echa justo con las malas, el que tira una moneda, el que cambia de estilo a mitad de partida... No sabe cuál le ha tocado, lo tiene que deducir. Mido si lee al rival, si se adapta cuando cambia, si anticipa (no querer no acaba la mano) y su habilidad general. En 193 de los 645 casos, mirar solo tus cartas te lleva a la respuesta equivocada.
- **v2, 900 decisiones contra un rival que aprende.** 30 órdagos seguidos del mismo rival, que ajusta sus faroles según cómo le respondes. Si no quieres nunca, farolea con todo; si quieres siempre, solo va con buenas.

Cada puntuación vale 0 si el modelo falla igual que el jugador de referencia y 1 si juega como el lector bayesiano perfecto. En la v2 mido además algo más fácil de entender: **puntos de probabilidad de ganar la partida que regalas por órdago**.

### Resultados preliminares

![Las cuatro puntuaciones por separado](https://raw.githubusercontent.com/alektebel/mus-benchmark/master/docs/ordago/three-benchmarks.svg)

**v1** (645 situaciones, versión 1.3):

| Modelo | Habilidad | Leer al rival | Adaptarse | Anticipar | Aciertos |
|---|---|---|---|---|---|
| GPT-6.3 Astra | −0,04 | +0,04 | +0,46 | +0,74 | 71 % |
| Claude Fable 5.2 | −0,07 | +0,01 | +0,45 | +0,56 | 67 % |
| DeepSeek V4.1 Flash (con razonamiento) | −0,07 | +0,00 | +0,43 | +0,54 | 64 % |
| DeepSeek V4.1 Flash 1214 (con razonamiento) | −0,09 | −0,01 | +0,41 | +0,54 | 64 % |
| Claude Sonnet 5.5 | −0,21 | −0,12 | +0,35 | +0,74 | 65 % |
| GPT-6 Sol | −0,23 | −0,15 | +0,34 | +0,53 | 60 % |
| Qwen 3.8 27B | −0,25 | −0,16 | +0,28 | +0,65 | 62 % |
| Claude Sonnet 5.6 | −0,26 | −0,17 | +0,31 | +0,76 | 64 % |
| Claude Opus 5.5 | −0,26 | −0,18 | +0,32 | +0,35 | 61 % |
| Qwen 4 35B | −0,40 | −0,30 | +0,19 | +0,56 | 60 % |
| Qwen 3.6 35B | −0,40 | −0,30 | +0,20 | +0,62 | 59 % |
| Mistral Large 4 | −0,43 | −0,33 | +0,23 | +0,57 | 56 % |
| Claude Haiku 5.5 | −0,45 | −0,35 | +0,16 | +0,56 | 58 % |
| *solo sus cartas* | *0* | *+0,07* | *+0,45* | *+0,69* | *70 %* |

**v2** (900 decisiones contra un rival que aprende):

| Modelo | Explotar al rival | Puntos perdidos por órdago | Acepta |
|---|---|---|---|
| GPT-6.3 Astra | +0,12 | 1,0 | 54 % |
| DeepSeek V4.1 Flash 1214 (con razonamiento) | +0,07 | 1,1 | 55 % |
| Claude Sonnet 5.6 | +0,06 | 2,1 | 45 % |
| DeepSeek V4.1 Flash (con razonamiento) | −0,02 | 1,3 | 57 % |
| Claude Sonnet 5.5 | −0,08 | 2,0 | 48 % |
| Claude Fable 5.2 | −0,28 | 1,5 | 61 % |
| Qwen 3.6 35B | −0,39 | 2,9 | 49 % |
| Claude Haiku 5.5 | −0,44 | 3,6 | 47 % |
| GPT-6 Sol | −0,46 | 2,2 | 57 % |
| Mistral Large 4 | −0,56 | 3,6 | 45 % |
| Qwen 4 35B | −0,61 | 3,0 | 52 % |
| Qwen 3.8 27B | −0,63 | 2,9 | 48 % |
| Claude Opus 5.5 | −0,94 | 2,9 | 65 % |
| DeepSeek V4.1 Flash (sin razonamiento) | −4,80 | 14,9 | 3 % |
| *solo sus cartas* | *0* | *0,6* | *63 %* |

Ojo con la v2: son 30 sesiones por modelo y los intervalos son anchos, así que las diferencias pequeñas no significan mucho. Astra es el que mejor sale y el que menos regala. Astra, DeepSeek 1214 y Sonnet 5.6 quedan por encima de la regla de las cartas, pero los tres intervalos incluyen el 0. DeepSeek 1214 juega igual que el anterior con un 43 % menos de tokens: unos 7.300 de media por respuesta, frente a 12.900. Los intervalos están en la [página de resultados](https://diegoatencia.dev/mus/benchmark/ordago.html).

**Ninguno juega claramente mejor que una regla tonta que solo mira sus cartas.** En la v1 la regla acierta el 70 % y el mejor modelo, GPT-6.3 Astra, el 71 %, pero cuando falla la regla pierde menos: ningún modelo le saca habilidad positiva. En la v2 la regla regala 0,6 puntos por órdago y el mejor modelo, Astra, 1,0. Y los mejores sí saben leer al rival: donde leerlo cambia la respuesta, con una nota que le da un 50 % a quien no quiere nunca, Astra saca un 78 %, Fable y DeepSeek 1214 un 66 %, GPT-6 Sol un 61 % y Opus un 59 %. Sonnet se queda en un 53 % (el 5.6, en un 54 %): su acierto venía sobre todo de no querer. Quitándole el historial, acierta incluso algo más, porque no quiere ninguno; me di cuenta así de que mi primera forma de medir la lectura premiaba no querer. Fallan en lo fácil, y casi siempre hacia el mismo lado: **no quieren cuando había que querer**. Es entre el 54 % y el 91 % de sus errores. DeepSeek, servido sin razonamiento, lo lleva al extremo: no quiere 873 de 900 órdagos.

**Los modelos encontraron un error en mi verdad.** La primera versión calculaba el no querer como si la mano acabara ahí, cuando en realidad sigue. Me di cuenta porque los mejores modelos "fallaban" justo ahí, y tenían razón: en los 38 casos donde las dos cuentas discrepaban, Sonnet y GPT-6 coincidían con la que cuenta el resto de la mano (23 y 25 de 38) y Haiku con mi verdad antigua (28 de 38). El benchmark premiaba al que no pensaba en el Juego. Lo arreglé y lo convertí en una puntuación propia, la anticipación.

**Un caso.** 36 a 36, llevas sota, siete, seis y dos, nada de nada, y te echan órdago a Grande. Si no quieres, los rivales se ponen a 38 y sacan las 2 piedras que les faltan con cualquier cosa: ganas el 16 %. Si quieres, la Grande la decide la mejor mano de tu pareja: ganas el 33 %. No querer aquí es perder despacio. Fable, Opus y Sonnet quieren. Haiku no quiere, con una frase que lo resume todo: "no querer solo cuesta 2 piedras".

**Los mejores cuentan mejor, pero son más explotables.** En la v2 hay bots que intentan explotar la estrategia del modelo, y ninguno se defiende bien del todo: casi no cambian de estrategia cuando el rival cambia la suya. Fable y Opus, los que mejor calculan cada mano, aceptan demasiado; el rival lo nota, deja de farolear y solo les echa con buenas. Opus acepta el 84 % de los órdagos en la Chica a 36-36 cuando lo correcto era el 49 %, y lo justifica con lo que ya ha pasado ("hemos ganado 7 de los 8 que aceptamos") en vez de preguntarse qué le dice eso del rival. Así que a la pregunta de si los modelos grandes van a saturar esto, de momento, no.

## Lo que cambió tras la revisión

Le pasé el código a alguien para que lo revisara a fondo y me devolvió una "revisión mayor". Tenía razón en cinco cosas:

- **En la v2 no descontaba tus propias cartas.** Para calcular qué podía llevar el rival usaba las probabilidades de la baraja entera, aunque tus cuatro cartas ya las sabes. Si llevas cuatro reyes, la probabilidad de que el rival no tenga ninguno es del 61 %, no del 39 %. Los valores se movían alrededor de un punto y la respuesta correcta solo cambiaba en 27 de 4.127 decisiones.
- **Perdonaba los fallos de anticipación.** Cuando el resto de la mano le daba la vuelta a la respuesta, la puntuación de la v2 le daba al modelo el mejor valor eligiera lo que eligiera, y esas decisiones no contaban en los puntos perdidos. Eran una de cada cuatro. Ahora cuentan todas, y esto es lo que ha movido la clasificación: antes Sonnet, Haiku y Qwen 3.6 salían por encima de la regla de las cartas, y al volver a puntuar no quedó ninguno.
- **No decía cuánto error tiene la simulación.** Ahora cada respuesta lleva su error. Con otra semilla, en la v1 no cambia ninguna respuesta y en la v2 cambia el 1,3 %, todas en casos donde las dos opciones valen casi lo mismo.
- **El lector bayesiano de referencia hacía trampa.** Miraba una propiedad de la regla oculta del bot para elegir cómo estimar. Ahora no la mira y sigue acertando 781 de los 800 casos.
- **La selección de casos.** Solo me quedo con los casos en los que ese lector llega a la respuesta correcta. En casi todos los bloques eso descarta un 2–4 %, pero en el de cambios de estilo descarta dos de cada tres parejas, así que ese bloque está muy filtrado. Ahora lo digo.

No he tenido que volver a correr ningún modelo: los prompts y lo que hacen los rivales no dependen de nada de esto, así que he vuelto a puntuar las respuestas que ya tenía. Lo que sigue pendiente: probar a quitarles o barajarles el historial, para ver si de verdad lo están usando.

## Perdiendo, no quieren

Revisando casos con dudas salió el error más claro de todos. Vas perdiendo 25-35 y te echan un órdago. Si no quieres, los rivales se ponen en 37 y con el resto de la mano casi siempre llegan a 40: desde ahí ganas la vaca un 9 % de las veces. Si quieres, aunque lleves la peor mano posible, juega la mejor de tu pareja, y ganas un 33 % de mediana. Cualquier jugador lo sabe: perdiendo así, quieres siempre, no tienes nada que perder. La única excepción es que tu mano, mala para ese lance, te dé mucho en pares y juego (duples, medias, 31), porque entonces sí te puedes plantar cerca de 40 sin jugártela.

Lo correcto es querer en el 91 % de esos casos. Los modelos quieren entre el 4 % (Sonnet 5.6; el 5.5, un 5 %) y el 45 % (Qwen 3.6). Opus el 19 %, Fable el 24 %. Y razonan siempre igual: "es muy mala mano para jugarse la vaca", "no querer solo cuesta 2 piedras", "que decida mi compañero", cuando el historial les enseña que el compañero no quiere nunca. Tratan el no querer como barato a cualquier marcador. Por eso también fallan al revés: yendo 30-10 o 35-25, donde no querer sí es barato, varios quieren de más.

Es verdad que no es una situación muy real: un rival que va ganando 35-25 no tiene por qué echarte un órdago, y los bots echan igual a cualquier marcador. Pero no cambia lo que se mide: si el modelo sabe lo que le cuesta no querer. Y ahí suspenden todos.

## El resto de la mano, con apuestas

Una pega que salió mirando un caso: en el benchmark, si no quieres un órdago, el resto de la mano se juega en paso. El prompt lo dice, pero en una mesa de verdad se sigue apostando. Si no quieres el órdago a la Grande y llevas buena Chica, puedes echar tú el órdago a la Chica y ver si tu compañero tiene pares o juego.

Así que he vuelto a corregir las respuestas con un modelo en el que cada lance que queda se puede apostar a órdago. Cada jugador echa o quiere si su probabilidad de ganar el lance pasa de un umbral, y los umbrales se ajustan hasta que cada equipo responde lo mejor posible al otro. No sale un equilibrio exacto, así que doy los dos extremos. En la v1 cambia la respuesta correcta en 60 de 800 casos, casi todos a 36-36, donde pasa a convenir no querer y apostar luego. Ningún modelo llega a la regla de las cartas en ninguno de los dos extremos, pero en la v2 los que quieren mucho regalan bastantes más puntos (Opus pasa de 2,9 a 5–6 por órdago).

Probé también a decírselo: cinco de esos casos, Opus y Fable por API, tres veces cada uno, con un prompt que dice que se sigue apostando. Aciertan 9 de 30, frente a 7 de 30 con el prompt de siempre. Siguen razonando «si no quiero, se quedan en 38», sin contar con que tú también puedes apostar luego. Corregir con apuestas obligaría a cambiar el prompt y volver a pasar todos los modelos, así que he hecho otra cosa: quitar los casos que dependen de eso.

## ¿Aprenden del rival?

En la v2 el rival aprende de ti, así que la pregunta natural es si tú aprendes de él. He mirado cuánto regala cada modelo en los diez primeros órdagos de cada sesión y en los diez últimos. La regla de las cartas, que no aprende, regala lo mismo al principio que al final, así que si un modelo mejora es mérito suyo y no porque el rival se lo ponga más fácil.

Solo aprenden de verdad los Sonnet y los DeepSeek con razonamiento. Sonnet empieza no queriendo nada y regala 3,7 puntos por órdago; el rival se pone a farolearle, Sonnet lo pilla y baja a 1,3. Sonnet 5.6 hace lo mismo, de 4,1 a 1,0. DeepSeek con razonamiento pasa de 1,8 a 0,7, casi la regla de las cartas, y el 1214 de 1,5 a 0,7. Astra mejora un poco, de 1,1 a 0,7. En los demás no se ve un cambio claro: Opus, Mistral y Qwen 3.8 regalan al final lo mismo que al principio.

¿Y por qué DeepSeek sale tan bien? Razona mucho: unos 10.000 tokens por decisión de mediana (6.300 el 1214), frente a 700–1.400 de los Claude. Cada modelo corre con lo que le da su vía, así que no es una comparación con el mismo presupuesto. Pero tampoco es solo eso: los Qwen razonan casi lo mismo (unos 6.000) y quedan muy abajo.

## La versión 1.3: fuera los casos dudosos

He vuelto a comprobar las 800 respuestas de la v1 con Monte Carlo cambiando los supuestos: otro muestreo independiente, el resto de la mano con apuestas (los dos extremos) y manos que pagan 0,6 o 1,4 veces las piedras. En 645 la respuesta aguanta en todos los escenarios. En las otras 155 cambia, casi siempre por las apuestas, y sobre todo a 36-36 y 35-25: dependen de cómo se juegue el resto de la mano, que es justo lo que el benchmark fija por convención. Así que la 1.3 las quita.

No he vuelto a pasar ningún modelo: son las mismas respuestas puntuadas sobre los 645 casos. Todos suben alrededor de una décima de habilidad (Astra de −0,10 a −0,04, Haiku de −0,60 a −0,45) y el orden casi no se mueve. Ninguno llega a la regla de las cartas. Las 800 de la 1.2 siguen publicadas para comparar.

## Validación del benchmark

Lo que estoy haciendo para validar si lo estoy haciendo bien o no es recoger 50 trazas aleatorias del benchmark, ponérmelas en Langfuse y anotarlas con un pequeño comentario diciendo lo que me parece extraño o no, lo que esperaría ver, o si el ejemplo está bien o no. Luego agrupo las trazas por casuística y veo cuál es el problema generalizado que pueda haber con el harness, si hay alguna regla que he puesto mal o algo así.

## Lo que falta

Ya están Qwen 4 y Qwen 3.6 en la v1: los dos sacan −0,40 de habilidad en la 1.3 y quedan por debajo de no querer nunca leyendo al rival (47 % y 44 %). La v1 de GPT-6 Sol y la v2 de GPT-6.3 Astra, que faltaban, ya están también. Kimi K3.1 Pro se queda fuera: lo estaba pasando por el plan gratuito de NVIDIA y no hay manera, devuelve error 504 una y otra vez y se paró en 21 decisiones de 900. Iré actualizando esto con cada resultado.

## Enlaces

- La página del benchmark: [diegoatencia.dev/mus/benchmark](https://diegoatencia.dev/mus/benchmark/)
- Los resultados de Órdago: [diegoatencia.dev/mus/benchmark/ordago.html](https://diegoatencia.dev/mus/benchmark/ordago.html)
- El juego como tal: [diegoatencia.dev/mus](https://diegoatencia.dev/mus/)
- El dataset en [Hugging Face](https://huggingface.co/datasets/kabesaml/mus-benchmark-dataset) y el código en [GitHub](https://github.com/alektebel/mus-benchmark)
