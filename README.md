# LivePath

**Web de les extensions:** <https://moominot.github.io/extensions-ingetrazo/>

- **Català:** murs i repeticions mentre dibuixes.
- **Castellano:** muros y repeticiones mientras dibujas.
- **English:** walls and repeats as you draw.

Extensió d'IngeTrazo: traces un recorregut amb un llapis i veus en directe què en surt.

![Un mur i una balustrada fets amb LivePath, amb el tauler de l'extensió](docs/livepath.png)

*Mur amb dos trams rectes i un arc (mode mur). La balustrada combina el sòcol i el passamà (mode mur) amb els balustres (mode repetició) sobre el mateix recorregut.*

- **Mur:** un rectangle (gruix i alçada) o la cara seleccionada s'estira al llarg del traç, amb les cantonades a biaix.
- **Repetició:** còpies d'un grup o component a una distància; l'eix vermell de l'objecte segueix el traç. Totes comparteixen geometria.

**El perfil d'un mur en un pendent** es pot mantenir **vertical** (per defecte: l'alçada es mesura a plom, els extrems es tallen a plom i les cantonades es fan a biaix en planta) o **perpendicular** al traç (s'inclina amb el pendent). En un traç pla són el mateix. El perfil vertical no pot fer una volta enrere exacta en planta, i en un traç totalment vertical es fa servir el perpendicular.

Als murs, els arcs es parteixen en segments amb les arestes suavitzades. En repetició, les còpies es reparteixen sobre la corba sencera.

## Instal·lació

Copia la carpeta `livepath/` (la que conté `__init__.py`) dins la carpeta de plugins d'IngeTrazo (**Extensions ▸ Obre la carpeta de plugins**) i reinicia el programa. Les proves es fan amb el codi d'IngeTrazo 0.6.3.2.

## Ús

1. Obre la pestanya **LivePath** i tria el mode.
2. En repetició, selecciona un grup o component. Amb un perfil de cara, selecciona la cara.
3. **Dibuixa**, i clica punt rere punt.

| Acció | Com |
|---|---|
| Trams rectes o arcs | **L** o **A** |
| Arc | des de l'últim punt: **A**, punt de pas, punt final |
| Segments dels arcs | escriu `12s` i prem Intro |
| Acabar | Intro o doble clic |
| Tancar el recorregut | clic al primer punt |
| Treure l'últim punt | Retrocés o Ctrl+Z |
| Cancel·lar | Esc |
| Canviar el costat (mur) o girar 90° (repetició) | Ctrl |
| Longitud del tram | escriu el número i prem Intro: el tram surt de l'últim punt cap al cursor (negatiu, cap a l'altra banda). Admet les unitats del document (`2,5`, `2.5`, `30cm`, `1'6"`…) i es veu al camp de valors i vora el tram. Retrocés esborra una xifra; Esc, l'escrit. Amb el cursor sobre l'últim punt, segueix la direcció del tram anterior. `x;y;z` és un desplaçament |
| Longitud d'un arc | amb el punt de pas posat, és la **corda** (del punt inicial al final); el punt de pas no es mou. El camp mostra la corda i el radi (`R`). Abans del punt de pas, és la distància fins a aquest punt |
| Abans del primer punt | el número és la distància (repetició) o el gruix, o `gruix;alçada` (mur) |

Cada traç és un grup i un sol pas de desfer. El traç no es pot editar després.

## Proves

```bash
INGETRAZO_SRC=<codi d'IngeTrazo> QT_QPA_PLATFORM=offscreen uv run --no-project --with pyside6 --with numpy --with pytest python -m pytest tests
```

```bash
uv run --no-project --with pyside6 --with numpy python tests/panel_shots.py <codi d'IngeTrazo> <carpeta>
```

La imatge de dalt es torna a fer amb `tools/doc_shot.py <codi d'IngeTrazo> docs/livepath.png`.

## Pendent

- Editar el traç després de dibuixar-lo (moure punts, canviar el perfil o la distància). Els paràmetres ja es desen a `group.ext["livepath"]`.
- Biblioteca de perfils.
- «Conjunts»: una barana amb barrots i passamà en un sol traç.

## Llicència

GPL-3.0-or-later.
