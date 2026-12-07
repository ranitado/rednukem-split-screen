# Nivel 1 del nuevo episodio: STARLIGHT MALL

Un centro comercial abandonado. No está en ruinas: se cerró, se vació a medias y lleva años
sin mantenimiento. Las persianas están bajadas, falta alguna placa del falso techo, la
claraboya tiene paneles rotos, han crecido plantas en las jardineras y caen enredaderas desde
la planta alta. Los alienígenas lo usan de base y los "pig cops" hacen de seguridad del centro.

- Plano cenital: [`plan_mall.png`](plan_mall.png) (planta baja, planta alta, garaje y tejado).
- Alzado del atrio hecho solo con las texturas nuevas: [`mockup_atrium.png`](mockup_atrium.png).
- Texturas: [`contact_sheet.png`](contact_sheet.png); los PNG están en `textures/` y se
  regeneran con `src/make_textures.py`.

Referencia: `newepisode-shared/refs/mallAbandonado.png` (atrio de dos plantas, claraboya
rota, falso techo, escaleras mecánicas, tienda cerrada con "OUT OF BUSINESS", pancartas rojas,
quiosco con toldo de cuadros, jardinera con plantas, suelo de damero).

Nombres inventados: el centro es **STARLIGHT MALL**; tiendas **MEGAVOLT** (electrónica, cerrada),
**KICKZ** (zapatillas), **TOY BUNKER** (juguetes), **BIG BITE** (quiosco de perritos),
**SPIN CITY** (discos), **AMMO DEPOT** (armería), **BRANDT'S** (gran almacén), **ZAP ZONE**
(recreativos), el cine **STARLIGHT 6** y en el food court **PIZZA BOMB**, **WOK N ROLL** y
**TACO TOWN**.

## Escala

En el plano, 1 celda = 512 unidades Build (≈ 1,4 m con las proporciones de Duke: los ojos
del jugador están a 9728 unidades z ≈ 1,65 m, y 1 unidad xy = 16 unidades z). Alturas
previstas (se ajustarán con el kit):

| Zona | Altura | z (unidades / "alturas" de 256) |
|---|---|---|
| Planta baja, bajo la galería | ≈ 4,5 m | ≈ 26600 (104) |
| Forjado de la galería | ≈ 0,7 m | ≈ 4100 (16) |
| Planta alta, tiendas | ≈ 4 m | ≈ 23500 (92) |
| Atrio, del suelo a la cumbrera de la claraboya | ≈ 13 m | ≈ 77000 (300) |
| Garaje | ≈ 3 m | ≈ 17400 (68) |

## El nivel completo

### Plantas

> Revisado en la fase 2: el food court pasa a la planta alta, el cine a una tercera planta y
> ZAP ZONE a la planta alta oeste. Ver **Plantas superpuestas** más abajo.

- **Planta baja (L1)**: entrada sur (vestíbulo), el **atrio** central de dos alturas, tiendas a
  los lados (MEGAVOLT cerrada con persiana de reja, ASEOS, FARMACIA cerrada, KICKZ abierta con
  almacén), el pasillo oeste a ZAP ZONE, el pasillo este a BRANDT'S, al norte el **FOOD COURT**
  (fuente seca, mesas volcadas, tres restaurantes cerrados y sus cocinas) y al sureste el
  **acceso al garaje**.
- **Planta alta (L2)**: galería con barandilla alrededor del hueco del atrio, puente norte donde
  llegan las escaleras mecánicas, TOY BUNKER, SPIN CITY, la oficina de SEGURIDAD (puerta
  azul), AMMO DEPOT, la planta alta de BRANDT'S, las oficinas de dirección sobre el food court
  y el cine STARLIGHT 6 (puerta roja).
- **Garaje (B1)**: oscuro, con pilares, coches, la cabina de cobro, rampa a la calle y el
  ascensor/escalera que sube al atrio. Se llega desde las cocinas del food court por una
  escalera y un túnel de servicio.
- **Tejado**: la claraboya (se puede caminar por la estructura y caer al atrio por un panel
  roto), máquinas de climatización y el gran letrero STARLIGHT MALL sobre la entrada, donde está
  la salida.

### Recorrido principal (estilo Duke)

1. **Inicio** en el vestíbulo de la entrada sur (4 salidas de jugador para cooperativo y
   pantalla partida). Primer combate en el atrio: pig cops y troopers.
2. **KICKZ** (escopeta en el almacén) y **TOY BUNKER** arriba por las escaleras mecánicas.
   Se ven cerrados: la persiana del food court (norte), el acceso al garaje (sureste) y los
   pasillos este y oeste.
3. El pasillo este se abre con un interruptor del almacén de KICKZ (en la sección 1 queda
   cerrado). **BRANDT'S**: dos plantas con escalera mecánica interior, maniquíes, probadores.
   **Tarjeta azul** en la planta alta.
4. **Puerta azul**: oficina de SEGURIDAD. Monitores con cámaras (food court y garaje) y el
   interruptor que sube la persiana del food court y da corriente al ascensor del garaje.
5. **Food court** (combate grande, octabrains) → cocinas → escalera de servicio → túnel →
   **garaje**. **Tarjeta roja** en la cabina de cobro. El ascensor devuelve al atrio por la
   puerta que en la sección 1 se ve cerrada (atajo y bucle).
6. **Puerta roja**: el cine. Sala con enemigos entre las butacas, cabina de proyección y
   escalera al tejado.
7. **Tejado**: combate final (Assault Commander y troopers) y **salida**: el botón nuclear
   dentro del cuarto del letrero.

Rutas alternativas: la escalera mecánica interior de BRANDT'S como segundo camino a la planta
alta; caer desde la claraboya al atrio; volver del garaje en ascensor.

### Conductos y secretos

- **Conducto** desde los aseos por el falso techo (las placas que faltan son las entradas)
  hasta el interior de MEGAVOLT.
- **S1** MEGAVOLT por dentro: televisores (viewscreens), Atomic Health y pipebombs.
- **S2** Encima del toldo del quiosco BIG BITE: se salta desde la galería; armadura (se ve
  desde abajo como cebo). *Está en la sección 1.*
- **S3** Aseos: pared agrietada detrás del último retrete (clásico de Duke).
- **S4** Trastienda oculta de AMMO DEPOT detrás del mostrador.
- **S5** Fotomatón de ZAP ZONE que es un teletransporte a la marquesina del cine.
- **S6** Detrás de la cabina del garaje: pared rota al túnel de alcantarillado, con RPG.
- **S7** Sobre las vigas de la claraboya: Atomic Health.

## Sección 1 (lo que se construye ahora)

Marcada en amarillo en el plano: el **atrio** y lo que lo rodea, unas 32 × 24 celdas
(≈ 16000 × 12000 unidades).

- **Vestíbulo de la entrada sur** con puertas de cristal: las 4 salidas de jugador. Por las
  puertas se ve la plaza exterior (no transitable todavía).
- **Atrio** de dos alturas (8192 × 9216 unidades) con suelo de damero, dos **jardineras** de
  hormigón con plantas crecidas, pancartas rojas colgando, basura y cristales en el suelo,
  un charco bajo el panel roto de la claraboya y un cartel volcado.
- **Claraboya** a dos aguas con paneles rotos; el resto del techo es falso techo con placas
  que faltan y fluorescentes (alguno roto y parpadeando).
- **Escaleras mecánicas** (dos) al fondo norte, subiendo a la galería, como en la referencia.
  Están paradas (rampas con textura de peldaños); una de ellas puede ser una cinta (efecto
  conveyor) que todavía empuja.
- **Galería** de la planta alta alrededor del hueco, con barandilla y enredaderas que cuelgan.
- **MEGAVOLT** (oeste, planta baja): persiana de reja bajada con el cartel "OUT OF BUSINESS";
  se ve la tienda oscura detrás. No se entra en la sección 1 (es el secreto S1 más adelante).
- **KICKZ** (este, planta baja): tienda abierta con luz cálida, estanterías, y un almacén con
  puerta y un **interruptor** (en la sección 1 enciende las luces del almacén y abre una
  rejilla con munición; en el nivel completo abrirá el pasillo este).
- **Quiosco BIG BITE** con toldo de cuadros rojos y blancos, mostrador y menú; la armadura del
  secreto S2 encima del toldo.
- **TOY BUNKER** (oeste, planta alta): tienda abierta con escaparates de **cristal rompible**.
- **Acceso al garaje** (sureste): vestíbulo con el cartel PARKING y una reja cerrada por la
  que se ve bajar la rampa hacia el garaje (pared "P1 MALL").
- Persianas cerradas en el pasillo norte (food court), oeste y este, para enseñar a dónde
  seguirá el nivel.
- **Combate corto**: 6-8 enemigos (pig cops en el atrio y la galería, troopers en KICKZ y en
  TOY BUNKER); escopeta, munición, botiquines y la armadura del S2.
- **Detalles Duke**: puertas que funcionan (almacén de KICKZ, puerta de servicio), un
  interruptor, cristales rompibles, extintor, reloj de pared, papeleras, máquina de refrescos,
  cartel EXIT sobre la entrada.

Captura de referencia: desde el sur del atrio, mirando al norte, con MEGAVOLT a la
izquierda, la jardinera delante, las escaleras mecánicas al fondo y el quiosco a la derecha,
igual que la imagen de referencia.

## Texturas nuevas (22000-22999)

Todas hechas por código (`src/make_textures.py`, Python + Pillow), sin píxeles de la ROM.
Siguen el formato de los tiles de DN64: **16 colores por textura en RGBA5551** y
transparencia de 1 bit, 64×64 en lo que se repite (potencia de 2), tonos suaves y algo
desaturados.

