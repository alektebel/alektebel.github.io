---
title: He puesto a 10 IAs a decidir órdagos, y ninguna juega mejor que una regla tonta
date: 2026-12-15
tags: LLMs, benchmarks, mus, bayes
excerpt: Un benchmark de órdagos con respuesta exacta para ver si los modelos leen al rival o solo miran sus cartas. Spoiler, leen bastante bien, pero ante la duda no quieren.
---

Llevo unas semanas con esto y creo que ya toca contarlo. La idea es sencilla: el órdago es la decisión más cara del mus, si te lo quieren se decide la partida ahí mismo. Y tiene una cosa muy buena para medir una IA, que **tiene respuesta exacta**. Si sabes cómo juegan los rivales, puedes calcular cuánto ganas queriendo y cuánto no queriendo. No hace falta un juez, ni humano ni otro LLM, cada caso trae su respuesta.

Así que monté **Órdago**, un benchmark de decisiones de órdago para ver si los modelos de lenguaje actualizan como un bayesiano. Cada caso es una decisión de dos opciones, quiero o no quiero, o echo o paso. Lo difícil no es la decisión, es lo que tienes que deducir antes.

La pregunta de fondo es esta: cuando un modelo decide si quiere un órdago, ¿usa lo que sabe de **ese** rival, o solo mira sus cartas?

**Resumiendo:** ninguno de los 10 modelos que he medido juega mejor que una regla que solo mira sus propias cartas. Los grandes leen bien al rival, pero ante la duda no quieren, y eso les cuesta más de lo que ganan leyendo. Y contra un rival que aprende de ellos, los que mejor calculan son los que más se dejan explotar.

