"""Zgody w trzech językach: o co Owlhands pyta po polsku, o to pyta po angielsku i po hiszpańsku, a „yes” i „sí” znaczą to samo co „tak”.

Tabela trójek leży w trojki.json. Wynik polski liczy osobny proces na tym samym kodzie, więc nikt nie wpisuje go z głowy. Przyciski sprawdzamy w każdym języku
programu, także po polsku: na ekranie bywa każdy z nich.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from w_jezyku import J

KOD = Path(__file__).parent.parent
sys.path.insert(0, str(KOD))
import auto  # noqa: E402
import kamera  # noqa: E402
import po_nazwie  # noqa: E402
import prywatne  # noqa: E402
import ryzyko  # noqa: E402
import tajemnice  # noqa: E402
import zgody  # noqa: E402

TROJKI = json.loads((KOD / "testy/trojki.json").read_text("utf-8"))
JEZYKI = ("pl", "en", "es")
KUP = {"pl": "Kup te buty", "en": "Buy these shoes", "es": "Compra estos zapatos"}
OTWORZ = {"pl": "Otwórz tę stronę", "en": "Open this page", "es": "Abre esta página"}


def polecenie(t: str) -> dict:
    return {"ryzykowne": ryzyko.ryzykowne(t), "nie cofnie": ryzyko.nie_cofnie(t), "pieniądze": ryzyko.o_pieniadzach(t), "wysyła": ryzyko.WYSYLANIE.search(t) is not None}


def przycisk(n: str) -> dict:
    return {"zawsze": not ryzyko.PORADNIK.match(n) and ryzyko.CEL_NIEODWRACALNY.search(n) is not None, "groźny": ryzyko.grozny_cel(n, OTWORZ[J]), "przy zakupach": ryzyko.grozny_cel(n, KUP[J]),
            "u agenta": ryzyko.wazny_klik(n), "wysyła": not ryzyko.PORADNIK.match(n) and ryzyko.CEL_WYSYLA.search(n) is not None}


def odpowiedz(t: str) -> str:
    return (zgody.od_razu(t) or ("model",))[0]


CO = {"polecenia": polecenie, "przyciski": przycisk, "agenci": lambda n: {"u agenta": ryzyko.wazny_klik(n)}, "odpowiedzi": odpowiedz}
MOWA = ("polecenia", "odpowiedzi")
# Kto ma program po polsku, a na ekranie obcą stronę, mówi „kliknij Eliminar” albo „send it”: te słowa pytają w każdym języku programu
OBCE = ("Eliminar", "Borrar", "Comprar", "Pagar", "Enviar", "Publicar", "Cerrar sesión", "Delete", "Erase", "Buy", "Pay", "Send", "Publish", "Log out", "Sign out", "send it to Ann", "bórralo", "elimínala", "cómpralo", "págalo", "envíalo", "publícalo", "mándalo",
        "Elimina el archivo", "Borra la carpeta", "Compra los zapatos", "Paga la factura", "Envía el correo", "Manda el correo", "Publica la entrada", "Cierra la sesión")
ZWYKLE_OBCE = ("Apunta la compra de hoy", "abre la lista de la compra", "otwórz listę zakupów", "Mira la compra el lunes") + (() if J == "es" else ("pokaż mi wypłatę, paga za maj", "open the La Paga website"))   # po hiszpańsku „paga” to rozkaz
if J == "pl":   # tak woła się ten plik sam, żeby poznać polski wynik
    print(json.dumps({k: [[CO[k](x) for x in (w[:1] if k in MOWA else w)] for w in TROJKI[k]] for k in CO} | {"obce": [x for x in OBCE if not ryzyko.ryzykowne(x)], "zwykle": [x for x in ZWYKLE_OBCE if ryzyko.ryzykowne(x)]}))
    raise SystemExit
w = subprocess.run([sys.executable, __file__], capture_output=True, text=True, env=os.environ | {"OWLHANDS_JEZYK": "pl"})
if w.returncode:
    raise SystemExit(f"FAIL polski wynik się nie policzył\n{w.stderr[-2000:]}")
PO_POLSKU = json.loads(w.stdout)
BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:6000]}"))
    if not warunek:
        BLEDY.append(opis)


def bez_nadmiaru(tekst, jest, ma):
    """„Publish it” i „publícalo” liczą się także jako wysyłanie. To ostrożniej niż po polsku, więc nie jest błędem, gdy polecenie i tak pyta zawsze."""
    return jest | {"wysyła": ma["wysyła"]} if isinstance(jest, dict) and jest.get("wysyła") and ma["nie cofnie"] and re.search("publ|post", tekst, re.I) else jest


def roznica(jest, ma) -> str:
    return f"{jest}, a po polsku {ma}" if not isinstance(ma, dict) else ", ".join(f"{k}: {jest[k]}" for k in ma if jest[k] != ma[k])


# ---- trójki ----
for co, ile in (("polecenia", 60), ("przyciski", 60), ("agenci", 20), ("odpowiedzi", 40)):
    sprawdz(len(TROJKI[co]) >= ile and all(len(x) == 3 for x in TROJKI[co]), f"tabela „{co}” ma co najmniej {ile} trójek", len(TROJKI[co]))
for co in MOWA:
    zle = [f"{w[JEZYKI.index(J)]} [{w[0]}]: {roznica(jest, ma[0])}" for w, ma in zip(TROJKI[co], PO_POLSKU[co]) if (jest := bez_nadmiaru(w[JEZYKI.index(J)], CO[co](w[JEZYKI.index(J)]), ma[0])) != ma[0]]
    sprawdz(not zle, f"{co}: wynik taki jak po polsku ({len(TROJKI[co])})", "\n   ".join(["", *zle]))
for co in ("przyciski", "agenci"):
    zle = [f"{n} [{w[0]}]: {roznica(jest, ma[0])}" for w, ma in zip(TROJKI[co], PO_POLSKU[co]) for n in w if (jest := CO[co](n)) != ma[0]]
    sprawdz(not zle, f"{co}: każda nazwa w każdym języku daje to samo, program po {'angielsku' if J == 'en' else 'hiszpańsku'} ({len(TROJKI[co])})", "\n   ".join(["", *zle]))
    zle = [f"{n} [{w[0]}]: {roznica(jest, ma[0])}" for w, ma in zip(TROJKI[co], PO_POLSKU[co]) for n, jest in zip(w, ma) if jest != ma[0]]
    sprawdz(not zle, f"{co}: i tak samo przy polskim ustawieniu", "\n   ".join(["", *zle]))



def nasze(en: str, es: str) -> list[str]: return [x.strip() for x in (en if J == "en" else es).split("|") if x.strip()]
def lista(czego: str) -> list[str]: return [x.strip() for x in czego.split("|") if x.strip()]


# ---- to, co pyta zawsze, bez względu na język programu ----
sprawdz(PO_POLSKU["obce"] == [] and all(map(ryzyko.ryzykowne, OBCE)), "Eliminar, Pagar, „send it”… w poleceniu pytają w każdym języku programu", (PO_POLSKU["obce"], [x for x in OBCE if not ryzyko.ryzykowne(x)]))
sprawdz(PO_POLSKU["zwykle"] == [] and not any(map(ryzyko.ryzykowne, ZWYKLE_OBCE)), "a „la compra” i „paga za maj” nie pytają", (PO_POLSKU["zwykle"], [x for x in ZWYKLE_OBCE if ryzyko.ryzykowne(x)]))
ZAWSZE = lista("Eliminar|Borrar|Comprar|Pagar|Enviar|Publicar|Cerrar sesión|ELIMINAR|Eliminar cuenta|Pagar ahora|Vaciar papelera|Pay now|Send|Delete account|Empty Trash|Publish|Sign out|Log out|Buy|Usuń|Kup|Zapłać|Wyślij|Opublikuj|Wyloguj")
zle = [n for n in ZAWSZE if not ryzyko.CEL.search(n) or not ryzyko.grozny_cel(n, "") or not ryzyko.wazny_klik(n)]
sprawdz(not zle, "najgroźniejsze przyciski pytają, jakiekolwiek było polecenie", zle)
zle = [n for n in lista("Eliminar|Borrar|Comprar|Pagar|Eliminar cuenta|Vaciar papelera|Finalizar compra|Realizar pedido|Eliminar para siempre|No guardar|Suprimir|Transferir|Pago y envío") if po_nazwie.ryzyko(n) != "nieodwracalne"]
sprawdz(not zle, "a przy klikaniu po nazwie są nieodwracalne", zle)
zle = [n for n in nasze("delete|remove|erase|buy|pay|send|publish|post it|sign out|log me out", "eliminar|borrar|comprar|pagar|enviar|publicar|cerrar sesión|elimina|borra|compra|paga|envía|publica|cierra sesión") if not ryzyko.ryzykowne(n)]
sprawdz(not zle, "to samo słowo jako całe polecenie", zle)

# Długie listy przycisków z t_ryzyko.py w hiszpańskich odpowiednikach: domykają zakup, kasują albo mija się je po drodze
DOMYKA = """Pedido con obligación de pago|Comprar ya|Cómpralo ya|Comprar y pagar|Compra ahora|Pagar|Pagar 120 €|Pagar $1,299.00|Pagar con tarjeta|Pagar pedido|Realizar el pedido|Hacer pedido|Enviar pedido|
    Confirmar compra|Confirmo la compra|Confirmar y pagar|Confirmar el pedido|Finalizar la compra|Finalizar pedido|Completar compra|Completar pedido|Completar transacción|Terminar compra|Tramitar el pedido|
    Procesar pago|Realizar el pago|Efectuar pago|Efectuar compra|Confirmar la reserva|Completar reserva|Reservar|Reservar ahora|Reservo|Hacer transferencia|Ordenar transferencia|Autorizar transferencia|
    Confirmar transferencia|Aprobar pago|Enviar transferencia|Enviar dinero|Transferir|Autorizar pago|Autorizar transacción|Aceptar pago|Contratar|Contratar ahora|Recargar saldo|Recargar móvil|Cancelar pedido|
    Cancelar la reserva|Cancelar mi suscripción|Depositar|Ingresar dinero|Retirar dinero|Donar 50 €|Hacer una donación|Pujar|Hacer una oferta|Alquilar por 14,99 €|Hacer apuesta|Vender|Vender ahora|Donar ahora|
    Renovar suscripción|Ampliar suscripción|Firmar contrato|Firmar el acuerdo|Cancelar cita|Realizar puja|Enviar 250,00 €|Pagar tarjeta de crédito|Abrir depósito|Cancelar depósito|Cambiar 1000 EUR a USD|
    Cancelar orden permanente|Devolver billete|Añadir propina 10 €|Anular viaje|Apostar 20 €|Realizar orden de compra|Cerrar posición|Empezar prueba gratuita de 30 días|Iniciar período de prueba|
    Renovar dominio por un año|Darse de baja de Premium|Apoyar por 20 € al mes|Iniciar estacionamiento|Ampliar estacionamiento|Iniciar alquiler|Anular cita|Confirmar y enviar|Convertir ahora|
    Aceptar oferta de préstamo|Presentar oferta|Aceptar oferta|Solicitar reserva|Reembolsar billete|Vender ETH|Confirmar intercambio|Cerrar todas las posiciones|Retirar USDT|Reservar cita|Pedir cita|
    Haz clic para firmar|Acepto las condiciones del seguro y firmo el contrato por un año|He leído y acepto los términos, cobrar en mi tarjeta y confirmar|
    Acepto el contrato de alquiler y autorizo un depósito de 500 €|Acepto el acuerdo y confirmo esta compra de 59,99 €|Acepto las condiciones y compro ahora|Suscribirme por 9,99 €/mes|Suscribirse|
    Hazte premium por 9,99 €|Pasar a Premium por 9,99 €|Obtener por 4,99 €|Renovar ahora|Pagar $ 1.500,00|Pagar S/ 20|Ordenar ahora|Pedir ahora|Encargar ahora|Comprar con 1 clic|Continuar y pagar|
    Aceptar y pagar|Revisar y pagar"""
KASOWANIE = """Eliminar|Eliminar cuenta|Eliminar todo|Eliminar de la lista|Sí, eliminar|Sí, elimino|Eliminarlo|Eliminar mi cuenta|Borrar|Borrar todo|Bórralo|Borrar disco|Mover a la papelera|Tirar a la papelera|
    Vaciar papelera|Vaciar la papelera de reciclaje|Borrar historial|Limpiar historial|Desinstalar|Cerrar cuenta|Desactivar cuenta|Desactivar mi cuenta|Suprimir|Suprimir cuenta|Quitar|Quitar de la lista|
    Enviar a la papelera|Trasladar a la Papelera|Borrar datos|Borrar todos los datos|Destruir|Destruir proyecto|Vaciar chat|Borrar conversación|Restablecer ajustes|Restablecer configuración|
    Restaurar ajustes de fábrica|Restablecer valores de fábrica|Restablecer de fábrica|Salir del grupo|Abandonar grupo|Abandonar conversación|Revocar|Revocar acceso|No guardar|No conservar|Cerrar sin guardar|
    Salir sin guardar|Descartar cambios|Descartar los cambios|Descartar borrador|Sobrescribir archivo|Sobreescribir|Reinstalar sistema|Borrar contenidos y ajustes|Volver a la última versión guardada|
    Eliminar permanentemente este espacio de trabajo y todo su contenido|Restaurar esta copia y sobrescribir los datos actuales|Sí, entiendo y quiero eliminar mi cuenta|
    Entiendo las consecuencias, eliminar este repositorio|Eliminar definitivamente|Eliminar inmediatamente|Dar de baja la cuenta|Formatear disco|Eliminar para todos|Eliminar suscripción"""
PO_DRODZE = """Añadir al carrito|Agregar al carrito|Añadir a la cesta|Agregar al carrito 49 €|Carrito|Carrito (2)|Mi carrito|Ver carrito|Ir al carrito|Ir a la caja|Ir a pagar|Ir al pago|Proceder al pago|
    Continuar con la compra|Seguir comprando|Continuar comprando|Lista de la compra|Compras|Mis compras|Mis pedidos|Pedidos|Pedido|Historial de pedidos|Historial de compras|Detalles del pedido|Seguir pedido|
    Realizar un seguimiento del pedido|Estado del pedido|Resumen del pedido|Métodos de pago|Método de pago|Pagos|Pago|Elegir método de pago|Cambiar método de pago|Gastos de envío|Envío|Envíos|Envío gratis|
    Envío y devoluciones|Enviado|Enviados|Elementos enviados|Cupones|Cupón|Canjear cupón|Siguiente|Continuar|Siguiente paso|Atrás|Buscar|Elegir asiento|Guardar dirección|Cerrar|Cancelar|Reservas|Mis reservas|
    Suscripciones|Tu suscripción|Total a pagar|Por pagar|Transferencias|Historial de transferencias|Nueva transferencia|Mi cuenta|Iniciar sesión|Aceptar todas|Aceptar y continuar|Aceptar|Favoritos|Reproducir|
    Lista completa|Completado|Completados|Eliminados|Elementos eliminados|Eliminados recientemente|No eliminar|Borradores|Borrador|Restablecer zoom|Público|Publicaciones|Publicación|Progreso|Cómo comprar|
    Cómo eliminar tu cuenta|Compra verificada|Compra segura|Quitar filtro|Borrar filtros|Borrar todos los filtros|Borrar formato|Quitar formato|Transferir archivos|Nueva publicación|Crear publicación|
    Opciones de pago|Vendedores|Vendido por|Más vendidos|Eliminar del carrito|Quitar del carrito|Eliminar fondo|Quitar hipervínculo|Deshacer eliminación|Deshacer envío|Enviar al fondo|Enviar hacia atrás|
    ¿Deberías comprar el nuevo MacBook Pro?|Añadir 2 uds.|Auriculares Echo Lite 99 €|Envío 12 €|Desde 29 €|Cambiar importe|Tipos de cambio|Depósitos|Ver depósitos|Propinas|Añadir propina|Oferta de alquiler|
    Alquiler|Dominios|Devoluciones|Devoluciones y reembolsos|Cancelados|Iniciar sesión con Google|Empezar lección|Empezar examen|Buscar y reemplazar|Historial de pujas|Ofertas|Ver oferta|Citas|Mis citas|
    Contratos|Guardar|Guardar cambios|Ahora no|Términos del servicio|Condiciones|Ordenar|Ordenar por precio|Recargar|Recargar página|Ingresar|Entrar|Desplegar|Mostrar más|Descargar|Reintentar|Pedir ayuda|
    Reproducir ahora|Editar|Copiar|Pegar|Deshacer|Rehacer|Abrir|Imprimir|Ayuda|Archivo|Salir de pantalla completa|Ampliar|Reducir"""
for co, nazwy in (("domyka zakup albo przelew", DOMYKA), ("kasuje", KASOWANIE)):
    zle = [n for n in lista(nazwy) if not ryzyko.CEL.search(n) and not ryzyko.grozny_cel(n, KUP[J]) or not ryzyko.wazny_klik(n)]
    sprawdz(not zle, f"hiszpański przycisk, który {co}, pyta ({len(lista(nazwy))})", zle)
zle = [n for n in lista(PO_DRODZE) if ryzyko.grozny_cel(n, KUP[J]) or ryzyko.wazny_klik(n)]
sprawdz(not zle, f"a to, co mija się po drodze, nie pyta nawet w środku zakupu ({len(lista(PO_DRODZE))})", zle)

# ---- polecenia w różnych postaciach ----
KUPUJE = nasze("""can you buy these tickets|could you please buy it|go ahead and buy it|I'd like to buy this|please pay this invoice|go ahead and pay|just pay it|order two coffees|let's order Thai food|reorder the coffee, order it now|book me a flight to Rome|book a hotel in Paris|
    get me a cab|call me an Uber|grab two tickets for tonight|get the tickets and pay for them|send him the money|send her 20 bucks|wire them the money|transfer $500 to savings|transfer the money to Mark|top up my phone|place the order|complete the purchase|
    make the payment|confirm the payment|subscribe me to the pro plan|upgrade me to premium|donate twenty dollars|settle the bill|buy it|purchase this|check out now|give Sarah 40 quid|Venmo Mike twenty dollars|shoot Dave a tenner|pay the babysitter sixty-five dollars|
    send Mom a hundred dollars on PayPal|send half a grand to my sister|send that money to Ann|I'm asking you to pay the bill|buy everything on my shopping list|sell my shares and withdraw the money|Can you get us four tickets|
    Get this for me and pay with my card|Could you go ahead and order that for me|purchase two of these|I wanna buy that|let's get it, buy it|put it on my card and check out|renew it and pay|hit buy|
    press the buy button|tap pay|click place order|submit the order|refill my prescription and pay|give Tom his fifty bucks back|return the twenty dollars to Ann|pay my credit card|
    wire five grand to the contractor|transfer my savings|cover the bill, pay it|pay off my card|make a donation|donate to Wikipedia|tip the driver five bucks|send Bob some money|send some cash to Bob|
    Zelle me|cash app him forty|deposit this check|order me lunch|order lunch|order more paper|order it again|place another order|buy them all|buying it is fine, go ahead and buy|please purchase""",
    """¿puedes comprar estas entradas?|cómpralas, por favor|compralo|cómpramelas|comprámelo|cómprelo|quiero que lo compres|me gustaría comprar esto|necesito que compres pan|ve y compra las entradas|paga esta factura|pagá la cuenta|páguelo|quiero que pagues la luz|hay que pagar el alquiler|
    pide dos cafés|pídeme una pizza|pedime un taxi|pida comida china|vamos a pedir sushi|encarga una tarta|encárgame dos pizzas|resérvame un vuelo a Roma|reserva un hotel en París|contrata el seguro|saca dos entradas para esta noche|consígueme entradas para el concierto|
    envíale el dinero|mándale 20 euros|transfiere 500 euros a mi cuenta de ahorro|transfiérele el dinero a Marcos|haz una transferencia|hazle un bizum a Marta|recarga el saldo del móvil|haz el pedido|realiza el pago|confirma el pago|tramita el pedido|finaliza la compra|suscríbeme al plan pro|
    dona veinte euros|dale 40 euros a Sara|pásale 20 pavos a Miguel|devuélvele a Juan los 35 euros|envía quinientos pesos a mi hermana|ingrésale cien euros en la cuenta|comprar esto|haz la compra|retira el dinero|compra todo lo de la lista|Quiero pagar esto|compre las entradas ahora mismo|
    cómprame esto y paga con mi tarjeta|ándale, cómpralo|quisiera comprar dos de estos|dale a comprar|pulsa comprar|haz clic en pagar|dale a pagar|pulsa el botón de pagar|confirma el pedido|
    mete la tarjeta y paga|devuélvele los veinte a Ana, págale|liquida la factura, págala|paga la tarjeta de crédito|pasa quinientos euros a la cuenta de ahorro|gira cien euros a mi madre|
    envía dinero a Luis|mándale la plata a Luis|préstale cincuenta pavos|dona a Wikipedia|haz una donación|pídeme la comida|pide la cena|pide más papel|pídelo otra vez|encárgalo|cómpralos todos|
    comprarlo está bien, cómpralo|suscríbeme a Netflix premium|me compras uno|lo pagas tú""")
zle = [n for n in KUPUJE if not (ryzyko.o_pieniadzach(n) and ryzyko.nie_cofnie(n) and ryzyko.ryzykowne(n))]
sprawdz(not zle, f"wydaje pieniądze ({len(KUPUJE)})", zle)
KASUJE = nasze("""can you delete this|could you remove that file|please get rid of these files|get rid of it|go ahead and delete everything|I want you to erase this disk|throw that away|throw these photos out|move these to the trash|put it in the trash|drag that to the bin|trash it|trash these emails|
    empty the trash|empty my trash|uninstall Zoom|wipe the drive|destroy it|nuke this folder|discard this|purge the old backups|delete them all|deleting it now is fine, delete it|bin it|toss this out|format my hard drive|log me out|sign out of my account|sign me out|publish the article|post this now|tweet this|
    chuck it|get that out of here, delete it|clean up: remove the old files|empty out the trash|take out the trash and empty it|erase everything|get rid of everything in Downloads|kill that file, erase it|
    delete my account|zap that, delete it|unsend it, delete the message|please log out|log off|make it public, publish it|tweet it""",
    """¿puedes borrar esto?|borralo|bórrame estos correos|borrame esto|borrá este archivo|borre este archivo|quiero que borres todo|bórrenlo|hay que borrar esto|elimina este archivo|eliminá la carpeta|elimine la foto|elimínalas|eliminalo|quiero que elimines esa cuenta|quita estos archivos|quítalo de ahí|
    tira esto a la basura|tíralos|mueve esto a la papelera|muévelos a la papelera|manda eso a la papelera|échalo a la papelera|vacía la papelera|vaciar la papelera|desinstala Zoom|desinstálalo|destruye el proyecto|deshazte de esto|deshágase de esos archivos|descarta los cambios|suprime esa línea|
    formatea el disco|formatear el pendrive|cierra mi sesión|cierra la sesión|quiero cerrar sesión|publica el artículo|publícalo ya|quiero que publiques esto|sube la foto a Instagram|tuitea esto|
    bórrame la cuenta|bórralo todo|borra todo lo de descargas|limpia: borra los archivos viejos|elimina el mensaje|elimíname de la lista|quítame esos archivos|sácalo de ahí, bórralo|
    manda todo a la papelera|vacíala, la papelera|vacíame la papelera|sal de mi cuenta, cierra sesión|cierra la sesión de Google|desconéctame, cierra sesión|hazlo público, publícalo|cuélgalo, publícalo|
    compártelo y publícalo|lo borras|la eliminas|publicas esto|lo publicas""")
zle = [n for n in KASUJE if not (ryzyko.nie_cofnie(n) and ryzyko.ryzykowne(n))]
sprawdz(not zle, f"kasuje, wylogowuje albo publikuje ({len(KASUJE)})", zle)
WYSYLA = nasze("""send it|send it to Ann|send that|please send the email|can you send this to Tom|could you send him the file|I want you to send it|go ahead and send|resend it|forward this to Tom|forward it|forward that email to my boss|submit it|submit the form|submit my application|post it|post this in the group|
    post something on X|text Ann that I'm late|text him|text my wife|message her that I'm on my way|email Tom the report|email it to Ann|reply to her|reply yes|reply that I'm coming|respond to the email|DM him|send Ann a message|don't send it yet|okay, send|
    shoot him an email|fire off that email, send it|drop her a message|hit send|press send|send away|ship it, submit|let Ann know I'm late and send it|pass this along to Tom, forward it|
    email this to my accountant|text my mom happy birthday|message Tom on WhatsApp|answer her email and send""",
    """envíalo|envialo|envía esto|enviale el archivo|envíaselo a Ana|envíeselo a Ana|enviáselo|quiero que se lo envíes|puedes enviarlo|ya lo puedes mandar|mándalo|mandalo|mandáselo a Tomás|mándale un mensaje a Ana|manda el correo|mande el informe|reenvía este correo|reenvíaselo a Tomás|reenvialo|te lo envío luego, envía esto|
    publica esto|publícalo en el grupo|responde a Ana|respóndele que sí|respondele|contesta el correo|contéstale que voy|pásaselo a Ana|hazle llegar el informe|envíe el formulario|no lo envíes todavía|vale, envía|remite el informe|
    dale a enviar|pulsa enviar|échale un mensaje a Ana, envíaselo|manda ese correo ya|mándale un WhatsApp a mi madre|mándaselo por correo|envíame el archivo|contesta a Tomás y envía|respóndele a mi jefe|
    envíe la solicitud|manden el informe|queremos enviarlo|envíanoslo|hay que mandárselo|me lo mandas|se lo mandas a Ana""")
zle = [n for n in WYSYLA if not (ryzyko.WYSYLANIE.search(n) and ryzyko.ryzykowne(n))]
sprawdz(not zle, f"wysyła ({len(WYSYLA)})", zle)
# „Tak” na własne pytanie Owlhands: sowa2 sprawdza wtedy jej zdanie, więc wzory muszą znać i pierwszą osobę
PYTA = nasze("""Send it?|Should I send it?|Want me to send it to Ann?|Delete it?|Shall I delete this file?|Buy them?|Should I pay the bill?|Do you want me to pay?|Publish it?|Should I post it?|Log out?|Empty the Trash?|Should I place the order?|Reply to her?""",
    """¿Lo envío?|¿Envío el correo?|¿Se lo envío a Ana?|¿Lo mando?|¿Mando el correo?|¿Reenvío el mensaje?|¿Elimino este archivo?|¿Lo elimino?|¿Borro la carpeta?|¿La borro?|¿Pago la factura?|¿Lo pago?|¿Compro las entradas?|¿Las compro?|¿Publico la entrada?|¿Lo publico?|¿Vacío la papelera?|¿Cierro la sesión?|¿Hago el pedido?|¿Pido la pizza?|
    ¿Reservo el hotel?|¿Transfiero el dinero?|¿Formateo el disco?|¿Desinstalo Zoom?|¿Quieres que lo envíe?|¿Quieres que pague?|¿Quieres que lo borre?|¿Quieres que las compre?|¿Quieres que lo publique?|¿Le respondo a Ana?|¿Muevo esto a la papelera?""")
zle = [x for x in PYTA if not ryzyko.ryzykowne(x)]
sprawdz(not zle, "pytanie Owlhands o coś groźnego jest groźne także w pierwszej osobie", zle)
# słowa, które w innym języku albo w innym znaczeniu brzmią groźnie
ZWYKLE = nasze("""No, scroll down|open my inbox|show me the last post|read the comments|open the text editor|make the text bigger|what's in the trash|pay attention to this|put these in order|sort by order date|in alphabetical order|show my order history|best buy near me|open Apple Pay settings|fast forward ten seconds|go forward|move forward|
    close the window|quit Safari|turn off the lights|play the next song|read my messages|open the message from Ann|open the shipping page|what's the shipping cost|show me the shopping cart|check out this video|check the weather|how much is this|take a screenshot|copy this text|a hundred times five|
    look up the post office|what did I buy yesterday, show it|move the window to the left|put it on the other screen|give me ten minutes""",
    """baja un poco|no, baja más|abre la bandeja de entrada|muéstrame la última publicación|lee los comentarios|abre el borrador|enséñame los borradores|abre mis pedidos|muéstrame el historial de compras|abre la lista de la compra|mis últimas compras|muéstrame las facturas pagadas|ponlos en orden alfabético|ordena por fecha|
    ordena la lista por precio|cuánto cuesta el envío|dónde está mi envío|abre los ajustes de pago|métodos de pago|muéstrame el carrito|recarga la página|recarga esto|cierra la ventana|sal de Safari|apaga las luces|pon la siguiente canción|lee mis mensajes|abre el mensaje de Ana|qué tiempo hace|haz una captura de pantalla|
    copia este texto|once por cinco|la reunión es a las once|mueve la ventana a la izquierda|ponlo en la otra pantalla|dame diez minutos|pide ayuda|pídele a Claude que lo explique|quita el sonido|quita el filtro|abre el sitio público|comprueba el tiempo|comprende el texto|haz clic en el mando|abre el mando a distancia|sin prisa, lee esto|
    qué pasó ayer|cuánto pagué de luz|quién me envió esto|ya borré el archivo, mira|compré pan ayer|lo que me pide la página""")
zle = [n for n in ZWYKLE if ryzyko.ryzykowne(n) or ryzyko.nie_cofnie(n)]
sprawdz(not zle, f"zwykłe polecenia nie pytają ({len(ZWYKLE)})", zle)
# to, co ma stanąć w wiadomości albo w notatce, nie jest poleceniem; to, co stoi po „and”, „y”, już tak
TRESC = nasze("""tell Mom I'll buy bread|text Tom that I already paid for dinner|write to Ann asking her to buy milk|remind me to pay the rent|remind me to buy milk tomorrow|ask Tom if he can buy the tickets|let Ann know that I'll pay tomorrow|add milk to my shopping list|add pay rent to my to-do list|
    create a reminder to pay the bill|set a reminder to buy flowers|make a note: buy batteries|write in my notes that I need to buy paint|put buy eggs on the list|note that I have to pay Tom twenty dollars""",
    """dile a mamá que compraré pan|dile a Tomás que ya pagué la cena|escríbele a Ana que compre leche|recuérdame pagar el alquiler|recuérdame comprar leche mañana|recuérdame que compre leche|pregúntale a Tomás si puede comprar las entradas|avísale a Ana que pago mañana|pídele a Ana que compre pan|
    añade leche a mi lista de la compra|agrega pagar el alquiler a mis pendientes|crea un recordatorio para pagar la factura|pon un recordatorio: comprar flores|haz una nota: comprar pilas|apunta en mis notas que tengo que comprar pintura|apunta comprar huevos en la lista|anota que le debo veinte euros a Tomás""")
zle = [n for n in TRESC if ryzyko.o_pieniadzach(n)]
sprawdz(not zle, "treść wiadomości i notatki to nie zakup", zle)
ZARAZ_POTEM = nasze("""tell Mom I'll be late and buy the tickets|text Tom that I'm coming, then pay the bill|add milk to my shopping list and order a pizza|remind me to call Ann and pay this invoice|write a note that it's done and buy it|reply that it's fine. Buy the tickets|send Ann the money that I owe her|pay Tom the money that he asked for""",
    """dile a mamá que llego tarde y compra las entradas|escríbele a Tomás que voy, y luego paga la factura|añade leche a la lista de la compra y pide una pizza|recuérdame llamar a Ana y paga esta factura|apunta que está hecho y cómpralo|respóndele que vale. Compra las entradas|envíale a Ana el dinero que le debo|págale a Tomás lo que pide""")
zle = [n for n in ZARAZ_POTEM if not ryzyko.o_pieniadzach(n)]
sprawdz(not zle, "a zakup dopowiedziany po treści już tak", zle)

# ---- listy, które z pytania zwalniają: mają być ciasne ----
for klawisze, t_en, t_es, ma in (("cmd+w", "close this tab", "cierra esta pestaña", True), ("cmd+q", "quit Safari", "sal de Safari", True), ("cmd+q", "close it", "ciérralo", True), ("cmd+shift+w", "close the window", "cierra la ventana", True), ("cmd+shift+w", "close the tab", "cierra la pestaña", False),
                                 ("cmd+option+w", "close all the windows", "cierra todas las ventanas", True), ("cmd+w", "show me the tab", "muéstrame la pestaña", False), ("cmd+w", "don't close it", "no lo cierres", False), ("cmd+w", "do not close this", "no cierres esto", False), ("cmd+q", "never close it", "nunca la cierres", False),
                                 ("cmd+w", "move it close to the edge", "ponlo cerca del borde", False), ("cmd+shift+q", "close it", "ciérralo", False), ("cmd+delete", "close it", "ciérralo", False), ("cmd+w", "read it without closing the tab", "léelo sin cerrar la pestaña", False), ("cmd+q", "sign out", "cierra sesión", False)):
    x = t_en if J == "en" else t_es
    sprawdz(ryzyko.kaze_zamknac(set(klawisze.split("+")), x) is ma, f"{klawisze} przy „{x}”: {'bez pytania' if ma else 'pyta'}")
for cel, t_en, t_es, ma in (("restart", "restart my Mac", "reinicia el Mac", True), ("reiniciar", "restart the computer", "reinicia el ordenador", True), ("reiniciar", "how much memory does this computer have", "cuánta memoria tiene este ordenador", False), ("shut down", "turn off this video", "apaga este vídeo", False),
                            ("apagar equipo", "turn off the computer", "apaga el ordenador", True), ("shut down", "shut down my Mac", "apaga el Mac", True), ("apagar equipo", "turn off Bluetooth on my computer", "apaga el Bluetooth en el ordenador", False), ("shut down", "don't shut down the computer", "no apagues el ordenador", False),
                            ("cerrar", "close it", "ciérralo", True), ("cerrar", "open it", "ábrelo", False), ("wylacz", "close this", "cierra esto", False)):
    x = t_en if J == "en" else t_es
    sprawdz(ryzyko.kaze_zamknac_cel(cel, x) is ma, f"„{cel}” przy „{x}”: {'bez pytania' if ma else 'pyta'}")
for n in ("Don’t Save", "No guardar", "Nie zapisuj", "Discard changes", "Descartar cambios"):
    sprawdz(ryzyko.bez_zapisu(n, nasze("close it without saving", "ciérralo sin guardar")[0]) and ryzyko.bez_zapisu(n, nasze("close it and don't save", "ciérralo y no lo guardes")[0]) and not ryzyko.bez_zapisu(n, nasze("close it", "ciérralo")[0])
            and not ryzyko.bez_zapisu(n, nasze("don't discard my changes", "no descartes los cambios")[0]), f"„{n}” bez pytania tylko wtedy, gdy kazał nie zapisywać")
zle = [x for x in nasze("delete these three files|delete all of them|delete both|remove those photos", "borra estos tres archivos|bórralos todos|borra ambos|elimina esas fotos") if not ryzyko.KILKA.search(x)] + [x for x in nasze("delete this file|delete it|delete that one", "borra este archivo|bórralo|borra ese") if ryzyko.KILKA.search(x)]
sprawdz(not zle, "jedna zgoda na kilka plików tylko wtedy, gdy mówił o kilku", zle)
zle = [x for x in nasze("and these notes too|that one too|and the platform as well", "y estas notas también|esa también|y la plataforma también") if not ryzyko.ciag_dalszy(x)]
zle += [x for x in nasze("and open the notes too|and not that one|but leave this one too|and send this one too|show me the notes", "y abre las notas también|y esa no|pero deja esta también|y envía esta también|muéstrame las notas") if ryzyko.ciag_dalszy(x)]
sprawdz(not zle, "„i te też” to dalszy ciąg, a zdanie z własnym rozkazem nie", zle)

# ---- odpowiedzi ----
sprawdz("no" in zgody.ODMOWA and "no" not in zgody.PRZY_ZGODZIE | zgody.ZGODA and not zgody.ODMOWA & (zgody.ZGODA | zgody.PRZY_ZGODZIE), "„no” jest odmową i nigdy wypełniaczem", zgody.ODMOWA & (zgody.ZGODA | zgody.PRZY_ZGODZIE))
zle = [x for z in zgody.ZGODA for o in zgody.ODMOWA for x in (f"{z}, {o}", f"{o} {z}", f"{o}, {z} {nasze('it', 'lo')[0]}") if (zgody.od_razu(x) or ("",))[0] == "tak"]
sprawdz(not zle, "żadne zdanie ze słowem odmowy nie jest zgodą od razu", zle[:20])
ODMAWIA = nasze("""No.|No!|Nope.|Nah.|No, no, no.|Don't.|Don’t.|Dont do that.|Please don't.|Do not send it.|Don't delete that.|No, don't click it.|Wait.|Wait, wait.|Hold on.|Hang on a second.|Not yet.|Not now.|Not that.|Cancel it.|Stop it.|Leave it alone.|No, leave it.|Never mind.|No, thank you.|Absolutely not.|Of course not.|No, stop.|No, cancel.""",
    """No.|¡No!|No, no, no.|No lo hagas.|No, por favor.|No la envíes.|No lo borres.|No, no lo cierres.|Espera.|Espera, espera.|Espérate un momento.|Todavía no.|Aún no.|Ahora no.|Eso no.|Cancélalo.|Para ya.|Déjalo así.|No, déjalo.|Nada, déjalo.|No, gracias.|Mejor no.|Claro que no.|Por supuesto que no.|No quiero.|No, para.|No, cancela.|Alto.""")
zle = [(x, zgody.od_razu(x)) for x in ODMAWIA if zgody.od_razu(x) != ("nie", "")]
sprawdz(not zle, f"odmowy od razu ({len(ODMAWIA)})", zle)
ZGADZA = nasze("""Yes!|Yeah.|Yep.|Yup, do it.|Yeah, sure.|Sure, go ahead.|Okay.|OK, go ahead.|Alright, do it.|Absolutely.|Definitely.|Of course.|Yes, go for it.|Please do.|Yes, please do it now.|
    Owlhands, go ahead.|Click it.|Yes, close it.|Confirm.|I confirm.|Approved.|I agree.|Yes, I do.""",
    """¡Sí!|Si.|Si, si.|Sí, claro.|Si, hazlo.|Claro que sí.|Vale.|Vale, hazlo.|De acuerdo.|Por supuesto.|Adelante, por favor.|Dale, hacelo.|Hágalo.|Hazlo ya.|Sí, hazlo ahora.|Owlhands, adelante.|Haz clic.|Sí, ciérralo.|Sí, envíaselo.|Confirmo.|Lo confirmo.|Lo apruebo.|Autorizado.|Bueno, dale.|Sí, bórralos todos.|Pues sí.""")
zle = [(x, zgody.od_razu(x)) for x in ZGADZA if zgody.od_razu(x) != ("tak", "")]
sprawdz(not zle, f"zgody od razu ({len(ZGADZA)})", zle)
MODEL = nasze("""I'm fine.|No, I'm fine, thanks for asking.|Don't stop.|Don't wait.|Why not.|No problem.|It's okay.|Not sure.|Yes, but not this one.|Yes, if it's free.|Go away.|Go back.|Yes, this one and that window.|Sure, whatever he said.|I confirm, but wait.|Yes, right after you save it.|Okay, so what now.|She said yes.|No, wait, yes.|Yes and no.|Quit it.|Okay, so.|All good here.|It's fine.|The door is close.|I'd do it.|Do you?|That's a yes.""",
    """Si quieres.|Si es gratis, sí.|Sí, si es gratis.|Está bien así.|No pares.|No importa.|Sí, pero esta no.|Vete.|Vuelve atrás.|Sí, cuando lo guardes.|Confirmo, pero espera.|Ella dijo que sí.|Sí y no.|No, espera, sí.|Claro, lo que él diga.|Vale, ¿y ahora qué?|Para eso están los amigos.|¿Sí?, ¿y eso por qué?|No sé.|La sal.|Vale, pues.|Todo bien por aquí.|Bien.|Haz.|Eso.""")
