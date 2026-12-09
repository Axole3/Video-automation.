"""10 Spanish 'night' stories in the style of the reference (moody blue sets, phone screens, party
windows). Theme: he is never enough for her because of his looks.
Each line: (narration, scene spec). Scene types are drawn in night_kit.py. Last line: black card."""

STORIES = [
    dict(id=101, slug="visto", lines=[
        ("Le escribió buenos días, como siempre.", dict(t="chat", msgs=[("me", "buenos días 🌞"), ("me", "¿dormiste bien?")], status="en línea")),
        ("Visto. Sin respuesta.", dict(t="chat", msgs=[("me", "buenos días 🌞"), ("me", "¿dormiste bien?")], status="en línea", seen=True)),
        ("Le preguntó si quería salir esa noche.", dict(t="chat", msgs=[("me", "¿salimos hoy?"), ("her", "estoy cansada")], status="en línea")),
        ("Solo, frente al espejo, buscó qué estaba mal.", dict(t="mirror")),
        ("Esa noche pasó por el café de siempre.", dict(t="street", walk=True)),
        ("Ella estaba ahí. Riendo.", dict(t="window", place="cafe", mood="laugh")),
        ("Con alguien que parecía sacado de una revista.", dict(t="window", place="cafe", mood="laugh", couple=True)),
        ("Su celular vibró: perdón, me quedé dormida.", dict(t="lock", note="perdón, me quedé dormida 😴")),
        ("Él se fue caminando, despacio.", dict(t="street", walk=True, away=True)),
        ("Nunca le mintió con la mirada... solo con mensajes.", None),
    ]),
    dict(id=102, slug="la_historia", lines=[
        ("Él cambió su foto de perfil diez veces.", dict(t="room", pose="phone")),
        ("Ninguna le gustaba.", dict(t="mirror")),
        ("Ella subió una historia: aburrida, ¿alguien?", dict(t="story", text="aburrida... ¿alguien? 🥱")),
        ("Él respondió en un segundo: yo voy.", dict(t="chat", msgs=[("me", "yo voy 🙋‍♂️")], status="en línea")),
        ("Ella no contestó.", dict(t="chat", msgs=[("me", "yo voy 🙋‍♂️")], status="en línea", seen=True)),
        ("Diez minutos después, otra historia.", dict(t="story", photo=True)),
        ("Ella, abrazada al chico del gimnasio.", dict(t="window", place="party", mood="laugh", couple=True)),
        ("Él apagó el celular.", dict(t="room", pose="sad", dark=True)),
        ("Ninguna foto cambia lo que ella ve.", None),
    ]),
    dict(id=103, slug="el_cumpleanos", lines=[
        ("Le preparó una sorpresa para su cumpleaños.", dict(t="room", pose="happy", balloons=True)),
        ("Globos, pastel, su canción favorita.", dict(t="cake")),
        ("La llamó. No contestaba.", dict(t="call", name="Ella ❤️")),
        ("Esperó hasta la medianoche.", dict(t="room", pose="sad", balloons=True, clock=True)),
        ("Las velas se derritieron solas.", dict(t="cake", melt=True)),
        ("Su celular vibró. Una foto.", dict(t="lock", note="📷 Foto", photo=True)),
        ("Ella, soplando velas en otra fiesta.", dict(t="window", place="party", mood="laugh", couple=True)),
        ("Él apagó las luces.", dict(t="room", pose="sad", balloons=True, dark=True)),
        ("Celebró su día... sin él.", None),
    ]),
    dict(id=104, slug="la_ventana", lines=[
        ("Ella vivía frente a su ventana.", dict(t="window", place="home", mood="smile")),
        ("Cada noche, se saludaban desde lejos.", dict(t="window", place="home", mood="wave")),
        ("Él le escribió una carta. Tres páginas.", dict(t="room", pose="write")),
        ("Se la dejó en la puerta.", dict(t="hall", walk=True)),
        ("Esa noche, ella la leyó...", dict(t="window", place="home", mood="read")),
        ("y se rió de él.", dict(t="window", place="home", mood="laugh")),
        ("Luego llegó él. El de siempre en sus fotos.", dict(t="window", place="home", mood="laugh", couple=True)),
        ("Ella cerró la cortina.", dict(t="window", place="home", closed=True)),
        ("Él dejó de mirar por la ventana.", None),
    ]),
    dict(id=105, slug="la_parada", lines=[
        ("Llovía en la parada del autobús.", dict(t="street", rain=True)),
        ("Ella no tenía paraguas.", dict(t="street", rain=True, woman=True)),
        ("Él le dio el suyo, sin decir nada.", dict(t="street", rain=True, woman=True, man=True)),
        ("Caminó a casa empapado. Sonriendo.", dict(t="street", rain=True, walk=True, away=True)),
        ("Al día siguiente, la buscó para saludarla.", dict(t="street", man=True)),
        ("Ella pasó con su paraguas...", dict(t="street", rain=True, woman=True, umbrella=True)),
        ("abrazada a otro chico.", dict(t="street", rain=True, couple=True, umbrella=True)),
        ("Ni siquiera lo miró.", dict(t="street", rain=True, man=True, sad=True)),
        ("Le dio refugio. Otro le dio amor.", None),
    ]),
    dict(id=106, slug="la_llamada", lines=[
        ("A las tres de la mañana, ella lo llamó llorando.", dict(t="call", name="Ella ❤️")),
        ("Él salió corriendo, en pijama.", dict(t="hall", walk=True)),
        ("La escuchó dos horas.", dict(t="room", pose="phone", dark=True)),
        ("Ella le dijo: eres el único que me entiende.", dict(t="chat", msgs=[("her", "eres el único que me entiende 🥺")], status="en línea")),
        ("Él pensó que por fin era su momento.", dict(t="mirror")),
        ("Al día siguiente, ella volvió con su ex.", dict(t="window", place="party", mood="laugh", couple=True)),
        ("El que la había hecho llorar.", dict(t="lock", note="📷 Nueva foto de perfil", photo=True)),
        ("Él guardó su número. Nunca lo borró.", dict(t="room", pose="sad", dark=True)),
        ("Siempre fue su refugio. Nunca su elección.", None),
    ]),
    dict(id=107, slug="la_boda", lines=[
        ("Le llegó la invitación a la boda.", dict(t="letter")),
        ("La invitación era de ella.", dict(t="letter", open=True)),
        ("Él la quiso desde la escuela.", dict(t="room", pose="sad")),
        ("Nunca se atrevió a decírselo.", dict(t="mirror")),
        ("En la boda, ella brillaba.", dict(t="window", place="wedding", mood="smile")),
        ("Él aplaudió desde la última fila.", dict(t="window", place="wedding", mood="smile", couple=True)),
        ("Ella le dio las gracias por venir.", dict(t="chat", msgs=[("her", "gracias por venir 🤍")], status="en línea")),
        ("Él se fue antes del baile.", dict(t="street", walk=True, away=True)),
        ("Lo que no dijo... se casó con otro.", None),
    ]),
    dict(id=108, slug="el_regalo", lines=[
        ("Ahorró tres meses para su regalo.", dict(t="room", pose="happy")),
        ("Un collar con su inicial.", dict(t="gift")),
        ("Ella lo abrió y sonrió.", dict(t="window", place="party", mood="smile")),
        ("Le dio un abrazo rápido.", dict(t="window", place="party", mood="smile")),
        ("Él se sintió el hombre más feliz.", dict(t="mirror", happy=True)),
        ("Una semana después, vio sus fotos.", dict(t="story", photo=True)),
        ("Llevaba otro collar. El de él.", dict(t="window", place="party", mood="laugh", couple=True)),
        ("El suyo estaba en la basura del salón.", dict(t="gift", trash=True)),
        ("Le dio su corazón. Ella eligió otro.", None),
    ]),
    dict(id=109, slug="en_linea", lines=[
        ("Ella estaba en línea.", dict(t="chat", msgs=[("me", "hola 👋")], status="en línea")),
        ("Él escribió, borró, y volvió a escribir.", dict(t="chat", msgs=[("me", "hola 👋")], status="en línea", typing=True)),
        ("Le preguntó si quería ver una película.", dict(t="chat", msgs=[("me", "hola 👋"), ("me", "¿quieres ver una película? 🎬")], status="en línea")),
        ("Ella dejó de estar en línea.", dict(t="chat", msgs=[("me", "hola 👋"), ("me", "¿quieres ver una película? 🎬")], status="últ. vez hace 1 min")),
        ("Él esperó toda la noche.", dict(t="room", pose="phone", dark=True, clock=True)),
        ("A las dos, una historia nueva.", dict(t="story", photo=True)),
        ("En el cine. Con otro.", dict(t="window", place="cinema", mood="laugh", couple=True)),
        ("Él dejó el mensaje sin borrar.", dict(t="room", pose="sad", dark=True)),
        ("En línea para todos... menos para él.", None),
    ]),
    dict(id=110, slug="la_fiesta_de_graduacion", lines=[
        ("Ensayó un mes para invitarla al baile.", dict(t="mirror")),
        ("Compró una flor para su muñeca.", dict(t="gift", flower=True)),
        ("Caminó hasta su casillero, temblando.", dict(t="hall", walk=True)),
        ("Ella dijo que ya tenía pareja.", dict(t="window", place="school", mood="smile")),
        ("El capitán del equipo.", dict(t="window", place="school", mood="laugh", couple=True)),
        ("La noche del baile, él se quedó afuera.", dict(t="street", walk=True)),
        ("Mirando por la ventana.", dict(t="window", place="party", mood="laugh", couple=True)),
        ("Hasta que apagaron la luz.", dict(t="window", place="party", closed=True)),
        ("Algunos solo miran el baile desde afuera.", None),
    ]),
]

from night20_stories import STORIES as _S20  # noqa: E402  (batch 201-220)
STORIES += _S20
from night30_stories import STORIES as _S30  # noqa: E402
STORIES += _S30
from night35_stories import STORIES as _S35  # noqa: E402
STORIES += _S35
from night40_stories import STORIES as _S40  # noqa: E402
STORIES += _S40
