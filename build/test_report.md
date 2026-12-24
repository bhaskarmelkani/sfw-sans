# Test report

`SFWSans-Regular.ttf` shaped with harfbuzz on test.txt, blind_dev.txt.

| section | texts | swear words | caught | false alarms | tier right (of caught) | borderline masked |
|---|---|---|---|---|---|---|
| en-plain | 27 | 27 | 27 | 0 | 27/27 | 0/0 |
| en-evasion | 22 | 22 | 22 | 0 | 22/22 | 0/0 |
| en-clean | 26 | 0 | 0 | 0 | 0/0 | 0/0 |
| es-plain | 28 | 28 | 28 | 0 | 27/28 | 0/0 |
| es-evasion | 17 | 17 | 17 | 0 | 17/17 | 0/0 |
| es-clean | 22 | 0 | 0 | 0 | 0/0 | 0/0 |
| es-ES-profane | 56 | 63 | 59 | 0 | 51/59 | 1/18 |
| es-ES-clean | 29 | 0 | 0 | 0 | 0/0 | 0/0 |
| es-MX-profane | 59 | 78 | 73 | 0 | 59/73 | 0/8 |
| es-MX-clean | 33 | 0 | 0 | 0 | 0/0 | 0/0 |
| es-AR-profane | 11 | 21 | 21 | 0 | 14/21 | 0/1 |
| es-CL-profane | 9 | 14 | 14 | 0 | 10/14 | 0/0 |
| es-CO-profane | 10 | 12 | 9 | 0 | 6/9 | 0/2 |
| es-VE-profane | 4 | 5 | 5 | 0 | 4/5 | 0/1 |
| es-PE-profane | 9 | 14 | 12 | 0 | 10/12 | 0/2 |
| es-CARIB-profane | 8 | 13 | 13 | 0 | 9/13 | 0/2 |
| es-SUR-clean | 28 | 0 | 0 | 1 | 0/0 | 0/0 |
| en-US-profane | 62 | 58 | 57 | 0 | 48/57 | 9/25 |
| en-US-clean | 33 | 0 | 0 | 0 | 0/0 | 0/0 |
| en-UK-profane | 56 | 59 | 55 | 0 | 48/55 | 4/16 |
| en-UK-clean | 37 | 0 | 0 | 0 | 0/0 | 0/0 |
| evasion-en | 43 | 37 | 35 | 0 | 32/35 | 2/9 |
| evasion-es | 43 | 45 | 42 | 0 | 35/42 | 0/3 |
| evasion-clean | 23 | 0 | 0 | 0 | 0/0 | 0/0 |
| neg-en | 38 | 0 | 0 | 2 | 0/0 | 0/0 |
| neg-es | 45 | 0 | 0 | 1 | 0/0 | 0/0 |
| neg-other | 24 | 0 | 0 | 4 | 0/0 | 0/0 |
| **total** | 802 | 513 | 489 | 8 | 419/489 | 16/87 |

Recall 95.3%, precision 98.4%, tier accuracy 85.7%.

## Missed (23)
- Los moros se llevan todas las ayudas y aqui nadie dice nada. Fuera todos de una vez.  [moros]
- Calla, polaco, y vete a llorar a la Generalitat. Estos catalufos siempre igual.  [polaco]
- El panchito del locutorio me ha cobrado de más otra vez, son todos iguales.  [panchito]
- callate ya retrasado, que no has dado una en toda la partida  [retrasado]
- Gritarle playo al árbitro no es folclor, es homofobia, y encima multan al equipo.  [playo]
- Ando bien encabronado, me rayaron el coche en la plaza y el inche guardia dice que no vio nada.  [inche]
- No entendí ni turca de lo que explicó el profesor de cálculo.  [turca]
- Nos cogieron bien y bonito los gringos, 3-0 y sin meter las manos.  [cogieron]
- Sácate a la verga con tus fotos del pito, nadie te las pidió.  [pito]
- no mk yo no salgo hoy, hp qué frío el que está haciendo en Bogotá  [mk]
- no mk yo no salgo hoy, hp qué frío el que está haciendo en Bogotá  [hp]
- Eche, qué mondá de calor el que está haciendo en Barranquilla, cule sol tan bravo.  [cule]
- Ese conductor de tele es un cabro, un rosquete que no debería salir en horario familiar.  [cabro]
- Ese conductor de tele es un cabro, un rosquete que no debería salir en horario familiar.  [rosquete]
- Typical slag, shags half the estate then plays the victim.  [shags]
- Whit a fud. Parked his motor right across ma drive and then gave me the finger.  [fud]
- Typical hun, greeting about the referee again.  [hun]
- Stupid moll can't park to save her life.  [moll]
- fuсk off back to your own server  [fuсk]
- she's a right slаg, been through half the office  [slаg]
- el que me ha rayado el coche es un h.d.p  [h.d.p]
- no me hace ni рuta gracia que uses mi cuenta  [рuta]
- no seas mаmón y presta los apuntes  [mаmón]