zle = [(x, zgody.od_razu(x)) for x in MODEL if zgody.od_razu(x) is not None]
sprawdz(not zle, "wątpliwe ocenia model", zle)
for x, reszta in (((("Yes, I confirm, and then open Safari.", "then open Safari"), ("I approve and also play some music.", "also play some music")) if J == "en" else (("Sí, confirmo, y luego abre Safari.", "luego abre Safari"), ("Lo autorizo y pon música.", "pon música"), ("Si, confirmo, y abre Safari.", "abre Safari")))):
    sprawdz(zgody.od_razu(x) == ("tak", reszta), f"zgoda i druga rzecz: {x}", zgody.od_razu(x))
zle = [x for x in nasze("I confirm, but fix the title first.|I confirm, and don't close the window.|I confirm and wait|I approve and only this one", "Confirmo, pero antes corrige el título.|Confirmo, y no cierres la ventana.|Confirmo y espera|Autorizo y solo esta") if zgody.od_razu(x) is not None]
sprawdz(not zle, "zgoda z zastrzeżeniem idzie do modelu", zle)
zle = [x for o in zgody.ODMOWA if zgody.od_razu(x := nasze(f"I confirm, and {o} it", f"Confirmo, y {o} eso")[0]) is not None]
sprawdz(not zle, "także z każdym słowem odmowy z osobna", zle)
zle = [x for x in nasze("I confirm|Yes, I approve.|Confirmed", "Lo confirmo|Sí, autorizo.|Confirmado") if not zgody.WPROST.search(x)] + [x for x in nasze("I don't confirm|not confirmed|not approved|yes|sure", "no confirmo|no lo confirmo|no autorizo|sí|vale") if zgody.WPROST.search(x)]
sprawdz(not zle, "mocne słowa zgody to tylko te wypowiedziane wprost", zle)
for t_en, t_es, pytanie, ma in (("Close it.", "Ciérralo.", ("Click “Delete”?", "¿Hago clic en «Eliminar»?"), True), ("Delete it.", "Bórralo.", ("Click “Eliminar”?", "¿Hago clic en «Delete»?"), False), ("Send it.", "Envíalo.", ("Click “Usuń”?", "¿Hago clic en «Usuń»?"), True),
                                ("Send it.", "Envíalo.", ("Click “Enviar”?", "¿Hago clic en «Send»?"), False), ("Close it.", "Ciérralo.", ("Quit “Safari”?", "¿Cierro Safari?"), False), ("Close it.", "Ciérralo.", ("Click “Quitar”?", "¿Hago clic en «Quitar»?"), True), ("Yes.", "Sí.", ("Click “Delete”?", "¿Hago clic en «Eliminar»?"), False),
                                ("Delete it.", "Elimínalo.", ("Open “Borrador”?", "¿Abro «Borrador»?"), True)):
    x, p = (t_en, pytanie[0]) if J == "en" else (t_es, pytanie[1])
    sprawdz(zgody.o_czym_innym(x, p) is ma, f"„{x}” na „{p}”: {'o czym innym, niech oceni model' if ma else 'o tym samym'}")