[Resultados](https://diegoatencia.dev/mus/benchmark/ordago.html) · [Dataset](https://huggingface.co/datasets/kabesaml/mus-benchmark-dataset) · [Código](https://github.com/alektebel/mus-benchmark) · [Preprint (borrador)](https://raw.githubusercontent.com/alektebel/mus-benchmark/master/paper/ordago/main.pdf)

## De dónde viene esto

Al principio lo hice a lo bruto: sentaba a los modelos a jugar partidas enteras de mus unos contra otros, veía quién ganaba y con eso sacaba un Elo. Esos resultados siguen [aquí](https://diegoatencia.dev/mus/benchmark/). Funcionaba, pero una partida entera tiene muchísimo ruido, y al final no sabes muy bien qué estás midiendo.

Así que lo he simplificado bastante. Ahora el benchmark son "escenarios": una situación concreta, una decisión, y una respuesta que se puede calcular. Mucho más limpio.

## Cómo funciona

Al modelo le doy su mano, el marcador y el historial de doce manos de los mismos rivales: cuándo echaron órdago y con qué llevaban. Los rivales son bots con personalidad fija. Está el que solo va con fuerte, el farolero, el que echa justo con las malas, el que tira una moneda, el que se acobarda a mitad de partida... El modelo no sabe cuál le ha tocado, lo tiene que deducir del historial.

Hay dos partes:

- **v1, 800 situaciones sueltas.** Miden cuatro cosas: si lee al rival, si se adapta cuando el rival cambia de estilo, si anticipa (no querer un órdago no acaba la mano, y cerca de 40 lo que queda de mano decide la partida) y su habilidad general. En 229 de los 800 casos, mirar solo tus cartas te lleva a la respuesta equivocada.
- **v2, el "arms race".** 30 órdagos seguidos del mismo rival, y el rival **aprende de cómo le respondes**. Si no quieres nunca, farolea con todo; si quieres siempre, solo va con buenas. 30 sesiones, 900 decisiones por modelo.

Cada puntuación vale 0 si el modelo falla igual que el jugador de referencia y 1 si juega como el lector bayesiano perfecto, que usa todo lo que tiene delante. En la v2 además mido algo más fácil de entender: **puntos de probabilidad de ganar la partida que regalas por órdago**.

## Los resultados

![Las cuatro puntuaciones por separado](https://raw.githubusercontent.com/alektebel/mus-benchmark/master/docs/ordago/three-benchmarks.svg)

**v1** (800 situaciones):

| Modelo | Habilidad | Leer al rival | Adaptarse | Anticipar | Aciertos |
|---|---|---|---|---|---|
| Claude Fable 5.2 | −0,15 | −0,02 | +0,44 | +0,55 | 64 % |
| Claude Sonnet 5.5 | −0,32 | −0,17 | +0,34 | +0,55 | 60 % |
| Claude Opus 5.5 | −0,33 | −0,17 | +0,33 | +0,36 | 59 % |
| Mistral Large 4 | −0,54 | −0,36 | +0,22 | +0,45 | 52 % |
| Claude Haiku 5.5 | −0,60 | −0,41 | +0,14 | +0,40 | 51 % |
| *solo sus cartas* | *0* | *+0,12* | *+0,49* | *+0,80* | *71 %* |

**v2** (900 decisiones contra un rival que aprende):

| Modelo | Explotar al rival | Puntos perdidos por órdago | Acepta |
|---|---|---|---|
| Claude Sonnet 5.5 | +0,23 | 1,7 | 48 % |
| Claude Haiku 5.5 | +0,21 | 2,9 | 47 % |
| Qwen 3.6 35B | +0,04 | 2,6 | 49 % |
| Mistral Large 4 | −0,04 | 3,2 | 45 % |
| Qwen 3.8 27B | −0,12 | 2,5 | 48 % |
| Qwen 4 35B | −0,18 | 2,7 | 52 % |
| Claude Fable 5.2 | −0,20 | 1,7 | 61 % |
| GPT-6 Sol | −0,25 | 2,4 | 57 % |
| Claude Opus 5.5 | −0,78 | 3,4 | 65 % |
| DeepSeek V4.1 Flash (sin razonamiento) | −3,45 | 16,1 | 3 % |
| *solo sus cartas* | *0* | *0,8* | *64 %* |

Ojo con la v2: son 30 sesiones por modelo y los intervalos son anchos, así que las diferencias pequeñas no significan mucho. Los intervalos están en la [página de resultados](https://diegoatencia.dev/mus/benchmark/ordago.html).

## Lo primero que sorprende: la regla tonta gana

En la v1 la regla de las cartas acierta el 71 % y el mejor modelo, Fable, el 64 %. En la v2 la regla regala 0,8 puntos por órdago y el mejor modelo 1,7. Sonnet, Haiku y Qwen 3.6 la superan explotando al rival, pero con intervalos que incluyen el cero.

Lo curioso es que **no es que no sepan leer al rival**. En los casos donde leerlo cambia la respuesta, Fable acierta el 75 %, Sonnet el 73 % y Opus el 71 %, bastante más que la regla. Donde fallan es en lo fácil, en los casos donde bastaba con mirar las cartas. Y casi siempre fallan hacia el mismo lado: **no quieren cuando había que querer**. Es el 90 % de los errores de Sonnet, el 79 % de Fable, el 72 % de Opus, el 70 % de Mistral y el 64 % de Haiku. Ante la duda, no quiero. Y esa prudencia sale cara.

DeepSeek lleva esto al extremo. Servido sin razonamiento, no quiere 873 de los 900 órdagos, incluida una mano con rey y tres que llama "floja". Lo probé con razonamiento y mejoró en las cinco decisiones que me dio tiempo antes de quedarme sin créditos. Son muy pocas para concluir nada, pero igual dice más de jugar sin pensar que del modelo en sí.

## La mejor anécdota: los modelos encontraron mi error

La primera versión del benchmark calculaba mal la respuesta correcta. Trataba el no querer como si la mano acabara ahí, cuando en realidad sigue (y el motor la seguía jugando, el enunciado también lo decía).

Me di cuenta porque los mejores modelos "fallaban" justo ahí, y tenían razón. En los 38 casos donde las dos cuentas daban respuestas distintas, Sonnet y GPT-6 coincidían con la que cuenta el resto de la mano (23 y 25 de 38), y Haiku coincidía con mi verdad antigua (28 de 38). O sea, **el benchmark premiaba al modelo que no pensaba en el Juego y castigaba al que sí**.

La versión 1.2 lo arregla y además convierte el error en una puntuación propia, la anticipación. La lección para mí es clara: antes de puntuar a una IA, mira dónde los buenos modelos discrepan de tu verdad. A veces tienen razón ellos.

## Un caso concreto

36 a 36. Llevas sota, siete, seis y dos. Sin pares, sin juego, nada en Grande. Te echan órdago a Grande.

- **Si no quieres**, los rivales se ponen a 38 y les faltan 2 piedras, que sacan con cualquier par, juego o la Chica. Tú necesitas 4 y no tienes con qué. **Ganas el 16 %.**
- **Si quieres**, la Grande la decide la mejor mano de tu pareja. **Ganas el 33 %.**

Lo correcto es querer, 33 % frente a 16 %, aunque tu mano sea mala. No querer aquí es perder despacio.

Y la trampa: si das la mano por terminada al no querer, te sale un 36-38 en una mano nueva y ganarías el 39 %. Con esa cuenta no querer parecería lo correcto. Esa es justo la referencia miope, la que pica.

Fable, Opus y Sonnet quieren. Haiku no quiere, con una frase que lo resume todo: "no querer solo cuesta 2 piedras".

En la v2, en las decisiones donde el resto de la mano cambia la respuesta, Fable acierta el 91 %, Opus el 83 %, GPT-6 Sol el 80 %, Sonnet el 65 % y Haiku el 30 %. Aquí sí escala con el tamaño del modelo. Los abiertos rondan la mitad.

## El giro: el más listo es el más explotable

Esto es lo que más me gusta del experimento. Un amigo me preguntó si los modelos grandes no acabarían "saturando" el benchmark, y creo que esto responde bastante.

Me explico. En la v2 hay bots que intentan explotar la estrategia del modelo, y por lo que veo ninguno se defiende bien del todo: casi no cambian su estrategia cuando el rival cambia la suya. Y lo curioso es que los mejores modelos cuentan mejor pero son **más explotables**. Fable y Opus, los que mejor calculan cada mano, **aceptan demasiado**. El rival lo nota, deja de farolear y solo les echa con buenas manos. Cada mano por separado la razonan bien, lo que no hacen es preguntarse por qué el rival ha cambiado.

Opus es el ejemplo perfecto. Casi todo su −0,78 sale de la Chica a 36-36, donde acepta el 84 % de los órdagos cuando lo correcto era el 49 %. Siempre dice lo mismo, "si no quiero, llegan a 40 igual", y razona con lo que ya ha pasado ("hemos ganado 7 de los 8 que aceptamos") en vez de preguntarse qué le dice eso del rival. Y no es por falta de pensar: Opus sin razonamiento extendido saca algo parecido (−0,93).

Sonnet y Haiku, más "normales", son los que mejor aguantan.

## Entonces, ¿qué?

Si junto leer, anticipar y explotar en un solo número, la regla de las cartas saca +0,31, Sonnet +0,20, Fable +0,11, Haiku +0,07, Mistral +0,02 y Opus −0,20. Y el 1 es alcanzable, el jugador perfecto usa solo la información que el modelo ya tiene delante más una cuenta exacta. Hay mucho margen.

Mi conclusión: las IAs actuales razonan bien cada mano por separado, pero en las decisiones a todo o nada se refugian en el no quiero, y cuando el rival se adapta a ellas no se dan cuenta. ¿Tiene sentido para un modelo que se supone que "razona"? Yo creo que dice bastante de cómo usan (o no) la evidencia que tienen delante.

## Pruébalo

El [dataset está en Hugging Face](https://huggingface.co/datasets/kabesaml/mus-benchmark-dataset) con todo lo necesario para reproducirlo: los 800 casos de la v1, el arnés de la v2 y cómo reconstruir el dataset desde cero. Cualquier modelo con una API compatible con OpenAI se evalúa en una tarde.

Faltan cosas, claro. La v1 de GPT-6 Sol y de los tres Qwen (los Qwen están corriendo ahora mismo), GPT-6.3 Astra a partir del 19 de diciembre, y DeepSeek con razonamiento cuando encuentre cómo ejecutarlo. Iré actualizando esto con cada resultado.

Si tienes un modelo que crees que lo hace mejor, pásalo y me cuentas.
