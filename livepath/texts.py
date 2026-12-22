# SPDX-License-Identifier: GPL-3.0-or-later
"""The extension's words: English in the code, Catalan and Spanish here."""
from __future__ import annotations

LANGUAGE = lambda: "en"  # noqa: E731 - setup() points it at IngeTrazo's

#: English -> (Catalan, Spanish)
_TABLE = {
    "Draw a path and get a wall along it, or copies of an object.": (
        "Dibuixa un traç i obtén un mur al llarg, o còpies d'un objecte.",
        "Dibuja un trazo y obtén un muro a lo largo, o copias de un objeto."),
    "Wall": ("Mur", "Muro"),
    "Repeat": ("Repetició", "Repetición"),
    "Sweep a profile along the path": (
        "Estira un perfil al llarg del traç",
        "Estira un perfil a lo largo del trazo"),
    "Copies of an object along the path": (
        "Còpies d'un objecte al llarg del traç",
        "Copias de un objeto a lo largo del trazo"),
    "Profile": ("Perfil", "Perfil"),
    "Rectangle": ("Rectangle", "Rectángulo"),
    "Face": ("Cara", "Cara"),
    "Thickness": ("Gruix", "Grosor"),
    "Height": ("Alçada", "Altura"),
    "Take the selected face": ("Agafa la cara seleccionada",
                               "Tomar la cara seleccionada"),
    "No face taken": ("Cap cara agafada", "Ninguna cara tomada"),
    "Face of {w} × {h}": ("Cara de {w} × {h}", "Cara de {w} × {h}"),
    "Select one face first.": ("Primer selecciona una cara.",
                               "Primero selecciona una cara."),
    "The traced line runs along": ("El traç passa per",
                                   "El trazo pasa por"),
    "Left": ("Esquerra", "Izquierda"),
    "Centre": ("Centre", "Centro"),
    "Right": ("Dreta", "Derecha"),
    "The profile stays": ("El perfil es manté", "El perfil se mantiene"),
    "Perpendicular": ("Perpendicular", "Perpendicular"),
    "The profile stays in vertical planes: on a slope its height is measured "
    "plumb and its ends are cut plumb.": (
        "El perfil queda en plans verticals: en un pendent, l'alçada es "
        "mesura a plom i els extrems es tallen a plom.",
        "El perfil queda en planos verticales: en una pendiente, la altura "
        "se mide a plomo y los extremos se cortan a plomo."),
    "The profile stays square to the path: on a slope it leans with it.": (
        "El perfil queda perpendicular al traç: en un pendent s'inclina amb "
        "ell.",
        "El perfil queda perpendicular al trazo: en una pendiente se inclina "
        "con él."),
    "Object": ("Objecte", "Objeto"),
    "Take the selected object": ("Agafa l'objecte seleccionat",
                                 "Tomar el objeto seleccionado"),
    "No object taken": ("Cap objecte agafat", "Ningún objeto tomado"),
    "Select one group or component first.": (
        "Primer selecciona un grup o un component.",
        "Primero selecciona un grupo o un componente."),
    "That object has no geometry.": ("Aquest objecte no té geometria.",
                                     "Ese objeto no tiene geometría."),
    "Point on the path": ("Punt sobre el traç", "Punto sobre el trazo"),
    "Base centre": ("Centre base", "Centro base"),
    "Origin": ("Origen", "Origen"),
    "The object's own origin. A group that has none uses its lowest "
    "corner.": (
        "L'origen propi de l'objecte. Un grup que no en té fa servir la "
        "cantonada inferior.",
        "El origen propio del objeto. Un grupo que no lo tiene usa su "
        "esquina inferior."),
    "Turn": ("Gir", "Giro"),
    "Turns each copy. 0° = the object's red axis follows the path.": (
        "Gira cada còpia. 0° = l'eix vermell de l'objecte segueix el traç.",
        "Gira cada copia. 0° = el eje rojo del objeto sigue el trazo."),
    "Spacing": ("Separació", "Separación"),
    "Distance": ("Distància", "Distancia"),
    "From the axis of one copy to the next.": (
        "De l'eix d'una còpia al de la següent.",
        "Del eje de una copia al de la siguiente."),
    "Fitted": ("Ajustada", "Ajustada"),
    "Exact": ("Exacta", "Exacta"),
    "Copies reach both ends of each segment, evenly, never further apart "
    "than the distance.": (
        "Les còpies arriben als dos extrems de cada tram, repartides, sense "
        "passar mai de la distància.",
        "Las copias llegan a los dos extremos de cada tramo, repartidas, sin "
        "pasar nunca de la distancia."),
    "Copies are exactly the distance apart; what is left over stays at the "
    "end of each segment.": (
        "Les còpies van exactament a la distància; el que sobra queda al "
        "final de cada tram.",
        "Las copias van exactamente a la distancia; lo que sobra queda al "
        "final de cada tramo."),
    "Upright": ("Vertical", "Vertical"),
    "Leaning": ("Inclinada", "Inclinada"),
    "Copies stay upright on slopes; the distance is measured in plan.": (
        "Les còpies es mantenen dretes als pendents; la distància es mesura "
        "en planta.",
        "Las copias se mantienen derechas en las pendientes; la distancia se "
        "mide en planta."),
    "Copies lean with the slope; the distance is measured along it.": (
        "Les còpies s'inclinen amb el pendent; la distància es mesura sobre "
        "la línia inclinada.",
        "Las copias se inclinan con la pendiente; la distancia se mide sobre "
        "la línea inclinada."),
    "Copy at the start": ("Còpia a l'inici", "Copia al inicio"),
    "Copy at the end": ("Còpia al final", "Copia al final"),
    "Draw": ("Dibuixa", "Dibujar"),
    "Click point after point in the view. L = line, A = arc.": (
        "Clica punt rere punt a la vista. L = línia, A = arc.",
        "Haz clic punto tras punto en la vista. L = línea, A = arco."),
    "{kind} · L = line · A = arc · type a length + Enter · Enter or double "
    "click = finish · Ctrl = {what}": (
        "{kind} · L = línia · A = arc · escriu una llargada + Intro · Intro o "
        "doble clic = acaba · Ctrl = {what}",
        "{kind} · L = línea · A = arco · escribe una longitud + Intro · Intro "
        "o doble clic = terminar · Ctrl = {what}"),
    "Move the cursor to say which way the segment goes.": (
        "Mou el cursor per indicar cap a on va el tram.",
        "Mueve el cursor para indicar hacia dónde va el tramo."),
    "Line": ("Línia", "Línea"),
    "Arc": ("Arc", "Arco"),
    "Arc: click its start, a point it passes through, and its end": (
        "Arc: clica l'inici, un punt de pas i el final",
        "Arco: haz clic en el inicio, un punto de paso y el final"),
    "Arc: click a point it passes through, then its end": (
        "Arc: clica un punt de pas i després el final",
        "Arco: haz clic en un punto de paso y después en el final"),
    "Arc: {n} segments": ("Arc: {n} segments", "Arco: {n} segmentos"),
    "change the side": ("canvia el costat", "cambiar el lado"),
    "turn 90°": ("gira 90°", "girar 90°"),
    "The traced line runs along: {side}": (
        "El traç passa per: {side}", "El trazo pasa por: {side}"),
    "Turn: {deg}°": ("Gir: {deg}°", "Giro: {deg}°"),
    "That path cannot be made: it turns straight back on itself.": (
        "Aquest traç no es pot fer: torna enrere sobre si mateix.",
        "Ese trazo no se puede hacer: vuelve atrás sobre sí mismo."),
    "No copy fits on that path.": ("En aquest traç no hi cap cap còpia.",
                                   "En ese trazo no cabe ninguna copia."),
    "More than {n} copies: make the distance longer or the path shorter.": (
        "Més de {n} còpies: posa més distància o fes el traç més curt.",
        "Más de {n} copias: pon más distancia o haz el trazo más corto."),
    "{name} (repeated)": ("{name} (repetit)", "{name} (repetido)"),
    "Show the tab: walls and repeated objects along a traced path.": (
        "Mostra la pestanya: murs i objectes repetits al llarg d'un traç.",
        "Muestra la pestaña: muros y objetos repetidos a lo largo de un "
        "trazo."),
    "Click the title to fold or unfold this group": (
        "Clic al títol per plegar o desplegar el grup",
        "Clic en el título para plegar o desplegar el grupo"),
}


def tr(text: str, **values) -> str:
    try:
        lang = str(LANGUAGE() or "en").lower()[:2]
    except Exception:  # noqa: BLE001
        lang = "en"
    entry = _TABLE.get(text)
    if entry is not None and lang in ("ca", "es"):
        text = entry[0 if lang == "ca" else 1]
    return text.format(**values) if values else text