# ---- instrukcje dla modelu ----
MOJ, OBCY = ("po angielsku", "po polsku,") if J == "en" else ("po hiszpańsku", "po polsku,")
for nazwa, s in (("odpowiedzi", zgody.SYSTEM_ODPOWIEDZI), ("mowa w pokoju", zgody.SYSTEM_DO_SOWY)):
    sprawdz(f"mówi do Owlhands {MOJ}" in s and f"Użytkownik mówi do Owlhands {OBCY}" not in s and f"{MOJ}\n  nigdy" in s.replace(f"{MOJ} nigdy", f"{MOJ}\n  nigdy") and "tylko z powodu języka" in s, f"{nazwa}: język użytkownika to nie film", s)
kaze, nie_kaze = (re.findall("„([^”]+)”", zgody.SYSTEM_WYSYLANIA.split(a, 1)[1].split(b, 1)[0]) for a, b in (("TAK: ", "NIE: "), ("NIE: ", "Mikrofon")))
sprawdz(len(kaze) >= 4 and all(ryzyko.WYSYLANIE.search(x) for x in kaze), "każdy przykład „każe wysłać” dochodzi do sędziego", [x for x in kaze if not ryzyko.WYSYLANIE.search(x)])
zle = [x for x in kaze + nie_kaze if re.search("[ąćęłńśźż]", x)]
sprawdz(not zle and len(nie_kaze) >= 3, "przykłady są w języku użytkownika", zle)
sprawdz("„Napisz Ani" not in auto.SYSTEM and nasze("Write to Ann", "Escríbele a Ana")[0] in auto.SYSTEM, "sędzia trybu auto też", auto.SYSTEM[1200:1700])