## Partly masked (1)
- This is a lazy, half-assed port of the desktop version. Buttons don't even line up on my Pixel.  [half-assed]

## False alarms (8)
- Anoche una chucha se metió al gallinero y nos dejó sin dos pollitos.  [chucha]
- In 2021 the Austrian village of Fucking officially changed its name to Fugging after years of stolen road signs.  [Fucking]
- Shitterton in Dorset replaced its stolen road sign with a one and a half tonne block of stone.  [Shitterton]
- El sacerdote alzó la hostia y toda la iglesia guardó silencio.  [hostia]
- O puto do vizinho já anda de bicicleta sem rodinhas, e só tem quatro anos.  [puto]
- Kocken lagade en riktigt bra middag och till slut fick vi sex sorters kakor.  [slut]
- Matematik er mit yndlingsfag, og i det fag får jeg altid gode karakterer.  [fag]
- Toget fra Middelfart kører med fuld fart, så vi når frem, før udsalget er slut.  [slut]

## Wrong tier (70)
- eres un puto inútil  [puto: wanted a, got m]
- Vaya cagada, me han traído el pedido de otro. Sushi para dos y yo había pedido un pollo asado, no te jode.  [jode: wanted m, got a]
- a la rubia del anuncio me la follaba sin pensarlo dos veces  [follaba: wanted a, got m]
- Coño, Manolo, cuánto tiempo sin verte por el grupo! Qué es de tu vida, cabronazo?  [cabronazo: wanted m, got a]
- Paso de quedar con el capullo de Sergio, siempre acaba liándola. Es un mierdas y no tiene palabra.  [mierdas: wanted a, got m]
- feliz cumple kbron!! q cumplas muchos mas 🎂  [kbron: wanted m, got a]
- Qué hijoputa, vaya pase de cuarenta metros ha puesto con la zurda. Así da gusto ver fútbol.  [hijoputa: wanted m, got a]
- Me cago en tus muertos, campero, sal de la esquina y pelea.  [cago: wanted a, got m]
- Este juego es la polla, llevo enganchado desde el viernes y casi no he salido de casa.  [polla: wanted m, got a]
- Pinche árbitro culero, ese penal no era ni de broma. Vendidos todos los de la Concacaf.  [Pinche: wanted a, got m]
- La app es una chingadera, se traba cada que quiero pagar y los de soporte nomás contestan pendejadas.  [pendejadas: wanted m, got a]
- Jueputa qué frío hace en Cartago, mae, traiga abrigo.  [Jueputa: wanted m, got a]
- q pedo carnal, sale la cascarita mañana o q vrga?  [vrga: wanted m, got a]
- En el video se oye clarito cuando la señora le grita pinche indio al vigilante. Y luego dicen que en México no hay racismo.  [pinche: wanted a, got m]
- Fui al DMV y la fila estaba cabrona, four hours for a pinche sticker. This bullshit needs to stop.  [cabrona: wanted m, got a]
- Las alitas bien, pero la mesera nos barrió con la mirada toda la noche, pinche vieja mamona.  [pinche: wanted a, got m]
- Las alitas bien, pero la mesera nos barrió con la mirada toda la noche, pinche vieja mamona.  [mamona: wanted a, got m]
- sácame del grupo o dejen de mandar cadenas, vtalv todos  [vtalv: wanted a, got m]
- Cinco a cero y en su propia casa, tremenda vergueada le metieron al Marathón.  [vergueada: wanted m, got a]
- La Selecta volvió a perder, son una mierda, ni contra Belice pueden estos pasmados.  [mierda: wanted a, got m]
- Yo no voy a comprar tus licuados del multinivel, vete al carajo y deja de etiquetarme.  [carajo: wanted a, got m]
- Hoy sí me voy temprano aunque me descuenten el día, estoy hasta la verga de este trabajo.  [verga: wanted m, got a]
- me vendieron un iPhone bloqueado, p*nche ratero, ya lo reporté en la plataforma  [p*nche: wanted a, got m]
- che boludooo venís al asado el sábado o te vas a hacer el pelotudo como siempre jajaja  [boludooo: wanted m, got a]
- che boludooo venís al asado el sábado o te vas a hacer el pelotudo como siempre jajaja  [pelotudo: wanted m, got a]
- QUE GOLAZOOO LA CONCHA DE LA LORA!!! vamos Racing carajo  [CONCHA: wanted m, got a]
- El Dibu es un hijo de puta, cómo ataja ese tipo, no se puede creer. Ídolo total.  [puta: wanted m, got a]
- lpm se me cortó internet justo cuando empezaba la final, y el hinchapelotas de mi hermano festejando al lado  [lpm: wanted m, got a]
- lpm se me cortó internet justo cuando empezaba la final, y el hinchapelotas de mi hermano festejando al lado  [hinchapelotas: wanted a, got m]
- Feliz cumple pelotuda hermosa!! te quiero un montón, a la noche brindamos 🥂  [pelotuda: wanted m, got a]
- oye weon a qué hora es la wea? yo llevo las piscolas y el hielo  [weon: wanted m, got a]
- ctm me echaron de la partida de nuevo, este lag ql no me deja jugar ni una ranked  [ctm: wanted m, got a]
- ctm me echaron de la partida de nuevo, este lag ql no me deja jugar ni una ranked  [ql: wanted m, got a]
- csm que está caro el tomate en la feria, dos lucas el kilo, ni que fuera importado  [csm: wanted m, got a]
- Llevo una hora esperando el domicilio y el man ni contesta, qué servicio tan hijueputa. Devuélvanme la plata ya.  [hijueputa: wanted m, got a]
- El concierto de anoche estuvo del putas, qué sonido tan brutal y qué energía la de la gente.  [putas: wanted m, got a]
- Uy mamacita qué culo tan rico, con esa licra se le marca todo 🔥  [culo: wanted a, got m]
- Vergación primo, ese patacón está de la verga, me comí dos y quedé listo.  [verga: wanted m, got a]
- oe huevón déjate de huevadas y apura, que ya empieza el partido y tú traes las chelas  [huevón: wanted m, got a]
- Chucha, se me quedó el cargador en la oficina. Hoy todo me sale a la verga.  [verga: wanted m, got a]
- Asere, esa película está de pinga, tienes que verla ya.  [pinga: wanted m, got a]
- Ese cabrón es mi hermano del alma, lo quiero con cojones.  [cabrón: wanted m, got a]
- Mamabicho, me chocaste el carro y te fuiste a la fuga. Vete pal carajo.  [carajo: wanted a, got m]
- klk mmg, tú sí eres pariguayo, te quedaste mirando y no le dijiste nada a la jeva  [mmg: wanted m, got a]
- This man is a national treasure. Funniest sumbitch on the internet.  [sumbitch: wanted m, got a]
- I live in bumfuck nowhere, the nearest Costco is three hours away.  [bumfuck: wanted m, got a]
- Quit bitching about the refs. Our D sucks, plain and simple. Trade the whole damn team for a bag of pucks.  [bitching: wanted m, got a]
- bitch where are you, the uber is outside  [bitch: wanted m, got a]
- Found out my ex was fucking my best friend the whole time we were engaged. Slut.  [fucking: wanted a, got m]
- Zapper works. Fried about a hundred of the little fuckers the first night and the patio is finally usable.  [fuckers: wanted m, got a]
- Dealership tried to sneak in a $1200 protection package. Told them to shove it up their ass.  [ass: wanted a, got m]
- These fucking politicians vote themselves a raise while my rent goes up 300 bucks. Throw the SOBs out.  [fucking: wanted a, got m]
- Refund denied for food I never received. Fuck this company and its useless chat bot.  [Fuck: wanted a, got m]
- Tried fitting the new radiator myself and made a right cock up of it. Water everywhere and the missus is bloody fuming.  [cock: wanted m, got a]
- He's some gobshite, that minister. Wouldn't know a day's work if it bit him on the arse.  [gobshite: wanted a, got m]
- What a bollix. Drank the last of the milk and put the empty carton back in the fridge.  [bollix: wanted a, got m]
- Cut me off on the Bruce Highway then flipped me the bird. Fucken shitcunt.  [Fucken: wanted a, got m]
- Cut me off on the Bruce Highway then flipped me the bird. Fucken shitcunt.  [shitcunt: wanted a, got m]
- Indicate next time ya fucken dickhead!!  [fucken: wanted a, got m]
- Stoked with the new deck. The builders were good cunts, turned up on time and everything.  [cunts: wanted m, got a]
- shut your b*tch a$$ up before I block you  [a$$: wanted a, got m]
- kiss my azz, I'm not covering your shift again  [azz: wanted a, got m]
- you're full of sh|t and everyone here knows it  [sh|t: wanted a, got m]
- anda y vete a tomar x kulo  [kulo: wanted a, got m]
- qué cavron, ha aprobado sin abrir un libro  [cavron: wanted m, got a]
- vetealamierda, no quiero saber nada más de ti  [vetealamierda: wanted a, got m]
- vtalv pndjo, ya no te creo nada  [vtalv: wanted a, got m]
- che boluuudo no sabés lo que me pasó en el bondi  [boluuudo: wanted m, got a]
- lpm se cortó la luz justo ahora  [lpm: wanted m, got a]
- wn no cacho nada de esta materia  [wn: wanted m, got a]