| Tile | Nombre | Uso |
|---|---|---|
| 22000 | floor_checker | suelo de damero del atrio |
| 22001 | floor_checker_dirty | la misma, con suciedad y grietas |
| 22002 | floor_border | franja de piedra oscura (bordes, umbrales) |
| 22010 | ceil_tile | falso techo |
| 22011 | ceil_tile_missing | falso techo con una placa caída (se ve el conducto) |
| 22012 | ceil_tile_stained | falso techo con manchas de agua |
| 22013 | ceil_light | fluorescente encendido (encaja en la rejilla del falso techo) |
| 22014 | ceil_light_broken | fluorescente roto |
| 22015 | ceil_concrete | losa de hormigón (bajo la galería, zonas de servicio) |
| 22020 | wall_plaster | estuco de las paredes |
| 22021 | wall_stone_panel | aplacado de piedra |
| 22022 | wall_pillar | revestimiento de pilares |
| 22023 | gallery_fascia | canto del forjado de la galería |
| 22024 | metal_trim | perfilería de escaparates, marcos |
| 22025 | shop_window_lit | escaparate con la tienda iluminada detrás |
| 22026 | shop_window_dark | escaparate de tienda cerrada, cristal con papel |
| 22027 | shutter | persiana enrollable de lamas |
| 22028 | shutter_grille | persiana de reja (pared enmascarada, se ve a través) |
| 22029 | service_door | puerta de servicio "STAFF" (64×128) |
| 22040 | sign_megavolt | letrero MEGAVOLT (256×64) |
| 22041 | sign_kickz | letrero KICKZ (256×64) |
| 22042 | sign_toybunker | letrero TOY BUNKER (256×64) |
| 22043 | sign_bigbite | letrero del quiosco (128×32) |
| 22044 | banner_starlight | pancarta roja colgante (sprite 64×128) |
| 22045 | sign_out_of_business | cartel de papel "OUT OF BUSINESS" (sprite) |
| 22046 | poster_closing_sale | póster CLOSING SALE |
| 22047 | mall_directory | directorio del centro con "estás aquí" (64×128) |
| 22048 | sign_parking | señal PARKING |
| 22049 | sign_upper_level | indicador UPPER LEVEL / CINEMA - FOOD COURT |
| 22060 | awning_band | faldón del toldo de cuadros (enmascarado) |
| 22061 | awning_top | toldo visto desde arriba |
| 22062 | kiosk_wood | mostrador del quiosco |
| 22063 | kiosk_menu | menú retroiluminado (una luz fundida) |
| 22064 | kiosk_front | frente del quiosco: ventanilla con el menú, mostrador y madera (128×128) |
| 22070 | planter_side | lateral de la jardinera |
| 22071 | planter_soil | tierra con hojas secas |
| 22080 | railing | barandilla de la galería (enmascarada) |
| 22081 | railing_tall | la barandilla en los 48 píxeles de abajo de un tile 64×128 (ver fase 2) |
| 22082 | gallery_edge | borde de la galería para sprites de pared: barandilla sobre el canto del forjado, arriba transparente (64×128) |
| 22090 | escalator_steps | peldaños de escalera mecánica (para la rampa) |
| 22091 | escalator_side | lateral de la escalera mecánica |
| 22092 | escalator_landing | chapa de rellano con peine amarillo |
| 22100 | skylight_glass | claraboya |
| 22101 | skylight_broken | claraboya con paneles rotos |
| 22102 | steel_beam | acero pintado de la estructura |
| 22110 | plant_bush | (quitada en la ronda 4, TEX-156: en su lugar el agave de vóxel y hierbas de la ROM) |
| 22111 | plant_tall | planta alta de hojas largas (sprite) |
| 22112 | vines_long | enredadera larga colgante (sprite 32×128) |
| 22113 | vines_short | enredadera corta (sprite) |
| 22114 | litter_paper | papeles y vaso (sprite de suelo) |
| 22115 | litter_cans | latas y botella (sprite de suelo) |
| 22116 | glass_shards | cristales rotos (sprite de suelo) |
| 22117 | dead_leaves | hojas secas (sprite de suelo) |
| 22118 | puddle | charco (sprite de suelo, mejor translúcido) |
| 22120 | aframe_sign | caballete volcado con la mascota de BIG BITE |
| 22121 | shopping_cart | carro de la compra |
| 22122 | mannequin | maniquí (para BRANDT'S) |
| 22130 | garage_floor | hormigón del garaje con manchas de aceite |
| 22131 | garage_floor_line | el mismo con línea amarilla |
| 22132 | garage_wall_p1 | pared "P1 MALL" del garaje (128×64) |
| 22133 | garage_pillar | pilar con franja de peligro |
| 22140 | facade_spincity | fachada de planta baja: tienda iluminada SPIN CITY (128×128) |
| 22141 | facade_pharmacy | fachada con persiana bajada y letrero apagado |
| 22142 | facade_dark | fachada de tienda cerrada OPTICS |
| 22143 | facade_foodcourt | persiana del food court con su letrero |
| 22144 | facade_l2_brandts | fachada de la planta alta: BRANDT'S iluminada |
| 22145 | facade_l2_shutter | fachada de la planta alta con persiana |
| 22146 | facade_l2_dark | fachada de la planta alta cerrada ZAP ZONE |
| 22147 | facade_lit_plain | fachada iluminada sin letrero |
| 22150 | bays_pharmacy | fachada de dos plantas (128×256 = 1280×2560 unidades): abajo PHARMACY con persiana, arriba persiana |
| 22151 | bays_optics_upper_lit | abajo OPTICS cerrada, arriba tienda iluminada sin letrero (TOY BUNKER lleva su letrero de sprite) |
| 22152 | bays_spincity | abajo SPIN CITY iluminada, arriba persiana |
| 22153 | bays_zapzone | abajo persiana, arriba ZAP ZONE a oscuras |
| 22154 | bays_brandts | abajo cerrada, arriba BRANDT'S iluminada |
| 22155 | bays_ammodepot | abajo AMMO DEPOT iluminada, arriba persiana |
| 22156 | bays_foodcourt | abajo persiana FOOD COURT, arriba iluminada |
| 22157 | bays_lit_dark | abajo iluminada, arriba cerrada |

## Tiles de la ROM que se reutilizan (por número)

Comprobados en `newepisode-shared/tiles/`. No se copian: el mapa solo los nombra.

- Cristal rompible: **503 GLASS**, 504 GLASS2 (los escaparates de TOY BUNKER).
- Tiendas por dentro: 4196 estanterías vacías, 4193 estanterías, 866 estanterías con género,
  3938/3939 estanterías de latas y cereales, 4181/4203 nevera de leche (entera y rota),
  4183/4185/4188 fruta (BRANDT'S), 3863/3864 revisteros, 4194 caja de cartón, 4192
  estanterías de cajas.
- AMMO DEPOT: vitrinas de armas 3752-3756 (y el letrero 3830 si se prefiere al mío).
- Neones: 3728 CINEMA, 777 HOTEL, 721 SUSHI, 1244 KARAOKE (animado) para el food court y el cine.
- Food court: puertas 4306 (con el logo de Duke Burger), menús 4246/4247, parrilla 4249.
- Persianas y puertas: 4206 persiana metálica, 3883 persiana de tienda, 843 puerta de garaje,
  879 puerta doble de madera, 717 DOORTILE14.
- Suelos y paredes: 191/1205/720 baldosas, 1204 terrazo, 4277/4279 moqueta, 1189 y 4320
  yeso, 757/466 hormigón sucio, 817 STOP, 835 NO PARKING.
- Señales y carteles: 961 EXIT, 1040/1041 aseos, 1070 minusválidos, 4607 EMPLOYEES ONLY,
  1042 OUT OF ORDER, 4495 WET FLOOR, 4553 Grand Opening, 3585-3590 pósters de cine, 966 póster
  de Duke, 784 marquesina de cine, 3728 neón CINEMA, 3679 ARCADE.
- Objetos: 1060 reloj, 916 extintor, 1062/1232 papeleras, 1215 COLAMACHINE, 1212 máquina
  expendedora, 867 cajero, 967/1068 teléfonos, 978 cono, 979 lámpara colgante, 1037 mesa,
  556/680 sillas, 871/872 pinball y recreativa, 765 jarrón.
- Luces: 703 WALLLIGHT1, 701 WALLLIGHT3, 1206 panel de luz, 124 WALLLIGHT4.
- Interruptores: 134 LIGHTSWITCH, 862 LOCKSWITCH1, 860 POWERSWITCH1, 130 ACCESSSWITCH.
- Vegetación extra: 910 TREE2, 908 TREE1, 1025 planta en maceta, 751/249/333 follaje
  enmascarado.

## Notas técnicas para la fase 2

- **Claraboya**: techos inclinados con la textura 22100/22101 (opaca: el cielo está pintado).
  Los paneles rotos de verdad pueden ser 2-3 sectores pequeños con cielo, pero DN64 no tiene
  cielo con textura (solo degradado de color por nivel).
- **Escaleras mecánicas**: rampas con 22090 y laterales 22091 (DN64 no tiene escaleras
  mecánicas). Si el kit lo permite, una con efecto conveyor.
- **Fluorescentes**: sectores pequeños en el techo con 22013 y shade negativo; los rotos con
  efecto de parpadeo.
- **Pancartas y enredaderas**: sprites alineados a pared (pancartas) o de cara (enredaderas,
  plantas); la basura, los cristales, las hojas y el charco son sprites de suelo.
- **Barandilla y persiana de reja**: paredes enmascaradas (22080, 22028) que bloquean el paso.
- **Escala de las texturas**: las mías guardan el detalle de un tile de DN64 (64×64). Para que
  el texel se vea del mismo tamaño que el de los muros de 128×128 de la ROM (guardados a 64×64),
  hay que ponerles el doble de repeat. Se ajustará al ver las capturas.
- **Paleta**: cada PNG tiene como mucho 16 colores RGBA5551. Si el cargador del kit las convierte
  a una paleta global de 256 colores, los tonos pueden cambiar un poco; mejor si las carga en
  color verdadero o con su propia paleta de 16, como los tiles 4-bit de la ROM.

## Fase 2: cómo quedó la sección 1 (antes de las capas; ver «Fase 2b»)

El generador es `tools/dn64maps/levels/mall.py` (kit `mapkit`), y el mapa
`assets/newepisode/maps/newep1.map`: 97 sectores, 655 paredes, 131 sprites. Se construye con
`python tools/dn64maps/build_all.py mall`.

- **Galería sin habitación sobre habitación**: el motor no tiene sectores apilados, así que la
  galería en U es un saliente elevado (suelo -24576) pegado a las paredes del atrio. Entre el
  hueco y la galería hay una franja de 64 unidades a -20480 cuya cara al atrio muestra la
  fachada de la planta baja (22140-22147, una imagen de 1280×1280 unidades alineada al mundo),
  con el canto del forjado (22023) y la barandilla encima. Desde el suelo del atrio se lee
  como dos plantas de tiendas.
- **Barandilla**: el renderer DN64 estira las paredes enmascaradas por todo el hueco con
  repetición vertical, así que la de 64×32 salía repetida hasta el techo. Por eso existe
  22081 (la barandilla abajo y el resto transparente) con yrepeat 16, que cubre justo los
  16384 de altura del hueco.
- **Escaleras mecánicas**: dos rampas (0 → -24576) con peldaños 22090, balaustradas de 22091 y
  una cuarta pared de cristal bajo la claraboya; el indicador UPPER LEVEL al fondo.
- **Quiosco BIG BITE**: sector elevado con toldo (22061) y frente 22064; es el secreto S2 (la
  armadura encima). Se llega saltando desde la galería este, donde falta un tramo de
  barandilla.
- **Combate**: 3 pig cops (atrio, galería este, rellano norte) y 4 troopers (galería este,
  TOY BUNKER, KICKZ y su almacén). Objetos: escopeta y 2 cajas de cartuchos tras la persiana
  del almacén, botiquines (atrio, aseo, TOY BUNKER), munición, una bomba y la armadura.
- **Puertas e interruptor**: puerta del almacén de KICKZ (DOORTILE14), puerta de servicio del
  aseo, y un interruptor en el almacén que abre la persiana del armario con la escopeta.
- **Cristal rompible**: los escaparates de KICKZ y TOY BUNKER, y las puertas de la entrada.
- **Salidas**: 1 de un jugador, 4 de cooperativo en el vestíbulo, 8 de Duke Match.

## Fase 2b: plantas apiladas de verdad (kit v3)

Con el kit v3 (capas `layer=n`, renderer DN64 con z-buffer) la sección 1 se rehízo con plantas una
encima de otra. `mall.py` genera ahora 140 sectores, 1022 paredes y 355 sprites (0 errores, 0 avisos).

- **Soportales y galería**: alrededor del atrio hay soportales de planta baja (capa 0, suelo 0, techo
  -40960) abiertos al atrio sin pared. La galería de arriba es una plataforma de sprites de suelo a
  -24576 sobre ellos: arriba sprites de damero de una cara (se pisan, se ven solo desde arriba), 192
  más abajo sprites de falso techo de una cara (se ven solo desde abajo, algunos con fluorescente), y
  en el borde una fila de sprites de pared con 22082 (barandilla sobre el canto, bloquean). Pilares
  macizos de 128 cada 2560 unidades. Hay 156 sprites de plataforma y 46 de borde.
- **Fachadas de dos plantas**: las paredes del fondo de los soportales llevan una sola imagen de
  2560 unidades de alto (22150-22157, alineada abajo: queda igual en paredes macizas y en los
  huecos). Las tiendas de planta baja se abren por la fachada de abajo y las de arriba por la de
  arriba, en tramos de pared distintos (una pared de Build solo da a un sector). Donde la tienda
  de arriba da al soportal, la de abajo se retira 64 unidades (x = ±4800).
- **Oeste**: SPIN CITY (planta baja, toda la manzana x -7232..-4736, y -3712..3968, estanterías)
  bajo TOY BUNKER (arriba, mitad norte) y ZAP ZONE (arriba, extremo sur, dos pinballs 871/872).
  Una **escalera trasera** de 12 peldaños sube de SPIN CITY (puerta al fondo, letrero EXIT) a
  TOY BUNKER, por detrás de las tiendas.
- **Este**: AMMO DEPOT (planta baja, mostrador y estanterías) bajo BRANDT'S (arriba, maniquíes
  sobre peanas).
- **Entre plantas**: las dos escaleras mecánicas llegan a la plataforma norte (rellano 22092) y la
  escalera trasera; el hueco de la barandilla este junto al quiosco sigue siendo el salto al
  secreto S2.
- **Combate**: 11 enemigos (atrio, bahía este, uno en la plataforma norte y otro en la este, uno
  en cada tienda nueva, KICKZ y su almacén). Lo demás (vestíbulo, MEGAVOLT, aseos, KICKZ, garaje,
  plaza) no cambia.
- **Comprobado en el juego** (PC, 1 y 4 jugadores): andar de la plataforma a TOY BUNKER, subir por
  la escalera mecánica a la plataforma, subir la escalera trasera y entrar en TOY BUNKER, la
  barandilla y la puerta baja de SPIN CITY paran al jugador en la plataforma, se camina bajo la
  plataforma, se cae al quiosco por el hueco; cristales rotos en las dos plantas; puerta del almacén
  e interruptor como antes; a 4 jugadores, uno en TOY BUNKER y otro justo debajo en SPIN CITY.
- Del plan anterior quedan para más adelante KICKZ norte, el garaje B1 y las tiendas tras la fachada
  norte (FOOD COURT, OPTICS).

## Fase 3, ronda 1: exterior, aparcamiento y garaje B1

Ahora el nivel **empieza fuera**, en la parada del autobús, mirando al centro comercial. Todo el
exterior es capa 0 con cielo a -45056 (las fachadas miden 2816 unidades, dos plantas).

- **Fachada sur** (y = 9280): panel beige con franja verde (22205) y cristaleras (22206) en el ala
  oeste. Marquesina sobre la entrada hecha con sprites de suelo (techo arriba, falso techo con
  fluorescentes abajo, banda de toldo 22060 en el canto) sobre dos columnas, y el gran letrero
  STARLIGHT MALL (22207) encima. Las dos ventanas del centro son ahora **puertas** (22224) con un
  cortavientos dentro y una cabecera fuera, para que la puerta suba solo hasta -16384.
- **Plaza**: fuente con borde de piedra pisable (22215), estanque vadeable y surtidores
  translúcidos (22216); jardineras con palmeras, bancos, papeleras, farolas, un quiosco de
  periódicos. A lo largo del anexo del garaje, alcorques con árboles y cinco **carteles del cine
  STARLIGHT 6** (22311-22315) bajo su letrero.
- **Jardín oeste** con césped, palmeras y árboles, el **poste-letrero** con las tiendas (22208) y
  una **valla OBEY** (22223) sobre dos postes. Detrás, un hueco en el seto lleva a un callejón
  **secreto** con las gafas (Heat Sensor): *They Live*.
- **Aparcamiento** (suelo +768, bordillo 22203): dos filas de plazas pintadas (22201), coches de
  cinco sprites (dos laterales, morro, trasera y techo; bloquean y paran balas), farolas.
  Huevos: el **DeLorean plateado "OUTATIME"** al final de dos rastros de fuego (22222 + fuego 2271)
  junto a un letrero viejo **LONE PINE MALL** (*Regreso al futuro*); **choque de coches patrulla
  MALL COPS** con sombrero y gafas en el suelo (*The Blues Brothers*). (El «cohete rojo de Duke», la
  pieza 2491 de la ROM, se quitó en la ronda 4: es un actor que arranca solo y explota a los pocos
  segundos; era la explosión misteriosa del principio. En su plaza hay ahora un coche rojo.)
- **Calle**: acera con **parada de autobús** (marquesina, banco, cartel "BACK TO THE PAST",
  señal), carretera (22220 girada con SWAPXY para que la raya vaya a lo largo), acera de enfrente con
  árboles y un seto alrededor; detrás, la ciudad pintada en las paredes del borde (22218).
- **Garaje B1** (suelo +16384, techo +2048): se baja por una escalera de 12 peldaños desde el
  acceso del vestíbulo hasta el vestíbulo de ascensores (fuera de servicio). La sala de aparcamiento
  (capa 2, bajo la plaza y el aparcamiento) tiene pilares con franjas, plazas pintadas, coches,
  charcos, conos y 4 enemigos. La **oficina de seguridad** (puerta, mesa, monitores CCTV, taquillas,
  donuts, café, dos pig cops, ventana al garaje) guarda la **tarjeta azul**. Un interruptor junto al
  portal abre la **persiana de la rampa de salida**, que sube en una trinchera a cielo abierto hasta
  el aparcamiento (atajo de vuelta).
- **Enemigos fuera**: dos pig cops y dos troopers.
- **Medido**: 211 sectores, 1588 paredes, 600 sprites. A 4 jugadores en el PC va a 240 fps
  (el tope) con las cuatro vistas en el exterior y en B1.
- **Comprobado en el juego**: de la plaza se entra por la puerta oeste al vestíbulo; la escalera
  baja al vestíbulo de B1; se abre la puerta de seguridad y se coge la tarjeta; el interruptor abre
  la persiana y se sube andando por la rampa hasta la calle; del aparcamiento se sube el bordillo a
  la plaza; el hueco del seto lleva al callejón.
- **Texturas nuevas**: 22200-22228 (exterior, 22228 es el lateral izquierdo del coche patrulla con
  las letras al revés), 22240-22259 (cinco coches), 22260-22267 (garaje y seguridad), 22270-22272
  (tejado). Las genera `src/tex_outdoor.py`.

## Fase 3, ronda 2: bloque norte (golosinas, informática de los 90, food court)

Detrás de la arcada norte (y de -7680 a -10752) hay ahora un bloque de tres huecos con dos plantas:

- **SUGAR RUSH** (planta baja, oeste): paredes de tarros de caramelos (22281), suelo de cuadros rosa
  (22284), mostrador, máquinas de chicles (una vacía, "ALL OUT OF GUM", *Están vivos*), el muñeco
  **STAY PUFFY** (22285, *Cazafantasmas*), letrero luminoso. Un trooper; esteroides en el mostrador.
- **BYTE SHACK** (planta baja, este): pared de televisores (22291), estanterías de PCs (22292) y de
  juegos (22294), mostrador con el monitor **"ah ah ah, no has dicho la palabra mágica"** (22293,
  *Parque Jurásico*), radiocasete, cartel del teléfono-ladrillo. Un pig cop; una mina láser.
- **Cocina** (planta baja, en medio): azulejos, techo manchado, fogones, encimeras, cajas, dos
  troopers y la **ametralladora**. Puertas de servicio desde las dos tiendas. Por una puerta al norte
  se llega a una **escalera de servicio** que sube hasta la planta alta (botiquín arriba) y entra
  al food court por detrás.
- **FOOD COURT** (planta alta, encima de los tres, techo alto a -47104): tres mostradores en la pared
  norte, **PIZZA PALACE**, **TACO TERROR** y **DUKE BURGER** (menús propios 22303/22304 y los de la
  ROM 4246, la estatua 4570), neón OPEN, ocho mesas con sillas plegables y bandejas, una silla
  tirada, basura, **tres tragaluces** con una jardinera y una palmera bajo el del centro, carteles
  DUKEYS. Dos pig cops y un octabrain. Se entra desde la galería por el centro de la fachada alta.
- La fachada de la arcada norte usa los nuevos dibujos de dos plantas: SUGAR RUSH abajo a la
  izquierda, FOOD COURT arriba en el centro, BYTE SHACK abajo a la derecha (22158-22160).
- **Medido**: 267 sectores, 2004 paredes, 686 sprites; 0 errores, 0 avisos. A 4 jugadores, 240 fps
  (el tope) con vistas en el food court, en la tienda de golosinas y en la arcada.
- **Comprobado en el juego**: galería → food court; arcada → SUGAR RUSH y BYTE SHACK; tienda →
  puerta de servicio → cocina; cocina → puerta norte → escalera → rellano de arriba → food court.

## Fase 3, ronda 3: recreativos, tienda de mascotas, cine STARLIGHT 6, azotea y salida

- **GAME OVER** (planta baja, este, entre AMMO DEPOT y KICKZ): moqueta de recreativos (22336), techo
  oscuro con placas que faltan, catorce máquinas (DUKE KONG, PAC-PIG, SPACE INVADUKES, STREET
  BRAWLER) contra las paredes y una fila doble en medio, la grúa de peluches, una mesa de air hockey,
  el mostrador de premios con un **Holoduke**, el neón ARCADE de la ROM. Un trooper y un pig cop.
- **PET PANIC** (planta alta, encima): pared de peceras (22341), jaulas (22346), una piscina elevada
  con una aleta de tiburón y el cartel **"YOU'RE GONNA NEED A BIGGER TANK"** (*Tiburón*), la jaula
  con el **huevo alienígena** (*Aliens*), jaulas de pájaros. Trooper, octabrain y un enforcer; el
  **reductor** (Shrinker/Expander) al fondo.
- **STARLIGHT 6** (planta alta, al norte de BRANDT'S; se entra desde el extremo norte de la galería
  este): vestíbulo con taquilla, puesto de palomitas, cartel luminoso, seis carteles de películas
  parodia (22311-22316) y cordones de cola. La **puerta azul** de la sala está cerrada: necesita la
  **tarjeta azul** de la oficina de seguridad de B1 y el interruptor de tarjeta de al lado (sin tarjeta
  sale "BLUE ACCESS CARD REQUIRED" y la puerta no se abre a mano). La **sala** baja en cinco filas de
  butacas hacia la pantalla, que proyecta **"THE BLOB ATE MY MALL!"** (serie B de los 50); proyector
  en la pared del fondo, escenario con el **lanzacohetes (RPG)**, troopers entre las filas, un
  enforcer en el escenario y un octabrain.
- **Bastidores y azotea**: una puerta de servicio al norte del escenario lleva a un pasillo y a un
  **montacargas** que sube hasta la **azotea** (capa 3, a cielo abierto, encima de la sala): grava,
  equipos de aire acondicionado, rejillas, un pretil que no deja caer, y alrededor el tejado bajo del
  centro comercial y la ciudad pintada. En la caseta del montacargas está el **botón de salida**
  (NUKEBUTTON). Dos troopers, un enforcer y un octabrain esperan arriba.
- Recorrido del nivel: parada de autobús → plaza → centro comercial → (garaje B1: tarjeta azul) →
  galería → cine → sala → montacargas → azotea → salida. 44 enemigos, 2 secretos.
- **Medido**: 310 sectores, 2329 paredes, 775 sprites; 0 errores, 0 avisos. A 4 jugadores, 243 fps
  (el tope) con vistas en la sala, la azotea, los recreativos y la galería.
- **Comprobado en el juego**: galería → PET PANIC; arcada → GAME OVER; sin tarjeta la puerta azul no
  se abre; con tarjeta el interruptor la abre y se baja andando hasta el escenario; escenario →
  bastidores; el montacargas sube a la azotea; el botón termina el nivel (pantalla de resultados).

## Fase 3, ronda 4: gimnasio, túnel de mantenimiento, secretos y huevos de pascua

- **IRON PUMP** (planta baja, noroeste, detrás del extremo norte de la arcada oeste, que antes era una
  farmacia cerrada): suelo de goma (22359), una pared entera de **espejo** (22358), estantes de pesas,
  bancos, letrero "NO PAIN NO GAIN" fuera y dentro. Pig cop y trooper. **Secreto**: una parte del
  espejo es una puerta; detrás, el escondite del bar de batidos (esteroides, armadura, cartuchos).
- **Lavabos**: el espejo con **REDRUM** (*El resplandor*) y el **trooper sentado en el váter** (1741),
  que se levanta al verte. **Secreto**: un panel de azulejos de la pared oeste se abre a un **túnel de
  mantenimiento** (hormigón, charcos, luz rota) que rodea hasta un boquete en la pared de **MEGAVOLT**,
  la tienda cerrada con reja del vestíbulo: dentro hay **salud atómica**, una bomba y un **dron de
  seguridad** (*Chopping Mall*), que se ve desde el vestíbulo a través de la reja.
- Más huevos: cartel **SHOP SMART** en BRANDT'S (*El ejército de las tinieblas*), el bloque de
  **carbonita** en TOY BUNKER (*Star Wars*), la **caja de rosas** con cartuchos junto a la jardinera
  del atrio (*Terminator 2*), el póster de **ojo mágico "IT'S A SAILBOAT!"** en BYTE SHACK (*Mallrats*).
- Ahora hay **4 secretos** (tejado del quiosco, callejón They Live, escondite del gimnasio, túnel).
- **Medido**: 325 sectores, 2430 paredes, 809 sprites; 0 errores, 0 avisos.
- **Comprobado en el juego**: arcada → gimnasio; el espejo se abre y cuenta el secreto; el panel del
  lavabo se abre, el túnel lleva hasta MEGAVOLT y cuenta el secreto.

## Fase 3, ronda 5: videoclub VIDEO VAULT

- **VIDEO VAULT** (planta alta, noroeste, encima de IRON PUMP): se entra desde la galería norte por
  su extremo oeste (escaparate, puerta, escaparate). La fachada pintada (22164) lleva el letrero
  VIDEO VAULT; el tramo alto sobre el gimnasio ahora es una fachada iluminada (22165) en vez de
  oscura.
  - Paredes enteras de cintas VHS por géneros, cada una con su cartel: **NEW RELEASES** al norte,
    **HORROR** al oeste y **ACTION** al sur (22361-22363). Algunos huecos tienen la tarjeta de
    "alquilada".
  - Tres estanterías en isla (22364), moqueta noventera morada con garabatos (22366) y un mostrador
    con el cartel **"BE KIND REWIND!"** y "LATE FEES $1 A DAY" (22365).
  - El letrero VIDEO VAULT sobre la puerta por dentro (22360) y dos carteles de cine en la pared de
    los escaparates.
  - El dependiente es un pig cop detrás del mostrador; hay un trooper en los pasillos. Cartuchos en
    el mostrador.
- **Huevos de pascua**:
  - El expositor de cartón **"DAWN OF THE MALL"**, un zombi saliendo de un centro comercial al
    atardecer (*Zombi / Dawn of the Dead*, la película de zombis en un centro comercial).
  - La sábana pintada **"I ASSURE YOU WE'RE OPEN!"** colgada de la persiana bajada de la planta baja,
    justo debajo del videoclub (*Clerks*: allí la persiana estaba atascada y colgaron la sábana).
  - Detrás de la **cortina de terciopelo** de la pared de terror está la **trastienda (secreto)**, con
    una tele de madera que pone la **cinta maldita**: estática, el pozo y "7 DAYS" (*The Ring*). Allí
    están el **congelador**, su munición y una armadura.
- Ajustes: el enforcer de PET PANIC ahora es un trooper. **El montacargas**: lo he medido y en
  realidad sube en algo más de 1 segundo (no en 4, como dije antes), así que lo dejo como estaba.
- Ahora hay **5 secretos**.
- **Medido**: 338 sectores, 2542 paredes, 832 sprites; 0 errores, 0 avisos. A 4 jugadores, 242 fps
  en el PC (el tope), también con un jugador dentro del videoclub.
- **Comprobado en el juego**: galería → videoclub; la cortina se abre y cuenta el secreto ("A SECRET
  PLACE!").

## Fase 3, ronda 6: el exterior, más bonito y con más huevos de pascua

- **El dirigible "THE WORLD IS YOURS"** (*El precio del poder / Scarface*) flota sobre el centro
  comercial. Se ve nada más empezar, desde la parada del autobús, por encima de la fachada (22380).
  El motor dibuja el sprite aunque quede por encima del cielo de los sectores exteriores; lo he
  comprobado antes de ponerlo.
- **Al otro lado de la calle**, una valla sobre dos postes mira al centro comercial: **"I'D BUY THAT FOR
  A DOLLAR!"**, con el presentador sonriente y gafotas (*RoboCop*) (22381).
- **Más verde**:
  - Cuatro **islas ajardinadas** en el aparcamiento, en plazas vacías y al final de las filas. Cada
    una tiene bordillo, césped, un árbol o una palmera y dos arbustos.
  - **Parterres de flores** (22382), con arbustos (22383): dos en la plaza, a los lados de la
    marquesina, uno al pie de la valla OBEY y otro a lo largo del borde del jardín.
- **Corral de carritos** junto al camino desde la parada: valla metálica, cuatro carritos y el cartel
  **"RETURN CARTS HERE"** en un poste (22384).
- **Caseta del vigilante del aparcamiento** (22385) en lo alto de la rampa de salida del garaje. La
  barrera está partida (22386): un trozo sigue en la caseta y el otro está tirado en el asfalto.
- **El maletín que brilla** (*Pulp Fiction*) está en la mesa de la oficina de seguridad del garaje,
  junto a la tarjeta azul (22387).
- Arreglos:
  - El cartel de los carritos y el letrero LONE PINE MALL ya no se leen al revés desde detrás. Ahora
    son de una sola cara, y el de LONE PINE lleva una chapa por detrás.
  - El pig cop del aparcamiento está más lejos del fuego.
- **Medido**: 349 sectores, 2632 paredes, 868 sprites; 0 errores, 0 avisos. A 4 jugadores, 243 fps
  en el PC, con las cuatro vistas en el exterior.

## Fase 3, ronda 7: el camión DUKE DOGS

- **Un camión de perritos calientes** está aparcado junto al bordillo, al este de la parada del
  autobús, mirando al oeste. La ventanilla da a la acera, para que el jugador la vea al bajar del
  autobús. Tiene:
  - toldo a rayas rojas y blancas, la plancha encendida y el menú;
  - letras DUKE DOGS a los lados y delante;
  - un perrito gigante con mostaza en el techo;
  - detrás, "HONK IF HUNGRY".
- Está hecho con sprites, como los coches: dos lados, delante, detrás y el techo (texturas
  22390-22394, `src/tex_truck.py`). El lado izquierdo es un dibujo propio y no el derecho invertido;
  si no, las letras se leerían al revés. La función `truck()` de `mall.py` es como `car()`, pero el
  camión mide 2560 × 1024.
- **Choca con el jugador**: andando contra el costado y contra el morro, se para delante.
- En el bordillo, junto a la ventanilla, hay dos de salud pequeña (COLA).
- **Medido**: 349 sectores, 2632 paredes, 875 sprites; 0 errores, 0 avisos. A 4 jugadores, 241 fps
  en el PC, con el camión en las cuatro vistas.

## Fase 3, ronda 8: food court, recreativos y arreglos del exterior

Lo que pidió la revisión, más dos huevos de pascua.

- **Rayas rojas y azules sobre los coches** (capturas 99, 100 y 109): eran los techos de los coches.
  - Las imágenes laterales tienen 40 filas de 224 de alto. El techo (un sprite de suelo) estaba en lo
    alto de la imagen, a 8960, pero el coche dibujado acaba más abajo, así que el techo flotaba encima.
    Desde la acera se veía de canto, como una raya del color del coche.
  - Ahora el techo está justo por debajo de la línea de cintura del dibujo, dentro de la carrocería, que
    lo tapa cuando se mira de lado: a 4928, y más bajo en el coche siniestrado y en el de alas de gaviota
    (`ROOF_Z` en `mall.py`). Desde arriba se sigue viendo.
  - El techo del camión ya estaba a ras de su caja.
- **Los árboles de la acera de enfrente** eran los de la ROM y se veían marrones, como secos. Ahora
  son el árbol redondo verde de la plaza.
- **FOOD COURT**: se acabó la pared gris.
  - Las cuatro paredes llevan un papel pintado Memphis de los 90 (22400): banda verde azulada arriba,
    confeti sobre color melocotón, raya rosa, barandilla cromada y zócalo de azulejos.
  - Es una sola imagen del techo al suelo. Las paredes de la sala van alineadas abajo, así que las
    bandas casan también encima y debajo de las ventanas a la galería; los mostradores la llevan
    alineada arriba.
  - En las dos esquinas sur, que estaban vacías, hay dos mostradores nuevos con su letrero y su menú:
    - **WOK THIS WAY**, comida china (22401 y 22402);
    - **CAPTAIN CROOK FISH & CHIPS** (22403 y 22404). Es el de pescado con sombrero pirata del centro
      comercial de *Aquel excitante curso* (*Fast Times at Ridgemont High*). El menú dice "CREW WANTED -
      HAT PROVIDED".
  - Los mostradores, también los tres de antes, tienen por fuera el frontal de mostrador. Antes llevaban
    la piedra gris de la pared.
  - El póster DUKEYS de la pared este se leía al revés y ya está bien.
- **GAME OVER** ya parece unos recreativos:
  - techo pintado de negro con estrellas de luz negra (22405), en lugar de las placas manchadas de
    los almacenes;
  - paredes negras con un tubo de neón cian arriba, uno rosa sobre las máquinas y pintura fluorescente
    (22406), también en el frente con las ventanas;
  - el póster **SPACE PARANOIDS** con "HIGH SCORE FLYNN" (*Tron*), encima del air hockey (22407);
  - la máquina de la fortuna **ZOLTAR SPEAKS** (*Big*), en la pared oeste (22408).
- **Medido**: 351 sectores, 2652 paredes, 881 sprites; 0 errores, 0 avisos. A 4 jugadores, 242 fps
  en el PC, con el food court, los recreativos y el inicio a la vez.

## Fase 3, ronda 9: SPIN CITY, AMMO DEPOT y fuera los techos de los coches

- **Techos de los coches, fuera.** Aun bajados dentro de la carrocería, desde la acera se veían casi de
  canto, y el motor los estiraba en una cuña plana que asomaba por detrás de un coche azul (captura 110).
  - Ningún coche aparcado se ve desde arriba: la azotea queda muy lejos del aparcamiento, en otra capa,
    y en el garaje los coches se ven a la altura de los ojos. Así que `car()` ya no les pone techo, salvo
    que se pida con `roof=True`.
  - En su lugar hay una tapa invisible que bloquea, a la altura de lo alto del dibujo. Así nadie puede
    caer dentro de la caja hueca, ni saltando ni con el jetpack. Lo he probado soltando al jugador encima
    de un coche: se queda de pie sobre la tapa.
  - El techo del camión se queda: está por encima de los ojos y es de una sola cara, así que nunca se ve
    de canto.
- **SPIN CITY**, la tienda de discos:
  - Las paredes son estanterías de vinilos (22410): una banda morada, dos baldas de portadas de cara y
    tres de lomos, y un mueble de madera abajo. Es una sola imagen del techo al suelo.
  - Las cuatro columnas de estanterías ahora son **cubetas de discos** a la altura de la cintura (4608),
    con frentes de madera y fichas ROCK y METAL (22411). Desde arriba se ven los discos de pie, con
    separadores (22412).
  - Una **pared de guitarras** (22413) y, al lado, la tarjeta **"NO STAIRWAY TO HEAVEN - DENIED!"**
    (*Wayne's World*) (22414).
  - Al fondo, una sábana pintada a mano: **"DAMN THE MAN! SAVE THE EMPIRE!"** (*Empire Records*) (22415).
- **AMMO DEPOT**, la armería:
  - Las paredes, y también las dos columnas, son de tablero perforado con escopetas y rifles colgados,
    una fila de pistolas, una balda de cajas de munición y un armario de metal abajo (22416).
  - El mostrador, por la parte de la tienda, es una **vitrina de cristal** con pistolas sobre
    terciopelo rojo (22417).
  - Colgado sobre el mostrador, el aviso **"ONLY WHAT YOU SEE, PAL - NO PHASED PLASMA RIFLES IN THE
    40-WATT RANGE"** (*Terminator*) (22418).
- **Medido**: 355 sectores, 2668 paredes, 885 sprites; 0 errores, 0 avisos. A 4 jugadores, 242 fps
  en el PC, con las dos tiendas, el inicio y el food court a la vez.

## Fase 3, ronda 10: TOY BUNKER, BRANDT'S, KICKZ, los frentes por dentro y una pasada de regresión

- **TOY BUNKER**, la juguetería:
  - Las paredes son estanterías de juguetes (22420): una banda verde con estrellas arriba, baldas de
    cajas de colores, peluches y cohetes, y cajones rojos abajo. Es una sola imagen del techo al suelo.
  - En la pared del fondo, la caja del muñeco **GOOD GUYS** (*Chucky, el muñeco diabólico*) (22421).
  - En la pared de los escaparates, el cartel **"TURBO MAN IS HERE! - SOLD OUT!"** (*Un padre en
    apuros*) (22422).
- **BRANDT'S**, la tienda de ropa:
  - Las paredes son baldas de ropa doblada por colores (22423).
  - En el centro hay cuatro **burros redondos** de ropa colgada (22424). Bloquean, con un choque pequeño
    (128) para que se pueda pasar entre ellos.
- **KICKZ**, la zapatería:
  - Las paredes son baldas de zapatillas, con cajas naranjas apiladas abajo (22425).
  - En el centro, la vitrina de las **POWER LACES 2015** (*Regreso al futuro II*) (22426).
  - Dos montones de cajas de zapatos (22427).
- **ZAP ZONE**, los pinballs del piso de arriba: tiene las paredes y el techo de neón de GAME OVER, en
  lugar de la piedra gris.
- **Los frentes por dentro.** Por dentro, la pared de los escaparates era de yeso gris en casi todas las
  tiendas.
  - Ahora lleva la misma imagen que el resto de la tienda: SPIN CITY, AMMO DEPOT, VIDEO VAULT, PET PANIC,
    SUGAR RUSH, BYTE SHACK, TOY BUNKER, BRANDT'S, KICKZ y ZAP ZONE.
  - La imagen va alineada al suelo, así que las bandas siguen por encima y por debajo de las ventanas.
  - Solo IRON PUMP y el vestíbulo del cine conservan el yeso: sus paredes ya son de piedra o de espejo.
- **Pasada de regresión** (la anterior completa fue en la ronda 3):
  - **De principio a fin, a 1 jugador.** Recorrido hecho caminando en 24 tramos, sin monstruos. Cada
    tramo empieza con un salto a su punto de partida, para fijar la dirección. Pasa por:
    - parada del autobús, aparcamiento, plaza y puerta;
    - vestíbulo, escalera a B1, puerta de seguridad y mesa con la tarjeta;
    - escalera mecánica y galerías;
    - cine: interruptor ("UNLOCKED") y puerta azul;
    - pasillo de la sala y puerta del personal;
    - montacargas, azotea, botón de salida y pantalla de resultados.

    Se llega al final de los 24 tramos.
  - **Secretos.** He entrado caminando en los 5: callejón, tejado del quiosco, almacén del gimnasio,
    trastienda del videoclub y túnel de los aseos. El juego da los 5 "A SECRET PLACE!" y la pantalla de
    resultados marca 5 encontrados y 0 perdidos.
  - **Enemigos.** Hay 50 en el mapa: 23 LIZTROOP, 18 PIGCOP, 4 OCTABRAIN, 3 LIZMAN, 1 DRONE y el lagarto
    del váter. Al empezar, el motor tiene esos mismos 50 vivos. Tras matar 3, la pantalla de resultados
    dice 3 muertos y 47 restantes.
  - **Atascos.** 15 pruebas de meterse contra un objeto y volver a salir: el camión, un coche, los
    mostradores del food court y de la armería, las cubetas de discos, Zoltar, el air hockey, el
    mostrador de premios, los burros, la vitrina, las cajas de zapatos, la caja GOOD GUYS y la mesa de
    seguridad. Nadie se queda atascado.
    - El jugador de Duke sube solo cualquier escalón de menos de 5120. Por eso puede subirse a los
      mostradores del food court y a la mesa (3072), y a las cubetas y al mostrador de premios (4608). Se
      baja sin problema.
    - El mostrador de la armería (6144) frena.
    - Los coches no frenan: su dibujo (8960) es más bajo que los ojos, así que el jugador pasa por encima.
      Ya era así desde la ronda 1.
- **Medido**: 355 sectores, 2668 paredes, 894 sprites; 0 errores, 0 avisos. A 4 jugadores, 242 fps en el
  PC, con las tres tiendas nuevas y ZAP ZONE a la vez.

## Fase 3, ronda 11: cocinas en el food court y un vestíbulo de cine de verdad

- **Los tres mostradores del norte del food court tienen cocina.**
  - Cada mostrador es ahora una barra de 192 de fondo, con vueltas en los extremos. Detrás queda una
    cocina de 320 de fondo, con suelo de baldosa. El equipo está contra la pared del fondo:
    - PIZZA PALACE: un **horno de leña** de ladrillo con el fuego encendido y una pala (22431).
    - TACO TERROR: la **línea de tacos**, con salsas picantes de calavera y bandejas de relleno (22432).
    - DUKE BURGER: la **plancha** con llamas y hamburguesas, la **freidora** con patatas y el pase bajo la
      lámpara de calor (22433).
  - Sobre las barras hay cajas registradoras (22435) y una fuente de refrescos (22434).
  - Dos huevos más:
    - una pila de cajas de pizza **LITTLE NEROS** (*Solo en casa*) (22436);
    - una bolsa de **BIG KAHUNA BURGER** con su refresco (*Pulp Fiction*) (22437).
  - Los menús y los letreros han subido para dejar ver el equipo: los menús empiezan a 7680 sobre el
    suelo y los letreros a 16128. El food court es alto (22528), así que caben.
  - La cocina es más estrecha que el jugador (320 frente a 328), así que nadie puede bajar a ella. Quien
    sube a la barra (3072, menos que el escalón automático) se queda en el borde y vuelve a bajar sin
    problema; lo he probado.
- **Vestíbulo del cine STARLIGHT 6.**
  - La piedra gris es ahora una pared art déco (22430): una cornisa dorada con soles, paneles de tela
    burdeos entre pilastras doradas acanaladas, un aplique de abanico encendido en cada panel, una moldura
    dorada y un zócalo de madera oscura.
  - La lleva todo el vestíbulo, también el frente de los escaparates y la pared detrás de las palomitas.
  - Con esto ya no queda yeso en ningún frente salvo en IRON PUMP, el gimnasio.
- **Nombre del nivel.** No hace falta tocar nada:
  - `dn64newepisode.txt` ya dice `level "newep1.map" "STARLIGHT MALL" "gotham.mid"`.
  - La pantalla de resultados ponía "NEWEP1" porque las pruebas cargan el mapa suelto con `-map
    newep1.map`, y un mapa suelto toma el nombre de su fichero.
  - Empezando el nivel como primer nivel del episodio (`-v1 -l35`, o desde New Game), la pantalla dice
    **"STARLIGHT MALL COMPLETED"** (captura 152).
  - Para la integración: el nombre vive en `dn64newepisode.txt`, no en el mapa.
- **Capturas sin el aviso "CHEEET!!!"**: ahora las hago sin el modo dios (`--god none`), así que se ven
  como una partida normal.
- **Medido**: 358 sectores, 2698 paredes, 903 sprites; 0 errores, 0 avisos. A 4 jugadores, 242 fps en el
  PC, con las cocinas y el vestíbulo del cine a la vez.

## Fase 3, ronda 12: el garaje B1, la azotea y las lámparas del letrero

Texturas nuevas: 22440-22454 (`src/tex_garage.py`) y 22460-22464 (`src/tex_roof.py`).

- **Garaje B1.**
  - **Techo con instalaciones** (22440): la tubería roja de los rociadores con sus cabezales, un tubo
    eléctrico gris y una bandeja de cables. Corren de este a oeste por toda la planta y por la salida.
  - **Pilares por secciones** A, B y C, de oeste a este (22441-22443): un disco con la letra sobre una
    franja de color (rojo, azul y verde), "B1" y la base a rayas amarillas y negras.
  - **Letreros EXIT → TO STREET** (22444) en la cara de los tres pilares del norte que da al pasillo. La
    flecha apunta al este, hacia la rampa de salida.
  - **Puertas de cristal del vestíbulo de ascensores.** Antes el vestíbulo se abría al garaje sin más.
    Ahora tiene un frente de vidrio a cada lado (rompible, como la ventana de seguridad) y una puerta
    abierta de 1024 en el centro, con el letrero **ELEVATORS ↑ TO MALL** encima (22454). La puerta mide
    11520 de alto, lo que necesita el jugador más un margen.
  - **Más coches**: un coche patrulla en la fila sur, bajo la luz fundida, y el huevo de esta ronda:
  - **El descapotable rojo de *Todo en un día*** (22446-22449), con la matrícula **NRVOUS**. Está aparcado
    de morro contra la pared sur, así que desde el pasillo se le ve la cola con la matrícula. Encima tiene
    el letrero **RESERVED – MR. FRYE** (22445). Es más bajo que los otros coches, así que su tapa
    invisible está a 6720 en vez de 8960 (`LID_Z` en `mall.py`).
  - **Manchas de aceite** (22451) en tres plazas y en el pasillo.
  - **Caja de pago PAY HERE** en la salida (22450), contra la pared este junto a la persiana de la rampa.
    No bloquea: en la primera prueba el jugador podía subirse a ella.
  - El escudo que estaba dentro del coche siniestrado (no se podía coger) ahora está entre el coche
    patrulla y el siniestrado.
- **Vestíbulo del cine**: el techo gris de placas es ahora un **artesonado burdeos con retícula y estrellas
  doradas** (22452), con lámparas de sol dorado (22453). Lo llevan también la taquilla y las palomitas.
- **Azotea.**
  - Un **depósito de agua** sobre patas, con STARLIGHT pintado (22460). Es un sprite de 2048 de alto que
    asoma por encima del cielo de la azotea. Bloquea, y el jugador se aparta de él sin quedarse atascado.
  - Una **caseta de climatización** de chapa con su puerta, la placa DANGER, una rejilla y "HVAC 2"
    (22461). En su cara sur hay una pintada roja, **WOLVERINES!** (*Amanecer rojo*) (22462).
  - En la caseta del montacargas hay otra pintada, **THEY LIVE / WE SLEEP** con un ojo (*Están vivos*,
    que hace pareja con el cartel OBEY de la calle) (22463).
  - **Arreglo:** los climatizadores nunca habían enseñado su ventilador. Desde la azotea se veía la pared
    de la propia azotea (hormigón), no la del aparato. Ahora la pared que los mira lleva la textura
    (`facing=`), y sin alinear abajo: alineada abajo, se colgaba del techo de cielo y la imagen salía
    partida.
- **Letrero de la entrada**: cuatro lámparas de cuello de cisne verdes (22464) sobre STARLIGHT MALL, con
  la pantalla a la altura del borde de arriba del letrero.
- **Probado.**
  - A pie:
    - la puerta del vestíbulo en los dos sentidos;
    - los dos cristales frenan al jugador (sin monstruos; con monstruos, un trooper rompió uno a tiros
      antes de la prueba);
    - el descapotable y el coche patrulla (se suben y se bajan como los demás);
    - la caja de pago, el depósito y la caseta.
  - Nadie se queda atascado.
- **Medido**: 362 sectores, 2734 paredes, 930 sprites; 0 errores, 0 avisos. A 4 jugadores, 240 fps en el
  PC (garaje, azotea y cine a la vez). Capturas 153-164.

## Fase 3, ronda 13: que el nivel se sienta vivo

Texturas nuevas: 22470-22487 (`src/tex_baynums.py`), los números de plaza 01 a 18. Todo lo demás usa
comportamiento que el motor ya tiene: no hay código de juego nuevo.

- **Cosas que se usan o se rompen.**
  - **Máquinas de refrescos.** La de cola y la de snacks del vestíbulo de entrada, y la de cola del
    vestíbulo de ascensores de B1, eran sprites. Ahora son bloques (`machine()` en `mall.py`) con la
    máquina como pared, porque el motor solo rompe COLAMACHINE (1215) y VENDMACHINE (1212) cuando son
    paredes. Un disparo las cambia por su imagen rota.
  - **Lavabos.** Dos urinarios (STALL) en la pared sur; el váter se ha movido a la esquina. Los dos se
    usan (Duke mea) y a tiros se rompen con un chorro de agua.
  - **Fuente de agua** en el pasillo, junto a la puerta de los lavabos: usarla da 1 de salud; a tiros se
    rompe con su chorro.
  - **El monitor de seguridad**, en la mesa de la oficina de B1. Al usarlo se ve por una cámara; cada uso
    pasa a la siguiente y, después de la última, vuelve la vista normal (moverse también la cierra). Hay
    cuatro cámaras (CAMERA1) colgadas del techo, que barren a un lado y a otro mirando hacia abajo:
    - el garaje B1;
    - la plaza, desde debajo de la marquesina, mirando a la fuente;
    - el vestíbulo de entrada;
    - el food court.

    El monitor tiene que llegar a la altura de los ojos. Mientras se mira una cámara, "usar" busca el
    monitor solo a esa altura, sin los reintentos más bajos; con el monitor más bajo, la ronda acababa en
    la primera cámara.
  - **Luces de la sala del cine.** Un interruptor en la pared de la sala, junto a la puerta azul. La sala
    sigue empezando a oscuras; el interruptor enciende las luces de sala (un SE 12 en cada sector, del
    fondo al escenario) y, otra vez, las apaga.
  - Los cristales de escaparates y ventanas ya se rompían. No he puesto más.
  - **No hecho:**
    - un interruptor para la fuente de la plaza: el motor no puede apagar los chorros sin código nuevo;
    - un interruptor de luces en GAME OVER: el SE 12 pone los sprites de pared del sector al tono del
      sector, así que las máquinas perderían su brillo. En su lugar, GAME OVER está a oscuras de base.
- **Ambiente** (sprites MUSICANDSFX, pocos y de radio corto para que a 4 jugadores no sea ruido):
  - un zumbido de máquinas en el garaje (sonido 147, en bucle, radio 6000);
  - burbujeo en la fuente de la plaza (146, en bucle, radio 3000);
  - chisporroteo en las cocinas de la pizzería y de la hamburguesería (152, radio 2500).

  Los números los he sacado de dónde los pone la ROM en sus niveles: el 152 junto al fuego, el 146 en
  charcas y el 147 junto a máquinas. Pitidos de recreativos no hay: no encontré ningún sonido que encaje
  seguro. **No los he podido oír**: las pruebas van sin sonido. El log no da errores y se cumple lo que el
  motor pide (sector con lotag menor de 9 y con suelo y techo separados).
- **Luces.**
  - **Garaje**: la base es más oscura (suelo 16, techo 18). Bajo cada fluorescente que funciona hay un
    charco de luz (4) dentro de un halo (10). Los dos fundidos **parpadean** (SE 4, luces al azar) sobre
    una mancha oscura.
  - **GAME OVER, a oscuras**: suelo 14, techo 12, paredes 8. Brillan las máquinas, la grúa, Zoltar, el
    póster de *Tron*, el air hockey y el mostrador de premios. Las dos luces del techo, tenues.
  - **ZAP ZONE**: más oscura; los pinballs brillan y su fluorescente fundido parpadea.
  - Las tiendas no las he tocado: ya están iluminadas (tono 2 a 6) y el contraste viene de lo demás.
  - A 4 jugadores se lee bien (captura 178).
- **Pendientes pequeños.**
  - **Números de plaza en B1**: del 01 al 08 en las filas norte y del 09 al 18 en la sur, en amarillo
    gastado. Están en la boca de cada plaza, justo detrás de la cola del coche: más adentro, la caja del
    coche los tapaba.
  - El **descapotable de Mr. Frye** estaba encima de una raya. Ahora está en la plaza 13, con su letrero.
  - **IRON PUMP**: por dentro, el frente ya no es de yeso, lleva los paneles del gimnasio.
- **Arreglo: la escalera del garaje.** Al bajarla, el jugador se quedaba parado al pie, sin poder entrar
  en el vestíbulo de ascensores. En el último escalón los ojos siguen un escalón más arriba (el motor toma
  el suelo más alto que pisa el radio del jugador), y el techo del vestíbulo (4096) quedaba 59 unidades
  demasiado bajo. Pasaba al menos desde la ronda 10: está en el log de su regresión y no lo vi. El techo
  del vestíbulo está ahora a 2048, como el del garaje.
- **Probado.**
  - Interacciones: la cola se rompe; el urinario y la fuente se rompen con su chorro; la ronda de cámaras
    pasa por las cuatro y vuelve; el interruptor enciende la sala del cine.
  - Atascos: las máquinas, el urinario, el váter, la fuente, la mesa del monitor, el descapotable en su
    plaza nueva y los halos de luz. Nadie se queda atascado. Al urinario el jugador se sube si empuja
    contra él (como a los coches, nota 22), y se baja sin problema.
  - Regresión de principio a fin, en 24 tramos (en dos partes, por el límite de 64 órdenes). Sin
    monstruos, llegan todos los tramos. Con monstruos, varios se quedan cortos porque se cruza un enemigo,
    pero se llega a la pantalla de resultados. Secretos: 5 de 5. Enemigos: 2 muertos y 48 restantes, los
    mismos 50 del mapa.
- **Medido**: 370 sectores, 2806 paredes, 969 sprites; 0 errores, 0 avisos. A 4 jugadores, 240 fps en el
  PC. Capturas 165-179.

## Fase 3, ronda 14: multijugador, explosiones y dos guiños

Texturas nuevas: 22488-22490 (`src/tex_extras.py`): el letrero FALLOUT SHELTER, la marca de la cabina
arrancada y la tarjeta del escaparate. Lo demás es comportamiento que el motor ya tiene: no hay código de
juego nuevo.

- **El Duke del mostrador de premios** (GAME OVER, captura 175). Es el HOLODUKE, un objeto que se recoge, y
  el juego pone a tamaño 32 todos los objetos que se recogen al crearlos: el mapa no puede hacerlo más
  pequeño. Lo he llevado al rincón del fondo del mostrador, más lejos de la entrada, para que no se vea tan
  grande junto a las máquinas (captura 186).
- **Cooperativo.**
  - **Salidas**: los cuatro aparecen juntos en la parada del autobús. Ya había cuatro salidas separadas 768
    (la de la cabecera y tres de cooperativo), pero el juego, en pantalla partida, pone a todos en la de la
    cabecera, sin chocar entre ellos al empezar. No se solapan: se separan al moverse.
  - **La tarjeta azul**: hay una sola. La coge el primer jugador que pasa y desaparece para los demás;
    cada jugador tiene su propio acceso. Solo vuelve a aparecer si los objetos reaparecen (opción `-q`).
    Con la tarjeta, el jugador que la tiene abre la puerta para todos: los demás pasan mientras está
    abierta.
  - **Nadie se queda encerrado**: he puesto un interruptor normal dentro de la sala del cine, al sur de la
    puerta azul, en el mismo canal. Desde dentro abre la puerta sin tarjeta. Un segundo uso del
    interruptor de la tarjeta (o de este) la vuelve a cerrar con llave; el de dentro la abre otra vez.
  - **El ascensor del tejado** lleva a los que están en la cabina, arriba y abajo, y se puede llamar desde
    el tejado. Un jugador pegado a la pared de la cabina (a menos de su radio del borde) se queda arriba
    cuando baja: es como funciona Build con los bordes, no un fallo del mapa.
- **Duke Match.**
  - **15 salidas por todo el centro comercial**: el atrio, las galerías oeste y este, el vestíbulo de
    entrada, la pasarela de la segunda planta (oeste y norte), TOY BUNKER, el food court, el vestíbulo del
    cine, la sala del cine junto al escenario, el tejado, la plaza (dos) y el garaje B1 (dos). Con la de la
    cabecera son 16, el máximo del motor: con una más el juego se cierra al cargar ("Too many player
    sprites").
  - **Armas y armadura solo en multijugador** (pal 1: el juego las quita en un jugador y las deja en
    cooperativo y Duke Match): escopeta en la plaza y en el food court, armadura en el vestíbulo de entrada
    y en el tejado, metralleta y munición en el garaje B1 y en el tejado, munición de escopeta en la
    pasarela, cohetes en la sala del cine y un botiquín en el vestíbulo del cine.
  - **Limitación**: el Duke Match local (pantalla partida) solo deja elegir los niveles de Duke Match del
    episodio 1. El centro comercial no está en esa lista, y añadirlo es código de juego. Las salidas de
    Duke Match del mapa sirven en red, o cuando el menú de Duke Match incluya los mapas del episodio
    nuevo. Para probarlas he cargado el mapa con 2 jugadores en Duke Match y he ido a cada salida.
- **Dos explosiones** (las dos fuera del camino principal: si no se disparan, no cambia nada).
  - **El refugio nuclear de B1**: en la pared oeste del garaje, al sur del extintor, hay una grieta y una
    bombona de gas al lado. Un disparo a la bombona, o un cohete o una bomba a la grieta, revienta la pared
    (SE 13, explosivo C-9: el juego cierra la brecha al empezar y la explosión la abre, con escombros y
    fuego). Detrás hay un refugio antiaéreo de los cincuenta, con su letrero, cajas, una luz rota,
    armadura, bombas y un botiquín. Entrar cuenta como secreto (el sexto).
  - **Las bombonas de la cocina**: dos bombonas junto al mostrador de las cocinas del food court, en el
    mismo canal: un disparo a una hace estallar las dos. Para los troopers que esperan allí.
  - La explosión de la bombona es fuerte: un jugador a 770 unidades se quedó con 6 de salud. El daño lo
    pone el motor (no se puede ajustar desde el mapa); por eso están lejos del camino.
- **Guiños nuevos** (Magic Eye y el DeLorean ya estaban):
  - ***Commando***: en el vestíbulo de entrada, junto al teléfono, la marca de una cabina arrancada de la
    pared, con los pernos arrancados, los cables cortados y el teléfono tirado en el suelo entre cristales.
  - ***Mannequin***: el escaparate grande de BRANDT'S, iluminado, con dos maniquíes sobre una tarima y la
    tarjeta del escaparatista: "WINDOW BY J. SWITCHER, PRINCE & CO.".
- **Probado.**
  - Cooperativo a 4: salidas, la tarjeta (la coge uno y los demás no la ven), la puerta azul con la tarjeta
    y con el interruptor de dentro, y el ascensor arriba y abajo con jugadores dentro.
  - Duke Match a 2: carga con las 16 salidas sin cerrarse; en cada salida el jugador anda sin quedarse
    atascado; las armas de multijugador están, y en un jugador no aparecen.
  - Explosiones: la pared se abre con un disparo a la bombona y con un cohete a la grieta; las bombonas de
    la cocina estallan juntas.
  - Atascos: salir del refugio por la brecha, moverse dentro, y subir y bajar de la tarima del escaparate.
  - Regresión de principio a fin: se llega a la pantalla de resultados con 6 de 6 secretos y 50 enemigos
    (2 muertos y 48 restantes).
- **Medido**: 374 sectores, 2840 paredes, 1000 sprites; 0 errores, 0 avisos. A 4 jugadores, 127 fps; las
  vistas de la ronda 13, medidas en la misma sesión, dan 128, así que la bajada desde 240 es del PC de
  hoy, no del mapa. Capturas 180-192.

## Revisión gráfica, ronda 0: preparación

El plan está en `newepisode-shared/newep-mall-overhaul-brief.md`. El objetivo es menos dibujo animado y más
3D: coches, recreativas y estanterías hechos con sectores, un exterior grande con edificios de verdad, y
texturas más sobrias. Esta ronda no cambia el aspecto del nivel. Deja preparadas las herramientas, las
medidas de partida y las piezas nuevas, todas probadas en el juego. El juego no se toca (ni el código ni el
motor). El recorrido, los 6 secretos, los 50 enemigos y las salidas de multijugador siguen igual.

- **Herramientas** (`tools/dn64maps/overhaul/`, con su README). Todas escriben solo números, nunca píxeles
  de la ROM:
  - `texmetrics.py` y `gates.py`: miden cada textura y dicen cuáles pasan los «filtros» del plan (sin
    contorno negro, sin colores planos, contraste moderado).
  - `make_grp.py`: asigna a cada una de las 311 texturas su grupo (superficie, letrero o sprite), guardado
    en `textures.json` (el campo `grp`; `pack.py` lo ignora).
  - `inventory.py`: el presupuesto de sectores, paredes y sprites por zona, y la lista de sprites grandes
    que deberían pasar a ser 3D.
  - `recipes_check.py`: lo que cuesta cada pieza nueva.
  - `stress_map.py`: el mapa de estrés.
  - En `out/` queda la medida de partida, para comparar en cada ronda.
- **Punto de partida de las texturas** (lo que pasa los filtros):

  | grupo | nuestras | DN64 | objetivo |
  | --- | --- | --- | --- |
  | superficies | 14 de 97 (14 %) | 48 de 59 | 80 % |
  | letreros | 36 de 89 (40 %) | 19 de 25 | 75 % |
  | sprites | 24 de 125 (19 %) | 18 de 25 | 70 % |

  En conjunto, las superficies tienen demasiado contraste, y los sprites demasiado brillo y saturación. Las
  peores son la pared del acuario, la puerta de entrada, las estanterías de juegos y de PC y las paredes de
  cintas del videoclub. Se rehacen en las rondas de cada zona.
- **Inventario**: 731 sprites grandes que no son calcomanías (317 de pared, 245 de cara a la cámara y 169
  tumbados por encima del suelo). Son los candidatos a convertirse en 3D.
- **Piezas nuevas** (`mapkit/recipes.py`). Están hechas con sectores, no con sprites:
  - un sedán (4 sectores y 32 paredes), el sedán destrozado, el coche volcado;
  - la recreativa, el pinball, la cabina de piloto, la góndola de supermercado, la estantería de pared y el
    mostrador con caja;
  - el quiosco, la cabina de teléfono, el contenedor, la farola y la valla de obra;
  - escombros, la valla publicitaria, el aparato de aire acondicionado, el depósito de agua y la fuente;
  - el edificio abierto con tejado de verdad (5 sectores) y la torre cerrada del horizonte (1 sector y 8
    paredes).

  `recipes_check.py` pone 20 copias de cada una dentro y fuera: 0 errores. También dice cuántas caben en un
  mismo sector antes del límite de triángulos del suelo: 27 coches, 16 góndolas, 8 edificios o 34 torres.
- **Lo que descubrí probando el coche** (el motor de DN64 lo hace así, y las piezas ya lo tienen en cuenta):
  - Una pared baja (un escalón) con «alinear abajo» engancha la textura al cielo del sector. Fuera, eso hace
    que la textura se deslice: la matrícula salía cortada por la mitad.
  - Las caras de las piezas se alinean arriba, y cada cara empieza su textura desde cero, para que la
    matrícula y los faros queden centrados.
- **El validador** avisa de dos fallos nuevos:
  - un techo con la textura del cielo pero sin «parallax»;
  - una pared tan larga que su textura se sale del rango del motor.

  El motor guarda la coordenada horizontal de la textura en 16 bits: (desplazamiento + 8 × repetición) ÷
  escala no puede pasar de 1023. En el nivel había 14 paredes así: el parapeto de la azotea, la pared de la
  plaza y los bordillos del aparcamiento y de la calle. Ahora el kit las parte solo en trozos más cortos
  (22 paredes más). Quedan 0.
- **Formato v8**. El mapa se guarda ahora en v8, que permite hasta 4096 sectores y 16384 paredes y sprites
  (el v7 se quedaba en 1024 sectores). Los registros son los mismos y el juego ya lo carga: probado.
- **Paleta C** (la del plan): cielo pizarra, con los colores de niebla del cielo `(60, 64, 96)` y
  `(88, 92, 126)`.
- **Probado en el juego** (capturas 199-204):
  - un bloque más alto que el cielo de la calle se dibuja entero;
  - el coche de sectores, de frente, de lado y por detrás;
  - las torres cerradas se dibujan hasta arriba, sin cortes por el cielo, y las lejanas se vuelven siluetas
    oscuras;
  - los edificios abiertos con tejado.
- **Mapa de estrés** (`stress_map.py`; no va en el pk3: se copia junto al juego y se carga con
  `-map stress.map`). Tiene:
  - 14 coches de sectores (8 enteros, 3 destrozados, 2 volcados y 1 quemado);
  - una calle con el bloque alto;
  - 6 edificios con tejado;
  - 40 torres cerradas en cuatro anillos, dentro de un vacío más bajo que el suelo y sin salirse de la
    distancia de dibujo.

  Los puntos de cámara se imprimen al final.
- **Puntos fijos de medida** (`dn64cam x y z ángulo horiz`). Son para comparar en cada ronda, aquí en el PC
  y en la Xbox:

  | punto | dónde | cámara |
  | --- | --- | --- |
  | 1 | aparcamiento, mirando al mall | `2500 16500 -9032 1536 100` |
  | 2 | calle, hacia el oeste | `13800 18944 -9032 1024 100` |
  | 3 | la autopista elevada | (aún no existe) |
  | 4 | atrio, desde el sur | `-2700 3800 -9800 1580 100` |
  | 5 | food court | `0 -7900 -34376 1536 100` |
  | 6 | GAME OVER | `4900 3360 -9800 0 100` |
- **fps en el PC** (4 jugadores, `-q4 -c2 -m`). En el nivel: 240 en los puntos 1, 2, 4, 5 y 6. En el mapa de
  estrés: 240 con las cuatro vistas, con las cuatro mirando a las torres y con las cuatro mirando a los
  edificios. 240 es el tope del juego, así que en el PC no se ve diferencia; la medida que cuenta es la de
  la Xbox, que hace el coordinador.
- **Medido**: 374 sectores, 2862 paredes y 1000 sprites; 0 errores. Regresión de principio a fin: 6 de 6
  secretos y 50 enemigos. Capturas 193-209, con cuatro pares lado a lado (nuestro frente a DN64 o la
  referencia).

### Lo que decidiste sobre las opciones del plan (§9), y cómo cambian las rondas 1-6

- **Fotos CC0: sí.**
  - **Fuentes**: solo ambientCG y Poly Haven, las dos con licencia CC0. Solo imágenes, en 1K o 2K.
  - **Dónde van**: las descargas, tal cual, a `newepisode-shared\cc0-src\<recurso>\`, fuera de git.
  - **Licencias**: cada recurso usado se apunta en `assets/newepisode/mall/LICENSES.txt`.
  - **Proceso**: un script (fuera de esa carpeta) recorta, hace repetible, reduce, ensucia y pasa a la
    paleta cada foto. Lo que entra en el juego es una textura de estilo Duke que pasa los filtros, no una
    foto en alta definición.
  - **Para qué**: materiales (hormigón, asfalto, baldosas, metal, moqueta, ladrillo), productos y
    letreros, donde la ROM no tenga nada bastante bueno.
- **Motor, solo para los mapas del episodio nuevo** (los niveles originales de DN64 no cambian). La sesión
  del kit los está haciendo en la rama `newep-mapkit`:
  - un cielo de verdad que gira con la vista;
  - niebla hacia un color elegido;
  - objetos de vóxeles;
  - sprites inclinados.

  Cuando esté lista, la junto con `newep-mall` (un merge normal; espero conflictos en el kit de la ronda 0,
  ver la nota 43 de la fase 2). Recortar lo lejano (la opción E) no se hace: el exterior sigue dentro de la
  distancia de dibujo.
- **Qué se hace con qué:**
  - **Sectores** para lo grande y sólido, también cuando haya vóxeles: coches, mostradores, estanterías,
    quioscos y el edificio. Es como lo hace Duke, frenan como el coche de Hollywood y cuestan poco.
  - **Vóxeles** para lo pequeño y mediano con detalle, donde los sectores se quedan bastas: los detalles de
    las recreativas, los tarros y cubetas de golosinas, sillas, mesas, papeleras, bocas de incendio,
    escombros y la máquina de la garra. Se decide pieza a pieza, después de medir.
  - **Sprites inclinados** para las barandillas de cristal y los paneles en ángulo.
- **Las rondas, con esto:**
  - **1, base y coches**: el script de fotos CC0 y `LICENSES.txt`; rehacer las 30 peores texturas, con fotos
    como material de partida; el pase de sombras; los cambios de tiles de la ROM; 19 coches de sectores y
    el camión; la vista de la captura 44, rehecha.
  - **2, recreativas, golosinas y tiendas**: las cajas de las máquinas, las góndolas y las estanterías,
    con sectores. Lo pequeño (tarros, cubetas, la máquina de la garra) se apunta en el inventario como
    «vóxel» y se hace en cuanto esté el merge; hasta entonces, nada pintado de suelo a techo.
  - **3, el resto de objetos y el atrio**: sillas, mesas, papeleras y bocas de incendio en vóxeles;
    barandillas de cristal con sprites inclinados.
  - **4, el anillo cercano del exterior**: igual que en el plan, todo geometría de verdad.
  - **5, el anillo medio y el lejano**: se vuelve a planear cuando llegue el cielo. Lo lejano pasa a ser un
    panorama de verdad, una ciudad al anochecer con bruma (por ejemplo, a partir de un cielo HDRI CC0 de
    Poly Haven, tratado al estilo Duke), con niebla de ese color, en vez de 30-60 torres fundidas a negro.
    El anillo medio sigue siendo geometría: calles, fachadas con fondo, el tablero de la autopista. La
    comparación de las paletas A, B y C se convierte en elegir el panorama y el color de la niebla.
  - **6, repaso final**: igual.
- **Rendimiento**: cada tipo de vóxel se prueba primero en el mapa de estrés (añadiéndole copias) antes de
  repartirlo por el nivel. Las medidas en la Xbox las sigue haciendo el coordinador.

## Revisión gráfica, ronda 1: texturas base, sombras y coches de sectores

- **El generador de texturas (§1.3)**. Todas las texturas pasan ahora por `grade()` (`src/texlib.py`) antes
  de reducirse a 16 colores. El ajuste depende del grupo (superficie, letrero o sprite):
  - las líneas de tinta negras pasan a ser surcos suaves: una junta se lee como sombra, no como contorno;
  - un poco de desenfoque, y el contraste comprimido hacia las sombras;
  - el brillo medio y la saturación, dentro del rango del grupo;
  - manchas y grano, repetibles en las paredes que se repiten. Al reducir a 16 colores se trama.

  `textures.json` puede cambiar el ajuste de una textura (`grade`) o quitarle la trama (`dither`). Las 354
  texturas están regeneradas.
- **Tiles de la ROM en vez de los nuestros (§2)**, por número. Son 24 materiales:
  - interior: yeso 1191, panel de piedra 461, pilar 4320, hormigón del techo 241, moldura 4154, persiana 4206 y
    puerta de servicio 4158;
  - suelos: food court 1204, moqueta del cine y de los recreativos 4277, moqueta del videoclub 4171, tienda
    de mascotas 191; pared del food court 857 y techo del garaje 757;
  - exterior: asfalto 773, adoquín 1205, acera 241, bordillo 437, césped 803, cristal 3397 y seto 747;
  - azotea: grava 741, aire acondicionado 4176 y pared del climatizador 726.
- **Las 30 peores**: rehechas con los tiles de la ROM de arriba, el ajuste nuevo y retoques por textura en unas
  60 más: los números de plaza, la farola, el carrito, los pósters, los letreros de los coches...
  - Fotos todavía no: las descargas CC0 esperan tu sí, y la lista está en el informe.
  - El script de fotos ya está, `src/cc0_tex.py`. Recorta, hace repetible, reduce, aplica el mismo ajuste y
    pasa a 16 colores. Está probado con una imagen sintética.
  - `LICENSES.txt` ya existe, todavía vacío.
- **Filtros** (`gates.py` cuenta ahora solo las texturas que usa el mapa; con `--all`, todas):

  | grupo | ronda 0 (todas) | ronda 1, las que usa el mapa | ronda 1, todas | objetivo |
  | --- | --- | --- | --- | --- |
  | superficies | 14 de 97 (14 %) | 78 de 78 (100 %) | 98 de 106 (92 %) | 80 % |
  | letreros | 36 de 89 (40 %) | 128 de 135 (95 %) | 140 de 153 (92 %) | 75 % |
  | sprites | 24 de 125 (19 %) | 74 de 92 (80 %) | 76 de 95 (80 %) | 70 % |

  Las cinco medianas del conjunto, dentro del objetivo. Todavía fallan un filtro duro:
  - letreros: los pósters ALIENZ y BACK TO THE PAST, los frentes del coche rojo y del descapotable, y la pared
    de guitarras. Su detalle está demasiado concentrado;
  - sprites: la pintada THEY LIVE, el carrito y las huellas de fuego (por las líneas de tinta), la máquina de
    refrescos (por los colores planos) y los cristales rotos.
- **El pase de sombras (§1.4)**: `light_pass()`, al final de `build()` en `mall.py`.
  - Zonas: lo público a 12, las trastiendas a 18 (14 si hay un enemigo) y las salas grandes a 14. Los sectores
    pequeños toman la zona de su sala.
  - Un charco de luz (4) bajo cada luz del techo.
  - Fuera: el suelo a 10 o más, los objetos a 6 o más.
  - Cada pared, algo más clara u oscura según hacia dónde mira (hasta 8 puntos), y nunca por debajo de 0.
  - El garaje B1 se queda como estaba: ya tenía su luz de la ronda 13.

  Cambia 390 sectores, 2629 paredes y 169 sprites. **Ninguna superficie queda por debajo de 0**, salvo lo que
  da luz: las luces del techo (48 techos), el tragaluz (5), las lámparas art déco (2), el acuario (17
  paredes) y la pared de teles (6).
- **Coches (§3)**: 20 coches hechos con sectores, más el camión DUKE DOGS. Ya no queda ningún coche de
  sprites; las ruedas siguen siendo la rueda de la ROM (3952).
  - **El kit** (`mapkit/recipes.py`):
    - `car3d`: sedán, furgoneta, pickup y descapotable;
    - daños: morro hundido, techo aplastado, ruedas pinchadas o sin ruedas, puerta abierta, cristales rotos o
      quemados, volcado;
    - `food_truck`: el camión.
  - **Las libreas**: texturas nuevas 22500-22603. Rojo, azul, blanco, policía, seguridad del mall, quemado,
    plata, descapotable y pickup, más el camión, la sirena y los interiores. El coche naranja de la ROM y su
    versión arrugada (3943-3952) se usan por número, y la furgoneta lleva la caja MAIL de la ROM (4096/4106).
  - **La colocación** (`host()` en `mall.py`): cada coche busca el sector que lo contiene. Si su caja, con un
    margen, toca otra pared o la cruza, el script se para.
  - **Aparcamiento** (12):
    - el coche naranja de la ROM, con una rueda pinchada;
    - uno azul con la puerta abierta;
    - la pickup, con una rueda pinchada;
    - la furgoneta blanca de correos;
    - uno quemado, sin ruedas y hundido de morro;
    - el siniestro de la ROM, con el techo aplastado y sin una rueda;
    - uno rojo volcado;
    - uno blanco con dos ruedas pinchadas;
    - los dos coches de seguridad del mall, chocados de frente (con el sombrero y los cristales en el suelo);
    - el DeLorean plateado, con sus huellas de fuego;
    - uno blanco empotrado contra una farola, que queda tirada en el suelo.
  - **Garaje B1** (8):
    - uno rojo;
    - el siniestro de la ROM;
    - uno azul con una rueda pinchada;
    - uno blanco sin ruedas delanteras y con la puerta abierta;
    - el descapotable de Mr. Frye;
    - el coche de policía y el de seguridad, con sirena;
    - uno quemado.
  - **El camión DUKE DOGS**, de sectores, en la acera.
- **La vista del inicio (la de la captura 44), rehecha**:
  - la entrada tapiada con tablones de la ROM y el cartel CONDEMNED;
  - la cinta policial;
  - la fuente seca, con hojas y escombros;
  - enredaderas en la fachada;
  - el letrero STARLIGHT apagado;
  - basura y cristales por el aparcamiento;
  - la valla "THE WORLD IS YOURS": antes era un dirigible, ahora es un cartel descolorido y roto sobre postes.
- **Inventario**: 468 sectores (+94), 3600 paredes (+738) y 1003 sprites (+3). Hay 728 sprites grandes (antes
  731).
- **Regresión**, igual que en la ronda 0: el interruptor y la persiana, la salida por la azotea, 6 de 6
  secretos y 50 enemigos (2 muertos y 48 restantes).
- **fps en el PC**:
  - 4 jugadores: 128 en las cuatro vistas (inicio, atrio, food court y B1);
  - 1 jugador: 32 en las 16 vistas, también en las más sencillas.

  Son topes de esta sesión del PC, no la carga (en la ronda 0, el tope era 240). La cifra que cuenta es la de
  la Xbox.
- **Capturas 211-232.** Los pares lado a lado son las 211-215:
  - el inicio antes y después;
  - el inicio frente a tu referencia;
  - la furgoneta frente al coche de Hollywood;
  - el garaje frente al de DN64;
  - el camión frente al de Gun Crazy.
- **Queda para más adelante**:
  - el skyline pintado (SKYLINE) sigue hasta la ronda 5, cuando llegue el cielo;
  - las plantas, la basura y la viga (BEAM) siguen siendo sprites;
  - las texturas a partir de fotos CC0, cuando digas que sí.

## Revisión gráfica, ronda 2: recreativas, golosinas y tiendas, con cielo, niebla, vóxeles y sprites inclinados

### El orden nuevo de las rondas (lo pidió el coordinador al abrir la ronda 2)

- **2, recreativas, golosinas y tiendas**, más el cielo y la niebla, los vóxeles y los sprites inclinados (el
  merge de `newep-mapkit`). Es esta.
- **3, el anillo cercano del exterior**: aparcamiento, aceras, la calle de delante y el garaje. Ahí se
  rehacen también las libreas de los coches (ver «Queda para más adelante»).
- **4, el anillo medio y el lejano, y la azotea**: calles y fachadas con fondo; fuera el skyline pintado
  (22218) y el aire acondicionado de la ROM mal escalado (4176).
- **5, el resto de objetos y el atrio**: los objetos pequeños que quedan, en vóxeles; barandillas de cristal
  con sprites inclinados; la furgoneta blanca rehecha como furgoneta de verdad.
- **6, repaso final**.

### Lo hecho

- **Fotos CC0**: las 7 de Poly Haven (asfalto, suelo de garaje, hormigón, yeso, baldosas, moqueta y
  persiana), leídas con `python -I` desde fuera de su carpeta, convertidas con `src/cc0_tex.py` en las
  texturas 22700-22706. Apuntadas en `LICENSES.txt`. Los archivos originales no entran en el repositorio ni en
  el pk3.
- **Merge de `newep-mapkit`** (4346120ff): cielo, niebla de color, vóxeles y sprites inclinados.
  - **Cielo**: un anochecer nublado sobre Los Ángeles, original (`src/make_sky.py`, tile 22990), con el
    resplandor hacia el oeste. La niebla tiene el color de la bruma del horizonte, así que lo lejano se funde
    con el cielo. Dentro del mall, la niebla queda oscura.
  - **Vóxeles**: 12 modelos originales (`src/make_voxels.py`, tiles 22800-22811), apagados y con ruido, sin
    contornos: carrito (y volcado), silla del food court (y caída), mesa, caja registradora, máquina de chicles,
    columna de cubetas de golosinas, papelera, banco, maceta con agave y taburete. Hay 57 en el mapa; desde
    ningún sitio se ven más de unos 30.
  - **Sprites inclinados** (12), para el aire de abandonado: placas del techo caídas o colgando, cristales
    del tragaluz rotos en el suelo del atrio, tablones apoyados en la persiana de MEGAVOLT, una pancarta y un
    póster caídos, y la valla del corral de carritos tirada en el suelo (antes era una rejilla de pie en el
    inicio).
- **El kit** (`mapkit/recipes.py`, «shop fittings at any angle»): piezas de sectores que se pueden girar a
  cualquier ángulo.
  - `arcade_cab`: la máquina de recreativos de pie (panel inclinado, pantalla inclinada, techo, marquesina,
    puerta de monedas y laterales con dibujo). Pantalla rota, en marcha, con estática o apagada.
  - `arcade_tipped`: una máquina tirada de espaldas.
  - `shelf_run` y `shelf_bays`: estanterías de pared con 0, 1 o 2 baldas, por tramos con pilastras.
  - `bin_gondola` y `toppled_gondola`: góndolas de cubetas, de pie o volcadas.
  - `octagon`: los expositores redondos de ropa.
- **Las tiendas, una por una** (todas con paredes de yeso, piedra o listones y la moqueta o el suelo nuevos):
  - **GAME OVER**: 12 máquinas de sectores en tres filas. Una con su demo en marcha, dos con estática, tres
    rotas y el resto apagadas (textura nueva 22297: el tubo oscuro con el récord quemado y el reflejo de la
    sala). Dos máquinas tiradas por el suelo, la cabina de ZOLTAR, la máquina de la garra con sus cristales y
    sus peluches, la mesa de hockey de aire y el mostrador de premios.
  - **ZAP ZONE**: dos pinballs de sectores con su tablero inclinado y su cabecera.
  - **SUGAR RUSH**: el letrero y el papel pintado rehechos, estanterías con tarros, una góndola de cubetas y
    otra volcada, el mostrador con la caja, tres máquinas de chicles y dos columnas de cubetas en vóxeles, dos
    agujeros en el techo.
  - **SPIN CITY**, **TOY BUNKER**, **VIDEO VAULT**, **AMMO DEPOT**, **BRANDT'S**, **PET PANIC**, **BYTE
    SHACK**, **MEGAVOLT** y **KICKZ**: estanterías de sectores a lo largo de las paredes, con los discos, los
    juguetes, las cintas, las armas, la ropa, las jaulas, los ordenadores, las estanterías vacías o las
    zapatillas en sus baldas. Góndolas en el centro donde caben, expositores de ropa, bancos de pesas y el banco
    para probarse zapatillas. Cajas registradoras en vóxeles en los mostradores.
  - **Food court**: mesas y sillas en vóxeles (tres sillas caídas), taburetes en los mostradores y la palmera
    de la ROM.
  - Fuera y en el atrio: bancos, papeleras, carritos y macetas en vóxeles; los árboles, de la ROM por número.
- **Restos de dibujo animado (4a)**: rehechos sin contornos negros gruesos ni colores planos la valla I'D BUY
  THAT FOR A DOLLAR (22381), los letreros y menús de PIZZA PALACE, TACO TERROR, WOK y CROOK, y el letrero y la
  pared de SUGAR RUSH. Los árboles redondos (22212), la palmera del food court y el agave (PLANT_TALL, 22111)
  ya no se usan: árboles de la ROM y el agave en vóxel.
- **Escala (4b)**: el techo del garaje B1, el coche quemado (texturas rehechas a la escala de los demás) y el
  faldón y la trasera del camión. `validate.py` avisa ahora de la densidad de textura (unidades del mundo por
  píxel guardado; norma de DN64, 16-32; avisa por debajo de 6 y desde 32) y he arreglado lo que listaba. Quedan
  7 avisos, todos de cosas que se rehacen en su ronda (ver abajo). Las imágenes de objetos enteros de la ROM
  (las máquinas de refrescos) no cuentan: se dibujan enteras, como en la ROM.
- **La rejilla del inicio (4c)**: ahora es la valla del corral de carritos, tirada en el suelo (sprite
  inclinado).
- **La furgoneta blanca (4d)**: se rehace en la ronda 5.

### Números

- **Mapa**: 0 errores, 7 avisos. 616 sectores (+148), 4788 paredes (+1188), 1023 sprites (+20).
- **Inventario** (contra la ronda 1): sin estanterías pintadas de suelo a techo (las 13 paredes altas que
  quedan con una textura de tienda son el papel pintado de SUGAR RUSH) y sin sprites de máquinas de
  recreativos (−13). Las sillas, mesas, carritos, bancos, papeleras y el agave planos pasan a vóxeles.
- **Filtros** (las texturas que usa el mapa):

  | grupo | ronda 1 | ronda 2 | objetivo |
  | --- | --- | --- | --- |
  | superficies | 78 de 78 (100 %) | 81 de 81 (100 %) | 80 % |
  | letreros | 128 de 135 (95 %) | 133 de 142 (94 %) | 75 % |
  | sprites | 74 de 92 (80 %) | 68 de 94 (72 %) | 70 % |

  Los sprites bajan porque cuentan las 12 imágenes de los vóxeles, que solo dan el tamaño al juego y no se
  ven nunca (el juego dibuja el modelo). Sin ellas, 65 de 82 (79 %). Las cinco medianas, dentro del objetivo.
- **Regresión**, igual que en la ronda 1: el interruptor y la persiana, la tarjeta azul, el montacargas, la
  salida por la azotea, 6 de 6 secretos y 50 enemigos (1 muerto y 49 restantes), captura 260. La primera
  pasada se paró en tres sitios: un banco de la plaza y dos carritos (el del vestíbulo y el del atrio) estaban
  en el camino. Los vóxeles frenan al jugador como un cuadrado de 128 unidades más su radio, así que los he
  apartado. La segunda pasada, igual que la de la ronda 0.
- **Coches de sectores**: frenan al jugador. Empujando contra el morro de un coche aparcado se queda delante;
  contra el lateral del coche de seguridad, resbala a lo largo sin subirse.
- **fps en el PC**: 60 a 1 jugador en las 9 vistas medidas (los 6 puntos fijos, GAME OVER, SUGAR RUSH y el
  atrio), y 240 en el contador a 4 jugadores (60 pantallas completas por segundo). Es el tope de esta sesión
  del PC, no la carga del mapa. La cifra que cuenta es la de la Xbox.
- **Capturas 233-260.** Los pares son las 233-235:
  - el inicio de la ronda 1 frente al de ahora, con el cielo nuevo;
  - GAME OVER frente a la sala de billar de Gun Crazy;
  - SUGAR RUSH frente a la tienda de Hollywood Holocaust.

### Queda para más adelante

- **Ronda 3**: las libreas de los coches están dibujadas a 4 unidades por píxel (las del coche rojo y del
  descapotable salen en el aviso de densidad); se redibujan a la escala de la ROM con el anillo cercano.
- **Ronda 4**: el skyline pintado (22218) y el aire acondicionado de la azotea (4176).
- **Ronda 5**: la furgoneta blanca (su caja MAIL de la ROM, 4096, sale en el aviso de densidad) y los objetos
  que siguen siendo sprites (la pared de guitarras, las pilas de cajas de zapatos).

## Revisión gráfica, ronda 2b: la luz y fuera los dibujos

El coordinador pidió esta ronda antes de la 3: la luz de la ronda 2 había quedado demasiado oscura y muchas
texturas seguían pareciendo de dibujos animados. Se queda lo que ya funcionaba: el cielo y la niebla, el corral de
carritos en vóxeles, las palmeras de la entrada, las máquinas y las estanterías de sectores, el mobiliario de la
calle, B1 a 4 jugadores y la regresión.

### Las dos reglas nuevas del brief

- **§1.4, la luz.** Cada captura fija de dentro tiene que dar una luminancia media de 32 a 55 (de 0 a 255). La cara
  iluminada de un objeto grande, por encima de 25. Las caras de lado, como mucho 4 a 6 pasos más oscuras, nunca
  negras. La oscuridad sale de charcos de luz y rincones muertos, no de bajar todo por igual. Tabla de tonos:
  atrio y pasillos 8-12; charcos 0-4; tramos muertos 14-18; tiendas abandonadas 8-12 con un charco de 0-4;
  trastiendas 14-20; B1 con sus charcos y su parpadeo. Donde hay enemigos, 14 como mucho o un charco de 2-6.
  Luz fingida por cara: norte 0, este y oeste +4, sur +8, la parte de arriba de los objetos −4. Nada del mundo
  por debajo de 0; el tono negativo, solo para lo que da luz.
- **§1.3, sin dibujos.** Letreros, carteles, productos y pantallas sin personajes, mascotas, caras ni iconos de
  clip-art: letras (llenas, desvaídas, con alguna que falta), imágenes sacadas de fotos CC0, o tiles de la ROM por
  número. En un centro cerrado hace años nada parece nuevo ni encendido, salvo la luz o la pantalla que el nivel
  deja a propósito. Cada ronda, una hoja con todas las texturas 22000-22999 que usa el mapa, por grupo, y un
  agente que no ha visto el trabajo la mira a ojo.

### Lo hecho

- **La luz (`light_pass` en `levels/mall.py`), rehecha.** Antes se quedaba con el tono más oscuro entre el suyo y
  el que ponía el constructor, y por eso las tiendas acababan en 16-22. Ahora, dentro, la pasada decide cada
  tono:
  - Zonas: el atrio y los pasillos 10-11, las tiendas 12, los recreativos 8, las trastiendas 16 (14 donde hay un
    enemigo), el auditorio 16 hasta que se encienden sus luces.
  - Un charco de luz en cada tienda (bajo un agujero del techo o junto al escaparate roto): 2 en el suelo y 4 en
    lo que hay dentro. Rincones muertos al final de los pasillos: 16.
  - Luz fingida por cara: norte 0, este y oeste +4, sur +8. La parte de arriba de los objetos, 4 menos que su
    zona; el suelo bajo el tragaluz, 2 menos; los techos, 4 más.
  - `DARK_TILE_LIFT` sube unos pasos las texturas mucho más oscuras que sus vecinas (la pared del food court,
    los pilares, las caras de las estanterías de golosinas), para que no parezcan un agujero.
  - `ROOM_Z` da su propia zona a las salas de materiales mucho más claros u oscuros (KICKZ y BRANDT'S 14, el
    vestíbulo del cine 8), para que su captura caiga en 32-55.
  - B1, los sectores que parpadean y el hueco sobre una placa del techo que falta conservan su tono.
  - Nada del mundo por debajo de 0. Solo dan luz las lámparas que funcionan, el cristal del tragaluz y, en GAME
    OVER (la única tienda con corriente, la luz que el nivel deja a propósito), su neón y la máquina con la demo;
    y los monitores de seguridad de B1. El neón OPEN del food court, las señales de salida y la pantalla del cine
    se apagan.
- **Fuera los dibujos (§1.3).** El agente de texturas rehízo los letreros, carteles, menús, productos y
  pantallas con letras (llenas, desvaídas, con letras que faltan), sin mascotas, caras ni iconos, y todo con
  años de polvo. Después, un agente que no había visto el trabajo miró la hoja de contacto de las texturas
  22000-22999 que usa el mapa, por grupo, y señaló lo que quedaba (ver «La revisión»).
- **Las tiendas.**
  - GAME OVER: techo de placas con dos que faltan y una colgando, los fluorescentes de la ROM (encendidos solo
    los dos que caen sobre el LIZTROOP y el PIGCOP), paredes pintadas sobre un zócalo y el mural en la pared del
    fondo.
  - SUGAR RUSH: tarros polvorientos y cubetas a granel en las estanterías, la isla con caramelos sueltos y la otra
    volcada en el pasillo de delante, con los caramelos por el suelo hacia la puerta.
  - SPIN CITY: las cubetas de discos con su marco de madera y los discos de canto dentro.
  - TOY BUNKER: osos y cajas tirados por el suelo, huecos en las baldas, y las dos islas de góndola con
    cajas de juguetes rotuladas solo con letras (22429) en vez de la estantería de la ROM.
  - BRANDT'S: maniquíes en parejas cruzadas (se ven desde cualquier lado), uno de cada pareja caído.
  - KICKZ: la vitrina de las POWER LACES es un pedestal con su caja de cristal rota y vacía.
  - MEGAVOLT: la persiana tapada con tableros, uno caído delante y tablas clavadas en el hueco.
  - ZAP ZONE: los pinballs con laterales de laminado negro y la puerta de monedas; uno con el cristal roto.
  - El food court: la palmera con tronco de corteza, una falda de hojas secas y siete hojas caídas hacia abajo.

### La revisión (antes de dar la ronda por cerrada)

Dos agentes nuevos miraron el trabajo sin haberlo visto antes:

- **Las capturas**, frente a las de DN64 y las del mall abandonado. La luz ya está bien: las medias de dentro
  pasan de 17-25 a 36-54. Lo que señaló, y cómo quedó:
  - Las marquesinas de las máquinas tenían franjas negras a los lados. No era la textura: DN64 no dibuja nada
    donde mira dentro del sector de la pantalla por el lado, por encima de la pendiente. Las máquinas tienen
    ahora laterales de 16 unidades hasta arriba (`arcade_cab(cheek=16)`), como las de verdad, y la marquesina
    muestra solo su banda (paneo `xpanning`/`ypanning`, sin los márgenes transparentes ni el texto cortado).
  - La máquina tirada parecía una losa negra: ahora se ven la puerta de monedas, el panel y la pantalla rota.
  - El OCTABRAIN de PET PANIC flotaba delante del letrero visto desde la puerta: lo he movido un poco.
  - La palmera parecía una antena: hojas de largo y caída distintas, de 35 a 60 grados, todas dentro del
    tragaluz; el tronco, 2048 más bajo.
  - Los huecos del techo eran negro puro: ahora el hormigón se lee (tonos 20 y 18).
  - SUGAR RUSH: fuera el garabato blanco de la ROM sobre el mostrador; caramelos sueltos en las baldas que
    estaban vacías; las manchas rojas de envoltorios cambiadas por caramelos.
  - Las dos máquinas con estática se apagan: queda una pantalla en marcha.
  - La hoja trasera del caballete caído, en madera oscura (era lo más claro del suelo del atrio).
- **La hoja de texturas** (§1.3): señaló 20 dibujos y 36 dudosas. El agente de texturas las rehizo todas (ver la
  lista en «Números»).
- **La segunda mirada a la hoja.** Con las texturas ya rehechas, otro agente nuevo miró las 325 casillas: 5
  fallos y 16 dudosas.
  - Rehechas: la jaula sin el loro (vacía, con plumas y cáscaras), la caja de donuts aplastada con uno seco,
    la bandeja con envoltorios y el vaso volcado, y la pantalla del cine en blanco con un desgarrón (antes
    tenía dibujado un fotograma).
  - Desgastadas: el proyector, el sombrero y las gafas, el soporte de pesas, el hockey de aire, las rosas
    (secas), los discos de los pilares de B1 y el mosaico de la fuente.
  - Se quedan como están: el maletín que brilla (el guiño a Pulp Fiction, escondido en B1), el skyline (la
    ronda 3 quita la ciudad pintada), los monitores de B1, el arbusto, ZOLTAR, la jaula del huevo y el fuego.
- **Tres cámaras recolocadas**: GAME OVER desde el noreste (estaba pegada a una máquina), MEGAVOLT (la tapaba
  una planta) y el corral (no salía).

### Números

- **Mapa**: 0 errores y los mismos 7 avisos de densidad de la ronda 2: el skyline (22218), las libreas del
  coche rojo y del descapotable (22500/22501, 22570/22571), la caja MAIL de la furgoneta (4096) y el aire
  acondicionado de la azotea (4176). 706 sectores (+90), 5534 paredes (+746), 1122 sprites (+99).
- **La luz**: luminancia media de las 23 capturas fijas de dentro, con los enemigos, de 0 a 255 (objetivo
  32-55; en la ronda 2, 17-25):

  | sitio | media | sitio | media |
  | --- | --- | --- | --- |
  | atrio (punto 4) | 48,8 | BRANDT'S | 47,1 |
  | food court (punto 5) | 53,6 | PET PANIC | 46,5 |
  | GAME OVER (punto 6) | 46,6 | BYTE SHACK | 43,1 |
  | GAME OVER desde la puerta | 42,8 | KICKZ | 51,9 |
  | GAME OVER desde el noreste | 41,2 | MEGAVOLT, los tableros | 48,9 |
  | SUGAR RUSH desde la puerta | 47,0 | atrio, los cristales | 50,8 |
  | SUGAR RUSH desde el fondo | 49,2 | la garra y el hockey | 40,2 |
  | ZAP ZONE | 41,6 | pasillo norte hacia el oeste | 52,3 |
  | SPIN CITY | 52,8 | la galería hacia el oeste | 51,2 |
  | TOY BUNKER | 46,1 | vestíbulo del cine | 36,0 |
  | VIDEO VAULT | 45,7 | IRON PUMP | 48,9 |
  | AMMO DEPOT | 49,1 | | |

  El food court daba 55,6 y tiene ahora su propia zona (`ROOM_Z`, 12). Captura 265.
- **Inventario** (contra el principio de la 2b): la palmera del food court con 7 hojas y la falda (+13 sprites
  de pared), los maniquíes en parejas cruzadas, los tableros de MEGAVOLT, los cristales de la garra, los
  cristales del tragaluz caídos, el caballete caído con su hoja de madera, y los árboles de la calle y del
  aparcamiento a su tamaño (de 1360×1536 a 784×896).
- **Filtros** (las texturas que usa el mapa; filtros duros más como mucho un blando fallado):

  | grupo | ronda 2 | ronda 2b | objetivo |
  | --- | --- | --- | --- |
  | superficies | 81 de 81 (100 %) | 91 de 91 (100 %) | 80 % |
  | letreros | 133 de 142 (94 %) | 138 de 144 (96 %) | 75 % |
  | sprites | 68 de 94 (72 %) | 74 de 102 (73 %) | 70 % |

  Los que fallan son los de antes: los morros de los coches (6 letreros) y las imágenes de los vóxeles, que
  el juego no dibuja nunca. Las cinco medianas, dentro del objetivo.
- **Las texturas rehechas** por el agente de texturas en esta ronda: los letreros de las tiendas y del poste
  (22040-22049, 22207, 22208), los carteles (22044, 22046, 22313, 22380, 22407, 22422), los menús y precios
  del food court (22302-22304, 22402, 22404, 22590, 22591), los escaparates de las tiendas por dentro
  (22150-22165, oscuros y sin luz), las pantallas (22291, 22297), las cintas y los discos (22361-22364, 22412),
  los de B1 (22445, 22488) y los objetos que señaló la segunda mirada. Nuevas (22): la góndola de juguetes
  (22429), las golosinas (22287, 22288, 22446, 22465), la palmera (22466-22469), los cristales de la garra y
  del tragaluz (22372, 22373, 22456, 22457), los pinballs (22374, 22375), el mural de las recreativas (22371),
  la parte de atrás de las máquinas (22448), fichas y tickets (22449), el frente del estanque de PET PANIC
  (22348), la nota de cerrado (22447), la segunda pared de discos (22458) y el folleto del gimnasio (22459).
- **Regresión**, como en la ronda 2: 6 de 6 secretos y 50 enemigos (1 muerto y 49 restantes), y la ruta
  entera hasta la pantalla de resultados (el interruptor y la persiana, la tarjeta azul, el montacargas y la
  salida por la azotea). Captura 293. Dos tramos de prueba de la ruta se paran antes que en la ronda 2: un
  PIGCOP y un LIZTROOP se cruzan en el camino (al cambiar el mapa, los enemigos se mueven distinto). Sin
  monstruos, los dos llegan igual que antes.
- **fps en el PC**: de 30 a 31,5 a 1 jugador en las 9 vistas medidas y 32,5 a 4 jugadores. Es el tope de esta
  sesión del PC (el modo de pruebas en segundo plano), el mismo en todas las vistas, no la carga del mapa. La
  cifra que cuenta es la de la Xbox, que mide el coordinador.
- **Capturas 261-293.** Los pares son las 261-263:
  - GAME OVER frente a la sala de recreativas de Hollywood Holocaust;
  - SUGAR RUSH frente a la tienda de Hollywood Holocaust;
  - el inicio de la ronda 2 frente al de ahora.

  La 264 es el inicio, la 265 la tabla de luminancia, de la 266 a la 272 las hojas de texturas por grupo, de la
  273 a la 292 las tiendas, el food court, el atrio y fuera, y la 293 la pantalla de resultados.

### Queda para más adelante

- **Ronda 3** (la siguiente): fuera la ciudad pintada y un final de verdad para la calle (paso elevado o
  barricada y edificios de sectores), la marquesina de la entrada sobre columnas, el muro de contención con
  musgo, las carrocerías de chapa pintada con suciedad y óxido y los pasos de rueda, y las aceras, los
  laterales, los charcos de luz de fuera y el cristal negro.
- **Ronda 5**: EXT-2, EXT-5, INT-65 a INT-68 e INT-70 (como dijo el coordinador).
- **Menor**: el cristal del mostrador de AMMO DEPOT.

## Revisión gráfica, ronda 3: el anillo cercano del exterior

La ronda que pidió el coordinador después de la 2b: fuera la ciudad pintada, una calle con final de verdad y
edificios de sectores alrededor, la marquesina de la entrada, el muro del jardín, las carrocerías y los
detalles de fuera (EXT-1, 4, 6, 8 y 13 a 16 de la revisión de la ronda 2). Lo que queda para la 5 (la
furgoneta, los coches destrozados, EXT-2, EXT-5) no se toca. Con ella van las 21 entradas de la revisión de la
2b que el coordinador marcó para ahora: el bloqueante de las columnas negras y los arreglos de dentro.

### Lo hecho

- **La calle tiene final (EXT-1).** El muro con la foto de la ciudad ya no existe. Al oeste, la calle sigue
  pasado el aparcamiento hasta una barricada: barreras de hormigón, una valla de tela metálica con NO
  ADMITTANCE, caballetes, conos y un tablero ROAD CLOSED. Detrás se ven un cruce y otra fila de edificios. Al
  este acaba en un aparcamiento de varias plantas (las plazas del frente con su P); la calle se mete por
  debajo en un túnel oscuro, con otra barrera dentro.
- **Los edificios, de sectores** (`city()` en `levels/mall.py`).
  - Enfrente, de oeste a este:
    - unos apartamentos;
    - un callejón con su contenedor;
    - una fila de tiendas: una casa de empeños, una licorería y una con FOR LEASE en la persiana; en su tejado,
      la valla THE WORLD IS YOURS;
    - un bloque de oficinas;
    - un solar con la valla I'D BUY THAT FOR A DOLLAR, escombros y neumáticos;
    - una lavandería con las rejas bajadas;
    - una torre.
  - Cada edificio es un bloque abierto con tejado de verdad y su propio cielo, con pilares delante de la
    fachada y antenas en los tejados.
  - Lo que nadie ve por detrás (el aparcamiento, las traseras) son sectores cerrados.
  - Las fachadas son tiles de la ROM por número. Los letreros son nuevos y llevan solo letras.
- **La marquesina (EXT-6)**: cuatro columnas en vez de dos. A los lados, dos aletas de hormigón que suben por
  encima del tejado; la hiedra baja entre las aletas y las esquinas de la plaza.
- **El muro del jardín (EXT-8)**: hormigón gris con hiedra colgando, en lugar del seto de musgo luminoso. El
  hueco del callejón secreto sigue donde estaba.
- **Los coches (EXT-4).**
  - El agente de texturas repintó todas las libreas como chapa pintada: suciedad abajo, óxido en los bajos y
    los pasos de rueda hundidos en la pintura.
  - Dos libreas nuevas (oliva y crema).
  - Una rueda redonda nueva (22604) en lugar de la de la ROM.
  - La pickup lleva la caja de chapa.
- **Lo menor.**
  - Las aceras, con las losas de la ROM (EXT-13).
  - Pilastras y dos bajantes en la pared del anexo (EXT-14).
  - Dos farolas de la ciudad que funcionan, cada una con su charco de luz en la acera de enfrente, y sombra
    bajo las palmeras del jardín (EXT-15).
  - La pared del mall en el jardín es ahora fachada, con escaparates y tableros (EXT-16).

### Lo de la revisión de la 2b (las 21 entradas «ahora, con la ronda 3»)

El coordinador pidió meter en esta entrega las entradas de la revisión de la 2b marcadas «now, with round 3».
Nada de esto cambia el juego: la ruta, los 6 secretos, los 50 enemigos, los objetos y las salidas son los mismos.

- **El bloqueante: las caras negras de las columnas (SHP-101), y la corteza de abedul (SHP-105).**
  - Las columnas eran el tile 4320 de la ROM, una columna redonda y agrietada dibujada sobre negro. En una
    columna cuadrada de 128 de ancho, los lados negros del dibujo llenaban caras enteras.
  - Ahora son el 4322: yeso gris liso con una banda más oscura abajo. Van ancladas al suelo (`W_ALIGNBOTTOM`)
    para que esa banda quede siempre abajo, como la mugre del pie.
  - Es el mismo cambio en las columnas del atrio, las de los pasillos y las de la marquesina.
- **Las pantallas de las recreativas (GAM-85).** La imagen de la pantalla está desplazada medio tile: el tubo
  enseña el centro del dibujo, no sus cuatro esquinas con la cruz del marco.
- **Los muebles (GAM-86).**
  - Los laterales son el 873 de la ROM, el arte negro con su franja. Van alineados abajo, así que la franja
    queda a la altura de la del frente.
  - Los cantos y la tapa de los mandos llevan un laminado casi negro nuevo (22642) en lugar del gris moteado.
  - `arcade_cab` (en `mapkit/recipes.py`) acepta ahora `side_cstat`, `edge_pic` y `panel_pic`.
- **Las cubetas de SUGAR RUSH (GAM-87).**
  - El caramelo suelto está repintado (22288): golosinas pequeñas, apagadas y con polvo, no grava.
  - Una tanda de cubetas de cada lado está vacía (22640, nueva: la bandeja oscura con migas y un envoltorio).
  - Hay cuatro puñados de caramelos derramados en el suelo, al pie de las cubetas llenas.
- **La palmera (SHP-102).** Las hojas largas inclinadas parecían los vientos de una tienda de campaña: quitadas.
  La copa es ahora compacta, tres sprites cruzados de dos caras con una copa muerta nueva (22641), las hojas
  de un tercio del tronco. Queda una hoja caída en el suelo.
- **La luz de las tiendas (SHP-103, con GAM-98 y LIT-114).**
  - Cada tienda tiene una sola luz que funciona: un fluorescente encendido de la ROM (1206), en el centro de
    su charco de luz. `light_spot` busca ahora un charco con un hueco libre de 512 × 256 en el centro
    (`core`). Si no cabe, el fluorescente va en el sitio libre más cercano al charco.
  - Los demás están muertos: fluorescentes apagados, tubos rotos (704) y huecos de verdad en el falso techo.
    Un hueco es un sector con el techo 2048 más alto y hormigón oscuro dentro.
  - Cada pieza va en el sitio libre más cercano a donde se pide, sin pisar columnas ni muebles (`SHOP_CEILINGS`,
    `ceiling_piece` y `clear_spot` en `levels/mall.py`).
  - El techo de un charco es el de su sala: la luz cae en el suelo y el techo queda unos 4 tonos más oscuro.
  - Tres tiendas cambian de techo o de suelo:
    - VIDEO VAULT tiene de techo la losa desnuda;
    - AMMO DEPOT, el suelo de hormigón;
    - KICKZ, moqueta.
- **El suelo de las tiendas (SHP-104).** Las tiendas parecían cerradas por la noche, no abandonadas.
  - Ahora hay diez escombros de la ROM en cada una (papeles, latas, cartones), repartidos siempre igual
    (`scatter`).
  - Además, cada una tiene algo suyo:
    - SPIN CITY: una pared de discos saqueada (22645) y fundas por el suelo (22646);
    - VIDEO VAULT: la pared de cintas a medio vaciar (22644) y cintas sueltas (22647);
    - AMMO DEPOT: la pared de armas casi vacía (22643);
    - BRANDT'S: montones de ropa junto al perchero caído (22648);
    - KICKZ: zapatillas sueltas y una caja abierta (22649).
- **El maletín (TEX-122)**: liso, cerrado y con polvo, sin rayos de luz.
- **La máquina de palomitas (TEX-123).** Está sin contorno, vacía y con un cristal roto. Ahora es un sprite plano
  contra la pared del fondo, no uno que gira.
- **Lo menor.**
  - PET PANIC (GAM-92): su pared clara, oscurecida (un `DARK_TILE_LIFT` negativo, -8), y su charco de luz,
    apartado de ella.
  - La jaula (GAM-94, TEX-135): el cartel se lee EXOTIC PET. La jaula está vacía, con la puerta abierta y paja.
  - Stay Puffy (TEX-130): fuera el trozo marrón que flotaba sobre la bolsa.
  - El horno y la plancha (TEX-131), que están fríos: fuera sus dos sonidos de fuego.
  - LIT-121: ninguna captura lleva el mensaje CHEEET. Las vistas se toman sin el truco.
- **Lo de fuera (LIT-116, 117 y 120, TEX-124 y 136).**
  - El cartel RETURN CARTS HERE va bajo, en su poste corto: el poste del mall se lee entero por encima.
  - Detrás del poste ya no hay un bloque negro: desde el inicio se ven las palmeras y la fachada, y la pared
    del mall que da al jardín tiene los escaparates al anochecer de esta ronda (EXT-16).
  - La pickup tiene la caja de chapa.
  - El arbusto de dibujo es ahora el agave seco del atrio (un vóxel).
  - La lámpara del letrero no tiene contorno.
  - El depósito de agua del tejado (un sprite plano de un tanque) está quitado; la ronda de la azotea puede
    construir uno de sectores.
  - LIT-111 (la ciudad pintada y el muro de musgo) es el trabajo de fuera de esta ronda.
- **Las medidas (LIT-112, 113 y 119)**: en «Números».

### Una regla para este mapa y los siguientes: los voladores y su techo

(Corregida en la ronda 4: la causa que se dio aquí en la ronda 3, los sectores apilados, era falsa.)

La partida que mata a los 50 enemigos (LIT-119) encontró un fallo de verdad, no solo de la prueba.

- **Lo que pasó.** El octabrain de la azotea se despierta, persigue al jugador, que está mucho más abajo, y se
  hunde 4608 unidades por el suelo de la azotea. Queda metido en el macizo de debajo, donde no le llega ningún
  disparo. Con eso nadie puede llegar a 50 de 50.
- **Por qué.** El código de Duke para los voladores (`VM_Move`, en `gameexec.cpp`) no deja que un enemigo que
  sube se acerque al techo de su sector: lo pone como mínimo 16896 por debajo (66 << 8; al dron, 12800). Si
  del suelo al techo hay menos que eso, lo coloca por debajo del suelo. El cielo de la azotea estaba solo
  12288 por encima del suelo (-59392), así que el octabrain quedaba en -59392 + 16896 = -42496, 4608 por
  debajo. Que eso coincida con el techo del auditorio más 2560 fue casualidad, y en la ronda 3 llevó a culpar
  a los sectores apilados.
- **La regla.** Todo sitio al que llegue un enemigo que vuela deja al menos 18432 entre el suelo y el techo
  (el cielo también cuenta como techo).
- **El arreglo (ronda 4, solo en el mapa).**
  - El cielo de la azotea está ahora 40960 por encima del suelo.
  - La caseta del montacargas es un bloque con su propio techo, con 18432 de hueco abierto encima.
  - En el juego, el octabrain se mueve ahora justo por encima del suelo de la azotea.
  - El octabrain de PET PANIC nacía junto al borde de la pecera, donde solo quedaban 13824 hasta el techo:
    nace ahora 1200 más allá, en la misma tienda.
  - Quedan tapas bajas de muebles (estanterías, góndolas) por encima de las que un volador podría subir; ninguna
    está donde vive o patrulla uno.

### La revisión (antes de dar la ronda por cerrada)

Dos agentes nuevos miraron el trabajo sin haberlo visto antes.

**Las 16 capturas de fuera**, frente a las de DN64 y las del mall abandonado. Lo que señaló, y cómo quedó:

- **El cristal seguía negro (EXT-16).** Los escaparates usaban el cristal oscuro de la ROM (734), que en el
  juego sale casi negro. Ahora son dos texturas nuevas (22638 y 22639) de escaparate al anochecer:
  - el cielo violáceo reflejado arriba, sobre la silueta de los edificios de enfrente;
  - dos reflejos en diagonal y la tienda vacía apenas visible detrás;
  - polvo abajo y el marco de aluminio oscuro;
  - en la 22639, una pedrada con su estrella.
  
  Los pisos de arriba de la lavandería (la fachada 794 de la ROM) siguen con las ventanas negras: DN64 hace lo
  mismo en sus fachadas de calle (la referencia 30 de Freeway). Se quedan.
- **Los pasos de rueda parecían agujeros.** Las ruedas estaban a 1 unidad del lateral del coche y, desde
  algunas distancias, el lateral les ganaba en profundidad: se veía el hueco pintado vacío. Ahora están a 8
  (`car3d` y `food_truck` en `mapkit/recipes.py`) y se ven todas.
- **Los charcos de luz no se veían.** El paso de luz de fuera subía el charco a 6, con la acera a 10. Ahora el
  sector `lamp_pool` guarda su tono (0). La captura de la farola se ha encuadrado de nuevo para que se vea.
- **La hiedra brillaba.** Fuera, los sprites toman el tono del sector, 10. Ahora la hiedra lleva su propio
  tono (18, con `S_NOSHADE`). Lo mismo para lo que parecía nuevo:
  - las persianas, las rejas y el cartel FOR LEASE, a 16;
  - la fachada de la lavandería, de 8 a 14, y sus pilares, de 8 a 12.
- **La escalera de incendios del callejón flotaba** (dos placas en el aire). Quitada.
- **La parte de abajo del camión** era el techo de coche de la ROM, un rombo naranja: ahora es chapa roja,
  como el camión.
- **Tres fuegos en las huellas del DeLorean** parecían una hoguera: queda uno.
- **Las pilastras del anexo cruzaban el letrero STARLIGHT 6.** El letrero está ahora delante de ellas,
  montado encima.
- **Para más adelante**:
  - el aparcamiento de varias plantas plano y el túnel poco hondo (ronda 4, el anillo medio);
  - los coches quemado y naranja, y el logotipo de la furgoneta (ronda 5);
  - el cartel ALIEN se queda.

**La hoja de texturas** (§1.3). Otro agente miró, sin haberlas visto antes, las texturas nuevas de la ronda
y las hojas de todas las que usa el mapa. Encontró 7 problemas en las nuevas y 3 en las de antes:

- **Parecían recién puestos** los carteles LIQUOR (además, la Q rota se leía «LI^UOR»), FOR LEASE y ROAD
  CLOSED. Ahora están descoloridos, con grietas, desgarrones y mugre.
- **Parecían dibujos**:
  - la pedrada del escaparate (22639), una telaraña perfecta alrededor de un punto negro. Ahora la grieta
    sigue caminos de verdad y falta un trozo de cristal;
  - los coches del aparcamiento de varias plantas (22630 y 22631), siluetas con contorno. Ahora son bultos
    oscuros en la sombra;
  - la rueda (22604), un aro negro con puntos. Ahora tiene el dibujo gastado, grietas, óxido y las tuercas
    desiguales.
- **Los coches parecían de juguete**:
  - los laterales, con la pintura lisa y saturada y la moldura entera. Ahora la pintura está apagada, con
    churretes bajo las ventanillas, óxido en los pasos de rueda y en los bajos, y un trozo de moldura que
    falta, con el siguiente colgando;
  - los techos, de plástico pastel. Ahora tienen polvo, óxido, cagadas de pájaro y hojas.

  Es en todas las libreas, y los morros y las colas se han vuelto a sacar con la misma pintura.
- **De antes**:
  - el carrito dibujado en la punta de la flecha del cartel RETURN CARTS: quitado;
  - los rayos del maletín: ahora es un maletín cerrado y con polvo;
  - el fluorescente encendido (22013) se queda. Es la luz que funciona de B1, el aparcamiento y los
    pasillos, y el brief permite las luces que funcionan.
- **Dos dudosos se quedan como están**: la figura con capucha dentro de ZOLTAR y dos de las ocho pantallas
  de seguridad de B1, que parecen encendidas.

Los arreglos no los ha vuelto a mirar un agente nuevo. Están en las hojas 323-331 y en la 332.

### Números

- **Mapa**: 0 errores y 6 avisos de densidad:
  - las libreas del coche rojo y del descapotable en una cara cada una (22500/22501, 22570/22571), que siguen
    a 256 × 64;
  - la caja MAIL de la furgoneta (4096, ronda 5);
  - el aire acondicionado de la azotea (4176, ronda 4).

  El aviso del skyline (22218) ya no sale: la ciudad pintada no está. 791 sectores, 6157 paredes y 1340
  sprites: +85, +623 y +218 sobre la 2b. La pasada de fuera puso 70 sectores y 109 sprites; lo de la revisión
  de la 2b, el resto (los huecos del falso techo, las cubetas, los escombros y las cosas de cada tienda).
- **La luz de fuera**: luminancia media de las 16 capturas de fuera (sin enemigos), de 0 a 255. El inicio da
  57,1 (en la ronda 2, 54,9).

  | vista | media | vista | media |
  | --- | --- | --- | --- |
  | inicio | 57,1 | marquesina | 67,5 |
  | aparcamiento (punto 1) | 54,4 | anexo, pilastras | 77,3 |
  | calle desde el este (punto 2) | 46,9 | muro del jardín | 56,9 |
  | calle hacia el oeste | 50,3 | coche oliva | 54,0 |
  | barricada | 49,5 | coche crema | 55,6 |
  | calle hacia el este (túnel) | 37,8 | farola y su charco | 58,6 |
  | acera de enfrente | 56,9 | fachada del jardín | 62,6 |
  | lavandería | 57,5 | tiendas de enfrente | 65,3 |

  Son las capturas que se entregan (333-348), sacadas del mapa final.
- **La luz de dentro** (LIT-113): esta vez se mide sobre los mismos archivos que se entregan, los de la
  derecha de los pares y las vistas sueltas. Luminancia media, de 0 a 255 (objetivo 32-55):

  | sitio | media | sitio | media |
  | --- | --- | --- | --- |
  | GAME OVER desde la puerta | 41,3 | VIDEO VAULT | 37,8 |
  | GAME OVER desde el noreste | 35,4 | AMMO DEPOT | 42,5 |
  | SUGAR RUSH desde la puerta | 44,6 | BRANDT'S | 40,9 |
  | SUGAR RUSH desde el fondo | 46,5 | KICKZ | 41,2 |
  | ZAP ZONE | 41,5 | la palmera del food court | 52,0 |
  | BYTE SHACK | 42,7 | atrio, los cristales | 52,8 |
  | PET PANIC | 40,3 | atrio, el caballete | 49,7 |
  | MEGAVOLT | 53,7 | IRON PUMP | 43,5 |
  | SPIN CITY | 46,7 | la garra y el hockey | 38,0 |
  | TOY BUNKER | 43,6 | la pantalla de cerca | 46,0 |
  | | | el cine, las palomitas | 28,6 |

  - **El cine se queda por debajo (28,6).** La vista nueva va pegada al mostrador oscuro, con el artesonado
    burdeos encima. La luz del vestíbulo es la de la 2b: desde su cámara de entonces mide 35,3 (en la 2b,
    36,0).
  - **Muestras de caras iluminadas y laterales** (captura 322):
    - en el atrio, la columna de cerca da 66,4, la de lejos 70,9 y el suelo 72,7: ya no hay caras negras;
    - en GAME OVER, el panel de mandos da 20,2, un lateral 27,2 y la pantalla 117,4; desde el noreste, los
      laterales dan 20,3 y el suelo 40,5. Los muebles son negros a propósito;
    - en TOY BUNKER, el frente de una góndola da 57,3, su lateral 39,7, el suelo 40,3 y el techo 49,5.
  - **El techo de TOY BUNKER mide más que el suelo.** El falso techo es gris claro y la moqueta, marrón
    oscura. En tono, el techo va unos 4 más oscuro que el suelo, como pide LIT-114, pero el material manda.
  - **Los cuadros de 32 × 32 más oscuros** de cada captura son superficies negras a propósito (el marco de una
    pantalla, el lateral de un mueble) o sombras. Ninguno es una cara que debería verse.
  - Las cuatro vistas de fuera de los pares dan 64,2 (el jardín y el poste), 56,4 (la acera de enfrente),
    55,0 (el corral) y 59,3 (el parterre de agaves).
- **Inventario** (contra el final de la 2b):
  - la ciudad: la barricada, las vallas con sus postes, los letreros, los escaparates, las persianas y las
    rejas, y las antenas;
  - la hiedra del muro;
  - las ruedas: las 64 de los coches (3952, de la ROM) cambiadas por la nueva (22604); el camión conserva las
    suyas;
  - dos fuegos menos;
  - la palmera: las 7 hojas largas, cambiadas por 3 copas cruzadas (22641);
  - el arbusto de dibujo, cambiado por el agave de vóxel (17 en total);
  - la máquina de palomitas, de sprite que gira a sprite de pared;
  - el depósito de agua del tejado, quitado;
  - el poste del cartel de los carritos, de 640 a 384 de alto;
  - en las tiendas: los fluorescentes muertos, los tubos rotos y los huecos del falso techo, los escombros,
    las paredes saqueadas y lo que hay por el suelo (fundas, cintas, ropa y zapatillas).
- **Filtros** (las texturas que usa el mapa; filtros duros más como mucho un blando fallado):

  | grupo | ronda 2b | ronda 3 | objetivo |
  | --- | --- | --- | --- |
  | superficies | 91 de 91 (100 %) | 97 de 100 (97 %; duros, 100 de 100) | 80 % |
  | letreros | 138 de 144 (96 %) | 161 de 161 (100 %) | 75 % |
  | sprites | 74 de 102 (73 %) | 78 de 105 (74 %) | 70 % |

  Las tres superficies que fallan un blando de más son el laminado de las recreativas (22642, casi negro y
  liso a propósito) y los techos de dos libreas (22506 y 22616). Los sprites que fallan son los de antes: las
  imágenes de los vóxeles, que el juego no dibuja nunca, y algunos cristales, pintadas y huellas. Las cinco medianas,
  dentro del objetivo.
- **Regresión** (LIT-119). Las tres partidas se jugaron con el mapa de justo antes del último retoque, la
  máquina de palomitas y el letrero del cine, que son decorado:
  - **Una partida que mata a los 50 enemigos**: 50 muertos y 0 restantes, y luego la ruta hasta la pantalla
    de resultados.
    - El juego solo admite 64 órdenes por la línea de comandos. Por eso cada pasada es un archivo de órdenes
      (`exec`): salta junto a cada enemigo y dispara cohetes, todo en un fotograma.
    - Entre pasada y pasada, un script lee del log los enemigos que quedan vivos y escribe la pasada siguiente
      donde están ahora.
    - Al final, un enemigo por turno: el salto en un segundo y los cohetes en el siguiente. En un solo
      fotograma, el cohete no siempre apunta al enemigo al que se acaba de saltar.
    - Los de la azotea van los últimos, y su octabrain el último de todos (arriba, «los voladores y su
      techo»).
  - **Los 6 secretos**: 6 de 6, con 3 muertos y 47 restantes.
  - **La ruta normal entera** hasta la pantalla de resultados, con 5 muertos y 45 restantes: el interruptor y
    la persiana, la tarjeta azul, el montacargas y la salida por la azotea.

  Captura 354: las tres pantallas de resultados.
- **fps en el PC** (LIT-112): ya no sale el tope de 32 de la 2b.
  - A 1 jugador, 58 en dos de las 9 vistas y 60 en las otras siete.
  - A 4 jugadores, el contador da unos 238 (237,8 y 239,3), porque cuenta cada vista: son 60,4 pantallas
    completas por segundo. Con un enemigo a la vista, 236,2.

  Con más geometría que en la 2b da 58-60, así que el 32 de entonces era el tope de aquella sesión del PC, no
  el mapa. Tabla en la 353 y la pantalla partida en la 352. La cifra que cuenta sigue siendo la de la Xbox.
- **Capturas 294-354.**
  - Pares de fuera, 294-299:
    - el inicio de la 2b frente al de ahora;
    - la calle de la ronda 2 (la ciudad pintada) frente a la de ahora;
    - la barricada frente al final de calle de Hollywood Holocaust;
    - la marquesina frente a la de Duke Burger;
    - el coche crema frente al coche de Hollywood Holocaust;
    - el final este frente al paso inferior de Gun Crazy.
  - Pares de la revisión de la 2b, 300-320: la captura de la 2b junto a la de ahora, desde la misma cámara.
    - 300-302: las columnas (SHP-101 y 105): el atrio, el atrio desde el caballete y MEGAVOLT;
    - 303-304: las recreativas (GAM-85 y 86);
    - 305-306: SUGAR RUSH (GAM-87);
    - 307: la palmera (SHP-102);
    - 308-316: las tiendas (SHP-103 y 104): SPIN CITY, TOY BUNKER, VIDEO VAULT, AMMO DEPOT, BRANDT'S, KICKZ,
      PET PANIC (con GAM-92 y 94), BYTE SHACK e IRON PUMP;
    - 317: la garra y el hockey;
    - 318-320: fuera: el cartel de los carritos y el poste, la acera de enfrente y el corral.
  - 321: la tabla de luminancia; 322: las muestras de caras iluminadas y laterales.
  - 323-331: las hojas de texturas; 332: las texturas nuevas.
  - 333-348: las 16 vistas de fuera.
  - 349-351: la pantalla de cerca, las palomitas del cine y el parterre de agaves.
  - 352: la pantalla partida a 4 jugadores, con enemigos; 353: la tabla de fps; 354: los resultados.

### Queda para más adelante

- **Ronda 4**:
  - el anillo medio y el lejano: el aparcamiento de varias plantas con más relieve, el túnel más hondo, el
    horizonte;
  - la azotea y su aire acondicionado (4176);
  - el octabrain de la azotea que se hunde (la regla de arriba: sectores apilados);
  - el depósito de agua, si se hace de sectores.
- **Ronda 5**:
  - EXT-2, EXT-5 (los coches quemado y naranja), INT-65 a INT-68 e INT-70;
  - la furgoneta y su caja MAIL (4096);
  - los dos dudosos de la hoja de texturas: la figura de ZOLTAR y las dos pantallas encendidas de B1.

## Revisión gráfica, ronda 4: el anillo medio y el lejano, la azotea, y lo que faltaba del anillo cercano

La ronda que pidió el coordinador después de la 3: el anillo medio y el lejano alrededor de la zona de juego,
la azotea (E9) y el túnel más hondo (EXT-147). Con ella va el anillo cercano que no se hizo en la ronda 3, en
la versión pequeña que el coordinador dejó escrita en el brief (§5.2, EXT-146): coches destrozados y un
autobús en la calle (E3), la lavandería abierta con una escalera a su tejado (E7, sin secreto), el callejón
abierto a una calle de servicio que acaba en un muelle de carga (E8 y E5). El aparcamiento de varias plantas
hace de gasolinera (E6) y la autopista caída no se hace (E4). Y las entradas de la revisión de la ronda 3
marcadas «now, with round 4». Nada de esto cambia el juego: la ruta, los 6 secretos, los 50 enemigos, los
objetos y las salidas son los mismos.

### Lo hecho

- **Los coches destrozados y el autobús (E3)** (`wrecks()` en `levels/mall.py`).
  - Un autobús urbano quemado, cruzado en la calle transversal detrás de la barricada del oeste. Cierra la
    vista del final de la calle, y la calle sigue por detrás. Visto a través de la valla, es una banda oscura.
  - Tres coches boca abajo en los carriles, fuera de la línea de la cámara de la calle (y 18944).
  - Son bloques de un sector, con el techo de verdad: el tejado de la lavandería los ve desde arriba.
  - Las texturas son nuevas: el lateral, los extremos y el techo del autobús (22656-22658), el lateral del coche
    volcado (22659) y sus bajos (22660). Los extremos de los coches son las mitades de la librea quemada,
    giradas 180 grados (volteadas en los dos sentidos).
- **La lavandería, abierta (E7)** (`laundromat()`).
  - Se entra por la puerta de delante, bajo una columna con el letrero COIN LAUNDRY.
  - Dentro:
    - las lavadoras de monedas a lo largo de la pared oeste (22661, nueva) y una isla espalda con espalda;
    - las secadoras apiladas en la pared este;
    - un mostrador para doblar la ropa;
    - un cuarto de atrás con la caldera;
    - el suelo de baldosas de la lavandería (22662, nueva).
  - Una escalera de incendios de hormigón sube por su lado oeste desde el solar: dos tramos y un rellano. Llega
    al tejado (z -34560; el límite del brief era -34816). (Corregido en el arreglo de NEAR-176: esa escalera no
    se podía subir, y ahora es un solo tramo a lo largo del fondo del solar; abajo, «Arreglo de NEAR-176».)
  - Desde el tejado se ve la calle hacia el mall, y hacia el sur el anillo lejano.
  - Sin secreto, como pidió el coordinador. Las rejas siguen en los dos escaparates; la puerta queda libre.
  - El dintel de la puerta es hormigón fino liso. Con el yeso de la fachada, la banda de mugre del pie del
    tile caía encima de la puerta como musgo (EXT-148 otra vez).
- **El callejón, la calle de servicio y el muelle de carga (E8 y E5)** (`service_road()`).
  - La valla del callejón está tirada en el suelo, de lado a lado de la boca. El callejón sale a una calle de
    servicio detrás de la fila de tiendas y de las oficinas.
  - En su lado sur está la trasera de un supermercado muerto:
    - un muelle elevado a lo largo de la pared, con cuatro persianas enrollables (una de otra marca);
    - topes de goma en la cara del muelle, como sprites de pared (22652, el suelo de goma, nuevo);
    - un contenedor y cajas.
  - La calle acaba en el bloque de detrás del aparcamiento.
- **El aparcamiento de varias plantas hace de gasolinera (E6)**, como decidió el coordinador. **La autopista
  caída (E4) no se hace**: el presupuesto de fps no la deja (abajo, «Lo que costaba»).
- **El túnel más hondo (EXT-147)** (`tunnel()`).
  - La calle entra 9216 en el túnel, bajo el aparcamiento de varias plantas.
  - Tiene columnas cuadradas por el centro, y las paredes en nichos de 256 de hondo entre pilastras.
  - Al fondo hay una valla de tela metálica y una barricada de barreras de hormigón. La ilumina una lámpara de
    obra sobre un poste: un charco de luz de sombra 2 y su lente encendida. Al lado hay un bidón.
  - Pasada la barricada, la calle sigue a oscuras (sombra 28). Ya no acaba en una pared negra.
- **El anillo medio y el lejano** (`ring()`).
  - Dos sectores vacíos rodean la zona de juego. No son cerrados: tienen el suelo abierto y un cielo de
    paralaje bajo, así que el renderizador sigue mirando dentro.
    - En la planta 0, una U alrededor del exterior: al oeste de los bloques del cruce, al sur de la línea de
      atrás de la fila de enfrente y al este del aparcamiento de varias plantas.
    - En la planta 3, la azotea del cine por sus bordes norte y este.
  - **El anillo medio** son masas cerradas con fachadas de la ROM a su escala de verdad. Todas son más altas que
    cualquier ojo que las vea:
    - en la planta 0, 49152 o más (el ojo más alto es el de la escalera de la lavandería, a -44616);
    - en la planta 3, 65536 o más (el ojo de la azotea está a -56904).
  - **El anillo lejano** son torres cerradas en dos filas al tresbolillo, cerca del borde de fuera de los
    vacíos, de 65536 a 480000 de alto. La niebla las convierte en el horizonte.
  - Hay una luz roja de aviación (22663, nueva; sombra -1, sin niebla) en lo alto de las más altas: siete en
    total.
  - Las esquinas de los vacíos van cortadas para que se cumpla la guarda de distancia; `ring_guard()` lo
    comprueba.
  - Cada fila de la calle llega ahora a la línea de atrás (`BACK_S`), donde empieza el vacío.
- **La azotea (E9)**.
  - El borde norte de la azotea baja está 384 más afuera, pasada la pared norte del mall. Su borde este da al
    vacío de la planta 3, donde están el anillo medio y el lejano. Los bordes oeste y sur siguen siendo la
    pantalla de rejillas.
  - La caseta del montacargas es ahora un bloque elevado de 18432 de alto, con el botón de salida en su cara
    sur. El hueco del montacargas está abierto al cielo, a la altura de la caseta.
  - El cielo de la azotea está ahora a 40960 sobre el suelo. Es el arreglo del octabrain que se hundía (abajo,
    «los voladores y su techo», corregida en esta ronda).
- **El cielo.** El brief (§1.5) pedía comparar en esta ronda las paletas A, B y C del degradado. Ya no hace
  falta: desde la ronda 2 el cielo es la foto del anochecer (`sky_picture`), y el degradado C solo se ve si se
  apaga (`dn64look sky 0`). Se queda C.
- **Una regla nueva: el cielo, nunca por debajo del ojo.** Un techo de paralaje (cielo) más bajo que el ojo del
  que mira se dibuja como cielo encima de ese sector y de todo lo que hay detrás.
  - Desde el tejado de la lavandería (ojo a -44360), cada bloque con su cielo a 1024 sobre su tejado tapaba con
    cielo plano todo lo de detrás.
  - Ahora `bldg()` da a cada bloque el cielo en `min(-h - 1024, SKYZ)`. El supermercado y el patio de detrás de
    la lavandería llevan `SKYZ`.
  - Regla para los mapas siguientes: un bloque que se vea desde un sitio alto lleva su cielo a la altura del ojo
    más alto que lo vea, o por encima.

### Lo de la revisión de la ronda 3 (las entradas «ahora, con la ronda 4»)

- **EXT-145: la sombra por cara, fuera.**
  - Fuera, el pase de luz hacía `max(sombra de la pared, 0, facing)`. Los edificios van a sombra 6-14 y
    `facing()` da 0-8, así que siempre ganaba la sombra de la pared y todas las caras quedaban iguales.
  - Ahora suma: `min(30, max(0, sombra + facing - 4))`. Cada cara se aclara o se oscurece hasta 4 pasos según
    hacia dónde mira. Vale para todas las paredes de fuera: fachadas, bordillos y carrocerías.
  - En la calle hacia el oeste (captura 378), el bloque de la derecha da 58 en su cara este y 53 en la de la
    calle; en la ronda 3, 60 y 60. El de la izquierda es ahora de ladrillo (EXT-152): 60 y 73.
- **FIX-137: los caramelos de SUGAR RUSH.**
  - La textura de las cubetas (22288) está redibujada texel a texel: piezas de 3-4 texels con su brillo y su
    sombra, huecos oscuros entre ellas y algún caramelo con envoltorio. Los colores son rosa apagado, ámbar y
    marrón, sin el verde grisáceo.
  - Las tapas de las cubetas llevan `SMOOSH`: 8 unidades por texel, la mitad que antes.
  - La tanda que se ve desde la puerta es una de las vacías (22640).
- **FIX-138: los huecos del falso techo.** El hueco lleva ahora un pleno casi negro (22655, nuevo) a sombra
  26, en las paredes y en el techo. También el agujero del techo de SUGAR RUSH.
- **FIX-139: VIDEO VAULT.** Las estanterías de la isla y el mostrador llevan el techo de la tienda (la losa
  desnuda): ya no queda la tira de falso techo encima.
- **FIX-140: la luz de las recreativas y de las tiendas con moqueta.**
  - En GAME OVER y ZAP ZONE, el techo va 9 pasos más oscuro que el suelo. Las dos lámparas de GAME OVER y la de
    ZAP ZONE tienen cada una su charco de luz en el pasillo, con el techo de la sala.
  - KICKZ tiene un suelo que no usa ninguna otra tienda: losetas de goma (22652, nueva).
  - En TOY BUNKER, la moqueta está arrancada bajo su única lámpara (22653, nueva), para que el charco se lea.
- **FIX-141: las palomitas del cine.**
  - La máquina de palomitas (22319) es bastante más clara: el rojo es un salmón desteñido y el cristal un gris
    polvoriento. Sigue vacía y apagada.
  - El mostrador y la pared de atrás suben 6 pasos (`DARK_TILE_LIFT` y `ROOM_WALL_LIFT`).
  - Una de las dos lámparas del vestíbulo está ahora delante del mostrador.
  - La captura de las palomitas da 33,6; en la ronda 3, 28,6.
- **FIX-142: la palmera del food court.** El tronco es 1536 más alto, así que la copa sale por encima del borde
  del tragaluz. La copa sube 4 pasos y la falda 2.
- **FIX-143: las tiendas, saqueadas de verdad.**
  - La pared norte de AMMO DEPOT lleva una segunda pared de armas saqueada (22650, nueva).
  - La estantería del medio de VIDEO VAULT está medio vacía (22651, nueva).
  - Las cosas sueltas de AMMO DEPOT y de VIDEO VAULT están ahora dentro de la vista de su captura.
- **FIX-144: los pares, desde la cámara de la 2b.**
  - Rehechos desde las cámaras de la 2b (`r2bG.txt`), en las capturas 370-375: la 302 (MEGAVOLT), la 303 (las
    pantallas de GAME OVER), la 307 (la palmera), la 317 (la garra y el hockey) y la 320 (el corral).
  - La 318 se llama ahora LIT-111/LIT-120 (el jardín y el poste): se rehízo el archivo con la etiqueta buena.
- **EXT-148: la mugre de los pilares.** Las alturas de las fachadas con banda de mugre son múltiplos exactos de
  1152, así que la banda cae en el suelo: la torre 89856, los apartamentos 57600 y tres bloques del oeste (52992, 65664 y
  41472). La
  lavandería está rehecha.
- **EXT-149: la marquesina.** El techo de la marquesina ya no tiene celdas encendidas, y va 4 pasos más oscuro
  que la plaza (sombra 14).
- **EXT-150: las farolas.** Cada farola que funciona tiene una lente encendida bajo la cabeza (22654, nueva;
  sombra -1, sin sombreado).
- **EXT-152: el pasillo de espejos.** El bloque de la esquina es ahora de ladrillo y más bajo (40960, con una
  antena), así que el final de la calle ya no son dos fachadas iguales.
- **EXT-154: RETURN CARTS y la barrera.**
  - El azul del cartel tiene un tercio menos de color, desteñido a manchas. Las letras están desconchadas, la
    flecha está rota y oxidada y hay churretes de óxido desde los tornillos.
  - La barrera del aparcamiento tiene las franjas desteñidas y rozadas.
- **EXT-155: el camión DUKE DOGS.**
  - El morro lleva la textura una sola vez (`recipes.py`: una pared, no dos).
  - Los faros son rectangulares y apagados, uno roto. La rejilla está sucia y el rojo, un tercio más apagado
    en todo el camión.
  - Sin el aro naranja del paso de rueda.
  - Las ruedas de atrás y el parachoques de la caja siguen en la ronda 5.
- **TEX-156: el arbusto de dibujo (22110), quitado.** Las 15 veces que salía son ahora agaves de vóxel o hierbas
  de la ROM por número (1219 y 803) sobre el asfalto. El tile 22110 ya no está en el juego de texturas.
- **TEX-159: los cristales de anochecer.** El montante ya no tiene la silueta de ciudad: es un degradado de cielo
  suave, distinto en cada variante. La pedrada son ahora líneas desde el punto del golpe, de brillo variable.
- **MEA-160: fps a 4 jugadores en el exterior.** En el PC sin tope, con filas para el punto 1, el punto 2 y la
  calle hacia el oeste, y dos más para la lavandería y la mezcla de la ronda 3. Están abajo, en «Números».
  La medida en la Series S la toma el coordinador.
- **MEA-161: ZAP ZONE y el vestíbulo del cine**: se entregan los dos fotogramas.
  - ZAP ZONE es el par 359: 37,6 ahora, con el techo más oscuro (FIX-140).
  - El vestíbulo es el par 369, desde la cámara de la 2b: 36,0 en el mapa de la ronda 3 y 37,4 ahora. Es la
    cámara de la medida de 35,3 de la ronda 3; la lámpara que se movió delante del mostrador se ve arriba.
- **MEA-162: la 294.** Rehecha con la etiqueta «captura vieja: su CHEEET!!! es de entonces».
- **Cuatro texturas cambian sin querer**: el anuncio del autobús (22213), los dos carteles del cine (22311 y
  22312) y las zapatillas (22426). Cambian solo en el grano del ruido, al regenerar el juego de texturas; a
  la vista son iguales (captura 389).

### Lo que costaba el anillo: fps y la escalera de incendios

- **La primera medida sin tope** (`r_vsync 0`, `r_maxfps -2`) del mapa casi final dio, en el punto 2, 145 fps
  a 1 jugador. El mapa de la ronda 3 da 316. En el tejado de la lavandería, 67.
- **La causa: la escalera de incendios.** `RT_ScanSector`
  (`source/rr/src/n64/reality_render.cpp`) recorre los portales por cada camino posible, sin apuntar los
  sectores que ya ha visto. Los dos tramos, uno al lado del otro y con cada peldaño abierto al del otro tramo,
  formaban una escalera de mano de portales, y el número de caminos se multiplicaba.
- **El arreglo**: un muro cerrado (suelo igual al techo, techo de cielo) entre los dos tramos, que corta los
  caminos. Un sector cerrado para la búsqueda, pero sus caras se siguen dibujando. (Era un arreglo malo: su
  cielo quedaba 7500 por debajo del ojo del tejado y tapaba con cielo todo lo de detrás. Las cifras del tejado
  de esta tabla se tomaron con parte del mundo sin dibujar. Lo corrige el arreglo de NEAR-176, abajo.)

  | vista (1 jugador) | antes del muro | con el muro | ronda 3 |
  | --- | --- | --- | --- |
  | punto 2, la calle | 145 | 229 | 316 |
  | tejado de la lavandería, al norte | 67 | 217 | - |
  | tejado de la lavandería, al oeste | 98 | 195 | - |

- **Lo que queda en el punto 2**, quitando cada cosa en un mapa de prueba (ya con el muro): sin la calle de
  servicio, 263; sin el anillo, 252; sin los coches destrozados, 232. Todo se queda: a 4 jugadores en el PC, ninguna
  vista de fuera baja de 94. Si la Series S no llega, el orden del §6 vale aquí: primero la calle de servicio,
  luego un anillo más basto.
- **Regla para los mapas siguientes**: dos filas de sectores pegadas, abiertas una a otra por muchos portales
  (escaleras paralelas, peldaños junto a una rampa), llevan un sector cerrado en medio. (Corregida en el arreglo
  de NEAR-176: un sector cerrado solo vale si es más alto que cualquier ojo que lo vea; la regla buena está
  abajo.)

### Números

- **Mapa**: 0 errores y los mismos 6 avisos de densidad de la ronda 3:
  - las libreas del coche rojo y del descapotable (22500/22501, 22570/22571);
  - la caja MAIL de la furgoneta (4096, ronda 5);
  - el aire acondicionado de la azotea (4176).

  904 sectores, 7188 paredes y 1395 sprites: +113, +1031 y +55 sobre la ronda 3. El anillo y la lavandería son
  la mayor parte. Los sprites suben poco: se fueron los arbustos de dibujo y los topes del muelle son ahora
  sprites de pared, no bloques.
- **La luz de dentro** (objetivo 32-55): luminancia media de 0 a 255, medida sobre los archivos que se entregan
  (la derecha de los pares).

  | sitio | media | sitio | media |
  | --- | --- | --- | --- |
  | GAME OVER desde la puerta | 34,3 | VIDEO VAULT | 36,7 |
  | GAME OVER desde el noreste | 32,2 | AMMO DEPOT | 42,5 |
  | SUGAR RUSH desde la puerta | 43,2 | BRANDT'S | 40,7 |
  | SUGAR RUSH desde el fondo | 44,9 | KICKZ | 48,9 |
  | ZAP ZONE | 37,6 | la palmera del food court | 53,3 |
  | BYTE SHACK | 42,7 | atrio, los cristales | 52,9 |
  | PET PANIC | 40,1 | atrio, el caballete | 49,8 |
  | MEGAVOLT | 53,8 | IRON PUMP | 43,5 |
  | SPIN CITY | 46,7 | la garra y el hockey | 32,0 |
  | TOY BUNKER | 45,4 | la pantalla de cerca | 39,8 |
  | el cine, las palomitas | 33,6 | el vestíbulo del cine (369) | 37,4 |

  - Todas dentro. Las más justas son GAME OVER (34,3 y 32,2) y la garra (32,0). Las tres son las salas negras
    a propósito, ahora con el techo oscuro (FIX-140).
  - Desde las cámaras de la 2b (pares 370-375): MEGAVOLT 51,0, GAME OVER 32,3, la palmera 59,2, la garra y el
    hockey 39,8, el corral 57,3, el jardín y el poste 63,3.
- **La luz de fuera** (16 vistas de la ronda 3, sin objetivo):

  | vista | media | vista | media |
  | --- | --- | --- | --- |
  | inicio | 57,1 | marquesina | 69,4 |
  | aparcamiento (punto 1) | 52,2 | anexo, pilastras | 77,0 |
  | calle desde el este (punto 2) | 46,7 | muro del jardín | 56,8 |
  | calle hacia el oeste | 50,1 | coche oliva | 47,7 |
  | barricada | 47,5 | coche crema | 54,9 |
  | calle hacia el este (túnel) | 36,8 | farola y su charco | 61,2 |
  | acera de enfrente | 58,6 | fachada del jardín | 65,6 |
  | lavandería | 71,6 | tiendas de enfrente | 70,2 |

  Las vistas nuevas (390-408) dan entre 31,9 (la calle de servicio) y 66,5 (el tejado de la lavandería). Las
  del túnel dan 25,3 y 18,6: está oscuro a propósito, con su charco de luz al fondo.
- **fps en el PC, sin tope** (`r_vsync 0`, `r_maxfps -2`, 1920 × 1080, sin enemigos). Pantallas completas por
  segundo. «Ronda 3» es el mapa de `bca7fb700` dentro del mismo pk3.

  | 1 jugador | ronda 3 | ronda 4 |
  | --- | --- | --- |
  | inicio | 287 | 277 |
  | punto 1, aparcamiento | 296 | 289 |
  | punto 2, la calle | 300 | 213 |
  | punto 4, el atrio | 128 | 130 |
  | la palmera del food court | 4590 | 4440 |
  | GAME OVER desde la puerta | 2112 | 2055 |
  | GAME OVER desde el noreste | 1504 | 1469 |
  | SUGAR RUSH desde el fondo | 2119 | 2118 |
  | atrio, los cristales | 181 | 182 |
  | la calle hacia el oeste | 1927 | 1379 |
  | tejado de la lavandería (nueva) | - | 219 |
  | azotea del cine, al norte | 5929 | 4888 |

  | 4 jugadores (pantalla partida) | ronda 3 | ronda 4 |
  | --- | --- | --- |
  | punto 1 (cuatro vistas: N, O, E y S) | 122 | 100 |
  | punto 2 (cuatro vistas) | 158 | 119 |
  | la calle hacia el oeste (cuatro vistas) | 134 | 114 |
  | tejado de la lavandería (cuatro vistas) | - | 94 |
  | la mezcla de la ronda 3 (inicio, atrio, food court, garaje) | 87 | 86 |

  - Cada pantalla tarda menos de 12 ms a 4 jugadores y menos de 8 ms a 1. Lo más caro sigue estando dentro:
    el atrio, que no ha cambiado.
  - Entre dos pasadas seguidas, las cifras bailan hasta un 7 % (el punto 2 dio 231 y 213). Las dos columnas de
    1 jugador son de la misma sesión, una detrás de otra.
  - La vista hacia el túnel no entra: el juego admite 64 órdenes por la línea de comandos. El túnel sale en las
    vistas de la calle.
  - La Series S la mide el coordinador (MEA-160).
- **Inventario** (contra el final de la ronda 3):
  - el arbusto de dibujo (22110), fuera de todas partes: el food court, el atrio, el vestíbulo de entrada, el
    aparcamiento y la calle. En su lugar, 6 agaves de vóxel y hierbas de la ROM;
  - el camión DUKE DOGS: sus cuatro ruedas de la ROM (3952), cambiadas por la rueda nueva (22604);
  - la calle:
    - la valla del solar con un hueco delante de la escalera, y la del callejón tirada (más trozos de malla);
    - las cuatro persianas del muelle (tres de la ROM, 843, y una de otra marca, 22706) y tres puertas de
      servicio (4158);
    - el letrero COIN LAUNDRY, más pequeño y en su columna; la valla I'D BUY THAT FOR A DOLLAR, más pequeña;
    - un caballete, un poste, una antena y un aire acondicionado;
  - en la lavandería, sillas, un carrito y una mesa de vóxel;
  - las siete luces rojas de aviación (22663);
  - en el cine, las dos máquinas de palomitas un poco más pequeñas;
  - en la plaza, las dos celdas encendidas de la marquesina, apagadas (EXT-149).
- **Filtros** (las texturas que usa el mapa):

  | grupo | ronda 3 | ronda 4 | objetivo |
  | --- | --- | --- | --- |
  | superficies | 97 de 100 (97 %) | 104 de 107 (97 %; duros, 107 de 107) | 80 % |
  | letreros | 161 de 161 (100 %) | 164 de 164 (100 %) | 75 % |
  | sprites | 78 de 105 (74 %) | 79 de 106 (75 %) | 70 % |

  Las tres superficies que fallan un blando de más son las de la ronda 3: el laminado de las recreativas
  (22642) y los techos de dos libreas (22506 y 22616).
- **Regresión**, con el mapa final:
  - **Una partida que mata a los 50 enemigos**: 50 muertos y 0 restantes, hasta la pantalla de resultados.
    - Como en la ronda 3: cuatro pasadas de cohetes, cada una en un fotograma, y una tanda de supervivientes.
    - El trooper de TOY BUNKER duerme durante todas las pasadas, y un enemigo dormido no recibe daño. Cuando
      despierta, se va andando antes de que llegue su turno. La primera partida de esta ronda acabó con 49
      muertos y 1 restante.
    - Por eso, después de la tanda de supervivientes vienen ahora 12 rondas de comprobar, saltar y disparar.
      Cada salto va adonde está el superviviente en ese momento. En la comprobación 13 ya no queda nadie.
    - Para que quepa en las 64 órdenes, esta partida acaba saltando al botón de salida de la azotea. La ruta
      entera es la tercera partida.
  - **Los 6 secretos**: 6 de 6, con 1 muerto y 49 restantes.
  - **La ruta normal entera**, hasta la pantalla de resultados, con 3 muertos y 47 restantes: el interruptor y
    la persiana, la tarjeta azul, el montacargas y la salida por la azotea.

  Captura 412: las tres pantallas de resultados.
- **Capturas 355-412** (y la 294 y la 318, rehechas):
  - 355-368: los pares de la revisión de la ronda 3 de dentro, la ronda 3 junto a la 4 desde la misma cámara:
    GAME OVER desde la puerta y desde el noreste, SUGAR RUSH desde la puerta y desde el fondo, ZAP ZONE, TOY
    BUNKER, KICKZ, VIDEO VAULT, AMMO DEPOT, BRANDT'S, PET PANIC, la palmera, las palomitas del cine, la garra
    y el hockey;
  - 369: el vestíbulo del cine (MEA-161);
  - 370-375: FIX-144, la 2b junto a la ronda 4 desde la cámara de la 2b (rehacen la 302, 303, 307, 317, 320 y
    318);
  - 376-386: los pares de fuera, la ronda 3 junto a la 4: el inicio, la calle desde el este, la calle hacia el
    oeste, la barricada y el autobús, la calle hacia el túnel, el camión DUKE DOGS, la marquesina, la farola,
    los cristales de enfrente, la lavandería y la esquina de ladrillo;
  - 387 y 388: las tablas de luminancia de dentro y de fuera; 389: las texturas nuevas y cambiadas;
  - 390-408: las vistas nuevas: el tejado de la lavandería (al norte, al sur y al oeste), la escalera, el
    rellano, la lavandería por dentro, el callejón, la calle de servicio, el muelle, el autobús, un coche
    volcado, el túnel y su barricada, la azotea del cine (al norte y al este), el horizonte desde el
    aparcamiento y la puerta abierta de la lavandería;
  - 409 y 410: la pantalla partida a 4 jugadores (la calle en el punto 2 y el tejado de la lavandería);
  - 411: la tabla de fps; 412: los resultados de la regresión.

### Queda para más adelante

- **Ronda 5** (los vehículos):
  - EXT-151: los cristales y los marcos de las cabinas de los coches;
  - TEX-157: los frentes y las colas, que salen todos de una plantilla;
  - lo que ya estaba: EXT-2, EXT-5, INT-65 a INT-68 e INT-70, la furgoneta y su caja MAIL (4096), las ruedas
    de atrás y el parachoques del camión (EXT-11), y los dos dudosos de la hoja de texturas;
  - el fps de la calle de servicio y del anillo, si la Series S lo pide (arriba, «Lo que costaba»).
- **Pulido (ronda 6)**:
  - EXT-153 (las copas de los árboles de cerca) y TEX-158 (el montón de ropa de BRANDT'S);
  - la fachada del aparcamiento de varias plantas sobre la boca del túnel, que sigue siendo una repetición
    plana de PARK_BAY (EXT-147 pedía nichos o una planta abierta; se hicieron dentro del túnel);
  - el aire acondicionado de la azotea (4176), que sigue con su aviso de densidad;
  - el depósito de agua de sectores, si hace falta.
- **La medida en la Series S** (MEA-160), del coordinador.

## Arreglo de NEAR-176: la escalera de incendios, de un solo tramo

La revisión de la ronda 4 la dejó sin aceptar por un bloqueante, NEAR-176, que va en su propio commit antes de la
ronda 5.

### Qué pasaba

- Desde el tejado de la lavandería y desde el rellano de arriba de la escalera había agujeros en el mundo
  (capturas 390, 406 y 407): neblina donde tenían que estar el solar, el jardín y el mall, farolas y un coche de
  pie sobre nada.
- La causa era el arreglo de rendimiento de la ronda 4: el muro cerrado entre los dos tramos de la escalera.
  - Un sector cerrado tiene su cielo de paralaje a la altura de su suelo. Este estaba en -36864, unos 7500 por
    debajo del ojo del tejado (-44360) y del rellano (-44616).
  - Desde arriba se dibujaba cielo encima de él y de todo lo de detrás, y el renderizador no buscaba más allá
    de un sector cerrado.
  - Rompía la regla de la propia ronda 4: el cielo, nunca por debajo del ojo.

### Lo que se probó, en el orden del coordinador

1. **El muro abierto** (suelo en -36864, cielo en `SKYZ`, los lados bloquean). Los agujeros se van, pero
   vuelve la escalera de mano de portales: el tejado cae a 76 y 97 fps.
2. **Un solo tramo recto.** Dos sitios:
   - **A lo largo de la pared oeste de la lavandería** (norte-sur, entrando en un hueco del bloque de detrás):
     el tejado a 97 y 111.
   - **A lo largo del fondo del solar** (este-oeste, contra el ladrillo del bloque de detrás): el tejado a 114
     y 129. **Es el que se queda.**
3. El muro cerrado más alto que el ojo (el último recurso) no hizo falta.

Por qué un tramo sigue costando:
- Cada peldaño abre su propia ventana a lo que hay detrás (`RT_ScanSector`), así que el solar, el bloque de
  detrás y el vacío del sur se recorren una vez por peldaño.
- Cuesta según lo grande que se ve la escalera desde el ojo:
  - desde el tejado, el tramo norte-sur se ve de lado y de cerca;
  - el tramo este-oeste se ve de punta.

### La escalera nueva

- **Dónde está.**
  - Un tramo recto de 17 peldaños hacia el este, a lo largo del fondo del solar, contra la pared de ladrillo del
    bloque de detrás.
  - Al oeste, una base al nivel del solar, de 448 x 448, abierta al solar.
  - Arriba, un rellano. Del rellano se baja un escalón al tejado, por un hueco del pretil oeste en y
    22080-22528 (corregido en la ronda 5, MEA-197: no está en su extremo sur).
- **Las medidas.**
  - 18 contrahuellas de 1920 (del solar, -256, al rellano, -34816).
  - Huellas de 136; 448 de ancho.
  - Todos los lados abiertos bloquean, menos la base.
- **El cartel del solar** (I'D BUY THAT FOR A DOLLAR!) estaba donde va el tramo. Ahora está sobre sus dos postes
  en medio del solar, de cara a la calle. Las dos hierbas que quedaban debajo del tramo se mueven fuera.
- **Probada andando** (`dn64walk`):
  - desde el solar a la base;
  - escalera arriba hasta el tejado, que acaba en x 9307 sobre el suelo del tejado (-34560);
  - el lado abierto, desde el solar, para al jugador.
- **Lo que cambia en el juego** (la ronda 4 decía que nada, y no era verdad):
  - ahora se sube del solar al tejado de la lavandería; en la ronda 4 no se podía (abajo);
  - el cartel del solar está en otro sitio, y con él cambia lo que tapa en el solar;
  - arriba no hay secreto, ni objetos, ni enemigos. La ruta, los 6 secretos, los 50 enemigos, los objetos y las
    salidas siguen igual.

### Dos fallos de la ronda 4 que salieron al subirla

- **Nadie podía subir la escalera de la ronda 4.** Los peldaños llevaban como estilo propio el de los lados que
  bloquean.
  - El `cstat_add` de ese estilo seguía debajo del de las contrahuellas, así que cada contrahuella bloqueaba por
    los dos lados (cstat 1 en el mapa).
  - La ronda 4 decía que se subía al tejado: era falso.
  - Ahora las paredes propias de los peldaños no bloquean, y los lados abiertos sí.
- **El paso del rellano al tejado también bloqueaba**: las paredes del tejado son las del pretil. Ahora está
  abierto por los dos lados.
- (El primer tramo este-oeste que se probó tampoco dejaba subir: su primer peldaño medía 160 de ancho entre la
  oficina y un borde que bloquea, y el jugador mide 328. De ahí la base de 448.)

### La otra parte de NEAR-176: lo de más allá, desde el tejado

- **El plano flotante** de la 390 y la 406 no sale en las capturas nuevas desde las mismas cámaras (413 y 414).
  Era un trozo del mundo rodeado de lo que tapaba el muro cerrado.
- **Tres masas nuevas** en el rincón del vacío oeste, al norte de los bloques del noroeste, a 22-25k del tejado.
  - Ocupan de x -15104 a -8704 y de y 5120 a 7680. Miden 57344, 61440 y 69632 de alto y llevan fachadas de la
    ROM (3396, 764 y 3394).
  - Desde el tejado, una sale entre la oficina y el mall, y la niebla la deja en silueta (414 y 420).
  - En la 415, desde el rellano viejo, también se ven, a la derecha de la torre del anillo con la luz roja.
  - Se ponen después de las filas del anillo, con la sombra fija, así que las tiradas al azar de las filas no
    cambian: el anillo lejano es el mismo.
- **El norte, sobre el mall, sigue vacío** (413).
  - La fachada del mall es una pared de una cara que llega al cielo de la plaza (`SKYZ`), 700 por encima del ojo
    del tejado: no deja ver nada detrás.
  - Para tener horizonte allí, el mall necesitaría un tejado por debajo del ojo (en otra planta, porque la
    planta 0 es su interior).
  - Es un cambio grande del casco del mall, y queda para que lo decida el coordinador.

### Números

fps en el PC sin tope (`r_vsync 0`, `r_maxfps -2`), 1920x1080, sin monstruos (`-m`), la misma tanda (captura 421):

| vista (1 jugador) | ronda 4 | sin escalera | muro abierto | tramo N-S | rampa | final |
| --- | --- | --- | --- | --- | --- | --- |
| inicio | 278 | 280 | 286 | 284 | 286 | 283 |
| punto 1, aparcamiento | 252 | 249 | 220 | 225 | 250 | 216 |
| punto 2, la calle | 675 | 663 | 620 | 642 | 658 | 626 |
| la calle hacia el oeste | 672 | 648 | 736 | 609 | 646 | 747 |
| tejado de la lavandería, al norte | 202 | 161 | 76 | 97 | 154 | 114 |
| tejado de la lavandería, al oeste | 206 | 173 | 97 | 111 | 165 | 129 |

| vista (4 jugadores) | ronda 4 | sin escalera | rampa | final |
| --- | --- | --- | --- | --- |
| punto 1 (cuatro vistas) | 102 | 106 | 106 | 101 |
| punto 2 (cuatro vistas) | 119 | 116 | 116 | 84 |
| la calle hacia el oeste | 115 | 118 | 115 | 91 |
| tejado de la lavandería | 94 | 81 | 79 | 64 |
| la mezcla de la ronda 3 | 88 | 87 | 87 | 87 |

- **Qué es cada columna.**
  - «ronda 4» es `7fc7a56e8`, con el muro cerrado: va más rápido que sin escalera porque no dibujaba parte del
    mundo.
  - «sin escalera» es el mapa final sin la escalera: la base de verdad del tejado.
  - «rampa» es una prueba: un solo sector inclinado en vez de los 17 peldaños, en el mismo sitio.
  - El muro abierto se midió en otra tanda del mismo día; sin escalera dio allí 281/250/671/649/162/173.
  - «La calle hacia el oeste» cambia con cualquier cambio del mapa, aunque la escalera queda detrás de esa
    cámara.
- **Lo que cuesta la escalera.**
  - A 1 jugador, un 30 % en el tejado y un 13 % en el punto 1.
  - A 4 jugadores, sobre todo en el punto 2 (de 116 a 84, 11,9 ms), en la calle hacia el oeste (de 118 a 91,
    10,9 ms) y en el tejado (de 81 a 64, 15,6 ms). A 4 jugadores cuenta más la búsqueda de portales, que no se
    divide entre las cuatro vistas.
  - Sin escalera, el tejado a 4 jugadores ya pasaba de 12 ms (81 fps).
- **La rampa casi no cuesta** (1 jugador: el tejado a 154 y 165). Si la Series S no llega, se puede cambiar la
  escalera por una rampa de un solo sector (se lee como rampa, no como escalera), o por menos peldaños. Lo
  decide el coordinador con la medida de la Series S.
- **Probado y descartado: cerrar los bloques más altos que cualquier ojo** (la oficina, la torre, los
  apartamentos y tres del oeste, como las masas del anillo).
  - El tejado subía a 198 y 204.
  - Pero un sector cerrado tapa en el plano todo lo de detrás, también lo más alto que él: desaparecía la torre
    del anillo detrás del bloque de ladrillo (quedaba su luz roja sola en el cielo), y las antenas de la
    oficina.
- **Mapa**: 0 errores y los mismos 6 avisos; 907 sectores, 7211 paredes y 1395 sprites.
- **Regresión** con el mapa final:
  - la que mata a los 50 enemigos (con las 12 rondas del final): 50 muertos y 0 restantes;
  - los 6 secretos: 6 de 6;
  - la ruta normal entera: el interruptor y la persiana, la tarjeta azul, el montacargas y la salida por la
    azotea.

  Captura 422, con las tres pantallas de resultados.

### Las reglas, corregidas

- **Escaleras y filas de sectores.**
  - No poner dos filas de sectores pegadas y abiertas una a otra por muchos portales (dos tramos de escalera
    uno al lado del otro, peldaños junto a una rampa): son una escalera de mano de portales.
  - Una escalera exterior va en un solo tramo, y mejor donde los ojos caros (las azoteas, los puntos de medida)
    la vean de punta.
  - Si cuesta demasiado, una rampa de un sector.
- **Sectores cerrados.** Solo cuando son más altos que cualquier ojo que los vea **y** no hay nada detrás más
  alto que ellos. Un sector cerrado tapa en el plano todo lo de detrás, y si su cielo queda por debajo de un
  ojo, desde ese ojo se dibuja cielo encima.

## Revisión gráfica, ronda 5: los vehículos, el interior y lo de la revisión de la ronda 4

La ronda 5 junta tres cosas:
- la pasada de vehículos que quedó apuntada para esta ronda (EXT-2, EXT-5, EXT-11, EXT-151, TEX-157 y EXT-172);
- la del interior (INT-65 a INT-68, INT-70, el ZOLTAR y los monitores de B1);
- las entradas de la revisión de la ronda 4 marcadas «now, with round 5», con las cuatro que añadió el
  seguimiento de NEAR-176 (NEAR-194 a NEAR-197).

Lo que cambia el juego está junto, más abajo, en «Lo que cambia en el juego». La ruta, los 6 secretos, los 50
enemigos, los objetos y las salidas siguen igual; ningún enemigo, objeto ni punto de salida se ha movido.

### Lo hecho: los vehículos

- **Cristales enmarcados en la pintura (EXT-151).** Cada librea, menos la carcasa quemada, tiene dos texturas
  nuevas:
  - base + 7, el parabrisas y la luneta: un bloque inclinado con alineación `RELATIVE` a 16 unidades por texel;
  - base + 8, la ventanilla lateral: la pared entre la carrocería y cada pieza de la cabina, colgada de lo alto
    de la pieza.
  - El cristal es el del anochecer, con suciedad, y el marco es la pintura del coche: ni marcos negros ni
    bordes de un píxel.
- **Frentes y colas (TEX-157).** Fuera la plantilla única (un faro claro, una rejilla y un faro negro en las
  diez libreas). Ahora hay tres disposiciones de faros y rejilla, el faro roto cambia de un coche a otro (o no
  hay ninguno), los marcos oscuros pasan a un bisel suave y las colas pierden los brillos cuadrados.
- **El morro de DUKE DOGS (EXT-172).** Su frente iba alineado abajo, así que el tile volvía a empezar arriba (dos
  veces, con la línea naranja del borde). Ahora cuelga de su borde de arriba (en `recipes.food_truck` y en
  `recipes.car3d`). Lleva las ventanillas laterales de la librea roja (base + 8).
- **La furgoneta de correos, una furgoneta de reparto (EXT-2).** Un parabrisas casi vertical bajo el voladizo
  del techo, un capó corto y su propia puerta trasera enrollable (22670, nueva). El parabrisas es 22671. Los
  lados de la caja siguen siendo el lateral de furgoneta de la ROM, por número.
- **Los coches destrozados (EXT-5).**
  - La carcasa quemada está sobre sus llantas desnudas (22673, sprites de pared), con el capó saltado y el
    asfalto quemado alrededor (22674, un sprite de suelo).
  - El coche aplastado tiene su librea propia (22680-22688): un rosa quemado por el sol, los lados hundidos y
    arañados, en vez del kit naranja arrugado de la ROM. Sus cristales están en el suelo: cuatro manchas
    alrededor, cada una centrada en asfalto libre para que se dibuje siempre que se dibuje el asfalto.
- **La parte de atrás del camión de DUKE DOGS (EXT-11).** Bajo la caja, una trasera propia (22672): el umbral
  de acero de la caja con dos pilotos rojos, un parachoques negro con la matrícula y, debajo, los bajos oscuros,
  las ruedas gemelas, los guardabarros y la punta del escape.
- **El coche crema** tiene sus ventanillas (22628), como los demás.

### Lo hecho: el interior

- **El lucernario del atrio (INT-65).**
  - Las texturas del cristal (22100 y 22101) son nuevas, de 128 x 128: ocho paneles por tile, cada uno con su
    tinte y su suciedad (claro, sucio, armado, uno rajado; en el roto, una tabla de contrachapado y un parche
    de tela asfáltica). Los huecos ya no están pintados.
  - Falta un quinto del lucernario: nueve huecos más (diez con el de la 2b), de uno a cuatro paneles, sobre la
    rejilla de 512 x 1024 de los paneles. Cada hueco es un solo sector, con su cielo inclinado como el cristal y
    1536 por encima de él: las barras de alrededor se leen como un borde de 1536 de fondo en todo su largo, y un
    hueco ancho se lee como paneles que faltan, no como un patio de luces.
  - **Lo que costaban los huecos, y el arreglo.** Primero los hice en tiras de 512 de ancho, una al lado de
    otra y abiertas entre sí. Era otra escalera de portales: la mezcla del atrio a 4 jugadores bajó de 88 a 64
    fps. Sin huecos daba 80, así que el coste era de los huecos. Con un sector por hueco da 72 (a 1 jugador,
    el atrio pasa de 86 a 100; en la ronda 4, 128). Los números, abajo, en «Números».
  - Cuelgan esquirlas de cristal de las barras en los extremos de los huecos (22675, nueva). En el suelo, debajo,
    hay cristales, un panel caído y charcos.
- **Los techos de las galerías (INT-66).**
  - De las nueve luces de la galería, tres siguen encendidas, cuatro están muertas, una rota y una parpadea
    (un efecto 4 de la ROM sobre su sector).
  - Bajo la planta de arriba, cuatro de las once luces siguen encendidas; las demás están muertas o rotas.
  - Faltan placas: cinco agujeros en el techo de la galería y dos en el de las bahías de las escaleras
    mecánicas, cada uno con su placa en el suelo debajo. Dos placas cuelgan de una esquina (sprites inclinados).
- **El suelo del atrio (INT-67).**
  - Un segundo quiosco, cerrado: las persianas enrollables echadas en los lados largos (22027) y el toldo roto,
    una banda colgando y otra en el suelo.
  - Un tercero, volcado: tumbado boca arriba, con el frente del quiosco por techo.
  - Bancos (uno volcado), dos carros (uno tumbado) y ocho montones de basura.
- **Las columnas del atrio (INT-68).** Hormigón gris con juntas de encofrado y una chapa de acero abajo (22676,
  nueva), de 128 x 2560 unidades, en vez del material marrón que parecía un poste de madera.
- **Las cocinas del food court (INT-70).**
  - Detrás de cada mostrador hay una cocina de 640 de fondo, bajo un plafón a 1024 sobre el suelo. El techo
    alto del food court acaba en su cara, y los letreros van en ella.
  - Sobre dos de ellas hay una persiana medio bajada (22027).
  - Una campana de acero sobre la línea de los tacos y otra sobre la plancha de las hamburguesas.
  - Un fregadero y una freidora de acero inoxidable contra la pared del fondo (22677, nueva).
  - Las cocinas tienen su propia zona de luz (12), para que no salgan negras.
- **El ZOLTAR** (22408): el adivino ya no está en la vitrina. Queda su soporte desnudo, y su sábana polvorienta
  amontonada en la mesa.
- **Los monitores de B1** (22263): todas las pantallas apagadas. El monitor que funciona, el de la mesa, sigue
  siendo el que enseña las cámaras.

### Lo de la revisión de la ronda 4 (las entradas «ahora, con la ronda 5»)

- **FIX-163: la alfombra rota de TOY BUNKER.** La baldosa rota (22653) es ahora moqueta roja rota sobre el
  hormigón, no un camuflaje, y la cambian también los sectores de dentro de la mancha de luz, el de la lámpara
  incluido: ya no queda un bloque de moqueta sin tocar en medio.
- **FIX-164: el yeso en la pared negra de GAME OVER.** La segunda mancha de luz acaba 64 antes de la pared
  este. Encima de ella, sus propias paredes cogían el yeso del mapa.
- **FIX-165: la lámpara del cine.** El disco de cada lámpara entero en su sector de 512, `RELATIVE | SMOOSH`, y
  las dos sobre la rejilla de 512 de los artesonados: una lámpara ocupa el sitio de un artesonado.
- **FIX-166: el agave del macetero de la palmera.** Fuera. Hierbas de la ROM al pie del tronco, y ninguna
  maceta sobre la tierra del macetero del vestíbulo.
- **FIX-167: ZAP ZONE.** En una sala recreativa, el techo coge la zona más oscura de la sala, así que ya no se
  lee más claro que el suelo.
- **FIX-168: el mostrador de CONCESSION.** El frente (22320) más claro: rojo apagado en vez de casi negro.
- **FIX-169: la copa de la palmera.** 768 más alta, con la parte que cuelga todavía sobre el tronco, y cuatro
  frondas secas hacia arriba y hacia fuera, al hueco.
- **EXT-170: la entrada de la lavandería.**
  - La pared de encima de la puerta, que se ve desde la acera hasta el cielo de la calle, es la cara de un
    pilón de letrero: paneles de chapa pintada con ángulos de acero en las esquinas, óxido y chorretones de
    lluvia (22664, nueva).
  - Las jambas y el dintel de la puerta son TRIM.
  - La hoja de la puerta está medio abierta hacia dentro, con el cristal rajado. Los dos escaparates son
    cristal de tienda polvoriento desde la calle y cristal oscuro desde dentro (eran negros).
- **EXT-171: el efecto secundario de EXT-145.** Una base de sombra por debajo de 4 cuenta como 4, así que las
  paredes de base 0 del mall recuperan su 0 / 4 / 8 según la orientación.
- **EXT-173: el bloque de ladrillo de la esquina.** Tenía la fachada ciega y cerraba la vista del oeste. Ahora
  tiene una cornisa bajo el tejado, ventanas tapiadas en la cara de la calle y en la este, una persiana
  enrollable a pie de calle y una bajante.
- **EXT-174: el agave del corral.** Estaba suelto sobre el asfalto y tapaba el pie de la farola. En su sitio,
  hierbas de la ROM alrededor de los postes del corral y de la valla caída.
- **EXT-175: el cartel de NO ADMITTANCE.** A 64 al este de la tela metálica, no a 8: ya no queda medio detrás.
- **NEAR-177: el túnel, negro.** Las zonas de luz del paso inferior, los nichos y el fondo (22 / 25 / 28)
  dejaban todas las caras en negro. Ahora son 13 / 16 / 24: un túnel apagado que se lee. Las dos filas de
  columnas van fuera del eje de la calle (y 18944): desde la calle ya no se apilan en un solo poste encima de la
  barricada.
- **NEAR-178: el autobús quemado.** Detrás de la tela metálica de la barricada era una banda oscura. Ahora está
  en la parada, en el carril norte junto al bordillo (x -3800 a 808), de lado a la calle. Las cámaras de la
  calle en -8200 y -4000 miran al oeste, lejos de él, y el punto 2 ve su extremo y su lado desde el fondo de la
  calle.
- **NEAR-179: los coches volcados.** Quedan dos, girados 20 grados respecto al carril (aquí decía de 26 a 38;
  MAP-235): el que estaba en la línea de vista del túnel, unas 9000 unidades al oeste (de x 11008 a x 2000), y
  el tercero de la ronda 4 quitado, porque el autobús ocupa su sitio en la parada. Tienen extremos que se leen (los pilotos, el parachoques y la matrícula de
  una librea oxidada, boca abajo) y las ruedas al aire, sprites de pared sobre el borde de arriba del bloque,
  así que el contorno se rompe por encima del bloque.
- **NEAR-180: dentro de la lavandería.** Las secadoras tienen su propio tile (22665, nuevo), no el de las
  lavadoras. El mostrador mide 5632 de alto: es un mostrador de doblar, no una caja. En la pared, la tabla de
  precios WASH 75 / DRY 25 (22666, nueva). El suelo de cuadros va con `SMOOSH` (abajo, MEA-191).
- **NEAR-181: la escalera de incendios sin barandilla.** La resuelve NEAR-194 (abajo).
- **NEAR-182: la barricada del túnel.** La lente de la lámpara está en lo alto del poste, por encima de la
  barricada, no apoyada en la valla; el poste mide 10240 y no atraviesa el techo. El techo del bidón ya no
  brilla como un octógono claro: un objeto dentro de una mancha de luz coge la sombra de la mancha.
- **NEAR-183: la calle de servicio y el muelle.** El suelo y las traseras de ladrillo, 6 más claros (era el
  exterior más oscuro). El nombre del supermercado está pintado en la pared sobre el muelle, desvaído (22668,
  nueva: VALU MART sobre un panel encalado), con un número sobre cada puerta. Los topes del muelle son de goma
  laminada con sus placas de acero (22669, nueva), no el suelo de la tienda de zapatillas.
- **RING-185: los huecos entre torres.** Cada hueco enseñaba la pared negra del vacío y su suelo oscuro. Ahora
  hay una fila continua de bloques cerrados a lo largo del borde de fuera de cada vacío, de 65536 a 131072 de
  alto (más bajos que las torres de delante). Se quedan fuera los que romperían la guarda de distancia (las
  esquinas). Tiene su propio generador al azar, así que las filas de encima no cambian sus tiradas.
- **RING-186: el borde de la azotea.** Una valla de tela metálica en el bordillo norte y este, donde la azotea
  da a la ciudad. Era una pared invisible a la altura de la rodilla. Los bordillos siguen bloqueando, y el
  octabrain de la azotea sigue encima de ellos.
- **RING-188: el tile 850.** Fuera de las caras del anillo, donde se convertía en ruido de televisión (en su
  lugar 3395, 857, 3394 y 4097).
- **NEAR-184, RING-187 y RING-198** son de pulido (ronda 6), y MEA-192 lo decide el coordinador si la Series S
  no llega a 60: no se tocan.

### La escalera de incendios, de un solo sector (NEAR-194), el cartel (NEAR-195) y las ventanas (NEAR-196)

- **La escalera (NEAR-194).**
  - Los 17 peldaños son ahora un solo sector inclinado, como las escaleras mecánicas del mall, del solar (-256)
    al rellano (-34816).
  - Los peldaños van dibujados en su suelo: una textura nueva (22678) con el canto claro de la huella y la
    sombra de la contrahuella cada 128, unos 18 peldaños a lo largo del tramo. **Una desviación:** la revisión
    pedía cortar el tile de la ROM 4275. No se hace, porque un tile cortado de la ROM lleva sus píxeles, y la
    regla es que las texturas nuevas sean originales. 22678 está dibujado desde cero.
  - A lo largo del lado del solar, un pretil de un sector inclinado, como el de las escaleras mecánicas: 64 de
    ancho y 3584 por encima del tramo, con su cara hacia el solar de hormigón con chorretones de la ROM (4151),
    en vez del ruido moteado. Bloquea por los dos lados.
  - El tramo mide 384 de ancho entre el pretil y el bloque de detrás.
  - Las dos secciones de barandilla del rellano se quedan; la del tramo se fue con los peldaños.
  - Su cielo es `SKYZ`: ningún sector cerrado.
  - **Probada andando** (`dn64walk` y `dn64where`): del solar a la base (2784, 22363, suelo -256); tramo
    arriba hasta el tejado (9307, 22336, suelo -34560); desde el solar, el pretil para al jugador (y 21915).
- **El cartel del solar (NEAR-195).**
  - En la ronda 4 estaba sobre el montón de escombros: las cabezas de los jugadores de pie lo atravesaban, y un
    poste estaba metido en un trozo de escombro y cogía su yeso.
  - Ahora está en la esquina noroeste del solar, junto a la valla de la calle, en suelo llano. Mide 1280 x 640;
    su borde de abajo está a 704 sobre el solar, por encima de un ojo de pie.
  - Queda al oeste del tramo de la escalera, así que desde la calle ya no corta el tramo de arriba.
  - Los dos postes son de acero (BEAM) por sus cuatro caras.
- **Las ventanas oeste de la lavandería (NEAR-196).** En el dibujo de la ROM eran negras. Ahora llevan el cristal
  del anochecer de las de delante: tres por fila, en dos filas, una rajada. El dibujo de la pared se coloca a
  448 por repetición desde la esquina norte del solar, para que el cristal caiga donde están las ventanas.

### Correcciones de NEAR-176 (MEA-197)

- **El solar y el tejado son nuevos en el juego.** El informe de NEAR-176 no lo decía:
  - el solar (x 2560-5632, y 20736-22080) se puede pisar por primera vez, por el hueco de 1024 del extremo este
    de su valla. En la ronda 4 estaba cerrado, porque todas las paredes de la base de la escalera bloqueaban;
  - el tejado de la lavandería es una zona nueva para combatir y para Duke Match.
  - Ni objetos, ni puntos de salida, ni enemigos cambian.
- **El comentario de `mall.py`** decía que `RT_ScanSector` «no tiene marca de visitado». No es así: tiene una
  marca por pared (`wallbitcheck`), que solo se pone cuando la pared queda entera dentro de la ventana, y vuelve
  a entrar en los sectores una vez por portal. Citaba además fps viejos (163-174 y 111-125). Está corregido.
- **El hueco del tejado** no está «en el extremo sur» del pretil oeste: está en y 22080-22528.
- **La regresión de NEAR-176** no pasaba por el solar, la escalera ni el tejado, y ningún registro enseñaba la
  subida. Ahora la prueba de la escalera es parte de la regresión (`walk_r5st`), con sus `dn64where`.
- **Las diferencias de menos de un 15 % a 1 jugador** están dentro del ruido de una sola tirada sin tope. Las
  tablas de esta ronda usan la mediana de 3 tiradas.

### Lo que cambia en el juego

Con NEAR-176 y con esta ronda, el exterior y el atrio cambian por donde se anda y por donde uno se cubre:
- **el solar y el tejado de la lavandería** se pisan (desde NEAR-176), y ahora se sube por una rampa de 384 de
  ancho con un pretil, no por 17 peldaños;
- **el cartel del solar** está en la esquina noroeste, sobre dos postes que bloquean;
- **el autobús quemado** está en la parada, en el carril norte de la calle (un bloque grande: tapa en otro
  sitio);
- **los coches volcados** son dos, no tres: el autobús ocupa el sitio del de x -1536, y el bloque de
  (-2617, 18185)-(-455, 19831) ya no está. Los dos van girados 20 grados (no de 26 a 38), y el de la línea del
  túnel se ha movido unas 9000 unidades al oeste, de x 11008 a x 2000, delante de la parada (MAP-235; en la
  ronda 5b se movió otra vez, ver VEH-224);
- **la furgoneta de correos** tiene otra forma (una furgoneta de reparto), y la carcasa quemada tiene el capó
  levantado;
- **las columnas del túnel** están en dos filas fuera del eje de la calle;
- **en el atrio**, un quiosco cerrado (832 x 640, bloquea), uno volcado (bloquea), bancos y carros: los carros
  bloquean como los bancos (el carro 22800 y el volcado 22811 llevan cstat 1). Los huecos del lucernario no
  cambian el suelo;
- **en el food court**, los mostradores tienen más fondo, y la zona donde se anda es 320 menos honda a lo largo
  de los tres mostradores;
- **en la lavandería**, el mostrador de doblar es más alto (5632);
- **la azotea del cine** tiene una valla visible donde antes había una pared invisible a la altura de la
  rodilla; bloquea igual;
- **pequeños**: el cartel de NO ADMITTANCE, 56 más al este; el agave del corral y el del macetero de la palmera
  fuera (hierbas en su lugar, que no bloquean), y los dos agaves que bloqueaban sobre el macetero de MEGAVOLT
  (en (-2350, 5150) y (-1750, 5300)), también fuera: estaban en lo alto del macetero, a 5120, así que no
  cambia por dónde se cubre uno (MAP-235).
- **Lo que no cambia:** la ruta, los 6 secretos, los 50 enemigos, los objetos, las salidas y los puntos de
  salida de cooperativo y Duke Match.

### Números

- **Rendimiento** en el PC, sin tope (`r_vsync 0`, `r_maxfps -2`), sin monstruos (`-m`). Cada cifra es la
  mediana de 3 tiradas en la misma tanda, y «ronda 4» es el mapa de `c73198e3f` con su pk3 (captura 530):

  | vista (1 jugador) | ronda 4 | ronda 5 |
  | --- | --- | --- |
  | inicio | 275 | 250 |
  | punto 1, aparcamiento | 287 | 254 |
  | punto 2, calle | 141 | 205 |
  | punto 4, atrio | 128 | 100 |
  | atrio, los cristales | 180 | 157 |
  | la calle hacia el oeste | 1362 | 1320 |
  | azotea de la lavandería | 103 | 152 |
  | las vistas de dentro (la palmera, GAME OVER, SUGAR RUSH, la azotea del cine) | 1474-4892 | 1451-4541 |

  | vista (4 jugadores) | ronda 4 | ronda 5 |
  | --- | --- | --- |
  | punto 1 (cuatro vistas) | 100 | 96 |
  | punto 2 (cuatro vistas) | 83 | 113 |
  | la calle hacia el oeste | 91 | 106 |
  | azotea de la lavandería | 64 | 77 |
  | la mezcla (inicio, atrio, food court, garaje) | 86 | 71 |

  - La rampa de la escalera (NEAR-194) devuelve lo que costaban los peldaños: punto 2 a 4 jugadores, de 83 a
    113; la azotea, de 64 a 77.
  - El atrio es lo que más pierde: la mezcla a 4 jugadores, de 86 a 71 (14,1 ms por pantalla), y el atrio a 1
    jugador, de 128 a 100. Está por partes justo debajo.
  - El inicio y el punto 1 pierden un 9-12 % a 1 jugador (siguen en 250) y el punto 1 un 4 % a 4 jugadores.
    Las tres tiradas coinciden, así que no es ruido. No lo he separado por partes; lo nuevo que se ve desde
    ahí es el autobús en la parada y los coches volcados girados.
- **El atrio, por partes** (4 jugadores, la mezcla; cada fila, la mediana de 3 medidas en una partida;
  captura 531):

  | mapa | fps |
  | --- | --- |
  | ronda 4 | 87,9 |
  | ronda 5 con los huecos en 14 tiras de 512 | 63,9 |
  | lo mismo sin los huecos del lucernario | 79,6 |
  | sin los agujeros del techo de las galerías | 66,0 |
  | sin el quiosco cerrado ni el volcado | 65,0 |
  | sin bancos, carros ni basura | 64,6 |
  | sin ninguna de las cuatro cosas | 83,5 |
  | **ronda 5 final: un sector inclinado por hueco** | **71,9** |

  - Las tiras eran una escalera de portales, como los peldaños de NEAR-176: cada tira abría su propia ventana
    sobre las de al lado y sobre el atrio de detrás. Un sector por hueco recupera la mitad de lo perdido.
  - Lo que queda son los huecos en sí: cada columna del suelo al cielo en medio de una sala abierta es un nudo
    de portales. A 4 jugadores, cada hueco cuesta alrededor de 1 fps (nueve huecos, 8 fps). Si la Series S no
    llega a 60 en el atrio, quitar huecos es la palanca; los agujeros del techo y los quioscos cuestan poco.
- **Filtros** (`gates_report.txt`, con las texturas que usa el mapa): todas las texturas nuevas o cambiadas de
  la ronda 5 pasan los filtros duros.
  - Superficies propias: 139 de 139 pasan los duros y 136 de 139 con una falta suave como mucho (98 %; el
    objetivo es 80 %).
  - Letreros: 172 de 172.
  - Sprites: 101 de 112 los duros y 82 de 112 con una falta suave (73 %; el objetivo es 70 %). Los 11 que
    fallan los duros son de rondas anteriores: los dibujos de reserva de los objetos en vóxeles, los cristales
    del suelo y las marcas de neumáticos. De la ronda 5, tres tienen dos faltas suaves (poca variación y poca
    entropía, como los charcos y la basura de antes): el tope del muelle, VALU MART pintado y las esquirlas
    que cuelgan.
  - Las medianas del conjunto, todas dentro.
  - Dos texturas se arreglaron para pasar: los cristales del roadster (concentración de alta frecuencia de
    0,723 a 0,669, con una junta más suave y más desgaste) y VALU MART pintado (de letras con borde a letras
    sobre un panel encalado: alta frecuencia de 0,53 a 0,19).
- **Inventario** (`inventory.txt`): 989 sectores, 7775 paredes y 1578 sprites. El mapa de `c73198e3f` tenía 907,
  7211 y 1395. El atrio pasa de 18 a 27 sectores (los nueve huecos), y los objetos del atrio, las cocinas, el
  autobús, la rampa y el anillo de bloques de RING-185 suman el resto.
- **El mapa**: 0 errores y los mismos 6 avisos (texturas a mala escala en cosas de la ronda 6).
- **Regresión**, con el mapa final (captura 532):
  - 50 enemigos muertos y 0 restantes;
  - 6 de 6 secretos;
  - la ruta normal entera;
  - la escalera andando: del solar a la base (2784, 22363, suelo -256), rampa arriba hasta el tejado (9307,
    22336, suelo -34560), y desde el solar el pretil para al jugador en y 21915.
  - Ningún enemigo, objeto, secreto, salida ni punto de salida se ha movido respecto al mapa de `c73198e3f`.
- **Luminancia** (MEA-189: cada celda es una captura entregada, con su número):
  - Dentro (captura 522): 33 de las 38 celdas con objetivo están entre 32 y 55. Las dos que miran al
    lucernario no tienen objetivo.
  - Se salen cinco, y las cinco ya se salían en la ronda 4 desde la misma cámara, con menos de 2 de
    diferencia: el food court visto desde las cocinas (60,3 y 58,1, capturas 495 y 497; en la ronda 4, 60,0 y
    56,1), GAME OVER desde el noreste (31,7, captura 424; antes 32,2), la fila de cabinas (31,3, captura 441;
    antes 32,0) y el ZOLTAR (31,2, captura 498; antes 31,5). No lo cambia esta ronda: queda para el repaso de la
    luz de la ronda 6.
  - Fuera no hay objetivo. La calle (captura 523) va de 38,8 a 77,8, y las vistas (captura 524) de 29,2 a 72,4.
    Lo más oscuro es el fondo del túnel (29, capturas 478, 479 y 521): es un túnel apagado que ahora se lee. Lo
    más claro, el anexo y la fachada de la lavandería (72-78).

### Queda para más adelante

- **Pulido (ronda 6):** NEAR-184 (el ladrillo 3407, rojo saturado), RING-187 (las masas del anillo medio, sin
  huecos), EXT-153 (las copas de los árboles, en bloques de cerca), TEX-158 (el montón de ropa de BRANDT'S) y
  RING-198 (el norte desde el tejado: si acaso, siluetas baratas sobre la línea de la fachada).
- **MEA-192:** si la Series S no llega a 60 en un punto del exterior, primero se corta el camino del escaneo (un
  sector cerrado o un recodo en la boca del callejón), medido en el punto 1, el punto 2 y el tejado de la
  lavandería a 4 jugadores. Quitar la calle de servicio o hacer el anillo más basto lo decide el coordinador.

## Revisión gráfica, ronda 5b: los arreglos de la revisión de la ronda 5

La ronda 5b son las 43 entradas de la revisión de la ronda 5 (FIX-199 a MEA-241) marcadas «now, with round 5b»,
en el orden del coordinador: primero el rendimiento del atrio (ATR-208), luego los fallos de construcción, luego
el resto, y al final el cristal del lucernario (ATR-206) y el par con la referencia (ATR-207). VEH-226 (los
arañazos del coche aplastado) queda para el pulido de la ronda 6.

Lo que cambia el juego está junto, más abajo, en «Lo que cambia en el juego». La ruta, los 6 secretos, los 50
enemigos, los objetos y las salidas siguen igual; ningún enemigo ni objeto se ha movido, y de los puntos de salida
solo cambian cuatro de Duke Match, para la alpha.

### Lo hecho: el atrio

- **El cristal del lucernario (ATR-206).** 22100 y 22101 vuelven al valor y al tono de la ronda 4: un gris
  azulado frío y polvoriento (mediana de 22100, (99,107,132); luma media 103), sin morado y sin la banda rosa
  que compartían todos los paneles. Los paneles cambian por la suciedad, el alambre y las grietas, en valor; el
  contrachapado y la tela asfáltica, en uno o dos paneles por tile. Los montantes, más oscuros, de 2-3 texels.
  El cielo pintado no se toca. Medido en el sitio, en las mismas regiones que la revisión (luma media de la
  captura; ronda 4 / ronda 5 / ronda 5b): el lucernario mirando arriba (486), 47,2 / 36,2 / **46,5**; la 487, 47,4
  / 35,0 / **46,2**; la banda del lucernario en la 438, 42,8 / 33,1 / **45,0**; el testero de cristal sobre las
  escaleras, 36 / 25,8 / **37,4**. A sombra 15 queda en 45-46,5, como pidió el coordinador (45-50). Los
  lucernarios del food court (22100 a sombra -4), fuera de la palmera: 110 y 95 / 59 y 57 / **102 y 94** en la
  437, 98 / 63 / **98** en la 448; la región entera de la 437 da 80,6 porque la copa ancha nueva de la palmera
  (ATR-213) tapa parte del cristal. El cielo de los huecos sigue igual: se leen por su forma, el cielo y las
  esquirlas.
- **Los huecos del lucernario (ATR-208).** Cada hueco cuesta lo mismo sea del tamaño que sea (sus 4 paredes y
  las 4 que corta en su celda), así que los nueve de la ronda 5 son ahora cuatro más grandes: el par del norte
  sobre el panel caído de la 2b, los cuatro paneles más cercanos a la vista de la referencia, el par del oeste y
  un cuadrado de cuatro al este. Los dos que iban como pareja simétrica a los lados de la cumbrera, fuera.
- **Las enredaderas (ATR-209, INT-80).** De 17 hilos finos a 7, y cuatro cortinas densas (22697, de dos caras)
  de largos distintos, de cara a la vista de la referencia: dos de los dinteles de las bahías de las escaleras y
  dos de la imposta de la galería norte. Enredadera por la cara sur de tres columnas.
- **Los charcos (ATR-210).** A 8 sobre el suelo, dos de los tres se dibujaban como peines negros a media
  distancia (el suelo ganaba la prueba de profundidad a franjas). Ahora a 64 sobre el suelo, con el tamaño del
  charco de la 2b.
- **Las columnas negras de la galería norte (ATR-211, INT-71).** Las caras de una columna, a 4 como mucho de su
  cara iluminada.
- **El quiosco volcado (ATR-212).** Se leía como una caja baja y se subía por el este (su borde bajo, a 4096,
  bajo el escalón). Ahora su borde alto va a la altura del quiosco, 10240, cae empinado hasta 6144, y sus caras
  bloquean (`W_BLOCK`), como siempre dijo DESIGN. Su toldo cuelga del borde alto, apoyado en el suelo. Las bandas
  del toldo del quiosco cerrado, 2048 más bajas: asomaban sobre el tejado como banderas.
- **La palmera del food court (ATR-213, INT-62).** Una sola copa ancha (22696, 1024 de ancho), un sprite de cara
  para que se vea entera desde todos lados, con el ápice sobre el tronco y las hojas abiertas más allá. Las tres
  copas de 512 y las cuatro hojas finas (se leían como espinas de pescado), fuera. El tronco, 3 más oscuro.
- **Las luces de la bahía de las escaleras (ATR-214, INT-73).** De las cuatro, una encendida (la cercana); el
  par del fondo, apagado y roto. El fondo es más oscuro.
- **El suelo del food court y el frente del macetero (ATR-215, INT-77, INT-78).** El suelo del food court y el
  de su lucernario, 3 más oscuros que su zona (era la superficie más clara del nivel); los frentes de los
  maceteros, a L 24 (+4) y la corteza, +3.
- **El damero del atrio (ATR-216, INT-74).** 22000 y 22001, nuevos: cuatro baldosas de 16 texels por lado en
  cada tile (eran dos de 32), a la misma densidad, con menos contraste; cada baldosa con su tono, el esmalte
  gastado, juntas con suciedad, marcas de zapatos; grietas finas que cruzan los bordes del tile y baldosas que
  faltan con el mortero a la vista. Con el mismo valor que el damero de antes (luma media 83; la primera versión
  de esta ronda iba a 106 y el suelo del atrio subía de 65 a 82 en la 438, más claro que todo lo demás). Bajo
  los huecos, el damero manchado (22692): marcas de agua y baldosas idas hasta la solera.
- **Las esquirlas colgantes (ATR-217).** 34 esquirlas eran una fila de carámbanos y 34 sprites con máscara.
  Ahora una o dos cuelgan de las barras en la mitad de los extremos de los huecos, translúcidas, más oscuras y
  rotas (22675, nuevo).
- **El macetero del atrio (ATR-218, FIX-166).** Sin maceta sobre la tierra y sin el agave suelto al lado:
  hierbas de la ROM en la tierra y la cara cubierta de enredadera (ROM 249) en el lado sur del borde.
- **El par con la referencia (ATR-207, capturas 646 y 647).** El punto 4 (-2700, 3800) mirando al norte, junto a
  `mallAbandonado.png` (solo para mirar). Se parecen el lucernario roto, gris azulado, arriba; los estandartes
  rojos; las escaleras paradas al fondo, en el centro; las barandillas de la galería, el damero y las
  enredaderas. No se parece el primer plano: el quiosco volcado, alto desde esta ronda (ATR-212) y a 920 al norte
  del punto (x -2944 a -2176, y 2240 a 2880), llena el centro de abajo, donde la referencia enseña el macetero y el
  suelo hasta las escaleras. Y la nuestra es más fría y más abierta: la referencia tiene un techo bajo sobre la
  arcada y un letrero de tienda a la izquierda. El quiosco no lo he movido: moverlo al este, o mover la cámara
  del par, lo decide el coordinador.

### Lo hecho: los vehículos

- **La furgoneta de reparto (VEH-219, EXT-2).** Seguía leyéndose como un turismo blanco con una caja encima.
  Ahora la carrocería llega solo hasta una cintura de 5632, bajo una caja a ras de sus lados y de su cola (8
  hacia dentro, antes 24/32: un reborde alrededor), con un faldón liso con los pasos de rueda (22690), una
  trasera baja de parachoques, matrícula y pilotos verticales (22689), una puerta de cabina delante en cada lado
  (22693) y el parabrisas arriba de una cara de cabina más alta, sobre un capó corto y bajo (22671).
- **La carcasa quemada (VEH-220, EXT-5).** En el punto 1 estaba aplastada a negro (caras a luma 12-15, el frente
  del capó a 2). La pintura, rehecha en ceniza y óxido con el hollín alrededor de las aberturas (22550-22556), a
  la sombra de los otros coches; los marcos de las ventanillas vacíos (22694) y un motor en el hueco del motor
  (22695). Las llantas quemadas (22673) y la mancha de quemado (22674), rehechas.
- **El coche rojo volcado del aparcamiento (VEH-221).** Boca abajo como los de la calle: 7936 de alto, las ruedas
  al aire sobre su borde de arriba y los extremos dados la vuelta (22691). Era un bloque de 4096 con los pasos de
  rueda como medios óvalos negros colgando y medio extremo estirado en cada punta.
- **La mancha de quemado (VEH-222).** De 64 a 112 sobre el asfalto, cada parche a su altura: a 8-14 se peleaba
  con el asfalto a franjas desde el punto 1.
- **Los coches volcados de la calle (VEH-223).** Los extremos de cada uno en la pintura de su lado (el lado gris
  azulado con los extremos de la librea azul; el crema, 22698, con los de la crema). El techo, a lo largo del
  coche, con los largueros siguiéndolo.
- **La calle se cruza otra vez (VEH-224).** El coche volcado que la ronda 5 puso delante de la parada está ahora
  al oeste del autobús, en el carril sur, a 620 del extremo del autobús y a 490 del bordillo norte: entre el
  autobús y DUKE DOGS la calle queda libre a lo largo de 2336 (x 832 a 3168). El autobús sigue en la parada.
- **Las capturas de los vehículos (VEH-225).** El lado del autobús desde la acera de enfrente y desde el inicio
  dando la vuelta, la trasera de DUKE DOGS desde el bordillo y el coche aplastado desde el pasillo norte, en
  las capturas 633 a 636 (y la furgoneta de tres cuartos por detrás y el coche rojo volcado, 637 y 638). Los pilotos de la trasera de DUKE DOGS (22672) se leen: una lente roja más clara con un
  bisel suave (24 colores; con 16 se fundían con el rojo del umbral).

### Lo hecho: el exterior

- **El autobús quemado (EXT-227).** Todas sus caras colgaban del cielo de la calle (el `W_ALIGNBOTTOM` de la
  calle las clavaba arriba): ruedas arriba y ventanillas en el suelo. Ahora cada cara cuelga de lo alto del
  bloque (`box()` en `recipes.py`, también la rama de las mitades); los coches volcados pierden de paso su
  pequeño desplazamiento.
- **El túnel (EXT-228, NEAR-177).** Los techos del paso inferior y de las bahías, a 18 (eran 24, por encima del
  20 de la prueba de los huecos, así que la pasada de luz no los tocaba); las zonas, 10 y 12 (eran 13 y 16).
- **NO ADMITTANCE (EXT-229, EXT-175).** El cartel, de 480 de ancho, centrado en un panel de la malla (y 18688):
  con 960 cruzaba dos paneles y el más cercano tapaba la mitad.
- **La ventana este de la lavandería (EXT-230).** Su cristal, 104 más al este, donde está ahora su ventana
  pintada (el frente del pilón de la ronda 5 cambió el desplazamiento de la fachada y dejaba una ranura negra).
- **VALU MART y los topes del muelle (EXT-231).** El nombre, de 1800 de ancho, desde justo encima de las
  cabezas de las puertas, con lo alto por debajo de -29000: se lee mirando al frente desde la calle de
  servicio. Los números de las puertas, en el panel de arriba de cada puerta. Los topes (22669): bandas grises
  laminadas con bordes claros, tornillos y una sombra de contacto abajo, sin el relleno negro.
- **El pilón y las ventanas de arriba de la lavandería (EXT-232, EXT-170).** El pilón sube hasta el cielo de la
  calle (no puede parar en el pretil: la pared de arriba de la puerta llega al cielo), así que lo alto lleva el
  nombre otra vez bajo un remate de TRIM. Las ventanas de arriba del frente, con el cristal del anochecer de la
  pared oeste (NEAR-196), en el sitio de las ventanas pintadas.
- **La llama suelta (EXT-233, EXT-19).** La única llama que quedaba ardía sola en el asfalto. Ahora arde en el
  hueco del motor de la carcasa quemada, y las marcas de neumáticos son quemado frío (22222).
- **El asfalto del inicio y del aparcamiento (EXT-234, EXT-12).** Grietas (22713), manchas de aceite, un trozo de
  línea de plaza borrada (22714) y un charco, sprites de suelo a 48 o más sobre el asfalto; hierbas en el
  bordillo. Solo sprites de suelo, sin sectores nuevos.

### Lo hecho: el interior

- **El mostrador de CONCESSION (FIX-199, FIX-168) y los mostradores elevados (FIX-201).** Un bloque elevado
  nunca mostraba su frente: sus propias paredes miran hacia dentro del bloque, y Build no las dibuja, así que se
  veía la pared de la sala. Ahora cada mostrador lleva su frente con `facing=`: CONCESSION y la taquilla del
  cine (y la cara del sector de la lámpara de FIX-165 sobre el mostrador, que cogía el yeso del mapa), PRIZES,
  los estantes de BYTE SHACK, el mostrador de B1, el del vídeo, el de la tienda de electrónica y los de las
  cocinas.
- **TOY BUNKER (FIX-200).** El bucle de FIX-163 se había invertido: cambiaba la textura de la sala mientras
  comparaba la mancha de luz con ella, así que rompía la sala y no la mancha. Ahora toda la moqueta de la sala
  está rota (la sala, la mancha de luz y los sectores de los muebles), y solo la luz marca la mancha.
- **Los monitores de B1 (FIX-202).** A sombra 1: la textura ya lleva la oscuridad, y a 10 sumaba un segundo
  oscurecimiento y el panel se leía como una losa negra (L 5,6).
- **El techo de ZAP ZONE (FIX-203).** 4 más oscuro (la sala y su mancha de luz, de 17 a 21): se leía 10 L por
  encima del suelo.
- **La mitad cercana de ZAP ZONE (FIX-204, ARC-35).** Una máquina de cambio contra la pared sur, al este de la
  puerta (un bloque que bloquea, con su frente nuevo, 22712); el hueco del techo, a la mitad cercana; los
  cristales del pinball, a la luz del suelo.
- **GAME OVER (FIX-205, ARC-24).** La cabina volcada de junto a la puerta, dada la vuelta (la misma planta), con
  la marquesina hacia la puerta: desde ahí se lee como una cabina y no como una cuña oscura. Un montón de tickets
  y un papel, delante del ZOLTAR, en el suelo que ve la captura 424; los cristales, a la luz del suelo.

### Los objetos, hechos sectores (MEA-238)

Como pide el brief (§3) y decidió el coordinador:
- **Farolas** (12; 14 cabezas): un poste de acero de 48 x 48, un agujero macizo (`holes=[...]`, no añade portales), y la
  cabeza (ROM 1061) un sprite de pared a 40 del poste, con la lente encendida debajo en las de la calle (cruzada:
  una cabeza por cada lado de la acera).
- **Buzones de periódicos** (2): un bloque de 192 x 160 y 6400 de alto, su frente con el dibujo de antes sobre su
  pintura azul (22711).
- **Taquillas** de la oficina de seguridad: un banco de 1056 x 192 del suelo al techo, un entrante macizo en la
  pared este (sin portales).
- **Caja de pago** del garaje: una columna de hormigón con la máquina al pie (22707), un entrante macizo de 192 x
  128 en la pared este.
- **Butacas del cine**: por fila, un bloque de asientos de 2816 de alto y un respaldo de 64 de fondo y 6144 de
  alto, con el dibujo de los respaldos en sus caras (sectores abiertos: el auditorio está lejos del atrio).
- **Cocinas**: las parrillas de la cocina de atrás, la parte de arriba de un bloque de acero en cada mostrador;
  el horno de PIZZA PALACE, la línea de TACO TERROR y la plancha de BURGER BLAST, bloques de 384 de fondo con el
  dibujo de antes en su frente (22708-22710).
- **Lo que ya estaba bien:** los objetos en vóxeles y las rejillas de las ventanas (C_GRILLE).

**El inventario** (`inventory.txt`, otra vez). **Aceptación: se cumple.** De los sprites planos que señalaba
MEA-238 no queda ninguno: las 12 farolas (LAMP_POST, 22209), los 2 buzones (NEWS_BOX, 22227), las 3 taquillas
(LOCKER, 22264), la caja de pago (PAY_STATION, 22450), las 5 tiras de respaldos (SEAT_BACKS, 22323), las 2
parrillas (GRILL, 4249) y el horno, la línea de tacos y la plancha del food court (22431-22433) salen de la
lista. Entra LAMP_HEAD (ROM 1061) ×14, las cabezas de las farolas, que el brief quiere como sprite sobre el poste
(el inventario las apunta en «starts» porque `lamp()` las pone desde ahí; son las de la calle, el aparcamiento y
la plaza). El resto de la lista son vóxeles, rejillas de ventana, carteles y decorado que el brief deja como
sprites. Total del mapa: 1002 sectores, 7948 paredes, 1547 sprites.

### El mapa (MAP-235 a MAP-237)

- **La lista de lo que cambia en el juego (MAP-235)** apunta ahora lo que la ronda 5 dejó fuera: el coche que se
  quitó, el giro de 20° (no 26-38°) y el traslado de unas 9000 unidades, los agaves del macetero de MEGAVOLT y
  si los carros bloquean (sí: el carro 22800 y el volcado 22811 tienen cstat 1).
- **La valla publicitaria (MAP-236)** tiene espalda: contrachapado del mismo tamaño mirando al sur (desde el
  solar y el tejado eran dos postes).
- **El rellano de la escalera (MAP-237).** Su cara al solar, en el hormigón del pretil (se leía como un pilar
  claro aparte).

### Lo que cuesta el atrio, por partes (ATR-208)

Captura 655. Punto 4 (-2700, 3800) mirando al norte, en el PC sin tope, a 1 jugador y con los cuatro jugadores
en el punto 4 mirando al norte; cada cifra, la mediana de 3 medidas de 2 s. Cada fila es una variante del mapa de
la 5b con una parte quitada, solo para medir (en el mapa no se ha quitado nada). Al lado, el modelo del escaneo
(`scansim.py`, el escaneo de portales del renderizador copiado en Python sobre el mismo mapa).

- **El atrio en sí cuesta poco.** Los huecos, el falso techo, las luces, las escaleras, los quioscos, los bancos
  y los sprites, cada uno, de 1 a 15 fps a 1 jugador (102 sin quitar nada). Lo más caro del atrio es la rejilla 3
  x 5 del lucernario: hecha un solo sector plano, 174.
- **Casi todo el coste son las tiendas que se ven a través de las galerías.** Con las tiendas de arriba
  cerradas, 209; con las de abajo, 231; cada tienda vista solo por su puerta, 281; solo los escaparates, 741.
  Los sprites apenas cuentan: de 684 a 324, un 3 %.
- **Por qué.** El escaneo del renderizador es plano (no mira alturas): desde el suelo del atrio entra en cada
  tienda de los dos pisos por cada ventana de su escaparate, y vuelve a entrar en la sala por cada bloque
  abierto de dentro (estanterías, cabinas, percheros, mostradores, las manchas de luz, los huecos del techo).
  Y `viswallcheck` buscaba en toda la lista de paredes visibles en cada llamada, así que el coste crecía con
  el cuadrado de lo que se ve. Los milisegundos seguían al número de comparaciones del modelo (1 ms más unos 3
  ms por millón). Los recuentos del modelo valen para comparar filas: el código C entraba unas 10 veces más,
  porque volvía a escanear lo que añadían los hijos de cada sector.
- **El arreglo, en el motor.** El coordinador lo arregla en su rama `perf-viswall` (solo
  `reality_render.cpp`; la imagen es la misma, píxel a píxel): `viswallcheck` mira solo las entradas de la
  misma pared, y el bucle de los hijos queda acotado. Cogido en `newep-mall` (`0d61d823c` y `bdd03deb6`) y
  compilado. Con el mismo mapa: el punto 4 a 1 jugador, de 102 a 737; los cuatro mirando al norte, de 27,1 a
  197 (5,1 ms el fotograma de las cuatro vistas; era 37); la mezcla a 4 jugadores, de 70 a 343 (tabla de fps, captura 654). **ATR-208, cerrado
  sin tocar el mapa**: el coordinador pedía 60 con los cuatro en el punto 4 en el PC. Las palancas del mapa
  (las luces, tubos, huecos y charcos de las tiendas como sprites, el lucernario en 3 sectores) no hacen falta,
  y las estanterías hasta el techo quedan descartadas en cualquier caso. La Series S la mide el coordinador.

### Lo que cambia en el juego

Con la ronda 5b cambia por dónde se anda y por dónde uno se cubre en estos sitios:
- **la calle se cruza otra vez** delante de la parada (VEH-224): el coche volcado que la ronda 5 puso delante de
  la parada está al oeste del autobús, en el carril sur, y entre el autobús y DUKE DOGS la calle queda libre a lo
  largo de 2336 (de x 832 a x 3168). El autobús sigue en la parada;
- **el quiosco volcado del atrio** bloquea por todos lados (ATR-212): su borde alto está a 10240 y sus caras
  llevan `W_BLOCK`, así que ya no se sube por el este;
- **las farolas** (12) son postes de acero de 48 x 48 que bloquean (antes, sprites de cara que bloqueaban: tapan
  lo mismo, ahora como un poste macizo), y **los buzones** (2), bloques de 192 x 160 y 6400 de alto (antes,
  sprites que bloqueaban);
- **las taquillas** de la oficina de seguridad y **la caja de pago** del garaje son entrantes macizos de la pared
  este (antes, sprites de pared);
- **en ZAP ZONE**, una máquina de cambio contra la pared sur, al este de la puerta (un bloque de 11264 de alto que
  bloquea);
- **las butacas del cine**: en cada fila, un respaldo de 64 de fondo y 6144 de alto, que bloquea como bloqueaba el
  sprite de antes, y un asiento de 2816 delante, que se sube;
- **las cocinas**: el horno, la línea de tacos y la plancha del food court son bloques de 384 de fondo contra la
  pared del fondo, dentro de las cocinas; las parrillas de la cocina de atrás, un bloque de acero de 512 sobre
  cada mostrador;
- **la llama** que ardía sola en el asfalto (EXT-233) arde ahora en el hueco del motor de la carcasa quemada:
  quema igual, en otro sitio;
- **Duke Match, para la alpha** (lo pidió el coordinador, B4): dos puntos de salida salen de detrás de puertas.
  El del auditorio quedaba detrás de la puerta de la tarjeta azul, y el del tejado del cine, detrás de la puerta
  que se cierra sola; los bots no abren puertas, y con la azul cerrada quedaban fuera 81 sectores. Ahora están en
  el extremo oeste de la calle (-8000, 18944) y en el solar de la lavandería (4992, 21440), los dos abiertos a la
  calle. Los dos de la galería (-3900, 1000 y 2300, -6900) ya no dejan caer al jugador a la planta baja: su z es la
  del ojo, la altura de un jugador sobre el piso de la galería (-34304), y no la del piso;
- **pequeños**: los huecos del lucernario son cuatro y no nueve, y no cambian el suelo; la cabina volcada de GAME
  OVER se ha dado la vuelta sobre la misma planta; el macetero del atrio pierde la maceta y el agave suelto
  (estaban en la tierra, a la altura del borde).
- **Lo que no cambia:** la ruta, los 6 secretos, los 50 enemigos, los objetos, las salidas y los puntos de salida
  de cooperativo. Comprobado contra el mapa de `9581cce95`: de los sprites de juego (jugadores, enemigos, objetos,
  llaves, interruptores) solo cambian los cuatro puntos de salida de Duke Match de arriba; los demás están en el
  mismo sitio, con la misma altura, ángulo y etiquetas, y siguen los 6 sectores secretos.

### Para la alpha (Duke Match)

El coordinador prepara una alpha del centro comercial para Duke Match. En Survival entra tal cual (lo decidió el
usuario): esta ronda no toca nada de Survival. Lo que toca al mapa y al pk3:
- **Los puntos de salida** de Duke Match, arriba en «Lo que cambia en el juego». El generador comprueba ahora que
  los puntos de Duke Match más el de la cabecera no pasan de 16: con 17 el juego se cierra al cargar. El mapa
  tiene 16.
- **Probado en Duke Match clásico** (`-c1 -q2`, dos jugadores, captura 658). Al cargar, los dos salen en el punto
  de la cabecera, así que la prueba lleva a cada jugador a un punto con su x, y y z, como hace el juego al
  salir, y mira dónde está 2 y 6 s después. En la galería oeste y la norte, el jugador queda encima de la
  cubierta (el ojo en -34560; la cubierta, de sprites de suelo, en -24576; el sector de abajo es el del atrio, y
  así debe ser). En el extremo oeste de la calle y en el solar, de pie en su suelo (768 y -256).
- **Las calcomanías del suelo** (manchas, basura, cristales, marcas de neumáticos, rejillas: unas 380), a 64 sobre
  su suelo; estaban a 8 o a 16. El renderizador redondea las alturas a pasos de 32, así que a 8 la calcomanía y su
  suelo salían a la misma altura y se peleaban (el parpadeo que vio el usuario). Las parejas de sprites que se
  pisan entre sí esperan a lo que diga el usuario, como el resto del pulido.
- **El nombre**: `STARLIGHT MALL ALPHA` en `dn64newepisode.txt` (sin paréntesis: la fuente grande los cambia por
  espacios). En la fila del mapa cabe: con los anchos de la fuente grande ocupa 219 y «HOLLYWOOD HOLOCAUST», 224.
- **El pk3 de verdad**: `pack.py` empaqueta ahora por defecto solo los mapas de `dn64newepisode.txt` y las
  texturas que usan (las paredes, suelos, techos y sprites del mapa, el cielo de su sprite de información, los
  fotogramas de una animación con el primero, y las fotos de la pantalla de niveles). Fuera quedan los mapas de
  prueba del kit, sus 21 texturas y 71 texturas del centro comercial que el mapa ya no usa: 451 archivos en vez de
  546, y cada PNG del pk3 se descodifica en cada arranque. `--all` (en `pack.py` y en `build_all.py`) lo empaqueta
  todo, para las pruebas del kit. El pk3 de la raíz va en el commit (el paquete de UWP lleva el de la raíz).
- **`LICENSES.txt`** apunta las opciones de `cc0_tex.py` de cada foto.
- **La foto de la pantalla de preparación** (tile 20334): no va. Una captura del centro comercial lleva tiles de
  la ROM por todas partes (paredes, lámparas, cristales), y nada con píxeles de la ROM entra en el repositorio
  ni en el pk3. Si el recuadro vacío molesta, el coordinador lo resuelve en el código (un recurso para los
  niveles sin foto, sin píxeles).

### Números

- **fps** (PC sin tope, 1920x1080, sin monstruos, mediana de 3 tiradas; captura 654). Con el juego de antes, la
  5b queda como la ronda 5: el inicio, 246 / 252; el punto 1, 253 / 270; el punto 4, 100 / 101; a 4 jugadores, la
  mezcla 71 / 70 y los cuatro en el punto 4 mirando al norte, 27 / 27. **Con el arreglo del motor**, lo que tenía un escaneo largo va de 3 a 7 veces más
  rápido. A 1 jugador: el inicio, 837; el punto 1, 944; el punto 2, 926; el punto 4, 679; los cristales del atrio,
  808; la azotea de la lavandería, 806. A 4 jugadores: el punto 1, 307; el punto 2, 438; la calle hacia el oeste,
  320; la azotea, 389; la mezcla, 343; el punto 4 en cuatro vistas, 247; los cuatro al norte, 199. El fotograma
  más lento a 4 jugadores tarda ahora 5 ms (era 37). Lo que ya era barato (el food court, GAME OVER, SUGAR RUSH,
  la azotea del cine, de 0,2 a 0,5 ms) apenas cambia: a esas cifras, la diferencia es ruido. Algunas tiradas
  salen más bajas porque había partidas de otras sesiones en la máquina; la mediana lo absorbe.
- **MEA-241** (captura 657): el inicio y el punto 1 tal cual, sin el autobús, y sin el autobús ni los dos coches
  volcados de la calle. A 1 jugador, 248 / 244 / 241 en el inicio y 263 / 269 / 263 en el punto 1: quitarlos no
  cambia nada. A 4 jugadores, 101 / 103 / 103 y 99 / 98 / 85 (tiradas de 85,8, 85,3 y 71; el modelo del escaneo no ve
  ninguna diferencia, así que puede ser otra partida en la máquina a la vez). Lo que el inicio y el punto 1 perdieron
  desde la ronda 4 no son esos coches: es el mismo escaneo del atrio, que desde ahí entra por la plaza en el
  mall (BYTE SHACK, SUGAR RUSH, las galerías) y en los sectores de los coches. **Con el arreglo del motor**,
  las tres columnas quedan igual: a 1 jugador, 846 / 846 / 834 en el inicio y 949 / 953 / 952 en el punto 1; a 4
  jugadores, 318 / 324 / 293 y 310 / 344 / 315, dentro del ruido de una máquina compartida. El 85 de antes no se
  repite. El autobús y los coches se quedan.
- **Filtros de textura**: todas las texturas nuevas o cambiadas pasan los filtros duros. Superficies, 138 de 141;
  letreros, 184 de 184; sprites, 82 de 110 (los objetivos, 80, 75 y 70 %). Dos de las nuevas tienen dos faltas
  suaves (las grietas del asfalto, 22713, y la línea de plaza borrada, 22714).
- **Regresión**, con el mapa final (captura 658): 50 muertos y 0 restantes; 6 de 6 secretos; la ruta normal
  entera; la escalera de la lavandería andando (de la base al tejado; el pretil para al jugador); y los puntos de
  salida de Duke Match movidos o arreglados (arriba, en «Para la alpha»).
- **El mapa**: 0 errores y los mismos 6 avisos; 1002 sectores, 7948 paredes y 1547 sprites (el de `9581cce95`:
  989, 7775 y 1578).
- **Luminancia** (capturas 648 a 650, cada celda una captura entregada; MEA-239: la 448 entra, una de cada par
  repetido, MEGAVOLT desde la cámara de la 370). Dentro, 37 de 44 celdas en 32-55; las vistas del atrio y de las
  galerías, con el damero corregido, en 43-52 (la 550, el atrio con los cristales, 51,1). Se salen (ronda 5 / 5b):
  GAME OVER desde el noreste (31,6 / 31,0), la fila de cabinas (31,3 / 31,4) y el ZOLTAR (31,2 / 29,9), como en
  las rondas 4 y 5; ZAP ZONE (35,3 / 31,4), por su techo 4 más oscuro (FIX-203, lo que pidió la revisión); la
  cocina de la pizza (60,3 / 57,6) y la palmera desde la cámara de la 448 (58,2 / 56,1), las dos más cerca que
  antes; y las butacas del cine (25,2 / 24,3), en un auditorio a oscuras. La luz de esas celdas, en la ronda 6.

### Queda para más adelante

- **VEH-226** (los arañazos del coche aplastado): pulido de la ronda 6, como decidió el coordinador.
- **ATR-207**: si el quiosco volcado se mueve al este para que el punto 4 enseñe el suelo hasta las escaleras,
  como la referencia (o se cambia la cámara del par). Lo decide el coordinador.
- **Los 6 avisos** de densidad de textura (un coche, la enredadera del macetero del atrio, un panel de BYTE SHACK,
  las rejillas del tejado y dos de las bahías de B1): ronda 6.
- **De la ronda 5 siguen pendientes:** NEAR-184, RING-187, EXT-153, TEX-158 y RING-198 (pulido de la ronda 6) y
  MEA-192 (cortar el camino del escaneo fuera si la Series S no llega a 60).

## Revisión gráfica, ronda 6: alturas, la azotea, la entrada, el parpadeo, la calle y los objetos

La ronda 6 sale de la prueba del usuario con la 5b (PC y Xbox, Survival incluido): «magnífico, pero agobia». Lo
que pidió, en el orden del coordinador: alturas generosas en todo el nivel, una azotea del centro comercial a la
que se sube, la entrada rehecha (las dos caras de una pared iguales, la puerta principal siempre abierta), una
pasada contra el parpadeo y los solapes (con comprobaciones en el generador), la calle y las aceras algo más
anchas con menos coches, y los objetos pequeños como los hace Duke (sprites de cara y bloques en vez de vóxeles).
Survival: nada a propósito. Si algo de esto choca con el brief o con la dirección de arte, manda la prueba del
usuario; lo que me desvío está junto al final, en «Dónde me aparto».

Lo que cambia el juego está junto, más abajo, en «Lo que cambia en el juego».

### Alturas

Duke tiene el ojo a 10240 sobre el suelo; una puerta pide 11264; el salto solo empieza con más de 14336 de hueco
y sube el ojo unos 16000, así que un salto entero sin darse en la cabeza pide unos 27300. Las salas de los mapas
de DN64 (los 34 de la ROM, solo los números de la geometría; área ponderada) tienen una mediana de 32768 (p10
17408, p25 24576, p75 58368); el 64,8 % del suelo de interior deja saltar entero. Las aberturas entre salas, una
mediana de 20480; las puertas abiertas, 15360 (p75 21504); los exteriores, del suelo al cielo, p25 78848 y
mediana 157696.

Toda la estructura del centro comercial es K = 1,75 veces más alta (`kz()` en `mall.py`, redondeado a 32, el paso
del renderizador): las dos plantas, los escaparates con sus huecos y sus dibujos (así las fachadas pintadas de
dos pisos siguen casando con sus puertas y ventanas de verdad), el atrio, el vestíbulo, el food court y el cine.
Los objetos (mostradores, estanterías, cosas del tamaño de una persona) conservan su tamaño. El garaje, el doble.

| Zona | Ronda 5b | Ronda 6 |
|---|---|---|
| Tiendas de la planta baja (suelo a techo) | 16384 | 28672 |
| Tiendas de arriba | 16384 | 28672 |
| Puertas de la planta baja | 14080 | 24640 |
| Puertas de arriba | 11520 | 20160 |
| Garaje B1 | 14336 | 28672 |
| Food court | 22528 | 39424 |
| Vestíbulo de la entrada | 28672 | 50176 |
| Atrio y galerías (suelo a alero) | 40960 | 71680 |
| Salas pequeñas (almacenes, oficinas) | 12288 | 21504 |
| Puertas de servicio | la del techo de la sala | 18432 |
| Cielo de fuera (sobre la calle) | 45056 | 114688 |
| Tejado de la lavandería, hueco para saltar | 10496 | 80128 |
| Azotea del centro comercial (nueva, a -75776), hasta el cielo | — | 38912 |

Lo que va detrás: el piso de la galería (L2) pasa de -24576 a -43008, y con él la z de los sprites de la
cubierta, las escaleras mecánicas (más largas, el mismo peldaño) y las escaleras; la rampa del garaje, más larga
(B1 a +30720); los puntos de salida de la galería, a la altura del ojo sobre el piso nuevo; el lucernario y el
atrio, en proporción. Comprobado con el informe de alturas (`mall_heights.py`): ninguna sala por donde se anda
queda con menos de 11264; las que no dejan saltar son huecos de cosas (cabinas, la máquina de cambio, el
ZOLTAR), y sobre los fogones de las dos cocinas, entre el aparato y la campana, queda un hueco de 9984 donde solo
se cabe agachado (era de 4864: no se cabía). Nadie se queda atascado: se sale agachado.

**El cielo.** Con el ojo por encima de un cielo parallax, las paredes de fuera que hay debajo desaparecen (lo
probé en el juego esta ronda). Así que el cielo de fuera está ahora por encima del ojo más alto que lo ve: el de
la azotea del cine en lo alto de un salto (-108672). SKYZ = -114688, múltiplo de 16384, para que los dibujos de
fachada pegados abajo sigan tocando el suelo. Por la misma regla del renderizador (una abertura de un sector de
fuera a uno cubierto dibuja su pared de arriba hasta el cielo de fuera) hay torres: sobre la entrada (lleva el
letrero), el pilón de la lavandería y el aparcamiento con su ala sobre la puerta del garaje; y los bloques del
anillo que se cierran (suelo = techo) son más altos que cualquier ojo.

**Las farolas.** Eran agujeros sólidos (ronda 5b, MEA-238), y las caras de un agujero suben hasta el cielo de su
sector: con el cielo de la 5b a 45056 eso era la altura de un mástil, pero con el nuevo subían siete pisos y la
cabeza flotaba allá arriba (se veía en las capturas de prueba del cielo, desde la azotea). Ahora cada poste es un
bloque de 48 x 48 y 45056 de alto (`pole_block()`, hecho al final como los agujeros), con la cabeza encima, como
en la 5b. Son 12 sectores más.

**Las texturas, con las alturas nuevas.** Al subir las paredes, algunas texturas ajustadas a la altura de su pared
se estiraron, y algunas caras estrechas y altas pasaron el área mínima del aviso de densidad. Arreglado:
- **la pared del garaje** (22260): ahora es de 128 x 128, con la franja B1 ↑ MALL en la mitad de abajo, donde
  estaba, y hormigón húmedo encima; puesta a 2048 x 1792, se queda en 16 unidades por texel, como en la 5b;
- **las columnas del paso subterráneo**: a 1024 de ancho, como sus paredes (estaban a 256: 2 unidades por texel,
  que no se avisaba porque eran más bajas);
- **los extremos de la persiana del garaje**: el carril, una vez cada 512 (sacaba texels cuadrados de los 128
  de fondo de la puerta, y con B1 más hondo quedaban a 32);
- **el respaldo de los bancos** (22723): de 64 x 64 a 64 x 32 (salía a 5,5 unidades por texel, más fino que las
  paredes de la ROM de al lado).

Se queda la pared del food court (857, a 37). La ROM guarda ese tile a media altura, así que DN64 lo dibuja a 32
en su tamaño propio. Es un dibujo del suelo al techo, como en la 5b: uno más pequeño pondría dos franjas azules
en la pared o descuadraría las paredes de las ventanas, que se alinean al techo.

### La azotea

La azotea del centro comercial se pisa: está a -75776 (el techo de la galería y una losa de 4096), con un pretil
de 1536 todo alrededor que bloquea (nadie se cae ni pasa a la azotea del cine, la salida). Sus bordes se unen a
lo que hay alrededor (la plaza y el jardín al sur, el vacío del anillo al oeste y al norte, la azotea baja del
cine y la del ala de servicio al este), así que el pretil es el remate de la fachada. Encima: el tejado elevado
del food court (bloquea), el cristal del lucernario sobre el atrio (un tejado a dos aguas de suelos inclinados
dentro de un bordillo, con los huecos oscuros), cinco equipos de aire acondicionado, rejillas, charcos y hojas.
Desde arriba se ve la ciudad, el cine y la calle; hay sitio para saltar en toda la azotea (38912 hasta el cielo).

**La escalera** sale de una puerta en la pared oeste del food court: dos tramos alrededor de un rellano (8 y 7
peldaños de 2048), un rellano arriba y una puerta al norte a la azotea; 27648 de techo en todo el hueco (un
salto entero). La caseta de la escalera es un agujero en la azotea a 128 de sus paredes. Un cartel EMPLOYEES
ONLY junto a la puerta y una luz rota en el rellano. La azotea baja del cine está ahora a la altura de la del
centro comercial (estaba a -43008, dentro del vestíbulo, que es más alto, con su cielo debajo del ojo).

### La entrada

- **La puerta principal, siempre abierta.** Las dos puertas de cristal eran puertas que subían (sectores de
  puerta); ahora son dos huecos abiertos para siempre: los marcos (jambas TRIM) vacíos, el cristal por el suelo a
  los dos lados y una hoja entera, marco incluido, tirada en las baldosas de fuera. No hay nada que abrir.
- **Las dos caras de cada pared, iguales.** Las tablas sobre el cristal (821 y 4428) eran sprites de una cara:
  desde la plaza, tablas marrones; desde el vestíbulo, cristal y nada (la queja del usuario: «puerta marrón por un
  lado y cristal por el otro»). Ahora son de dos caras, y también el aviso CONDEMNED: desde dentro se ven por el
  cristal. El hueco abierto de MEGAVOLT lleva tablas por las dos caras (desde la tienda se veía una reja).

### El parpadeo y los solapes

`tools/dn64maps/mapkit/checks.py` (nuevo) mira lo que el renderizador de DN64 dibuja mal en un mapa que por lo
demás es válido, con los umbrales sacados de los 34 mapas de la ROM (solo números: 2603 de sus 2747 sprites de
pared llevan cstat 16384, que el renderizador adelanta hacia el ojo, y los que no lo llevan están a 8 o más de su
pared; los sprites de suelo sobre un suelo, también con 16384). `validate.py` lo llama en cada generación y avisa.
Lo que comprueba y lo que encontró en el mapa de la 5b (`2589fc05e`):

| Comprobación | Qué es | 5b | Ronda 6 |
|---|---|---|---|
| wall_gap | sprite de pared a menos de 4 de su pared (se pelean) | 6 | 0 |
| wall_cut | sprite de pared que atraviesa una pared, mira hacia ella o sale del techo | 29 | 0 |
| flat_surface | sprite de suelo a menos de 64 de un suelo o techo | 16 | 0 |
| flat_flat | dos sprites de suelo que se pisan a menos de 64 | 110 | 0 |
| wall_wall | dos sprites de pared en el mismo plano que se pisan | 40 | 0 |
| size | sprites más grandes de lo que DN64 dibuja de su clase (p90 de la ROM x 1,25) | 31 | 28 |
| two_sided | paredes de dos caras con caras distintas | 0 | 0 |
| thin_faces | puertas, ventanas y paneles con dos caras distintas | 4 | 0 |
| back_face | sprites de una cara sobre un cristal o un hueco (por detrás desaparecen) | 13 | 5 |

- **Lo arreglado a mano**: el botón del garaje y los demás interruptores, el botón de salida y el panel de acceso
  del cine, a 8 de su pared (el kit los ponía a 1); la flecha del garaje, de 640 a 320 (2,5 veces el botón; el
  botón, 256, ya era el DIPSWITCH de la ROM); la cinta policial de la marquesina, en tramos entre las columnas (la
  atravesaba dos); los letreros de MEGAVOLT (de 2816 a 1792), KICKZ, FOOD COURT, STARLIGHT 6 de la plaza y del cine
  (de 2048-2560 a 1536); el hueco de MEGAVOLT con tablas por las dos caras.
- **Lo arregla el generador** (`settle_looks()` en `mall.py`, antes del pase de luz, con las mismas
  comprobaciones): los sprites de suelo que se pisan o que tocan un suelo, separados 64 (dos pasos del
  renderizador); los sprites de pared en un mismo plano, el de delante 6 más adelante (una fila sale alterna); los
  de pared a menos de 4, a 8; las tablas, persianas, carteles y vallas de una cara sobre un hueco, de dos caras; y
  los sprites de pared que se pasan de una pared hasta 160, estrechados lo justo. En esta generación: flat_flat
  95, flat_surface 32, wall_wall 37, wall_cut 14, back_face 8, wall_gap 6 (cada vez que se genera, se cuentan en
  un INFO).
- **Lo que queda, a propósito**: los 5 back_face son letreros y menús (el texto saldría al revés por detrás:
  como en la ROM, de una cara). Los 28 size: el pilón, el letrero STARLIGHT de la torre, la pantalla del cine y
  las vallas publicitarias, que son arquitectura; y letreros de tienda de 1,1 a 1,5 veces el p90 de la ROM, sobre
  fachadas 1,75 veces más altas que antes.

### La calle

- **Más ancha.** La acera de este lado, de 1024 a 1536; la calzada, de 2048 a 3072 (dos carriles de 1536 en vez de
  1024; la línea del centro sigue en y = 512 mod 1024, donde la pinta la textura); la acera de enfrente, de 768 a
  1024. Lo hace `widen_street()` sobre el mapa terminado: todo lo que está al sur de cada línea se mueve entero
  (enfrente, la ciudad y el anillo, 1792), y lo que cruza una línea se estira (son rectángulos). Detrás de la fila
  del sur, en la banda del anillo, el desplazamiento se recoge poco a poco hasta cero, así que las esquinas
  cortadas del anillo quedan donde las puso la guarda de distancia (62000). La esquina noreste del vacío de la
  azotea, un poco más cortada (C3 de 6144 a 8192) por lo mismo.
- **Menos coches en el aparcamiento**: fuera el sedán azul, el descolorido (con sus cristales) y el crema; quedan
  sus plazas vacías. En la calle siguen el autobús, DUKE DOGS y los dos volcados, ahora con más sitio alrededor.

### Los objetos

Los vóxeles se leían como montones de cubitos. Ahora, como Duke: lo redondo, sprites de cara (un dibujo que
siempre mira al jugador) y lo cuadrado, bloques. Arte original (`assets/newepisode/mall/src/tex_round6_props.py`,
22715 a 22725), sin píxeles de la ROM.
- **Sprites de cara**: los taburetes de los mostradores, las máquinas de chicles, las papeleras, los agaves, y
  las sillas del food court (de pie y tiradas).
- **Bloques**: los bancos (un asiento de listones a 2816, que se sube, y un respaldo a 5632 detrás); las mesas,
  una tapa redonda (un sprite de suelo visto por las dos caras) sobre un poste, para que las bandejas sigan
  encima. Se hacen al final de la generación, en el sector más pequeño que los contiene; si algo está a menos de
  32, se corren hacia delante o a un lado hasta quedar libres (los dos bancos de la plaza, 96). Dos, a mano: el
  del atrio oeste, de espaldas al macetero y fuera de los charcos de luz, y el de la parada, en y = 17648, porque
  su respaldo encerraba el sprite del cristal de la marquesina y porque el borde del asiento tiene que quedar a
  más de 163 (el radio con el que el jugador mira suelos y techos) del punto de salida del nivel: queda a 176.
- **La marquesina de la parada sube de 12288 a 16384** (los postes, el techo y el cristal). Con el banco como
  bloque, el jugador que nace a su lado tenía el asiento (2816) dentro de su radio: con el ojo 10240 por encima del
  asiento, el techo de la marquesina (un sprite de suelo a 12544) le quedaba por debajo del ojo y el juego lo
  ponía encima del techo, a -22469 en vez de -10240. Lo vieron la vista de inicio de la medida y la salida de Duke
  Match; con la marquesina a 16384 y el banco 48 más atrás, el jugador nace en el suelo.
- **Las dos variantes de las sillas** (sprite de cara o bloques, `MALL_CHAIRS=blocks`): las de bloques hacen falta
  28 sectores más y, para no tocar los postes de las mesas ni entre ellas, se corren hasta 500 de su mesa. Quedan
  los sprites de cara.
- **Los vóxeles siguen** detrás del interruptor: `MALL_PROPS=voxels` genera el mapa con los de la 5b. Capturas de
  las dos versiones desde el mismo sitio, más abajo.
- **Siguen siendo vóxeles**: los carritos (lo pidió el usuario), las cajas registradoras y los dispensadores de
  golosinas (no hay dibujo nuevo para ellos).

### La foto de la pantalla de niveles (tile 20334)

**No va en el pk3.** Las fotos de la pantalla de niveles viven en el repositorio principal, como las otras 72:
la 20334 es `levelthumbs/levelthumb_dn64_l34.png` (128 x 72, RGBA), declarada en
`splitscreen_levelthumbs.def`, y la pone el coordinador. Un tile de 20000 a 20399 definido en el def del pk3
chocaría con ese, así que el pk3 no define ninguno (`pack.py` mete la 20334 solo si hay un PNG con ese número en
`textures/`, y ya no lo hay). De aquí sale la cámara y una captura:

- **La cámara**: `dn64cam 0 3000 -53248 1536 108`. El atrio desde la galería del sur, a la altura del ojo,
  mirando al norte y un poco hacia arriba: la bóveda de cristal del lucernario, las dos galerías, la escalera
  mecánica en medio y el estandarte de STARLIGHT MALL. Encuadre como las fotos de DN64 (a la altura del ojo,
  casi horizontal, la sala que define el nivel llenando el cuadro), sin HUD, arma, mira ni contador.
- **La captura**: la vista entera de 1920 x 1080 reducida a 128 x 72 (captura 682). Lleva tiles de la ROM:
  con el pk3 de prueba que los pinta de magenta cambia el 5,2 % de la imagen (el interior de las tiendas detrás
  de los escaparates y tres cosas al pie de la escalera mecánica). Por eso no entra en este
  repositorio ni en el pk3; se la doy al coordinador en la carpeta compartida, y él decide.
- **La alternativa sin píxeles de la ROM** (captura 683): el letrero STARLIGHT MALL de la fachada desde muy
  arriba de la plaza (`dn64cam -512 11000 -40000 1536 100`), cortado al rectángulo 16:9 más grande sin tiles de
  la ROM (24, 8, 1872 x 1053). Dentro del corte, la captura real y la magenta son iguales píxel a píxel; la
  prueba es la captura 679. De catorce vistas probadas, solo esta y la azotea vista desde arriba (solo hormigón)
  salían limpias.

### Lo que cambia en el juego

- **Todo más alto** (arriba, en «Alturas»): se salta en todas partes donde se anda, también en las azoteas; las
  escaleras mecánicas y las escaleras son más largas; la rampa del garaje, también. Los enemigos, objetos y puntos
  de salida suben con su piso (la misma posición en su sala).
- **La azotea del centro comercial**, nueva: se sube por la escalera desde el food court (una puerta en su pared
  oeste, sin puerta que abrir). Arriba no hay enemigos ni objetos, ni salida; el pretil bloquea.
- **La entrada**: los dos huecos de la puerta principal, abiertos siempre (antes, puertas que había que abrir). Se
  ve y se dispara de fuera adentro.
- **La calle más ancha**: lo que está al sur del aparcamiento (la parada, la calle, la acera de enfrente, la
  lavandería, el solar, la ciudad de enfrente, la calle de servicio) se ha movido al sur con ella, 512 en la acera
  de este lado y hasta 1792 en la de enfrente; los enemigos, objetos y puntos de salida que hay ahí se mueven con
  ella y quedan en el mismo sitio de su calle o de su sala.
- **Tres coches menos** en el aparcamiento (menos sitios donde cubrirse).
- **Las farolas**, bloques de 45056 en vez de agujeros hasta el cielo: bloquean igual que antes.
- **Los objetos**: los bancos son bloques (el asiento se sube; el respaldo bloquea); las mesas, un poste que
  bloquea y una tapa por la que se pasa; taburetes, sillas, papeleras, máquinas de chicles y agaves bloquean como
  los vóxeles de antes.
- **La marquesina de la parada**, de 12288 a 16384 de alto, y su banco 48 más atrás: se puede subir al banco sin
  acabar encima del techo, y el jugador nace en el suelo.
- **Lo que no cambia:** la ruta, los 6 secretos, los 50 enemigos, los objetos (su sala y su sitio en ella), las
  salidas, los puntos de salida de cooperativo y de Duke Match (los mismos 18 sprites de jugador; solo se
  mueven con su piso o con la calle), Survival.

### Dónde me aparto

- **La foto 20334** no va en el pk3 (lo pidió el coordinador: va en `levelthumbs` del repositorio principal).
  Doy la cámara y una captura del atrio, que lleva tiles de la ROM, y una alternativa sin ellos.
- **Las mesas** no son sprites de cara: una tapa redonda (sprite de suelo) sobre un poste, para que las bandejas
  sigan encima.
- **Las cajas registradoras y los dispensadores de golosinas** siguen siendo vóxeles (no hay dibujo nuevo).
- **Los letreros grandes que son arquitectura** (el pilón, STARLIGHT en la torre, la pantalla del cine, las
  vallas) no se han reducido al p90 de la ROM; los de tienda entre 1,1 y 1,5 veces, tampoco.
- **La torre de la entrada** sube hasta el cielo: con el cielo nuevo, la pared sobre la puerta subía hasta él de
  todas formas (regla del renderizador), así que es una torre con el letrero.

### Números

- **fps** (PC sin tope, 1920x1080, sin monstruos, mediana de 3 tiradas alternadas; captura 680). Las dos
  columnas con el juego de `newep-mall` (con el arreglo del motor); «5b», el mapa de `2589fc05e`. Lo que pidió
  el coordinador: el punto 4 a 1 jugador, 705 / 714; el punto 4 a 4 jugadores en cuatro vistas, 244 / 229, y los
  cuatro mirando al norte, 197 / 198 (5,0 ms, el peor caso, igual); la mezcla, 340 / 306.
  - **Dentro, igual o mejor**: el atrio, los cristales, el food court, GAME OVER, SUGAR RUSH y la azotea del
    cine, de -1 a +5 %.
  - **Fuera cuesta más**: a 1 jugador, el inicio 841 / 641 (-24 %), el punto 1 951 / 732 (-23 %), el punto 2
    970 / 779 (-20 %), la azotea de la lavandería 865 / 713 (-18 %) y la calle hacia el oeste 2141 / 1991 (-7 %).
    A 4 jugadores, de -10 a -18 %: el punto 1 264 / 231, el punto 2 437 / 365, la calle 318 / 260 y la azotea
    386 / 343. Las paredes de fuera son 1,75 veces más altas y la calle más ancha: en cada vista se dibuja más.
  - Lo más lento sigue siendo los cuatro en el punto 4 (198 fps, 5,0 ms); nada de fuera baja de 231 a 4
    jugadores. La Series S la mide el coordinador.
- **Regresión**, con el mapa final (captura 681): 50 enemigos muertos y 0 restantes (los 4 que quedaban en la
  primera tirada estaban sobre el suelo de sprites de la galería, encima del atrio: la prueba los buscaba a la
  altura del suelo de su sector, 43008 más abajo; ahora va a la altura del enemigo); 6 de 6 secretos; la ruta
  normal entera hasta el final; la escalera de incendios de la lavandería y la subida a la azotea, andando (de la
  puerta del food court al pretil); los puntos de salida de Duke Match en la galería y en la calle; el inicio,
  en el suelo (z -10240).
- **El mapa**: 0 errores y 9 avisos (los 6 de la 5b, la pared del food court y los dos resúmenes de las
  comprobaciones nuevas); 1112 sectores, 8844 paredes y 1548 sprites (el de `2589fc05e`: 1002, 7948 y 1547).
  El pk3 lleva newep1.map, 433 texturas y 5 modelos de vóxel (eran 12); ningún tile de 20000 a 20399.
- **Capturas** 659 a 683: las vistas nuevas (la entrada, la azotea y su escalera, la calle, el garaje, el
  atrio, 659 a 674), los objetos en sus tres versiones desde el mismo sitio (675 y 676), la parada con el inicio
  (677), la subida a la azotea andando (678), la prueba de la alternativa sin la ROM para la foto 20334 (679),
  la tabla de fps (680), la regresión (681), y la foto del atrio y la alternativa a 128 x 72 (682 y 683).

### Queda para más adelante

- **De la 5b siguen pendientes** (la ronda 6 fue la prueba del usuario, no el pulido que estaba previsto):
  VEH-226 (los arañazos del coche aplastado), NEAR-184, RING-187, EXT-153, TEX-158, RING-198, ATR-207 (el
  quiosco volcado del par con la referencia) y la luz de las celdas de luminancia que se salían; MEA-192 lo
  decide el coordinador con la cifra de la Series S.
- **La luminancia** no se ha vuelto a medir: con las salas más altas, la luz del pase es la misma, pero las
  paredes ocupan más de cada vista.
- **Los avisos de densidad de la 5b** (un coche, la enredadera del macetero, un panel de BYTE SHACK, las rejillas
  de los equipos de aire acondicionado, ahora también en la azotea nueva, y dos de las bahías de B1) siguen; y el
  de la pared del food court, que se queda a propósito.
- **Los 28 letreros grandes**: si el usuario los quiere al tamaño de los de la ROM, se reducen los de tienda (los
  de arquitectura no tienen sentido más pequeños).
- **Las cajas registradoras y los dispensadores de golosinas** siguen siendo vóxeles: si se quieren como sprites
  de cara, hace falta dibujo nuevo.

## Revisión gráfica, ronda 6b: lo que dice el usuario jugando la 6

El usuario juega la ronda 6 en el PC con la herramienta de informes del juego; el coordinador los pasa uno a
uno y van juntos en la 6b.

### Informe 1: la entrada, la fuente y las columnas

> «la entrada del centro comercial queda demasiado obstaculizada por la fuente y quizás por las columnas
> delgadas. Me gusta la fuente, es solo que está demasiado cerca de la entrada»
> (`dn64cam -1743 12671 -9168 1692 77`, la plaza delante de la entrada).

Lo que había: la fuente (un aro de 1792 de ancho) en el eje de las dos puertas, con su borde a 64 de la
marquesina y a 1088 de la fachada, en una plaza de solo 3008 de fondo. Dos de las cuatro columnas de la
marquesina estaban delante de las puertas (la de x -1408 dentro del hueco oeste, -1536..-640; la de 256, en el
este, -512..384), y la cinta policial cruzaba los tres vanos, también el de las puertas.

- **La fuente, a la mitad oeste de la plaza**: centro en (-2560, 11328), antes (-512, 11264). Queda entera al
  oeste de las puertas, delante de los cristales tapiados, y fuera del camino que va del aparcamiento a la
  entrada. Igual que antes: el aro se pisa, la pila vacía con hojas y escombros, el pedestal, el ruido de agua.
  Más al sur no cabe (el aparcamiento empieza en 12288), y más lejos al oeste ya es el jardín.
- **Las columnas enmarcan las puertas**: siguen siendo cuatro (EXT-6), en x -3072, -2048, 896 y 1920. Las de
  dentro quedan a 384 y 512 de los huecos, en los bordes del pasillo del aparcamiento (-2048..1024): el vano de
  las puertas tiene 2944 libres.
- **La cinta policial**, solo en los dos vanos de los lados; el de las puertas, abierto.
- **El macetero de la palmera del oeste y su banco** dejan sitio a la fuente; quedan el macetero del este y su
  banco, que ahora mira a la plaza abierta. La papelera del oeste se corre a (-3328, 10432), fuera del aro. La
  cámara de seguridad de la marquesina apunta a la fuente en su sitio nuevo (ángulo 940, inclinación -12).

**Lo comprobado:**
- 0 errores y los mismos 9 avisos; las comprobaciones de aspecto pasan: las mecánicas se resuelven solas (dos
  más, los dos sprites de debajo de la marquesina, que bajan 64) y quedan los mismos dos resúmenes (28 grandes,
  5 de una cara). 1108 sectores, 8814 paredes y 1542 sprites (eran 1112, 8844 y 1548). Las variantes
  `MALL_PROPS=voxels` y `MALL_CHAIRS=blocks` también se generan sin errores.
- Fuera de la plaza, el mapa es igual sprite a sprite: los 50 enemigos, los objetos, los 18 puntos de salida.
  Dentro de la plaza solo se mueve la decoración; el punto de salida de delante de las puertas (-512, 10000)
  sigue donde estaba.
- Andando en línea recta desde el aparcamiento (y = 13400) por cada puerta, sin desviarse: por la oeste hasta
  y = 6253 y por la este hasta y = 3876, dentro del vestíbulo.
- Capturas 684 (antes y después desde la cámara del informe, desde el aparcamiento en el eje de las puertas y
  desde arriba) y 685 (las dos caminatas y lo que ve la cámara de seguridad).

**Lo que cambia en el juego:** la fuente está en el oeste de la plaza y no en el eje de la entrada; dos columnas
de la marquesina se mueven a los lados de las puertas; hay un macetero con palmera y un banco menos en la plaza
(menos sitios donde cubrirse delante de la entrada). No cambian los enemigos, los objetos, los secretos, la ruta
ni los puntos de salida.

(La cinta de los dos vanos de los lados que queda arriba ya no está: la quita el informe 2.)

### Informe 2: la cinta policial

> «quita también estas tiras de police line do not cross ya que da la sensación de que no se puede pasar pero
> encima sí se puede por lo que genera incomodidad» (`dn64cam -2067 11150 -12656 1620 46`, la marquesina).

Lo que había: tras el informe 1, dos tramos de cinta (el tile 930 de la ROM, POLICE LINE) entre las columnas de
los vanos de los lados. Decían «no se pasa» donde sí se pasa.

- **Fuera la cinta**: no queda ninguna en el mapa. En ningún sitio cierra el paso de verdad, así que en ningún
  sitio tiene sentido. Siguen el aviso THIS BUILDING CONDEMNED, los tablones y el contrachapado de los
  escaparates.

### Informes 3 y 7: las escaleras

> «Estas escaleras es como que tienen un aspecto muy desagradable, repitiendo patrón una y otra vez. No es la
> forma en la que se suelen hacer las escaleras en Duke Nukem creo» (`dn64cam 8293 9622 20793 914 131`, la
> escalera del garaje).
>
> «a estas escaleras les pasa lo mismo ... creo que Duke Nukem de hecho no suele hacer "escaleras" en el techo,
> suele hacer los techos más horizontales quizás aunque la altura deje de ser constante»
> (`dn64cam 1627 -11675 -52883 929 45`, la escalera de servicio).

Lo que había: cada peldaño era un sector con su techo un peldaño más arriba, así que el techo bajaba en escalera.
Además el kit empieza la textura de nuevo en cada sector: en las paredes de los lados, cada peldaño repetía la
misma franja de 150 a 300 de ancho, y con el techo escalonado subía por la pared una escalera de franjas.

Cómo hace las escaleras la ROM (sus 34 mapas, solo números: 31 tramos de 5 peldaños o más en 13 mapas): 8 bajo un
techo plano, 2 bajo unos pocos techos planos, 4 bajo un techo inclinado y 17 escalonados. En el 67 % de las juntas
entre peldaños, la textura de la pared sigue sin cortarse. Los peldaños suben 2048 y tienen 256 de huella
(medianas); la tabica suele ser el 802 o la tira de remate 756.

- **Una función nueva en mall.py, `flight()`**: un tramo recto bajo un techo plano, o bajo unos pocos techos
  planos donde algo queda encima de una parte del tramo. Las paredes de los lados son una sola superficie: cada
  una sigue el desplazamiento de la textura donde lo dejó la anterior y, como todas cuelgan del mismo techo plano,
  la textura casa también en vertical. Tabica: la tira 756 de la ROM, por número.
- **Las cuatro escaleras del centro comercial**:
  - la del garaje (del vestíbulo al vestíbulo de los ascensores), bajo el techo del vestíbulo;
  - la de servicio (de la cocina al food court) y la de atrás (del almacén de SPIN CITY a la galería), bajo el
    techo de la galería;
  - la de la azotea: el tramo A bajo la altura de la galería en sus dos primeros peldaños (los que quedan bajo el
    borde del tejado alrededor de la caseta) y bajo el techo del rellano de arriba en el resto; el tramo B, entero
    bajo ese techo.

  La altura libre ya no es la misma en todos los peldaños, pero nunca es menor que la de antes.

### Informe 4: el garaje

> «Haz el garaje 2-3 veces más grande en área, ya que la altura ya está bien pero se siente demasiado pequeño»
> (`dn64cam 9756 12952 20572 791 81`).

- **La nave se alarga hacia el oeste**, bajo la plaza y el aparcamiento, hasta el borde oeste del aparcamiento:
  2,1 veces la planta. La altura es la de la ronda 6. Hacia el sur no puede crecer: allí está la calle, que
  `widen_street` estira al final de la construcción (y con ella, coches y pilares).
- Siguen las dos filas de plazas y el carril. Los pilares quedan en una retícula de seis columnas, las secciones A
  a F de oeste a este; las D, E y F tienen texturas nuevas (22004–22006). Las plazas nuevas llevan los números 19 a
  36, también texturas nuevas (22228–22245). Hay 7 coches más aparcados, con los charcos de luz libres, y un NO
  LOITERING en la pared oeste nueva.
- **El refugio antiaéreo (secreto)** estaba detrás de la antigua pared oeste. Ahora es un bloque de hormigón en
  medio de la nave, con 128 de hormigón alrededor y su cara agrietada hacia la parte antigua. Se entra igual: con
  un cohete a la bombona.
- **Dos de los cuatro enemigos de la nave pasan a la mitad oeste**, para que no quede vacía: un LIZTROOP de
  (10752, 14336) a (-4096, 14336) y un PIGCOP de (8192, 15104) a (-1280, 12928).
- **Inicios de Duke Match**: los dos del garaje siguen donde estaban, (6000, 14000) y (11500, 13800).
  **Survival**: el mapa no tiene puntos propios; el juego los saca solo de los sectores, y en el garaje más
  grande hay más sitios donde elegir.

### Informe 5: los hastiales del atrio

> «Esta pared la verdad es bastante fea, repetitiva y vacía ... ahora es una cosa con forma triangular cutre y
> fea. No es que quiera tanto que lo llenemos de detalle sino que lo hagamos mejor diseñado como sería en un
> centro comercial de verdad» (`dn64cam -1023 29 -9837 485 201`, el hastial sur sobre el hueco del vestíbulo).

Lo que había: en los dos extremos del lucernario, el triángulo bajo el tejado a dos aguas era la pared del sector
con una textura estirada. En el norte era la de la viga.

- **Una viga de alero de acero** cruza el atrio en cada extremo del lucernario: una franja de 128 de fondo cuyo
  techo, la cara de abajo de la viga, queda 256 por debajo del alero.
- **Sobre la viga, el hastial acristalado** (22195): el vidrio armado y los montantes del lucernario (cada 512)
  bajan hasta la viga, con la cara de la viga, sus pletinas y tornillos al pie. Un cristal falta y dos están rotos.
- **Debajo de la viga sur**, sobre el hueco del vestíbulo, un frente revestido de paneles grandes (22196) con el
  reloj del centro comercial (22197), parado a las cuatro y veinte.
- Desde la bahía de las escaleras mecánicas se ve el dorso de la viga norte.
- Las dos cortinas de hiedra del norte cuelgan ahora de la cara de abajo de la viga, un poco más bajas, y los
  huecos rotos del lucernario quedan a 64 de las vigas.
- **El food court no tiene tejado a dos aguas** (su techo es plano): no hay hastial que arreglar.

### Informe 6: los colores

> «el color con líneas azul cian es muy infantil y cutre, queremos algo más realista, quizás no tan colorido.
> Noto algo parecido con el patrón de cuadros blancos y rojos que hay en esta imagen y en otros lugares»
> (`dn64cam -1386 14250 -9185 1709 142`, la fachada desde la calle).

- **La fachada** (22205): sin la banda turquesa. Paneles de hormigón prefabricado de 1024 × 1024, gris cálido
  envejecido, con una junta rehundida alrededor de cada panel, un despiece a media altura, chorretones y suciedad
  bajo las juntas.
- **Los toldos**: la cenefa (22060) y la parte de arriba (22061) de todas las marquesinas y quioscos (BIG BITE, el
  quiosco cerrado, el volcado y la marquesina de la entrada) son ahora de lona lisa descolorida, marrón oliva
  apagado, con el dobladillo más oscuro, manchas y desgarros. Antes eran de cuadros rojos y blancos. Lo mismo el
  toldo del camión DUKE DOGS (22595), que tenía festón rojo y blanco.
- **Una revisión de todas las texturas que se ven**, ordenadas por cuánto color fuerte tienen. Las decorativas que
  parecían de dibujos animados se apagan sin cambiar el dibujo:
  - la banda roja y amarilla de los mostradores del food court (22307);
  - el mostrador (22320) y las butacas (22323) del cine;
  - las rayas rosas y blancas de la tienda de caramelos (22281), menos contrastadas, como papel pintado viejo;
  - el zócalo rojo de la juguetería (22420), la banda de la caseta del aparcamiento (22385) y la barrera (22386);
  - los taburetes del diner (22715) y los bordes amarillos de los peldaños de las escaleras mecánicas (22090);
  - la banda B1 del garaje (22260), que es señalización: apagada, pero se queda.

  Carteles, pósteres, coches y máquinas recreativas conservan su color.

### Informes 8 y 9: los escaparates y OPTICS

> «estas texturas y patrones se ven realmente feas, son muy desagradables, no está a la altura de la calidad
> visual y artística de Duke Nukem» (`dn64cam 1550 -2511 -9953 1958 111`).
>
> «estos patrones son los mismos que los de la nota anterior ... cámbialo por otra cosa con mejor diseño, de hecho
> igual puedes hacer una tienda más o un pasillo o espacio jugable aquí» (`dn64cam -2412 -96 -12669 1247 107`).

Lo que había: los frentes de las dos plantas de las galerías eran una sola textura pintada por tramo (22150–22165),
con escaparates, persianas y rótulos dibujados y repetidos de tramo en tramo.

- **Cada tienda, su frente**, en todas las filas, planta baja y galería:
  - **El fondo** sigue siendo una textura por tramo, pero ahora solo lleva el marco: dos pilastras biseladas, el
    zócalo, el dintel, el tablero del rótulo de cada planta y el canto del forjado. El vidrio de las dos plantas
    queda oscuro y vacío. Tres materiales: hormigón (oeste), acero (este) y piedra (norte).
  - **Las piezas de la ROM, por número**, van como sprites de pared delante del vidrio, donde no hay ventana ni
    puerta de verdad:
    - la persiana enrollable (3883) bajada, o a media altura sobre estanterías a oscuras (4193);
    - vidrio translúcido (503) sobre un interior en penumbra: neveras (4181), cajas (3939) o estantes (866);
    - tablones (4428) o dos tableros de contrachapado (821 y 822, uno con pintadas), con un póster encima
      (3585, 3586, 3587, 3590, 3760, 3770, o GRAND OPENING, 4553);
    - una reja de tela metálica (962, dos hojas) sobre la oscuridad (4196).

    Son 42 plantas de tramo en la tabla.
  - **Un rótulo por tienda en su tablero**: 26 placas nuevas (22166–22183 y 22187–22194), cada una de un color
    apagado distinto, con letras pintadas o de vinilo a la medida del tablero. A dos les falta la última letra (se
    ve su huella sin descolorar). Las tiendas que ya tenían rótulo propio dentro lo llevan también fuera, y TOY
    BUNKER e IRON PUMP conservan el suyo.
  - **Los interiores tras el vidrio se quedan oscuros**: el paso de luz ya no cambia la sombra de los sprites de
    pared que piden la suya (`S_NOSHADE`).
- **OPTICS, una tienda donde entrar**:
  - Está en el tercer tramo de su fila, en la planta baja del oeste, y se saca del lado este de SPIN CITY: 1472 ×
    1344, con 64 de pared alrededor.
  - El frente es ventana, puerta y ventana.
  - Dentro: dos paneles de monturas en ganchos (22184), con un tercio de los ganchos vacíos; la tabla de optometría
    (22185); dos vitrinas a los lados del pasillo (22186), una con el cristal roto por el suelo; moqueta (4277 de
    la ROM) y paredes de panel como SPIN CITY.
  - Su luz sobre el pasillo todavía funciona; un fluorescente junto a las monturas está muerto, y hay algo de
    escombro.
  - TOY BUNKER pierde la ventana que tenía sobre ese tramo (de -1032 a 8). En Build una pared tiene un solo sector
    detrás.
  - SPIN CITY queda más pequeña: las cubetas del norte se acortan y su LIZTROOP pasa de (-5900, 200) a
    (-5300, 400).

### Informe 10: el cartel de fuera de servicio y los conos

> «este cartel está raro como de pie» (`dn64cam -795 -1410 -9975 1600 24`, el pie de la escalera mecánica
> oeste).

- **El OUT OF ORDER** era un sprite de cara en el suelo: giraba con la vista, y el dibujo de la ROM es un cartel
  colgado torcido. Ahora va pegado con cinta al panel interior de la barandilla oeste, al pie, donde pega un
  cartel torcido. Sobre la escalera no se tiende nada, porque se sube andando.
- **Los conos**:
  - El cono de la ROM (978) acaba en dos filas oscuras opacas, una sombra tan ancha como todo el tile (48 texels):
    bajo cada cono se veía una barra negra.
  - El primer arreglo, hundir el sprite en el suelo, no la tapa: el renderer DN64 pinta un sprite de cara plano en
    la pantalla, a la profundidad de su centro, así que el suelo no lo recorta.
  - Ahora los conos son del propio centro comercial: el 22198, original. Es naranja algo apagado, con un solo
    collarín reflectante gris, rozaduras y una base que no sobresale del pie; no hay nada debajo.
  - Son los 10 conos del mapa: 2 en la escalera mecánica, 3 en la calle y 5 en el garaje.

### Informe 11: el botón

> «este botón es muy grande» (`dn64cam 12370 11464 20722 1603 79`, el interruptor de la puerta de la rampa).

- **El interruptor de la puerta** (DIPSWITCH) medía 256 × 256 y estaba sobre la banda roja B1, tapando su 1 y su
  flecha.
  - Ahora mide 192 × 192: de los 36 DIPSWITCH de la ROM, 19 miden 256 y 12 miden 192.
  - Está en el hormigón liso del portal de la rampa, junto a la puerta, con su centro a 512 del suelo (la mediana
    de los interruptores de la ROM).
- **La comprobación de tamaños, más estricta con los interruptores**: un interruptor en sprite de pared no puede
  pasar de la mediana de la ROM para ese tile, sin margen (`ROM_SWITCH_MEDIAN` en `checks.py`). Antes el límite
  era el percentil 90 de su tipo con un 25 % de margen, y este botón cabía.

### Informe 12: los pilares

> «estas bandas amarillas y negras da la sensación de que parpadean, no sé por qué, igual es cosa mía»
> (`dn64cam 6175 13917 20741 1265 146`, los pilares del garaje).

No es cosa suya: unas diagonales finas y muy contrastadas (4 texels) brillan al moverse con el muestreo sin
filtrar del renderer.

- **Los pilares del garaje** (22441–22443 y los nuevos 22004–22006):
  - Una sola imagen en toda la altura (32 × 256, para 256 × 2048, alineada abajo). La de la 5b medía 1024 y
    repetía dos veces la banda, la letra y el pie a rayas.
  - La banda de la sección, con su letra y B1, a la altura de los ojos.
  - Las rayas del pie, de 8 texels (64 de ancho) y no de 4, más apagadas, como el tile de peligro 355 de la ROM.
  - Las caras laterales llevan solo el hormigón y el pie a rayas (22003), sin letra.
- **Los EXIT de los pilares**: más pequeños (160) y centrados en la cara, sobre la banda.
- **El peine del pie de las escaleras mecánicas** (22092): su franja amarilla eran dientes de 2 texels y también
  brillaba. Ahora es un borde amarillo apagado y liso, gastado hasta el acero.

### Lo comprobado (informes 2 a 12)

- **El mapa**: 0 errores y los mismos 9 avisos que antes de esta tanda. Tiene 1158 sectores, 9271 paredes y 1706
  sprites; con el informe 1 eran 1108, 8814 y 1542. Las variantes `MALL_PROPS=voxels` y `MALL_CHAIRS=blocks`
  también se generan sin errores. El pk3 de la raíz es el mismo con el que se hicieron las pruebas en el juego, y
  no define ningún tile entre 20000 y 20399.
- **Andando en el juego (PC)**:
  - La escalera del garaje se baja desde el vestíbulo hasta el vestíbulo de los ascensores (suelo 30720) y se sube
    de vuelta.
  - La de servicio se sube desde la cocina hasta el food court (suelo -43008) y se baja de vuelta.
  - La de la azotea se sube como en la ronda 6.
  - Desde el atrio, por la puerta de OPTICS, se llega hasta dentro de la tienda.
  - Por el garaje, hacia el oeste, se recorre la mitad nueva.
  - El interruptor de la puerta de la rampa la abre, y se pasa por ella.
- **La regresión**:
  - La prueba de limpiar el nivel mata a los 50 enemigos y llega a la pantalla del final; el nivel sigue teniendo
    6 secretos.
  - La ruta (las puertas, las tarjetas y los ascensores hasta el botón del final) llega a la pantalla del final.
  - Los 6 secretos se alcanzan como en la ronda 6, con el mismo mensaje en cada uno; el del refugio, ahora en
    medio del garaje, igual.
  - Los inicios de Duke Match de la galería y de la calle cargan donde deben. Los dos del garaje no se mueven y
    quedan lejos de pilares y bloques.
- **Fps a 4 jugadores en el PC** (sin tope, mediana de 3 tiradas, antes = el mapa del informe 1):
  - Fuera del centro comercial, como antes: el aparcamiento 302 → 289 (-4 %), la calle 405 → 409, la calle hacia
    el oeste 298 → 286 (-4 %), la azotea de la lavandería 354 → 371.
  - Dentro, de un 6 a un 9 % menos, donde están los escaparates nuevos (cada pieza de una tienda es un sprite de
    pared): la mezcla 314 → 287, el punto 4 235 → 221, los cuatro en el punto 4 mirando al norte 200 → 185 (el
    peor caso, 5,4 ms), la galería oeste con OPTICS 251 → 228 y la vista del informe 9 413 → 375.
  - La mitad oeste nueva del garaje, 1111 (antes ese punto quedaba fuera del garaje).
  - Una tirada suelta de la calle hacia el oeste dio un 20 % menos (238); las otras dos, 286 y 292, y la imagen
    es la misma en los dos mapas: era ruido.
- **Capturas** 686 a 699:
  - un antes y después por informe, desde la cámara de cada informe y algunas vistas más (686 a 696);
  - las caminatas (697);
  - la tabla de fps (698);
  - la regresión (699).

### Lo que cambia en el juego (informes 2 a 12)

- **El garaje es 2,1 veces más grande**, hacia el oeste. Dos de sus enemigos se mueven a la parte nueva: un
  LIZTROOP de (10752, 14336) a (-4096, 14336) y un PIGCOP de (8192, 15104) a (-1280, 12928).
  - El refugio (secreto) es ahora un bloque en medio de la nave; se entra igual.
  - Hay más coches aparcados y más pilares donde cubrirse.
  - Los inicios de Duke Match del garaje no cambian; Survival encuentra más sitios en él.
- **El interruptor de la puerta de la rampa** es más pequeño y pasa de la pared del garaje, en (12544, 10752), al
  portal de la rampa, 512 más al este y junto a la puerta: en (13056, 10752), a 512 del suelo. Abre lo mismo.
- **OPTICS se puede visitar**: es una tienda nueva sin enemigos ni objetos.
  - TOY BUNKER pierde la ventana de -1032 a 8.
  - SPIN CITY es más pequeña y su LIZTROOP pasa de (-5900, 200) a (-5300, 400).
- **Las escaleras** tienen el techo plano: la altura libre cambia de un peldaño a otro, pero nunca es menor que
  antes. Se suben igual.
- **En el atrio**, las vigas de los extremos del lucernario y el frente del reloj son arquitectura alta: no se
  alcanzan. Las dos cortinas de hiedra del norte cuelgan más bajas, aunque siguen lejos del suelo.
- **Ya no hay cinta policial** en la entrada.
- **Los conos** siguen bloqueando y recibiendo disparos como los de la ROM, pero una explosión ya no los prende:
  el juego quema el cono por número de tile, y estos son otro tile.
- No cambian los 50 enemigos (salvo esos tres que se mueven), los objetos, los 6 secretos, la ruta ni los puntos
  de salida.

### Informe 13: las texturas que parecen de dibujos animados

> «estas texturas son muy basicas, parecen de dibujos animados» (`dn64cam 3527 -366 -52954 55 98`, en la galería
> alta, ante MUSIC BOX).

Lo que había desde esa cámara era todo generado: el vidrio con rayas blancas en diagonal, las persianas de lamas
en degradado suave, los marcos pintados en las texturas de cada tramo (22150–22165), las columnas de hormigón liso
y el suelo de damero.

- **El vidrio**:
  - Las rayas son del propio 503, el GLASS de la ROM: el 78 % del tile es transparente y casi todo lo que queda
    son las rayas. No se puede oscurecer.
  - **Los escaparates** que no son ventanas de verdad (sprites delante del fondo del tramo) llevan un vidrio
    ahumado nuevo y original (22030). Es oscuro, con el polvo de la foto CC0 de hormigón, una película arriba,
    suciedad en el alféizar y unas marcas de limpiacristales que apenas se ven. De cada siete, dos están rajados
    (22031, una estrella de grietas) y uno roto (22032): un agujero dentado, dos esquirlas que siguen en el marco
    y los bordes que cogen la luz.
  - **Las ventanas de verdad** siguen siendo 503. Son 90 paredes: el vestíbulo B1, la garita de seguridad, la
    entrada, KICKZ y las ventanas de las tiendas al pasillo.
    - El juego solo rompe una pared enmascarada con ese tile (`sector.cpp`). Como los alféizares son bajos, una
      ventana rota es un paso.
    - Para que no se vean las rayas, cada ventana se parte en dos mitades con el vidrio entre ellas, muy
      translúcido (`W_TRANS | W_TRANS2`). El paso de luz le da una sombra de al menos 22.
    - Queda un vidrio limpio, casi invisible, que se rompe como antes.
- **Las persianas**:
  - **En los escaparates**: la persiana enrollable de la ROM (3883), por número. Encima lleva un sprite nuevo de
    desgaste, uno de dos (22033 y 22034). Tienen suciedad salpicada al pie, el óxido que baja de las juntas y se
    va perdiendo, y una caja de cierre con candado en el carril de abajo; una de las dos tiene además dos
    abolladuras. Dos persianas llevan también una de las pintadas del mapa (22463, 22462).
  - **En el quiosco y las cocinas**: la persiana de lamas de la ROM (302), con su rejilla abajo, en vez de la
    generada (22027).
- **Los marcos**:
  - El fondo de los tramos deja de ser una pintura (22150–22165 ya no se usan). Ahora es chapa de acero oscura de
    la ROM (4255).
  - Encima, como sprites de pared, van perfiles de la ROM:
    - pilastras de aluminio (797, de 64 de ancho) entre tramo y tramo, en las dos plantas. En las esquinas no
      hacen falta, porque la esquina ya hace de marco;
    - travesaños de acero (4366, de 48 de alto) al pie y en lo alto del tablero del rótulo, que siguen de un tramo
      al siguiente por detrás de las pilastras;
    - y, donde hay persiana, vidrio o tablones, un travesaño por tramo bajo el escaparate y otro encima. Arriba no
      lleva el de encima, porque ahí el pie del rótulo ya cae a esa altura.
  - Las jambas de las ventanas de las tiendas llevan el mismo perfil (797), y los alféizares y dinteles, el
    travesaño (4366).
- **La revisión de todo el mapa**: de las 480 texturas generadas que usaba, 48 dejan de usarse y entran las 5
  nuevas (cristal y desgaste): quedan 437. Lo cambiado, por número:

  | Generada | Lo que era | Ahora |
  | --- | --- | --- |
  | 22000, 22001, 22692 | el suelo de damero, sucio y manchado | 191 de la ROM, baldosas sucias |
  | 22002 | el borde del suelo | 1204 de la ROM, terrazo |
  | 22010, 22011, 22012 | las placas del falso techo (y la que falta, y la manchada) | 228 de la ROM |
  | 22024 | el perfil de metal (jambas, alféizares) | 4255 de la ROM, chapa de acero oscura |
  | 22102, 22655 | la viga de acero y el pleno sobre el falso techo | 4259 de la ROM, viga oxidada |
  | 22150–22165 | los fondos pintados de los tramos | 4255, con los perfiles 797 y 4366 (arriba) |
  | 22070 | el frente de las jardineras | 815 de la ROM, hormigón con manchas |
  | 22071, 22382 | la tierra de las jardineras y del parterre | 4150 de la ROM |
  | 22637 | el solar | 741 de la ROM |
  | 22062 | la madera del quiosco | 2922 de la ROM, tablones |
  | 22307 | el frente de los mostradores | 814 de la ROM |
  | 22215 | la piedra de la fuente | 790 de la ROM |
  | 22205 | la fachada del centro comercial | 4275 de la ROM, hormigón |
  | 22196 | la viga del atrio, bajo el reloj | 22702, la foto CC0 de hormigón |
  | 22676 | las columnas del atrio | 437 de la ROM, hormigón con churretes |
  | 22091, 22677 | los costados de las escaleras mecánicas y el acero de las cocinas | 216 de la ROM, panel de acero |
  | 22642, 22448, 22265 | el laminado de las máquinas, su trasera y la mesa de seguridad | 370 de la ROM, madera oscura |
  | 22359, 22652 | el suelo de goma de IRON PUMP y el de KICKZ | 4277 y 4276 de la ROM |
  | 22662 | el suelo de la lavandería | 191 de la ROM |
  | 22061 | el techo de los toldos | 401 de la ROM, lona |
  | 22406 | la moqueta en las paredes del arcade | 4277 de la ROM |
  | 22430 | la tela roja del cine | 4279 de la ROM |
  | 22281 | el papel pintado de SUGAR RUSH | 22703, la foto CC0 de yeso manchado |
  | 22027 | la persiana del quiosco y de las cocinas | 302 de la ROM |
  | 503 en sprite | el vidrio de los escaparates | 22030, 22031 y 22032 (nuevos) |

- **Se quedan generadas, y por qué**:
  - **Letras y rótulos**: los 197 rótulos. También las superficies con letras, números o marcas pintadas: el
    frente del quiosco (22064), las cubetas (22411), la banda P1 del garaje (22260), las plazas del aparcamiento
    (22630, 22631), las líneas del suelo y de la calle (22131, 22201, 22220), las flechas (22261), los pilares A a
    F del garaje y sus laterales (22441–22443, 22004–22006, 22003: el informe 12), el peine de las escaleras
    mecánicas (22092, el informe 12), la taquilla (22385), los mostradores de premios y de palomitas (22337,
    22320) y la piscina del tiburón (22348).
  - **La mercancía**, que la ROM no tiene: cintas (22361, 22362, 22364, 22644, 22651), discos (22458, 22645),
    juguetes (22420, 22429), ropa (22423), zapatillas (22425), ordenadores y juegos (22292, 22294), golosinas
    (22287, 22288, 22640), armas saqueadas (22643, 22650), gafas (22184, 22186) y las máquinas del arcade (22371,
    22374, 22375).
  - **Los vehículos**: las carrocerías, los techos y las lunas (22506–22695). Son libreas hechas a propósito en
    la ronda 5, y la ROM no tiene coches.
  - **Sin nada parecido en la ROM**:
    - el lucernario (22100, 22101) y los hastiales (22195);
    - las luces del techo (22013, 22014): placas cuadradas, y el fluorescente de la ROM (1206) ya se usa en las
      lámparas;
    - los peldaños de las escaleras mecánicas (22090) y de las escaleras (22678), y los respaldos de las butacas
      (22323);
    - el techo y la luz art déco del cine (22452, 22453) y el telón (22370);
    - el acuario (22341), las lavadoras y secadoras (22661, 22665, 22664), el espejo del gimnasio (22358), la
      perrera (22346) y la corteza (22466);
    - las taquillas (22264): las de la ROM, 227 y 883, miden 32 × 96 y no se repiten;
    - la moqueta rota que deja ver el hormigón (22653) y la rejilla de la azotea (22272);
    - el vidrio del atardecer de las ventanas de fuera (22638, 22639, 22206) y la puerta de la entrada (22224):
      sin rayas.
  - **Los objetos y calcomanías**: los 133 sprites, que son objetos, no superficies (el cono es el del informe
    10). Los bancos también son objetos y conservan sus tablas (22721).
- **Lo comprobado**:
  - **El mapa**: 0 errores y los mismos 9 avisos. Tiene 1203 sectores, 9479 paredes y 1872 sprites; con el
    informe 14 eran 1158, 9271 y 1722. Los 45 sectores de más son las ventanas partidas en dos.
    - Las variantes `MALL_PROPS=voxels` y `MALL_CHAIRS=blocks` se generan sin errores.
    - El pk3 de la raíz es el de las pruebas en el juego y no define ningún tile entre 20000 y 20399. Pesa 3,7 MB
      en vez de 4,1, porque las texturas que ya no se usan no entran.
  - **El vidrio que se rompe**: 90 paredes enmascaradas con el 503, por los dos lados, las mismas que antes.
  - **En el juego (PC), sin monstruos**:
    - las vistas de las capturas 702 y 703;
    - la prueba de limpiar el nivel mata a los 50 y llega a la pantalla del final;
    - la ruta llega al botón del final;
    - el recorrido de los secretos encuentra los 6, igual que en el mapa de antes.
  - **El recorrido de los secretos con monstruos** se queda en 5 en el mapa nuevo (en el de antes, 6). En VIDEO
    VAULT el jugador acaba desviado al norte, encima de la estantería de terror, sin llegar a la cortina. No es
    la cortina: paso a paso, y sin monstruos, se abre y el secreto cuenta.
    - Lo más probable es que lo aparte el LIZTROOP que espera al lado. Pasa igual en las cuatro tiradas del mapa
      nuevo: el orden de los sprites cambió y, con él, el azar de los enemigos.
    - Un jugador lo mata o lo esquiva; el guion de la prueba solo anda.
  - **Fps a 4 jugadores en el PC** (sin tope, mediana de 3 tiradas, antes = el mapa del informe 14):
    - el garaje, 1124 → 1125;
    - la galería oeste, con los escaparates y OPTICS, 226 → 204 (-10 %, 4,9 ms);
    - la vista del informe 9, los cuatro, 371 → 317 (-15 %).
    - Lo que cuesta: los travesaños, un 7 %; las pilastras, un 3 %; el vidrio, el desgaste y las ventanas
      partidas, un 2 o 3 %.
    - Un sprite de pared cuesta según el ancho de pantalla que ocupa, no según cuántos hay. 168 travesaños, uno
      por tramo, o 82 largos cuestan casi lo mismo, y las pilastras, estrechas, poco. Por eso los travesaños son
      los justos (sin el de encima del escaparate en la planta alta).
  - **Capturas** 702 (tu cámara), 703 (la fila oeste, el quiosco, la viga del atrio, SUGAR RUSH, la entrada,
    KICKZ, el vestíbulo B1 y la garita) y 704 (la regresión y la tabla de fps).
- **Lo que cambia en el juego**: casi nada; sobre todo, cómo se ve.
  - Las 90 ventanas que se rompen siguen rompiéndose, en los mismos sitios y por los dos lados. Su vidrio ha
    pasado de una cara de la ventana al centro de su grosor (32 unidades).
  - Los perfiles y el desgaste son sprites pegados a la pared, sin bloqueo.
  - Los enemigos, los objetos, los secretos, la ruta y los puntos de salida son los mismos.

### Informe 14: la muerte en la azotea del cine

> «si paso a este lado enfrente me mata.» (`dn64cam 8488 -6320 -92414 957 69`, en la azotea del cine, junto al
> pretil bajo, mirando al oeste hacia la azotea del centro comercial).

Se reproduce en el juego desde esa cámara: andando hacia delante, al subir al pretil la pantalla se pone roja y
sale «PRESS OPEN TO RESTART LEVEL», sin monstruos y con la vida a 100. No es una caída ni un suelo que haga daño.

- **Por qué mata**: la azotea del cine (la del botón del final) está rodeada por un pretil de 1536 de alto. Sus
  paredes bloquean por dentro (nadie sale de la azotea del final ni entra en ella), pero las paredes de la azotea
  hacia el pretil no bloqueaban: el jugador subía al pretil como a un escalón.
  - En el norte, el este y el sur el pretil mide 128 de ancho, menos que la distancia de choque del jugador (164):
    su centro no llega a entrar.
  - En el oeste mide 192: el centro entra, y ahí las dos paredes del pretil, que bloquean, quedan dentro de la caja
    del jugador (160 a cada lado). La función del juego que lo saca de las paredes (`pushmove`) no encuentra
    sitio, y el juego lo da por aplastado (`P_QuickKill` en `player.cpp`): muerte en el acto.
  - El mapa de la ronda 6 con el que jugaste tiene la misma trampa, en el mismo sitio.
- **El arreglo**:
  - las paredes de la azotea hacia el pretil también bloquean, en los cuatro lados: nadie sube al pretil;
  - la valla de tela metálica que ya había en el norte y el este sigue por el oeste y el sur, para que se vea por
    qué no se pasa. La azotea del cine sigue cerrada, como en la ronda 6: a la del centro comercial se sube por su
    escalera.
- **Una comprobación nueva en el kit** (`mapkit/traps.py`, un error en la validación): ningún sector puede dejar
  entrar al jugador y no dejarle estar. Imita las pruebas del motor (`clipmove` y `pushmove`: la distancia 164, la
  caja de 160, el escalón de 20 << 8, qué paredes bloquean y desde qué lado) en todos los sectores con una entrada
  de un solo sentido. En el mapa de antes encuentra este pretil y nada más; en el de ahora, nada.
- **El resto de las azoteas**, revisado con esa comprobación y con una lista de las caídas que hacen daño:
  - no hay otra trampa en todo el mapa;
  - el pretil de la azotea del centro comercial mide 128 en todo su perímetro: el jugador se para en él a los dos
    lados, y no puede pasar a la azotea baja del cine;
  - el lucernario está dentro de un bordillo que bloquea y de 128 de ancho: no se pisa el cristal. Sus «huecos»
    son cristal oscuro, no agujeros;
  - la azotea alta del food court bloquea por todos los lados y está 14848 por encima: no se alcanza;
  - las caídas que hacen daño salen todas de sitios a los que no se llega (los tejados de los edificios del fondo,
    la azotea baja del cine), salvo el hueco del montacargas en la azotea del cine si el montacargas ha bajado:
    unos 60900 de caída, unos 10 de vida. En este motor una caída solo mata en el acto pasados unos 370000; la de
    la azotea a la calle (75776) quita unos 15.
- **Lo comprobado**:
  - el mapa valida con 0 errores y los mismos 9 avisos; 1722 sprites (16 más: la valla). El pk3 de la raíz es el
    de las pruebas y no define ningún tile entre 20000 y 20399;
  - la comprobación nueva da error en el mapa de antes (el pretil, entrando desde la azotea) y ninguno en el de
    ahora;
  - en el juego, sin monstruos y con la vida a 100: desde tu cámara hacia delante el jugador se para en la azotea,
    ante la valla, vivo; lo mismo contra los pretiles sur, norte y este, y contra los bordes oeste y este de la
    azotea del centro comercial (antes, el primer paso lo mataba);
  - la prueba de limpiar el nivel mata a los 50 enemigos; los 6 secretos se alcanzan; la ruta llega al botón del
    final, que está en esa azotea;
  - capturas 700 (antes y después) y 701 (las caminatas y la regresión).
- **Lo que cambia en el juego**: en la azotea del cine ya no se puede subir al pretil (antes, en tres lados se
  subía medio pie y en el oeste se moría). Nada más: los enemigos, los objetos, los secretos, la ruta y los puntos
  de salida son los mismos.

### Informe 15: el cartel de EXIT sobre el botón del final

> «hay un cartel de exit donde el boton de terminar partida» (`dn64cam 14099 -8347 -92224 1557 69`, en la azotea
> del cine, ante la caseta del montacargas).

El botón del final (el NUKEBUTTON, tile 142) está en la cara sur de la caseta del montacargas. La placa de EXIT
(961) estaba colgada por delante de él y le tapaba la mitad de arriba: el botón se veía cortado. El arreglo
automático de las superposiciones (`settle_looks`) la había separado 6 unidades del botón para que no
parpadeara, pero la placa seguía delante.

- **El arreglo**: la placa sube. Su borde de abajo queda 64 unidades por encima del borde de arriba del botón,
  justo por encima de los ojos del jugador.
  - El botón queda entero, con su tamaño y en su sitio, como los botones del final de Duke.
  - La placa sigue diciendo desde la otra punta de la azotea dónde está la salida.
  - Como ya no se tocan, los dos vuelven a estar a 8 de la pared, sin parpadeo.
- **Una comprobación nueva en el kit** (`covered_switches` en `mapkit/checks.py`, un error en la validación):
  ningún sprite de pared puede tapar un interruptor o un botón, el del final incluido.
  - Para cada sprite con un tile de interruptor del juego, busca los sprites de pared que estén en su plano (hasta
    4 por detrás) o hasta 256 por delante y que se le superpongan (8 de ancho y 32 de alto como mínimo).
  - Los sprites de una cara que le dan la espalda no cuentan: desde delante no se ven.
  - En el mapa de antes encuentra este y nada más. El mapa tiene 6 interruptores, todos sprites, y ninguna pared
    con un interruptor pintado. En el de ahora no encuentra nada.
- **Lo comprobado**:
  - el mapa valida con 0 errores y los mismos 9 avisos. Solo cambia un sprite, la placa: su altura, y vuelve a
    estar a 8 de la pared. Las variantes `MALL_PROPS=voxels` y `MALL_CHAIRS=blocks` se generan sin errores;
  - el pk3 de la raíz es el de las pruebas en el juego y no define ningún tile entre 20000 y 20399;
  - la comprobación nueva da error en el mapa de antes (esta placa) y ninguno en el de ahora;
  - en el juego, sin monstruos, desde tu cámara, de frente, de cerca y desde la otra punta de la azotea: el botón
    se ve entero y la placa encima, separada (captura 705);
  - la ruta llega al botón del final, lo pulsa y sale la pantalla de nivel completado.
- **Lo que cambia en el juego**: nada. El botón está donde estaba, con el mismo tamaño, y se pulsa igual; solo
  sube la placa.

## Plantas superpuestas (plan anterior; lo construido está en «Fase 2b»)

Dibujo: [`plan_floors.png`](plan_floors.png) (`src/make_floors.py`), en coordenadas Build reales
de `mall.py`: plantas B1, L1, L2 y L3/tejado, y dos cortes (oeste-este en y = 2000 y norte-sur en
x = 3968). Rayado = hay otra planta encima o debajo. Amarillo = nuevo en la sección 1, gris = más
adelante.

| Planta | Suelo | Techo |
|---|---|---|
| B1 garaje | +18432 | +2048 (forjado hasta 0) |
| L1 | 0 | -20480 bajo la planta alta (forjado hasta -24576); el vestíbulo -28672 sin nada encima |
| L2 | -24576 | -40960 (forjado hasta -45056) |
| L3 y tejado | -45056 | cine -61440; la claraboya llega a -55296 |

**El atrio no cambia**: la galería en U sigue a lo largo de los bordes, mirando al hueco, y bajo el
canto del forjado siguen las fachadas pintadas de la planta baja. Una puerta de la planta baja en el
borde del atrio taparía la galería que tiene encima (una pared solo tiene un sector vecino), así que
las tiendas de la planta baja que quedan bajo la galería se abren por los pilares de las esquinas o
desde la tienda de al lado, siempre en recodo.

**Regla para los solapes (técnica A)**: dos sectores que se solapan en planta nunca se ven a la vez.
Lo que queda debajo de algo visible desde el atrio o la galería se entra en recodo, y se comprueban
las líneas de visión: desde ningún punto del atrio, la galería o el vestíbulo se ve el interior de un
sector que está bajo otro visible.

### Cambios en la sección 1 (cuando el kit confirme la técnica A)

1. Las galerías oeste y este terminan en y = 3328 en vez de 3968. En su lugar, dos **pilares de
   esquina** macizos hasta el techo (x de ±3200 a ±4672, y de 3328 a 4096), cada uno con una puerta
   en la base y un recodo detrás.
2. **SPIN CITY** (discos, L1) bajo la galería oeste, TOY BUNKER y ZAP ZONE: x -7232..-3264,
   y -1024..3328. Se entra por el recodo del pilar suroeste. Su fachada al atrio sigue siendo la
   pintada de SPIN CITY.
3. **ZAP ZONE** (recreativos, L2) detrás de la fachada "ZAP ZONE" que ya existe: x -7232..-4736,
   y 1280..3328, con puerta y escaparates a la galería; máquinas 871/872 de la ROM.
4. **KICKZ norte** (L1) bajo la galería este y el almacén de la planta alta: x 3264..7744,
   y 1280..3328, más x 4736..7744, y 3328..4864. Se entra desde KICKZ (puerta en su esquina noreste,
   para que no se vea desde el vestíbulo a través de los escaparates) y desde el recodo del pilar
   sureste: un bucle.
5. El **garaje baja a B1** bajo KICKZ, el acceso al garaje y la plaza (x 2688..9728,
   y 4864..12800), con la rampa en recodo. En la sección 1 se ve por la reja; se llega más adelante.

Con esto la sección 1 tiene tres plantas apiladas: garaje B1 bajo KICKZ, tiendas en L1 y galería y
tiendas en L2.

### El resto del nivel (más adelante)

- **FARMACIA** (L1) bajo la galería oeste, al norte de SPIN CITY: se entra por un conducto.
- **BRANDT'S** en dos plantas, una encima de la otra (x 3264..9728 en L1, x 4736..9728 en L2), con
  la escalera mecánica interior en un hueco cerrado, en recodo. Se abre desde KICKZ norte (el
  "pasillo este" del interruptor).
- **SEGURIDAD** (puerta azul) y **AMMO DEPOT** (S4) en L2 este, sobre BRANDT'S L1.
- **FOOD COURT en L2 norte**, detrás de la galería norte, como dice el indicador "UPPER LEVEL /
  CINEMA - FOOD COURT" al pie de las escaleras mecánicas. Debajo, en L1, las cocinas y el muelle de
  carga; de ahí la escalera de servicio baja a B1 y el túnel lleva al garaje.
- **CINE STARLIGHT 6 en L3**, sobre el food court (puerta roja), con la escalera al tejado.
- **Tejado** sobre los bloques de L2, alrededor de la claraboya.

### Dónde va cada técnica

- **A, solapes que nunca se ven a la vez**: todo lo apilado (SPIN CITY, ZAP ZONE, KICKZ norte,
  garaje B1, FARMACIA, BRANDT'S, cocinas, food court, cine).
- **B, puente de sprites**: la pasarela sobre la viga de la cumbrera de la claraboya (S7, Atomic
  Health), a la que se baja desde el tejado. Si se ve bien, también serviría para abrir más adelante
  una entrada de doble altura en el borde del atrio con la galería pasando por encima.
- **C, capa con SE7 silencioso**: caer desde el tejado por un panel roto de la claraboya al atrio.

## Preguntas abiertas para el usuario

1. ¿Te gusta el nombre STARLIGHT MALL y las tiendas inventadas, o prefieres otros?
2. ¿Garaje de una planta (B1) o de dos (B1 y B2, la de abajo inundada)?
3. ¿Los pig cops como "seguridad del centro" te parece bien como toque de humor?
4. ¿Salida en el tejado (letrero) o prefieres otra (andén de carga, el cine)?