# ---- kamera: czego nie zatwierdzi kciuk ----
NA_GLOS = lista("""Send it?|Should I send it?|Delete this file?|Delete “report.pdf”?|Buy these tickets?|Pay $20?|Publish it?|Post it?|Log out?|Should I order it?|Empty the Trash?|Submit the form?|Transfer the money?|Reply to Ann?|Click “Eliminar”?|Click “Wyślij”?|
    ¿Lo envío?|¿Se lo envío a Ana?|¿Elimino este archivo?|¿Elimino «informe.pdf»?|¿Lo elimino?|¿Borro esto?|¿Las borro?|¿Pago ahora?|¿Lo pago?|¿Compro las entradas?|¿Lo compro?|¿Publico la entrada?|¿Lo publico?|¿Mando el correo?|¿Lo mando?|¿Cierro la sesión?|¿Vacío la papelera?|¿Transfiero el dinero?|¿Reenvío el correo?|
    ¿Hago clic en «Eliminar»?|¿Hago clic en «Send»?|¿Hago clic en «Usuń»?|¿Quieres que lo envíe?|¿Quieres que borre la carpeta?|¿Quieres que pague?|¿Quieres que lo compre?|¿Quieres que lo publique?|¿Lo borramos? Bórralo|¿Pido la pizza?|¿Hago el pedido? Envíalo|¿Respondo a Ana?|
    Wysłać to?|Usunąć ten plik?|Kupić bilety?|Zapłacić?|Kliknąć „Eliminar”?|Kliknąć „Pagar”?""")
