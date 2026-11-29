"""Ten original short sad-twist stories (English) for the toy-animation batch.

Each story: title, narration (read by the narrator), and scenes. Each scene has an image
prompt and the narration words it covers (`cue` = first words of the line shown with it),
plus an optional speech bubble.
"""

STYLE = ("Soft 3D clay toy animation style, matte plasticine characters with big round noses, "
         "small dark bead eyes and thick eyebrows, simple rounded bodies, cozy cinematic lighting, "
         "muted warm colors, shallow depth of field. Vertical composition. ")
NO_TEXT = " Plain surfaces, no text, no letters, no numbers, no writing anywhere."
SAME = "Same art style and the same characters as the reference image. "

STORIES = [
    dict(slug="the_seat", title="The Seat",
         narration=("Every morning, he saved the seat next to him on the bus. Nobody was allowed to sit there. "
                    "People thought he was rude. One day, a girl sat down anyway. He didn't say a word. "
                    "He just looked out the window. Fifty years ago, he met his wife on this bus. "
                    "Since she passed, he still saved her seat. The next morning, the seat was empty. So was his."),
         scenes=[
             ("Inside a city bus in golden morning light: a kind old man with grey hair, round glasses and a brown cardigan sits by the window, his wrinkled hand resting gently on the empty seat beside him.", None),
             ("A crowded city bus, tired commuters standing and frowning at the one empty seat next to the old man with grey hair, round glasses and brown cardigan.", None),
             ("A young woman with headphones and a yellow raincoat sits down in the empty seat next to the old man with grey hair, round glasses and brown cardigan; he looks at her, surprised and hurt.", None),
             ("Close-up of the old man with grey hair, round glasses and brown cardigan looking out the bus window, eyes glistening, his reflection faint in the glass.", "That was her seat."),
             ("Warm faded flashback: a young man and a young woman in 1970s clothes sitting side by side on an old bus, laughing together, soft sepia light.", None),
             ("An empty city bus in cold early morning light, two empty seats side by side by the window, dust in the sunbeams, quiet and lonely.", None),
         ]),
    dict(slug="lunchbox_notes", title="Lunchbox Notes",
         narration=("Every day, his dad hid a note in his lunchbox. The letters were shaky. The words were spelled wrong. "
                    "The other kids laughed. So he started throwing the notes away before lunch. "
                    "Years later, cleaning out his dad's old desk, he found hundreds of crumpled pages. "
                    "The same three words, practiced over and over. His dad never learned to write. "
                    "He taught himself... just for those notes."),
         scenes=[
             ("A school cafeteria: a small boy with messy brown hair and a red sweater opens his lunchbox and finds a folded paper note, smiling shyly.", None),
             ("Three schoolkids pointing and laughing at the small boy with messy brown hair and red sweater, who looks down embarrassed at his folded note.", None),
             ("The small boy with messy brown hair and red sweater drops a folded paper note into a school trash can, looking sad.", None),
             ("Years later in a dim attic room: a grown man with messy brown hair and a red sweater opens a wooden desk drawer overflowing with crumpled paper.", None),
             ("Close-up of a man's hands holding many crumpled pages covered in shaky pencil scribbles, warm lamp light, emotional.", None),
             ("Warm flashback at night: a tired father with a moustache and work shirt sits at a kitchen table under a lamp, carefully practicing writing with a pencil, surrounded by crumpled paper.", None),
         ]),
    dict(slug="night_janitor", title="The Night Janitor",
         narration=("His dad never came to a single school play. Always working nights. So he stopped inviting him. "
                    "On graduation night, he looked at the empty seat in the front row one last time. "
                    "After the show, the old janitor stopped him. "
                    "His dad had cleaned that school every night for ten years. He never missed a single show. "
                    "He just watched from the back, in his uniform."),
         scenes=[
             ("A school stage with red curtains: a boy with curly black hair in a tree costume looks hopefully out at the audience.", None),
             ("A school auditorium front row with one empty red seat among smiling parents, spotlight dust in the air.", None),
             ("A teenage boy with curly black hair in a blue graduation gown and cap stands on stage, looking sadly at the audience.", None),
             ("A school hallway at night: a kind elderly janitor with a white beard and grey overalls talks gently to the teenage boy with curly black hair in a blue graduation gown.", "Your dad never missed one."),
             ("The dark back of a school auditorium: a father with curly black hair in a grey janitor uniform holding a mop stands in the shadows by the back door, smiling proudly at the stage.", None),
             ("The teenage boy with curly black hair in a blue graduation gown stands alone in an empty auditorium, looking at the open back door, light spilling in.", None),
         ]),
    dict(slug="the_door", title="The Door",
         narration=("Every evening at six, Max waited by the door. That's when his owner came home. "
                    "Every single day, for eleven years. Then one evening, he didn't come home. "
                    "Max waited anyway. Days. Weeks. Every evening at six. "
                    "Today, the door finally opened. Max's tail started wagging. "
                    "It wasn't him. It was the new family."),
         scenes=[
             ("A cozy house entrance at sunset: a golden retriever dog sits patiently facing the front door, tail curled, warm orange light from the window.", None),
             ("Warm happy memory: a bearded man in a denim jacket kneels at the open front door hugging the golden retriever, both overjoyed.", None),
             ("Night: the golden retriever lies alone by the closed front door in the dark, chin on paws, a lamp glowing softly.", None),
             ("The golden retriever lying by the front door while through the window the season changes to falling snow, dusty quiet house.", None),
             ("The front door opening with bright light pouring in, the golden retriever standing up, tail wagging, ears perked with hope.", None),
             ("A young family with two small kids and moving boxes standing in the bright doorway, looking down at the confused golden retriever.", None),
         ]),
    dict(slug="best_man", title="The Best Man",
         narration=("He'd been in love with her since seventh grade. He never told her. "
                    "She married his best friend. And he was the best man. "
                    "He wrote the speech about the girl who laughs at her own jokes, who steals your fries, "
                    "who makes every room warmer. Everyone cried. They said it was the most beautiful speech they'd ever heard. "
                    "Nobody noticed he never once looked at the groom."),
         scenes=[
             ("A classroom: a shy boy with straight black hair and freckles stares across the room at a laughing girl with a red ribbon in her hair.", None),
             ("A wedding ceremony in a garden: a bride with a red ribbon in her hair and a smiling groom at the altar, the man with straight black hair and freckles in a navy suit standing beside the groom.", None),
             ("A warm wedding reception with string lights: the man with straight black hair and freckles in a navy suit holds a microphone, giving a heartfelt speech.", None),
             ("Wedding guests at round tables wiping tears and smiling, string lights glowing.", None),
             ("Close-up of the man with straight black hair and freckles in a navy suit looking toward the bride with a soft, sad smile.", None),
             ("Night outside the reception: the man with straight black hair and freckles sits alone on stone steps, loosening his tie, party lights blurred behind him.", None),
         ]),
    dict(slug="the_wallet", title="The Wallet",
         narration=("He found a wallet on the street. Four hundred dollars inside. "
                    "Exactly what his mom needed for her medicine. He walked three miles to return it. "
                    "The rich man counted the money, laughed, and gave him one dollar. "
                    "He said thank you, and walked home. His mom asked where he'd been. He said, nowhere. "
                    "That night, she skipped her medicine again. He never told her about the wallet."),
         scenes=[
             ("A rainy city sidewalk: a thin boy with short dark hair in a worn grey hoodie picks up a brown leather wallet from a puddle.", None),
             ("A small shabby living room: the thin boy with short dark hair in a worn grey hoodie looks at his tired sick mother lying on a couch under a blanket, an empty pill bottle on the table.", None),
             ("A long empty road at dusk: the thin boy with short dark hair in a worn grey hoodie walks alone holding a brown wallet.", None),
             ("The grand doorway of a mansion: a smug rich man in a suit hands a single green paper bill to the thin boy with short dark hair in a worn grey hoodie.", "Don't spend it all at once, kid."),
             ("The thin boy with short dark hair in a worn grey hoodie walks home under streetlights at night holding a single green paper bill, small and alone.", None),
             ("A small dim kitchen: the thin boy with short dark hair in a worn grey hoodie forces a smile at his tired mother, hiding his sadness.", None),
         ]),
    dict(slug="two_cakes", title="Fourteen Cakes",
         narration=("He delivered birthday cakes for a living. Fourteen today. Big houses. Balloons. Kids screaming with joy. "
                    "Nobody looked at the delivery guy. At midnight, he got home with one small cupcake. "
                    "His daughter had fallen asleep waiting at the table. It was her birthday too. "
                    "He made fourteen kids happy today. Just not his own."),
         scenes=[
             ("A delivery man with a cap and a green work jacket carries a big white cake box up the steps of a fancy house decorated with balloons.", None),
             ("A bright birthday party: kids cheering around a big cake with candles, the delivery man in a cap and green work jacket standing unnoticed at the edge.", None),
             ("Night: the delivery man in a cap and green work jacket drives a small van, tired, city lights reflecting on the windshield.", None),
             ("A small dark apartment doorway: the delivery man in a cap and green work jacket steps in holding one little cupcake with a single candle.", None),
             ("A little girl with pigtails and a paper party hat asleep with her head on the kitchen table, a few deflated balloons around her, dim light.", None),
             ("The delivery man in a cap and green work jacket kneels beside the sleeping little girl with pigtails at the kitchen table, lighting the single candle on a cupcake in the dark, gentle glow on their faces.", None),
         ]),
    dict(slug="wrong_number", title="Wrong Number",
         narration=("Every Sunday, the old man called the wrong number. And every Sunday, the young woman listened. "
                    "He told her about his roses. About his late wife. About his daughter, who never visits. "
                    "He always said, you sound just like her. She always said, I get that a lot. "
                    "He forgot her face years ago. So every Sunday, she pretends to be a stranger. "
                    "Just to hear her dad talk about her."),
         scenes=[
             ("A cozy old living room: an old man with white hair and a green knitted vest sits in an armchair talking on a vintage phone, smiling, roses visible through the window.", None),
             ("A small modern apartment: a young woman with a dark bun and a beige sweater holds a phone to her ear, smiling with teary eyes.", None),
             ("A sunny garden: the old man with white hair and a green knitted vest tending red roses happily.", None),
             ("Close-up of the old man with white hair and a green knitted vest talking on a vintage phone in his armchair, warm and happy.", "You sound just like my daughter."),
             ("Close-up of the young woman with a dark bun and beige sweater on the phone, tears rolling down her cheeks while she smiles.", "I get that a lot."),
             ("A framed old photo on a wooden shelf showing a father holding a little girl on his shoulders, warm light, dust, a vintage phone beside it.", None),
         ]),
    dict(slug="ten_minutes", title="Ten More Minutes",
         narration=("When he was little, he always asked his big sister to play. And she always said, ten more minutes. "
                    "Her phone. Her friends. Her life. Ten minutes turned into years. "
                    "Today, he's moving out. She found his old board game in the closet and asked him to play. "
                    "He smiled, picked up his last box, and said, ten more minutes. "
                    "He never came back for the game."),
         scenes=[
             ("A child's bedroom: a little boy with spiky hair and striped pajamas holds a board game box up to his teenage sister with a ponytail who lies on her bed looking at her phone.", None),
             ("A child's bedroom: the teenage sister with a ponytail on her bed waves her hand dismissively, eyes on her phone, while the little boy with spiky hair and striped pajamas lowers his board game, disappointed.", "Ten more minutes."),
             ("The little boy with spiky hair and striped pajamas sits alone on the bedroom floor, setting up a board game for two players, lonely evening light.", None),
             ("Years later: a young man with spiky hair carries cardboard moving boxes down a hallway while his grown-up sister with a ponytail watches from a doorway, sad.", None),
             ("The grown-up sister with a ponytail holds a dusty old board game box in front of her, looking up hopefully.", None),
             ("An empty hallway with an open front door, sunlight streaming in, and a dusty board game box left alone on the floor beside the door.", None),
         ]),
    dict(slug="voice_notes", title="Voice Notes",
         narration=("Every time her mom called, she pressed decline. Can't talk. Busy. "
                    "So her mom sent voice notes instead. Every morning. Good morning, sweetheart. Did you eat? "
                    "She never listened to them. One morning, no voice note came. Then none the next. "
                    "She listens to them every night now. All three hundred and twelve."),
         scenes=[
             ("A busy office: a young woman with a short brown bob and a black blazer presses decline on her ringing phone, looking annoyed.", None),
             ("A small cozy kitchen at sunrise: a gentle mother with grey-streaked hair and a flowered apron speaks happily into her phone, recording a voice message.", None),
             ("Night: the young woman with a short brown bob scrolls on her phone in bed, uninterested, cold blue phone light on her face.", None),
             ("Morning: the young woman with a short brown bob sits up in bed staring at her phone, worried, soft morning light through curtains.", None),
             ("An empty small kitchen at sunrise: a flowered apron hanging on a wooden chair, a cold cup of tea on the table, quiet and still.", None),
             ("Night: the young woman with a short brown bob lies in bed holding her phone to her ear, eyes closed, a tear on her cheek, warm lamp glow.", None),
         ]),
]


def prompt_for(story_i, scene_i):
    p, _ = STORIES[story_i]["scenes"][scene_i]
    return STYLE + p + NO_TEXT
