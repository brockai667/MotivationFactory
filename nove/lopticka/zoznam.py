"""All episodes, written by hand. plan.py turns every entry into nove/epizody/<slug>.json (flights included)."""


def E(slug, mechanic, melody, palette, instrument, title, caption, tags, seed=1, opts=None, score=None, **more):
    return dict(slug=slug, title=title, caption=caption, tags=tags, mechanic=mechanic, melody=melody, palette=palette, instrument=instrument,
                seed=seed, opts=opts or {}, score=score or {}, **more)


EPISODES = [
    E("ring-004-auld-lang-syne", "rings", "auld", "gold", "klavir", "Seven Gold Rings, One Way Out",
      "The ball needs one gap in every ring. Each bounce plays the next note.\nTune: Auld Lang Syne, an old Scottish song.", "#satisfying #auldlangsyne #music"),
    E("ring-005-lullaby-shapes", "shapes", "lullaby", "lavender", "hracia", "Light Every Side to Open the Shape",
      "A shape only breaks when all its sides are lit. The last one takes patience.\nTune: Lullaby by Brahms.", "#satisfying #lullaby #brahms #musicbox", opts={"set": "mix"}),
    E("ring-006-can-can-split", "split", "cancan", "candy", "marimba", "Every Ring Sets Free One More Ball",
      "One ball becomes four, and they share the tune between them.\nTune: Can-Can by Offenbach.", "#satisfying #cancan #marimba"),
    E("ring-007-alouette-bricks", "bricks", "alouette", "bauhaus", "kalimba", "Brick by Brick Until the Wall Falls",
      "Every bounce knocks one brick out. When the ball slips through, the whole wall comes down.\nTune: Alouette, an old French song.", "#satisfying #alouette #kalimba"),
    E("ring-008-jesu-string", "string", "jesu", "violet", "struna", "Two Balls Weave a Star",
      "Each bounce pulls a thread. Watch what the threads make at the end.\nTune: Jesu, Joy of Man's Desiring by Bach.", "#satisfying #stringart #bach", opts={"balls": 2}),
    E("ring-009-mountain-king-grow", "grow", "mountain", "ember", "struna", "It Grows With Every Bounce",
      "The ball gets bigger on every note, and the ring stays the same size.\nTune: In the Hall of the Mountain King by Grieg.", "#satisfying #grieg #oddlysatisfying",
      score={"u": 0.245}, cover=7.0),
    E("ring-010-minuet-duet", "duet", "minuet", "mint", "zvonky", "The Left Hand and the Right Hand",
      "The top ball plays the melody, the bottom ball plays the bass. They finish on the same note.\nTune: Minuet in G by Petzold, long thought to be by Bach.", "#satisfying #minuet #bach #piano",
      score={"maxgap": 0.62}, instrument2="klavir"),
]