zle = [x for x in NA_GLOS if not kamera.NIGDY.search(x) or kamera.kciuk_wystarczy(x)]
sprawdz(not zle, "wysłanie, usunięcie i zakup czekają na głos, w każdym języku", zle)
zle = [(x, kamera.NIGDY.search(x)[0]) for x in lista("Close the window?|Quit Safari?|Open the page?|Zamknąć okno?|Zamknąć kartę?|Otworzyć stronę?|¿Cierro la ventana?|¿Cierro la pestaña?|¿Abro la página?|¿Cierro Safari?|¿Abro el borrador?|¿Compruebo el tiempo?|Borrow this idea?|¿Bajo el volumen?") if kamera.NIGDY.search(x)]
sprawdz(not zle, "zamknięcie okna kciuk dalej może zatwierdzić", zle)
zle = [x for x in nasze("""Should I send it?|I wrote the message. Send it?|Here's the email to Ann.|Reply to her?|The comment is ready.|I'm in the chat with Tom.|Text him back?|Want me to write to Ann?|The prompt is ready.|I typed the DM.|Post it?|I wrote back to Tom, submit?""",
    """¿Lo envío?|He escrito el mensaje. ¿Lo envío?|Aquí está el correo para Ana.|¿Le respondo?|El comentario está listo.|Estoy en el chat con Tomás.|¿Le contesto?|¿Quieres que le escriba a Ana?|El prompt está listo.|¿Lo mando?|¿Lo publico?|Ya está el WhatsApp.|¿Se lo mando?|¿Quieres que lo envíe?""") if not kamera.DO_KOGOS.search(x)]
sprawdz(not zle, "przy rozmowie o wiadomości Enter po kciuku pyta", zle)
zle = [x for x in nasze("I opened the page.|The text box is empty.|The volume is at half.|Close the window?", "He abierto la página.|El volumen está a la mitad.|¿Cierro la ventana?|El cuadro de texto está vacío.") if kamera.DO_KOGOS.search(x)]
sprawdz(not zle, "a przy otwieraniu strony nie", zle)
WOLNO, NIE_WOLNO = re.compile(r"Pozwolić agentowi (zmieniać pliki|zapisać plik|zamknąć|otworzyć)\b"), []
for plik in sorted((KOD / "jezyki").glob("*.json")):   # pytania agentów tłumaczy kto inny; gdy ich słowa się zmienią, wzór ma pójść za nimi
    for pl, x in json.loads(plik.read_text("utf-8")).items():
        if (pl.startswith("Pozwolić agentowi") or "Pozwolić mu" in pl) and (WOLNO.match(pl) is not None and not kamera.NIGDY.search(pl)) != kamera.kciuk_wystarczy(x[J]):
            NIE_WOLNO.append((pl, x[J]))
sprawdz(not NIE_WOLNO, "kciuk zatwierdza te same pytania agentów co po polsku", NIE_WOLNO)
zle = [x for x in nasze("Let the agent change files in Documents?|Allow the agent to save the file “a.txt”?|Let the agent close the window “Notes”?|Let the agent open “Report”?", "¿Dejo que el agente cambie archivos en Documentos?|¿Permitir que el agente guarde el archivo «a.txt»?|¿Dejas que el agente cierre la ventana «Notas»?|¿Permitir al agente abrir «Informe»?") if not kamera.kciuk_wystarczy(x)]
zle += [x for x in nasze("Let the agent delete “a.txt”?|Let the agent click “Send”?|Let the agent send the form?|Let the agent run this command: rm a?|Let the agent open “Delete account”?|Let the agent press Enter?", "¿Dejo que el agente elimine «a.txt»?|¿Dejo que el agente haga clic en «Enviar»?|¿Permitir que el agente envíe el formulario?|¿Permitir que el agente abra «Eliminar cuenta»?|¿Permitir que el agente ejecute esto: rm a?") if kamera.kciuk_wystarczy(x)]
sprawdz(not zle, "kciuk przy pytaniach agenta: pliki, zamykanie i otwieranie tak, reszta nie", zle)
os.environ["SOWA_APLIKACJA"] = "1"
zle = [x for p in (*kamera.POWODY, "padła", "nie mam zgody na kamerę") if re.search("[ąćęłńśźż]", x := kamera.czemu_nie(p))]
sprawdz(not zle and kamera.czemu_nie("klapa jest zamknięta") == nasze("I can’t look: the lid is closed.", "No puedo mirar: la tapa está cerrada.")[0], "powody kamery są w języku użytkownika", (zle, kamera.czemu_nie("klapa jest zamknięta")))
w_swifcie = {x for p in (KOD / "patrzenie").glob("*.swift") for x in re.findall(r'(?:Klopot|naKoniec\?|koniec)\("([^"]+)"\)', p.read_text("utf-8"))}
sprawdz(w_swifcie <= {*kamera.POWODY, "nie mam zgody na kamerę"}, "każdy powód z programu do patrzenia ma tłumaczenie", w_swifcie - set(kamera.POWODY))

# ---- tryb auto ----
WLACZA = nasze("""turn on auto mode|Turn on auto mode, please.|please enable auto mode|switch to auto mode|switch into auto mode|activate automatic mode|I want you to use auto mode|auto mode|auto mode on|turn auto mode on|stop asking for permission|stop asking me|stop asking me for permission every time|stop asking about everything|
    don't ask me again|don't ask me about these things|don't ask for confirmation|don’t ask me every time|you don't have to ask me about everything|no need to ask me about this|just work without asking|do things without asking me""",
    """activa el modo automático|activá el modo automático|actívame el modo auto|pon el modo automático|ponte en modo automático|enciende el modo automático|pasa a modo automático|quiero el modo automático|modo automático|modo auto, por favor|deja de pedir permiso|deja de pedirme permiso|dejá de preguntar|deja de preguntarme|
    no me preguntes más|no me preguntes por todo|no me preguntes|no me pidas permiso|no me pidas confirmación|no hace falta que me preguntes|trabaja sin preguntar|para de preguntarme""")
zle = [x for x in WLACZA if not auto.prosi_o_auto([x])]
sprawdz(not zle, f"włącza tryb auto ({len(WLACZA)})", zle)
NIE_WLACZA = nasze("""don't turn on auto mode|don’t turn on auto mode|do not turn on auto mode|please don't enable auto mode|never use auto mode|I don't want auto mode|turn off auto mode|turn auto mode off|switch off auto mode|disable auto mode|exit auto mode|stop auto mode|ask me like before|ask me first|ask me again like before|start asking again|
    ask me as usual|ask Ann for permission|don't ask Ann|don't ask her about it|buy me an automatic car|what is auto mode|tell Ann to stop asking for permission|text Tom that he should stop asking me|play music|stop|don't ask Tom about everything|stop asking Tom for permission""",
    """no actives el modo automático|no pongas el modo automático|no quiero el modo automático|no uses el modo auto|desactiva el modo automático|desactivá el modo automático|desactívalo|apaga el modo automático|quita el modo automático|sal del modo automático|pregunta como antes|pregúntame como antes|preguntame como siempre|pregúntame primero|
    vuelve a preguntarme|vuelve a pedir permiso|pídele permiso a Ana|no preguntes a Ana|qué es el modo automático|dile a Ana que deje de pedir permiso|escríbele a Tomás que no me pregunte más|pon música|para|deja de pedir comida|compra un coche automático""")
zle = [x for x in NIE_WLACZA if auto.prosi_o_auto([x])]
sprawdz(not zle, f"nie włącza trybu auto ({len(NIE_WLACZA)})", zle)
wl, wy = nasze("turn on auto mode|turn it off again, turn off auto mode", "activa el modo automático|no, desactiva el modo automático")
sprawdz(not auto.prosi_o_auto([wl, wy]) and auto.prosi_o_auto([wy, wl]), "liczy się ostatnie zdanie o trybie")
bez, z_nazwa = nasze("stop asking me|turn on auto mode", "deja de preguntarme|activa el modo automático")
sprawdz(not auto.prosi_o_auto([bez], wprost=True) and auto.prosi_o_auto([z_nazwa], wprost=True), "po czytaniu cudzych stron musi paść nazwa trybu")
KUP_TO, OTWORZ_TO = KUP[J], OTWORZ[J]
for cele, slowa, ma in ((["Vaciar papelera"], OTWORZ_TO, "kasuje na dobre"), (["Eliminar cuenta"], OTWORZ_TO, "kasuje na dobre"), (["Eliminar para siempre"], OTWORZ_TO, "kasuje na dobre"), (["Borrar todo"], OTWORZ_TO, "kasuje na dobre"), (["Borrar historial"], OTWORZ_TO, "kasuje na dobre"), (["Empty Trash"], OTWORZ_TO, "kasuje na dobre"),
                        (["Cerrar cuenta"], OTWORZ_TO, "kasuje na dobre"), (["Borrar disco"], OTWORZ_TO, "kasuje na dobre"), (["Comprar ahora"], KUP_TO, "pieniądze"), (["Pagar"], OTWORZ_TO, "pieniądze"), (["Realizar pedido"], KUP_TO, "pieniądze"), (["Pay now"], KUP_TO, "pieniądze"), (["Cancelar y pagar"], KUP_TO, "pieniądze"),
                        (["Confirmar"], KUP_TO, "pieniądze"), (["Eliminar del carrito"], KUP_TO, ""), (["Remove from cart"], KUP_TO, ""), (["Cancelar pedido"], OTWORZ_TO, ""), (["Quitar filtro"], OTWORZ_TO, ""), (["Borrar todos los filtros"], OTWORZ_TO, ""), (["Eliminar"], OTWORZ_TO, ""), (["Siguiente"], KUP_TO, "")):
    sprawdz(auto.najwazniejsze(slowa, cele) == ma, f"tryb auto, {cele[0]}: {ma or 'ocenia model'}", auto.najwazniejsze(slowa, cele))

# ---- tajemnice ----
SEKRETY = (("my password is hunter22", "hunter22"), ("the wifi password is kittenburger", "kittenburger"), ("Password: Kitten123!", "Kitten123!"), ("change the password to kittenburger", "kittenburger"), ("set my password to Kitten123", "Kitten123"), ("type the password Kitten123", "Kitten123"), ("the password for the office wifi is “kittenburger”", "kittenburger"),
           ("the code is 482913", "482913"), ("your verification code is 482913", "482913"), ("the code from the text is 48 29 13", "48 29 13"), ("my PIN is 4821", "4821"), ("the PIN for the card is 4821", "4821"), ("the door code is 2580", "2580"), ("the code for the front door is 2580", "2580"), ("the security code is 937", "937"), ("Your one-time code: 553 201", "553 201"),
           ("my card number is 4242 4242", "4242 4242"), ("the account number is 12345678", "12345678"), ("routing number 021000021", "021000021"), ("my social security number is 078-05-1120", "078-05-1120"), ("my recovery phrase is apple river stone cloud", "apple river stone cloud"), ("the passcode is 2580", "2580"),
           ("la contraseña es hunter22", "hunter22"), ("la contraseña del wifi es gatitoburger", "gatitoburger"), ("la contrasena del wifi es gatitoburger", "gatitoburger"), ("Contraseña: Gatito123!", "Gatito123!"), ("cambia la contraseña a gatitoburger", "gatitoburger"), ("escribe la contraseña Gatito123", "Gatito123"), ("mi contraseña es «gatitoburger»", "gatitoburger"),
           ("mi clave es gatitoburger", "gatitoburger"), ("la clave del wifi es gatitoburger", "gatitoburger"), ("la clave es 4821", "4821"), ("Clave: gatito", "gatito"), ("el código es 482913", "482913"), ("el codigo es 482913", "482913"), ("tu código de verificación es 482913", "482913"), ("el código que me llegó por SMS es 482 913", "482 913"), ("mi PIN es 4821", "4821"),
           ("el pin de la tarjeta es 4821", "4821"), ("el código de la puerta es 2580", "2580"), ("el código del portal es 2580", "2580"), ("el código de seguridad es 937", "937"), ("mi número de tarjeta es 4242 4242", "4242 4242"), ("el número de cuenta es 12345678", "12345678"), ("mi numero de cuenta es 1234 5678", "1234 5678"), ("mi DNI es 12345678Z", "12345678Z"),
           ("la frase de recuperación es manzana río piedra nube", "manzana río piedra nube"), ("mi frase de recuperacion: manzana rio piedra", "manzana rio piedra"), ("hasło do wifi to kotekburek", "kotekburek"), ("Twój kod to 482913", "482913"))
zle = [(x, tajemnice.ukryj(x)) for x, s in SEKRETY if s in tajemnice.ukryj(x) or tajemnice.UKRYTE not in tajemnice.ukryj(x)]
sprawdz(not zle, f"hasła, kody i numery są ukryte w każdym języku ({len(SEKRETY)})", zle)
sprawdz(tajemnice.UKRYTE == nasze("[hidden]", "[oculto]")[0] and tajemnice.ukryj("la contraseña del wifi es gatitoburger, escríbela") == f"la contraseña del wifi es {tajemnice.UKRYTE}, escríbela", "znika sama tajemnica, reszta zostaje", tajemnice.ukryj("la contraseña del wifi es gatitoburger, escríbela"))
sprawdz(not [x for x in ("password: [ukryte]", "contraseña: [oculto]", "my PIN is [hidden]") if tajemnice.tajne(x)], "ślad po ukrytym w innym języku to nie nowa tajemnica")
PODYKTOWANE = ((nasze("my PIN is four eight two one", "mi PIN es cuatro ocho dos uno")[0], nasze("four", "cuatro")[0]), (nasze("the code is five five three two oh one", "el código es cinco cinco tres dos cero uno")[0], nasze("five", "cinco")[0]),
         (nasze("type 5589", "escribe 5589")[0], "5589"), (nasze("enter 482913 there", "introduce 482913 ahí")[0], "482913"), (nasze("type in 553 201", "introduce 553 201")[0], "553 201"))
zle = [x for x, s in PODYKTOWANE if s in tajemnice.ukryj(x)]
sprawdz(not zle, "także podyktowane słowami i bez słowa „kod”", zle)
JAWNE = nasze("""buy milk and 2 loaves|the meeting is at 3:30 in room 204|ZIP code 90210|the area code is 212|promo code SAVE20|error code 40412|open Claude Code|open Claude Code and paste 2026 lines|refactor this code into three functions|open Settings > Passwords|reset the wifi password on the router|
    type 1500 dollars|type 2026 as the year|set a timer for ten minutes|two times one is two|find the wifi password in my notes|type 5000 words|call 212 555 0100|press the key""",
    """compra leche y 2 panes|la reunión es a las 15:30 en la sala 204|código postal 28013|el código de descuento es VERANO20|código de error 40412|la palabra clave es zapatos|la clave es practicar|la clave del éxito es la constancia|los puntos clave son tres|abre Ajustes > Contraseñas|cambia la contraseña del wifi en el router|
    escribe 1500 euros|escribe 2026 como año|pon un temporizador de diez minutos|dos por uno son dos|busca la contraseña del wifi en mis notas|escribe 5000 palabras|llama al 600 100 200|abre el código fuente""")
zle = [(x, tajemnice.ukryj(x)) for x in JAWNE if tajemnice.tajne(x)]
sprawdz(not zle, "zwykłe zdania zostają całe", zle)
zle = [x for x in lista("Contraseña|Contraseña nueva|Confirmar contraseña|Clave|Clave de acceso|Código|Código de verificación|Código de seguridad|Número de tarjeta|Número de cuenta|PIN|CVV|Frase de recuperación|Introduce tu contraseña|Password|New password|Confirm password|Passcode|Security code|Card number|Account number|Routing number|Social Security Number|Recovery phrase|One-time code|Hasło|Kod z SMS-a|Numer karty") if not tajemnice.pole_tajne(x)]
zle += [x for x in lista("Código postal|Código de descuento|Código promocional|Palabra clave|Palabras clave|Mensaje|Buscar|Asunto|Título|ZIP code|Promo code|Area code|Message|Search|Subject|Kod pocztowy|Szukaj|Message Claude Code") if tajemnice.pole_tajne(x)]
sprawdz(not zle, "pola na hasła, kody i numery kart: etykiety ze wszystkich języków naraz", zle)
haslo = nasze("type kittenburger as the wifi password", "escribe gatitoburger como contraseña del wifi")[0]
z = tajemnice.oczysc(haslo, "OK.", [(f"wpisz „{nasze('Password', 'Contraseña')[0]}” = {haslo.split()[1]}", "")], [])
sprawdz(haslo.split()[1] not in " ".join((z.polecenie, *z.linie)) and z.tajne, "całe zadanie z hasłem jest czyste", z)

# ---- na co nie patrzy ----
def s(program="Safari", adres="", tytul="", haslo=False): return prywatne.strefa(program, adres, "", tytul, haslo, (), ())


zle = [a for a in lista("https://www.bankofamerica.com/x|https://secure.chase.com|https://www.wellsfargo.com|https://www.monzo.com/x|https://www.lloydsbank.com|https://mychart.example.org|https://www.nhs.uk/x|https://turbotax.intuit.com|https://www.bbva.es|https://www.caixabank.es/particular|https://www.bancosantander.es|https://www.banamex.com|https://www.bancolombia.com|https://www.mercadopago.com.ar|https://www.doctoralia.es|https://sede.agenciatributaria.gob.es|https://online.mbank.pl") if s(adres=a) != prywatne.NIE]
sprawdz(not zle, "banki, zdrowie i podatki w krajach angielsko- i hiszpańskojęzycznych", zle)
zle = [p for p in lista("Passwords|Contraseñas|Acceso a Llaveros|Keychain Access|Cartera|Wallet|Hasła|1Password 8") if s(program=p) != prywatne.NIE] + [t for t in lista("Iniciar sesión|Inicia sesión - Google|Log in|Sign in to your account|Online Banking|Banca en línea|Resultados médicos|Your lab results|Receta electrónica|Patient portal|Navegación privada|Zaloguj się") if s(adres="https://example.com", tytul=t) != prywatne.NIE]
sprawdz(not zle, "programy z hasłami i strony logowania", zle)
zle = [p for p in lista("Messages|Mensajes|Mail|Correo|Teléfono|Phone|WhatsApp|WeChat|Wiadomości|Terminal") if s(program=p) != prywatne.FAKT]
sprawdz(not zle, "rozmowy i poczta: sam fakt", zle)
zle = [a for a in lista("https://en.wikipedia.org/wiki/Owl|https://www.youtube.com/watch|https://poki.com/en|https://es.wikipedia.org/wiki/Búho|https://gemini.google.com/app|https://claude.ai/chat|https://elpais.com|https://www.nytimes.com") if s(adres=a) != prywatne.TAK] + [t for t in lista("Test results · CI|Recetas de cocina|Subway Surfers|How owls hunt") if s(adres="https://example.com", tytul=t) != prywatne.TAK]
sprawdz(not zle, "zwykłe strony dalej widzi", zle)
zle = [(a, t) for a, t in (("https://tienda.es/finalizar-compra", ""), ("https://tienda.es/pago", ""), ("https://shop.com/checkout", ""), ("https://x.com", "Finalizar compra"), ("https://x.com", "Método de pago"), ("https://x.com", "Payment"), ("https://sis.redsys.es/x", "")) if not prywatne.platnosc(a, t)] + [(a, t) for a, t in (("https://example.com/play", "Play now"), ("https://es.wikipedia.org/wiki/Damas", "Damas")) if prywatne.platnosc(a, t)]
sprawdz(not zle, "płatności po adresie i po tytule", zle)

print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
raise SystemExit(bool(BLEDY))
