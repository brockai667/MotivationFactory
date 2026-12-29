"""The tunes. Old melodies only (every composer died before 1956), written out by hand in a small notation and
played by our own synthesiser. One bounce = one note, in the real rhythm of the score.

C4 = one unit, C4*2 = two units, r = rest, ~ = the last note is held on, (E3) = quiet accompaniment note,
C4' = grace note (heard, but no bounce of its own), | = bar line, / = a phrase starts here (good place for a break).
ch = chords, one entry per bar, several chords in a bar share it equally.
u = seconds per unit, bar = units per bar, up = units before the first full bar, tail = units after the last note starts.
"""
import re

PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
KIND = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "dim": (0, 3, 6)}


def midi(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    if not m:
        raise ValueError("bad note " + name)
    return PC[m[1]] + (m[2] == "#") - (m[2] == "b") + 12 * (int(m[3]) + 1)


def pc(name):
    return (PC[name[0]] + (name[1:] == "#") - (name[1:] == "b")) % 12


def chord(name):
    m = re.fullmatch(r"([A-G][#b]?)(m|7|dim)?", name)
    if not m:
        raise ValueError("bad chord " + name)
    return pc(m[1]), KIND[m[2] or ""]


T = {}


def tune(key, title, by, tonic, bar, u, mel, ch, up=0, tail=None, tr=0, grid=1.0, low=None, tempo=None, minor=False):
    T[key] = dict(title=title, by=by, tonic=tonic, bar=bar, u=u, mel=mel, ch=ch, up=up, tail=tail, tr=tr, grid=grid,
                  low=low, tempo=tempo, minor=minor)


# ------------------------------------------------------------------ one ball, medium tempo
tune("auld", "Auld Lang Syne", "an old Scottish tune", "F", 4, .43, up=1, tail=6, tr=0, mel="""
 C4 | / F4*1.5 E4*.5 F4 A4 | G4*1.5 F4*.5 G4 A4 | / F4*1.5 F4*.5 A4 C5 | D5*3 D5 | / C5*1.5 A4*.5 A4 F4 | G4*1.5 F4*.5 G4 A4
 | / F4*1.5 D4*.5 D4 C4 | F4*3 D5 | / C5*1.5 A4*.5 A4 F4 | G4*1.5 F4*.5 G4 D5 | / C5*1.5 A4*.5 A4 C5 | D5*3 D5
 | / C5*1.5 A4*.5 A4 F4 | G4*1.5 F4*.5 G4 A4 | / F4*1.5 D4*.5 D4 C4 | F4""",
     ch="C7|F|C7|F|Bb|F|C7|Bb C7|F|F|C7|F|Bb|F|C7|Bb C7|F")

tune("danube", "The Blue Danube", "Johann Strauss II", "C", 3, .283, up=1, tail=7, mel="""
 C4 | / C4 E4 G4 | G4*2 G5 | G5*2 E5 | E5*2 C4 | / C4 E4 G4 | G4*2 G5 | G5*2 F5 | F5*2 B3 | / B3 D4 A4 | A4*2 A5 | A5*2 F5
 | F5*2 B3 | / B3 D4 A4 | A4*2 A5 | A5*2 E5 | E5*2 C4 | / C4 E4 G4 | C5*2 C6 | C6*2 G5 | G5*2 C4 | / C4 E4 G4 | C5*2 C6
 | C6*2 A5 | A5*2 D4 | / D4 F4 A4 | A4*3 | (A4) F#4 G4 | / E5*3 | (E5) C5 E4 | E4*2 D4 | A4*2 G4 | C4""",
     ch="C|C|C|C|C|C|C|G7|G7|G7|G7|G7|G7|G7|G7|C|C|C|C|C|C|C|C|F|F|Dm|Dm|G7|C|C|G7|G7|C")

tune("surprise", "Surprise Symphony", "Joseph Haydn", "G", 4, .385, tail=6, mel="""
 G4 G4 B4 B4 | D5 D5 B4*2 | / C5 C5 A4 A4 | F#4 F#4 D4*2 | / G4 G4 B4 B4 | D5 D5 B4*2 | / G5 G5 C#5 C#5 | D5*4
 | / G4 G4 B4 B4 | D5 D5 B4*2 | / C5 C5 A4 A4 | F#4 F#4 D4*2 | / G4 G4 B4 B4 | D5 D5 B4*2 | / C5 A4 G4 F#4 | G4""",
     ch="G|G|D7|D7|G|G|G A7|D|G|G|D7|D7|G|G|D7|G")

tune("minuet", "Minuet in G", "Christian Petzold", "G", 6, .255, tail=9, mel="""
 D5*2 G4 A4 B4 C5 | D5*2 G4*2 G4*2 | / E5*2 C5 D5 E5 F#5 | G5*2 G4*2 G4*2 | / C5*2 D5 C5 B4 A4 | B4*2 C5 B4 A4 G4
 | / F#4*2 G4 A4 B4 G4 | A4*6 | / D5*2 G4 A4 B4 C5 | D5*2 G4*2 G4*2 | / E5*2 C5 D5 E5 F#5 | G5*2 G4*2 G4*2
 | / C5*2 D5 C5 B4 A4 | B4*2 C5 B4 A4 G4 | / A4*2 B4 A4 G4 F#4 | G4""",
     ch="G|G|C|G|Am|G|D|D7|G|G|C|G|Am|G|D7|G",
     low="""G3*4 A3*2 | B3*6 | C4*6 | B3*6 | A3*6 | G3*6 | D4*2 B3*2 G3*2 | D4*2 D3 C4 B3 A3 | B3*4 A3*2 | G3*2 B3*2 G3*2 | C4*6
 | B3*2 C4 B3 A3 G3 | A3*4 F#3*2 | G3*4 B3*2 | C4*2 D4*2 D3*2 | G3""")

tune("shchedryk", "Shchedryk", "Mykola Leontovych", "G", 6, .208, tail=10, minor=True, mel="""
 Bb4*2 A4 Bb4 G4*2 | Bb4*2 A4 Bb4 G4*2 | Bb4*2 A4 Bb4 G4*2 | Bb4*2 A4 Bb4 G4*2 | / D5*2 C5 D5 Bb4*2 | D5*2 C5 D5 Bb4*2
 | D5*2 C5 D5 Bb4*2 | D5*2 C5 D5 Bb4*2 | / G5*2 G5 G5 F5 Eb5 | D5*2 D5 D5 C5 Bb4 | C5*2 C5 C5 D5 C5 | G4*2 G4 G4 G4*2
 | / D4 E4 F#4 G4 A4 Bb4 | C5 D5 C5*2 Bb4*2 | D4 E4 F#4 G4 A4 Bb4 | C5 D5 C5*2 Bb4*2 | / Bb4*2 A4 Bb4 G4*2 | Bb4*2 A4 Bb4 G4*2
 | Bb4*2 A4 Bb4 G4*2 | Bb4*2 A4 Bb4 G4*2""",
     ch="Gm|F|Eb|D|Gm|F|Eb|D|Eb|Gm|F|Gm|D|D Gm|D|D Gm|Gm|F|Eb|D Gm")

tune("toreador", "Toreador Song", "Georges Bizet", "C", 4, .53, tail=4, grid=.5, mel="""
 G4 A4*.75 G4*.25 E4*1.5 E4*.5 | E4*.75 D4*.25 E4*.75 F4*.25 E4*2 | / F4 D4*.75 G4*.25 E4*2 | C4 A3*.75 D4*.25 G3*2
 | / D4*2 D4*.5 A4*.5 G4*.5 F4*.5 | E4*.5 D4*.5 E4*.5 F4*.5 E4*2 | / B3 E4 E4 D#4*.5 F#4*.5 | B4*4
 | / B4*.5 A4*.5 G#4*.5 A4*.5 D4*.5 E4*.5 F4 | r*.5 E4*.5 C4*.5 A4*.5 G4*2 | / r*.5 C4*.5 G3*.5 F4 E4*.5 D4 | C4""",
     ch="C|C|G7 C|D7 G|Dm|C|Em B7|Em|Dm|C|G7|C")

tune("greensleeves", "Greensleeves", "an old English tune", "A", 6, .272, up=1, tail=8, minor=True, mel="""
 A4 | / C5*2 D5 E5*1.5 F#5*.5 E5 | D5*2 B4 G4*1.5 A4*.5 B4 | / C5*2 A4 A4*1.5 G#4*.5 A4 | B4*2 G#4 E4*2 A4
 | / C5*2 D5 E5*1.5 F#5*.5 E5 | D5*2 B4 G4*1.5 A4*.5 B4 | / C5*1.5 B4*.5 A4 G#4*1.5 F#4*.5 G#4 | A4*6
 | / G5*3 G5*1.5 F#5*.5 E5 | D5*2 B4 G4*1.5 A4*.5 B4 | / C5*2 A4 A4*1.5 G#4*.5 A4 | B4*2 G#4 E4*3
 | / G5*3 G5*1.5 F#5*.5 E5 | D5*2 B4 G4*1.5 A4*.5 B4 | / C5*1.5 B4*.5 A4 G#4*1.5 F#4*.5 G#4 | A4""",
     ch="Am|Am|G|Am|E|Am|G|Am E|Am|C|G|Am|E|C|G|Am E|Am",
     low=""" r | A2*2 E3 A3*2 E3 | G2*2 D3 G3*2 D3 | A2*2 E3 A3*2 C4 | B3*2 G#3 E3*2 B2 | A2*2 E3 A3*2 E3 | G2*2 D3 G3*2 D3 | A2*2 E3 E3*2 B2
 | A2*2 E3 A3*2 B3 | C4*2 G3 E3*2 G3 | G2*2 D3 G3*2 D3 | A2*2 E3 A3*2 C4 | B3*2 G#3 E3*2 B2 | C3*2 G3 E3*2 G3 | G2*2 D3 G3*2 D3 | A2*2 E3 E3*2 B2 | A2""")

tune("lullaby", "Lullaby", "Johannes Brahms", "C", 3, .52, up=1, tail=4.5, grid=.5, mel="""
 E4*.5 E4*.5 | / G4*1.5 E4*.5 E4 | G4*2 E4*.5 G4*.5 | C5 B4*1.5 A4*.5 | A4 G4 D4*.5 E4*.5 | / F4 D4 D4*.5 E4*.5 | F4*2 D4*.5 F4*.5
 | B4*.5 A4*.5 G4 B4 | C5*2 C4*.5 C4*.5 | / C5*2 A4*.5 F4*.5 | G4*2 E4*.5 C4*.5 | F4 G4 A4 | G4*2 C4*.5 C4*.5
 | / C5*2 A4*.5 F4*.5 | G4*2 E4*.5 C4*.5 | F4 E4 D4 | C4""",
     ch="C|C|C|C|C G7|G7|G7|G7|C|F|C|G7|C|F|C|G7|C",
     low=""" r | C3 G3 E3 | C3 G3 E3 | C3 G3 E3 | C3 E3 G2 | G2 D3 F3 | G2 D3 F3 | G2 D3 F3 | C3 G3 E3 | F3 C4 A3 | C3 G3 E3 | G2 D3 F3 | C3 G3 E3
 | F3 C4 A3 | C3 G3 E3 | G2 D3 F3 | C3""")

tune("swan", "Swan Lake", "Pyotr Tchaikovsky", "A", 8, .262, tail=10, minor=True, mel="""
 E5*4 A4 B4 C5 D5 | E5*3 C5 E5*3 C5 | / E5*3 A4 C5 A4 F4 C5 | A4*5 D5 C5 B4 | / E5*4 A4 B4 C5 D5 | E5*3 C5 E5*3 C5
 | / E5*3 A4 C5 A4 F4 C5 | A4*6 A4*2 | / B4*2 C5*2 D5*2 E5 F5 | G5*3 F5 E5*2 F5 G5 | / A5*3 G5 F5*2 G5 A5 | B5*3 A5 E5 C5 B4 A4
 | A4""",
     ch="Am|Am|Am F|Dm Am|Am|Am|Am F|Am|G|C|F|E|Am")

tune("vltava", "Vltava", "Bedrich Smetana", "E", 6, .262, up=1, tail=8, minor=True, mel="""
 B4 | / E5*2 F#5 G5*2 A5 | B5*2 B5 B5*3 | / C6*3 C6*3 | B5*5 B5 | / A5*3 A5*2 A5 | G5*2 A5 G5*2 G5 | / F#5*3 F#5*2 F#5 | E5*5 B4
 | / E5*2 F#5 G5*2 A5 | B5*2 B5 B5*3 | / C6*3 C6*3 | B5*5 B5 | / A5*3 A5*2 A5 | G5*2 A5 G5*2 G5 | / F#5*3 F#5*2 F#5 | E5""",
     ch="Em|Em|Em|C|Em|Am|Em|B7|Em|Em|Em|C|Em|Am|Em|B7|Em", tr=-5)

tune("fifth", "Symphony No. 5", "Ludwig van Beethoven", "C", 4, .265, tail=8, minor=True, mel="""
 r G4 G4 G4 | / Eb4*4 | r F4 F4 F4 | / D4*4 | r G4 G4 G4 | / Eb4 Ab4 Ab4 Ab4 | G4 Eb5 Eb5 Eb5 | / C5*4 | r G4 G4 G4 | / D4 Ab4 Ab4 Ab4
 | G4 F5 F5 F5 | / D5*4 | r G5 G5 F5 | / Eb5*4 | r G5 G5 F5 | / Eb5*4 | r G4 G4 G4 | / Eb5*4 | r F4 F4 F4 | / D5*4 | r G5 F5 D5 | C5""",
     ch="Cm|Cm|G|G|Cm|Cm|Cm|Cm|G|G|G|G|G7|Cm|G7|Cm|Cm|Cm|G|G|G7|Cm")

tune("donna", "La donna e mobile", "Giuseppe Verdi", "F", 3, .365, tail=6, mel="""
 A4 A4 A4 | C5*.75 Bb4*.25' G4*2 | G4 G4 G4 | Bb4*.75 A4*.25' F4*2 | / A4 G4 F4 | F4*.75 E4*.25' E4*2 | G4 F4 D4 | D4*.75 C4*.25' C4*2
 | / A4 A4 A4 | C5*.75 Bb4*.25' G4*2 | G4 G4 G4 | Bb4*.75 A4*.25' F4*2 | / A4 G4 F4 | F4*.75 E4*.25' E4*2 | G4 F4 D4 | D4*.75 C4*.25' C4*2
 | / G4 G4 G4 | C5 G4*2 | A4 A4 A4 | D5 A4*2 | / C5 C5 C5 | D5*2 C5 | Bb4 A4 G4 | F4""",
     ch="F|C7|C7|F|F|C7|C7|F|F|C7|C7|F|F|C7|C7|F|C7|C|F|Dm|F|Bb F|C7|F")

tune("jesu", "Jesu, Joy of Man's Desiring", "Johann Sebastian Bach", "C", 9, .243, tail=10, mel="""
 (E4) C5 D5 E5 G5 F5 F5 A5 G5 | G5 C6 B5 C6 G5 E5 C5 D5 E5 | / F5 G5 A5 G5 F5 E5 D5 E5 C5 | B4 C5 D5 G4 B4 D5 F5 E5 D5
 | / E5 C5 D5 E5 G5 F5 F5 A5 G5 | G5 C6 B5 C6 G5 E5 C5 D5 E5 | / A4 G5 F5 E5 D5 C5 G4 C5 B4 | C5 E5 G5 C6 G5 E5 C5 E5 G5
 | / E5 C5 D5 E5 G5 F5 F5 A5 G5 | G5 C6 B5 C6 G5 E5 C5 D5 E5 | / A4 G5 F5 E5 D5 C5 G4 C5 B4 | C5""",
     ch="C C F|C C Am|F Dm G|G G G7|C C F|C C Am|F G7 G7|C C C|C C F|C C Am|F G7 G7|C")

tune("largo", "Largo, New World Symphony", "Antonin Dvorak", "C", 4, .76, tail=3.2, grid=.5, tr=-2, mel="""
 E5*.75 G5*.25 G5 E5*.75 D5*.25 C5 | D5*.75 E5*.25 G5*.75 E5*.25 D5*2 | / E5*.75 G5*.25 G5 E5*.5 D5*.5 C5 | D5*.5 E5*.5 D5*.75 C5*.25 C5*2
 | / E5*.75 G5*.25 G5 C6*.75 D6*.25 E6 | D6*.75 C6*.25 D6*.5 A5*.5 C6*2 | / E5*.75 G5*.25 G5 E5*.5 D5*.5 C5 | D5*.5 E5*.5 D5*.75 C5*.25 C5""",
     ch="C|G|C|G C|C|F C|C|G C")

tune("sugarplum", "Dance of the Sugar Plum Fairy", "Pyotr Tchaikovsky", "A", 4, .27, up=2, tail=8, minor=True, mel="""
 C6 A5 | C6*2 B5*2 | G#5*2 A5*2 | / G5 G5 G5*2 | F#5 F#5 F#5*2 | F5 F5 F5*2 | E5 A5 F5 A5 | / E5*2 r*2 | r*2 C5 A4 | / C5*2 B4*2 | F5*2 E5*2
 | / C6 C6 C6*2 | B5 B5 B5*2 | A5 A5 A5*2 | G#5 B5 A5 B5 | / G#5*2 r*2 | r*2 A5 F#5 | / A5*2 G#5*2 | r*2 G5 E5 | / G5*2 F#5*2 | r*2 F5 D5
 | / F5*2 E5*2 | r*2 E5*.5 G#5*.5 B5*.5 E6*.5 | A5""",
     ch="Am|Am|E7|Am|D7|F|Am F|Am|Am|Am|F|Am|Em|B7|E7|E7|Am|Am E7|Am|D7|Dm|Dm|E7|Am")

tune("amazing", "Amazing Grace", "an old hymn tune", "G", 3, .565, up=1, tail=5, grid=.5, mel="""
 D4 | / G4*2 B4*.5 G4*.5 | B4*2 A4 | G4*2 E4 | D4*2 D4 | / G4*2 B4*.5 G4*.5 | B4*2 A4 | / D5*3 | ~*2 B4 | / D5*1.5 B4*.5 D5*.5 B4*.5 | G4*2 D4
 | E4*1.5 G4*.5 G4*.5 E4*.5 | D4*2 D4 | / G4*2 B4*.5 G4*.5 | B4*2 A4 | G4""",
     ch="G|G|G|C|G|G|Em|D|D7|G|G|C|G|Em|D7|G")

tune("seventh", "Allegretto, Symphony No. 7", "Ludwig van Beethoven", "A", 4, .39, tail=6, minor=True, mel="""
 E4*2 E4 E4 | E4*2 E4*2 | / E4*2 E4 E4 | E4*2 E4*2 | / E4*2 E4 F#4 | G4*2 G4*2 | / G4*2 G4 G4 | G4*2 r*2 | / G4*2 G4 A4 | B4*2 B4*2
 | / F#4*2 F#4 G#4 | A4*2 A4*2 | / E4*2 E4 E4 | E4*2 E4*2 | / E4*2 F#4 G#4 | A4""",
     ch="Am|E|E|Am|Am|C|G|C|C|B7|B7|A|Am|E Am|E|Am")

tune("twinkle", "Twinkle, Twinkle, Little Star", "an old French tune", "C", 4, .5, tail=4.4, grid=.5, mel="""
 C4 C4 G4 G4 | A4 A4 G4*2 | / F4 F4 E4 E4 | D4 D4 C4*2 | / G4 G4 F4 F4 | E4 E4 D4*2 | / G4 G4 F4 F4 | E4 E4 D4*2
 | / C4 C4 G4 G4 | A4 A4 G4*2 | / F4 F4 E4 E4 | D4 D4 C4""",
     ch="C|F C|F C|G7 C|C G7|C G7|C G7|C G7|C|F C|F C|G7 C")

tune("flowers", "Waltz of the Flowers", "Pyotr Tchaikovsky", "C", 3, .43, tail=5, mel="""
 E5*2 B4 | D5*2 A4 | C5*2 F4 | B4*.333' C5*.333' B4*.334 A#4 B4 | / F5*2 C5 | E5*2 B4 | D5*2 G4 | C5*.333' D5*.333' C5*.334 B4 C5
 | / E5*2 B4 | D5*2 A4 | C5*2 F4 | B4*.333' C5*.333' B4*.334 A#4 B4 | / F5*2 C5 | F5*2 C#5 | F5*2 D5 | G5*.5 G4*.5 A4*.5 B4*.5 C5*.5 D5*.5
 | / E5*2 B4 | D5*2 A4 | C5""",
     ch="C|D7|G7|G7|G7|C|G7|C|C|D7|G7|G7|F|A7|Dm|G7|C|G7|C")

tune("unfinished", "Unfinished Symphony", "Franz Schubert", "G", 6, .27, tail=8, mel="""
 G4*2 D4*3 G4 | F#4*1.5 G4*.5 A4*3 G4 | / F#4*1.5 G4*.5 A4 D4 E4 F#4 | G4*2 D4*4 | / G4*2 D4*3 G4 | G#4*1.5 A4*.5 B4*3 A4
 | / G#4*1.5 A4*.5 B4 E4 F#4 G#4 | A4*2 E4*3 G#4 | / A4*2 D4*2 E4 F#4 | G4*6 | / G5*2 D5*3 G5 | F#5*1.5 G5*.5 A5*3 G5
 | / F#5*1.5 G5*.5 A5 D5 E5 F#5 | G5*2 D5*4 | / A5*2 D5*2 E5 F#5 | G5""",
     ch="G|D7|D7|G|G|E7|E7|Am|D7|G|G|D7|D7|G|D7|G")

tune("alouette", "Alouette", "an old French song", "G", 8, .245, tail=8, mel="""
 G4*3 A4 B4*2 B4*2 | A4 G4 A4 B4 G4*2 D4*2 | / G4*3 A4 B4*2 B4*2 | A4 G4 A4 B4 G4*4 | / G4 G4 G4 G4 G4 B4 D5*2 | D5 E5 D5 C5 B4 A4 G4*2
 | / D5 D5 D5*2 (D4) (D4) (D4*2) | D5 D5 D5*2 (D4) (D4) (D4*2) | / D5*2 C5*2 B4*2 A4*2 | / G4*3 A4 B4*2 B4*2 | A4 G4 A4 B4 G4*2 D4*2
 | / G4*3 A4 B4*2 B4*2 | A4 G4 A4 B4 G4""",
     ch="G|D7 G|G|D7 G|G|G|D7|D7|D7|G|D7 G|G|D7 G")

tune("mountain", "In the Hall of the Mountain King", "Edvard Grieg", "A", 8, .235, tail=11, minor=True, tr=5, mel="""
 A3 B3 C4 D4 E4 C4 E4*2 | D#4 B3 D#4*2 D4 Bb3 D4*2 | / A3 B3 C4 D4 E4 C4 E4 A4 | G4 E4 C4 E4 G4*4
 | / E4 F#4 G#4 A4 B4 G#4 B4*2 | C5 G#4 C5*2 B4 G#4 B4*2 | / E4 F#4 G#4 A4 B4 G#4 B4*2 | C5 G#4 C5*2 B4*4
 | / A3 B3 C4 D4 E4 C4 E4*2 | D#4 B3 D#4*2 D4 Bb3 D4*2 | / A3 B3 C4 D4 E4 C4 E4 A4 | G4 E4 C4 E4 G4*4
 | / A3 B3 C4 D4 E4 C4 E4 A4 | E4 C4 E4 A4 A4""",
     ch="Am|Am|Am|C|E|E|E|E|Am|Am|Am|C|Am|Am", tempo=[(0, 1.0), (112, 1.45)])

tune("ode", "Ode to Joy", "Ludwig van Beethoven", "C", 4, .41, tail=6, mel="""
 E4 E4 F4 G4 | G4 F4 E4 D4 | C4 C4 D4 E4 | E4*1.5 D4*.5 D4*2 | / E4 E4 F4 G4 | G4 F4 E4 D4 | C4 C4 D4 E4 | D4*1.5 C4*.5 C4*2
 | / D4 D4 E4 C4 | D4 E4*.5 F4*.5 E4 C4 | D4 E4*.5 F4*.5 E4 D4 | C4 D4 G3 E4 | / ~ E4 F4 G4 | G4 F4 E4 D4 | C4 C4 D4 E4 | D4*1.5 C4*.5 C4""",
     ch="C|G7|C|C G|C|G7|C|G C|G C|G C|G E|Am G|C|G7|C|G C")

tune("elise", "Fur Elise", "Ludwig van Beethoven", "A", 6, .198, up=2, tail=10, minor=True, mel="""
 E5 D#5 | E5 D#5 E5 B4 D5 C5 | / A4 (E3) (A3) C4 E4 A4 | B4 (E3) (G#3) E4 G#4 B4 | / C5 (E3) (A3) E4 E5 D#5 | E5 D#5 E5 B4 D5 C5
 | / A4 (E3) (A3) C4 E4 A4 | B4 (E3) (G#3) E4 C5 B4 | / A4 (E3) (A3) B4 C5 D5 | E5 (G3) (C4) G4 F5 E5 | D5 (G3) (B3) F4 E5 D5
 | C5 (E3) (A3) E4 D5 C5 | / B4 (E3) (E4) E4 E5 (E4) | (E5) E5 E6 (D#5) (E5) D#5 | E5 (D#5) (E5) D#5 E5 D#5 | / E5 D#5 E5 B4 D5 C5
 | A4 (E3) (A3) C4 E4 A4 | B4 (E3) (G#3) E4 G#4 B4 | / C5 (E3) (A3) E4 E5 D#5 | E5 D#5 E5 B4 D5 C5 | / A4 (E3) (A3) C4 E4 A4
 | B4 (E3) (G#3) E4 C5 B4 | A4""",
     ch="Am|Am|Am|E|Am|Am|Am|E|Am|C|G|Am|E|E|E|E|Am|E|Am|Am|Am|E|Am")

tune("moonlight", "Moonlight Sonata", "Ludwig van Beethoven", "C#", 12, .345, tail=9, minor=True, mel="""
 G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4 | / G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4 G#3 C#4 E4 | / A3 C#4 E4 A3 C#4 E4 / A3 D4 F#4 A3 D4 F#4
 | / G#3 B#3 F#4 G#3 C#4 E4 / G#3 C#4 D#4 F#3 B#3 D#4 | / E3 G#3 C#4 G#3 C#4 E4 G#3 C#4 E4 G#4 C#4 E4 | / G#4 D#4 F#4 G#3 D#4 F#4 / G#4 B#3 D#4 G#4 B#3 D#4
 | C#4""", ch="C#m|C#m|A D|G# C#m G# G#|C#m|G#|C#m", tr=12)

tune("prelude", "Prelude in C", "Johann Sebastian Bach", "C", 8, .183, tail=12, mel="""
 C4 E4 G4 C5 E5 G4 C5 E5 | C4 D4 A4 D5 F5 A4 D5 F5 | B3 D4 G4 D5 F5 G4 D5 F5 | / C4 E4 G4 C5 E5 G4 C5 E5 | C4 E4 A4 E5 A5 A4 E5 A5
 | C4 D4 F#4 A4 D5 F#4 A4 D5 | / B3 D4 G4 D5 G5 G4 D5 G5 | B3 C4 E4 G4 C5 E4 G4 C5 | A3 C4 E4 G4 C5 E4 G4 C5 | / D3 A3 D4 F#4 C5 D4 F#4 C5
 | G3 B3 D4 G4 B4 D4 G4 B4 | / G3 Bb3 E4 G4 C#5 E4 G4 C#5 | F3 A3 D4 A4 D5 D4 A4 D5 | F3 Ab3 D4 F4 B4 D4 F4 B4 | / E3 G3 C4 G4 C5 C4 G4 C5
 | E3 F3 A3 C4 F4 A3 C4 F4 | D3 F3 A3 C4 F4 A3 C4 F4 | / G3 D4 G4 B4 F5 G4 B4 F5 | C5""",
     ch="C|Dm|G7|C|Am|D7|G|C|Am|D7|G|A7|Dm|Bdim|C|F|Dm|G7|C")

tune("greatgate", "The Great Gate of Kyiv", "Modest Mussorgsky", "C", 4, .355, tail=7, mel="""
 C5*4 | D5*4 | / E5*2 C5 E5 | D5*2 G4*2 | / E5 G5 D5 C5 | B4*2 G4*2 | / E5 G5 D5 C5 | B4*2 G4*2 | / C6 C6 B5 G5 | A5 A5 F5 A5 | / G5*2 F5 E5
 | D5*4 | / G5*2 A5*2 | C5 C5 B4 A4 | / G4*2 F4 E4 | D4*4 | / G4*4 | C5""",
     ch="C|G|C Am|G|C G|G Em|C G|G Em|F G|F|C|Dm|G Am|F|C|Dm|G7|C")

tune("morning", "Morning Mood", "Edvard Grieg", "C", 6, .262, tail=8, tr=4, mel="""
 G4 E4 D4 C4 D4 E4 | G4 E4 D4 C4 D4 E4 | / G4 E4 G4 A4 E4 A4 | G4 E4 D4 C4*3 | / G4 E4 D4 C4 D4 E4 | G4 E4 G4 A4*2 G4 | / G4 E4 D4 E4*2 D4 | C4*6
 | / G5 E5 D5 C5 D5 E5 | G5 E5 D5 C5 D5 E5 | / G5 E5 G5 A5 E5 A5 | G5 E5 D5 C5*3 | / G5 E5 D5 C5 D5 E5 | G5 E5 G5 A5*2 G5
 | / G5 E5 D5 E5*2 D5 | C5""",
     ch="C|C|Am|C|C|F|C G|C|C|C|Am|C|C|F|C G|C")

tune("valkyries", "Ride of the Valkyries", "Richard Wagner", "A", 9, .235, up=1, tail=9, minor=True, mel="""
 E4 | / A4*1.5 E4*.5 A4 C5*3 A4*3 | C5*1.5 A4*.5 C5 E5*3 C5*3 | / E5*1.5 C5*.5 E5 G5*3 G4*3 | C5*1.5 G4*.5 C5 E5*4 r G4
 | / C5*1.5 G4*.5 C5 E5*3 C5*3 | E5*1.5 C5*.5 E5 G5*3 E5*3 | / G5*1.5 E5*.5 G5 B5*3 B4*3 | E5*1.5 B4*.5 E5 G#5*4 r E4
 | / A4*1.5 E4*.5 A4 C#5*3 A4*3 | C#5*1.5 A4*.5 C#5 E5*3 C#5*3 | A5""",
     ch="Am|Am|Am|C|C|C|C|Em|E|A|A|A")

# ------------------------------------------------------------------ fast tunes, for more balls
tune("turkish", "Turkish March", "Wolfgang Amadeus Mozart", "A", 8, .147, up=4, tail=12, minor=True, mel="""
 B4 A4 G#4 A4 | / C5*4 D5 C5 B4 C5 | E5*4 F5 E5 D#5 E5 | B5 A5 G#5 A5 B5 A5 G#5 A5 | / C6*4 A5*2 C6*2 | B5*2 A5*2 G5*2 A5*2 | B5*2 A5*2 G5*2 A5*2
 | B5*2 A5*2 G5*2 F#5*2 | E5*4 E5*2 F5*2 | / G5*2 G5*2 A5 G5 F5 E5 | D5*2 G4*2 E5*2 F5*2 | G5*2 G5*2 A5 G5 F5 E5 | D5*4 C5*2 D5*2
 | / E5*2 E5*2 F5 E5 D5 C5 | B4*2 E4*2 C5*2 D5*2 | E5*2 E5*2 F5 E5 D5 C5 | B4*4 B4 A4 G#4 A4 | / C5*4 D5 C5 B4 C5 | E5*4 F5 E5 D#5 E5
 | B5 A5 G#5 A5 B5 A5 G#5 A5 | / C6*4 A5*2 B5*2 | C6*2 B5*2 A5*2 G#5*2 | A5*2 E5*2 F5*2 D5*2 | C5*4 B4*2 A4 B4 | A4""",
     ch="Am|Am|Am|Am|Am|Em|Em|Em B7|Em|C|G|C|G|Am|E|Am|E|Am|Am|Am|F|Am E|Am Dm|Am E|Am")

tune("cancan", "Can-Can", "Jacques Offenbach", "C", 8, .186, tail=11, mel="""
 C4*4 D4 F4 E4 D4 | G4*2 G4*2 G4 A4 E4 F4 | / D4*2 D4*2 D4 F4 E4 D4 | C4 C5 B4 A4 G4 F4 E4 D4 | / C4*4 D4 F4 E4 D4 | G4*2 G4*2 G4 A4 E4 F4
 | / D4*2 D4*2 D4 F4 E4 D4 | C4 G4 D4 E4 C4*4 | / C5*4 D5 F5 E5 D5 | G5*2 G5*2 G5 A5 E5 F5 | / D5*2 D5*2 D5 F5 E5 D5 | C5 C6 B5 A5 G5 F5 E5 D5
 | / C5*4 D5 F5 E5 D5 | G5*2 G5*2 G5 A5 E5 F5 | / D5*2 D5*2 D5 F5 E5 D5 | C5 G5 D5 E5 C5""",
     ch="C|C|G7|C|C|C|G7|G7 C|C|C|G7|C|C|C|G7|G7 C")

tune("spring", "Spring", "Antonio Vivaldi", "C", 8, .25, up=1, tail=8, mel="""
 C5 | / E5 E5 E5 D5*.5 C5*.5 G5*3 G5*.5 F5*.5 | E5 E5 E5 D5*.5 C5*.5 G5*3 G5*.5 F5*.5 | / E5 F5*.5 G5*.5 F5 E5 D5 B4 G4 C5
 | / E5 E5 E5 D5*.5 C5*.5 G5*3 G5*.5 F5*.5 | E5 E5 E5 D5*.5 C5*.5 G5*3 G5*.5 F5*.5 | / E5 F5*.5 G5*.5 F5 E5 D5*2 (B4) C5
 | / G5 F5*.5 E5*.5 F5 G5 A5 G5*2 C5 | G5 F5*.5 E5*.5 F5 G5 A5 G5*2 C5 | / A5 G5*2 F5 E5 D5*.5 C5*.5 D5*2 | C5*2 (G4) C5 / G5 F5*.5 E5*.5 F5 G5
 | A5 G5*2 C5 G5 F5*.5 E5*.5 F5 G5 | A5 G5*2 C5 / A5 G5*2 F5 | E5 D5*.5 C5*.5 D5*2 C5""",
     ch="C|C|C|G|C|C|G|C F|C F|F C G G|C|F C|F C|C G C C")

tune("canon", "Canon in D", "Johann Pachelbel", "D", 4, .545, tail=4, grid=.5, mel="""
 F#5 E5 D5 C#5 | B4 A4 B4 C#5 | / D5 C#5 B4 A4 | G4 F#4 G4 E4 | / D4*.5 F#4*.5 A4*.5 G4*.5 F#4*.5 D4*.5 F#4*.5 E4*.5 | D4*.5 B3*.5 D4*.5 A4*.5 G4*.5 B4*.5 A4*.5 G4*.5
 | / F#4*.5 D4*.5 E4*.5 C#5*.5 D5*.5 F#5*.5 A5*.5 A4*.5 | B4*.5 G4*.5 A4*.5 F#4*.5 D4*.5 D5*.5 D5*.75 C#5*.25
 | / A5*.5 F#5*.25 G5*.25 A5*.5 F#5*.25 G5*.25 A5*.25 A4*.25 B4*.25 C#5*.25 D5*.25 E5*.25 F#5*.25 G5*.25
 | / F#5*.5 D5*.25 E5*.25 F#5*.5 F#4*.25 G4*.25 A4*.25 B4*.25 A4*.25 G4*.25 A4*.25 F#4*.25 G4*.25 A4*.25
 | / G4*.5 B4*.25 A4*.25 G4*.5 F#4*.25 E4*.25 F#4*.25 E4*.25 D4*.25 E4*.25 F#4*.25 G4*.25 A4*.25 B4*.25
 | G4*.5 B4*.25 A4*.25 B4*.5 C#5*.25 D5*.25 A4*.25 B4*.25 C#5*.25 D5*.25 E5*.25 F#5*.25 G5*.25 A5*.25 | D5""",
     ch="D A Bm F#m|G D G A|D A Bm F#m|G D G A|D A Bm F#m|G D G A|D A Bm F#m|G D G A|D A Bm F#m|G D G A|D A Bm F#m|G D G A|D",
     low=""" D4 A3 B3 F#3 | G3 D3 G3 A3 | D4 A3 B3 F#3 | G3 D3 G3 A3 | D4 A3 B3 F#3 | G3 D3 G3 A3 | D4 A3 B3 F#3 | G3 D3 G3 A3
 | D4 A3 B3 F#3 | G3 D3 G3 A3 | D4 A3 B3 F#3 | G3 D3 G3 A3 | D3""")

tune("nacht", "Eine kleine Nachtmusik", "Wolfgang Amadeus Mozart", "C", 8, .24, tail=8, tr=-5, mel="""
 C5*3 G4 C5*3 G4 | C5 G4 C5 E5 G5*4 | / F5*3 D5 F5*3 D5 | F5 D5 B4 D5 G4*4 | / C5*2 C5*3 E5 D5 C5 | B4*2 B4*3 D5 F5 B4 | / D5 C5 C5*3 E5 D5 C5
 | B4*2 B4*3 D5 F5 B4 | / C5 C5 B4 A4*.5 B4*.5 C5 C5 D5 C5*.5 D5*.5 | E5 E5 F5 E5*.5 F5*.5 G5*4 | / F5*2 D5 F5 E5*2 C5 E5 | D5*2 B4 D5 C5""",
     ch="C|C|G7|G7|C|G7|C|G7|C|C|F C|G7 C")

tune("symph40", "Symphony No. 40", "Wolfgang Amadeus Mozart", "G", 8, .158, up=2, tail=14, minor=True, mel="""
 Eb5 D5 | / D5*2 Eb5 D5 D5*2 Eb5 D5 | D5*2 Bb5*2 r*2 Bb5 A5 | / G5*2 G5 F5 Eb5*2 Eb5 D5 | C5*2 C5*2 r*2 D5 C5 | / C5*2 D5 C5 C5*2 D5 C5
 | C5*2 A5*2 r*2 A5 G5 | / F#5*2 F#5 Eb5 D5*2 D5 C5 | Bb4*2 Bb4*2 r*2 Eb5 D5 | / D5*2 Eb5 D5 D5*2 Eb5 D5 | D5*2 Bb5*2 r*2 Bb5 A5
 | / G5*2 G5 F5 Eb5*2 Eb5 D5 | C5*2 C5*2 r*2 D5 C5 | / C5*2 D5 C5 C5*2 D5 C5 | C5*2 A5*2 r*2 A5 G5 | / F#5*2 F#5 Eb5 D5*2 D5 C5
 | Bb4*2 Bb4*2 r*2 Bb5 A5 | / A5*2 C6*2 F#5*2 A5*2 | G5*2 D5*2 r*2 Bb5 A5 | / A5*2 C6*2 F#5*2 A5*2 | G5""",
     ch="Gm|Gm|Gm|Cm|Cm|D7|D7|D7|Gm|Gm|Gm|Cm|Cm|D7|D7|D7|Gm|D7|Gm|D7|Gm")

tune("entertainer", "The Entertainer", "Scott Joplin", "C", 8, .193, up=2, tail=12, mel="""
 D4 D#4 | / E4 C5*2 E4 C5*2 E4 C5 | ~*5 C5 D5 D#5 | / E5 C5 D5 E5*2 B4 D5*2 | C5*6 D4 D#4 | / E4 C5*2 E4 C5*2 E4 C5 | ~*6 A4 G4
 | / F#4 A4 C5 E5*2 D5 C5 A4 | D5*6 D4 D#4 | / E4 C5*2 E4 C5*2 E4 C5 | ~*5 C5 D5 D#5 | / E5 C5 D5 E5*2 B4 D5*2 | C5*6 C5 D5
 | / E5 C5 D5 E5*2 C5 D5 C5 | E5 C5 D5 E5*2 C5 D5 C5 | / E5 C5 D5 E5*2 B4 D5*2 | C5""",
     ch="G7|C C7|F C|C G7|C|C C7|F C|D7|G7|C C7|F C|C G7|C|C C7|F Fm|C G7|C")

tune("tell", "William Tell Overture", "Gioachino Rossini", "C", 8, .143, up=2, tail=14, mel="""
 G4 G4 | / G4*2 G4 G4 G4*2 G4 G4 | C5*2 D5*2 E5*2 G4 G4 | G4*2 G4 G4 C5*2 E5 E5 | D5*2 B4*2 G4*2 G4 G4 | / G4*2 G4 G4 G4*2 G4 G4
 | C5*2 D5*2 E5*2 C5 E5 | G5*5 F5 E5 D5 | C5*2 E5*2 C5*2 E5 E5 | / E5*2 E5 E5 E5*2 E5 E5 | E5*2 A5*2 E5*2 A5*2 | E5*2 A5*2 E5*2 D5*2
 | C5*2 B4*2 A4*2 E5 E5 | / E5*2 E5 E5 E5*2 E5 E5 | E5*2 A5*2 E5*2 A5*2 | G5*2 F#5*2 G5*2 F#5*2 | G5*2 (D5*2) (B4*2) G4 G4
 | / G4*2 G4 G4 G4*2 G4 G4 | C5*2 D5*2 E5*2 G4 G4 | G4*2 G4 G4 C5*2 E5 E5 | D5*2 B4*2 G4*2 G4 G4 | / G4*2 G4 G4 G4*2 G4 G4
 | C5*2 D5*2 E5*2 C5 E5 | G5*5 F5 E5 D5 | C5*2 E5*2 C5""",
     ch="C|C|C|C|G|C|C|C G7|C|Am|Am|Am|E Am|Am|Am|G D7|G|C|C|C|G|C|C|C G7|C")

tune("hungarian", "Hungarian Dance No. 5", "Johannes Brahms", "A", 4, .262, tail=8, grid=.5, minor=True, mel="""
 E5*3 A5 | C6*3 A5 | / G#5*3 A5*.5 B5*.5 | A5*4 | / F5*3 G5*.5 A5*.5 | E5*4 | / D5*.5 C5*.5 C5*.5 B4*.5 B4*1.5 E5*.5 | A4*4
 | / E4*1.5 A4*.5 C5*.5 E5*.5 A5*.5 C6*.5 | E6*3 C6 | / B5*3 C6*.5 D6*.5 | C6*4 | / F5*.5 G5*.5 A5*.5 F5*.5 E5*.5 F5*.5 G5*.5 E5*.5
 | D5*.5 E5*.5 F5*.5 D5*.5 C5*.5 D5*.5 E5*.5 C5*.5 | / D5*.5 C5*.5 C5*.5 B4*.5 B4*1.5 E5*.5 | A4*4
 | / E5*3 A5 | C6*3 A5 | / G#5*3 A5*.5 B5*.5 | A5*4 | / F5*3 G5*.5 A5*.5 | E5*4 | / D5*.5 C5*.5 C5*.5 B4*.5 B4*1.5 E5*.5 | A4""",
     ch="Am|Am|E7|Am|Dm|Am|E7|Am|Am|Am|G|C|F C|Dm Am|E7|Am|Am|Am|E7|Am|Dm|Am|E7|Am")

tune("badinerie", "Badinerie", "Johann Sebastian Bach", "B", 8, .142, tail=14, minor=True, mel="""
 B5*2 D6 B5 F#5*2 B5 F#5 | D5*2 F#5 D5 B4*4 | / F#4 B4 D5 B4 C#5 B4 C#5 B4 | A#4 C#5 E5 C#5 D5*2 B4*2 | / B5*2 D6 B5 F#5*2 B5 F#5 | D5*2 F#5 D5 B4*4
 | / D5 C#5 D5*2 D5 C#5 D5*2 | B5*2 D5*2 D5*2 C#5*2 | / F#5 E#5 F#5*2 F#5 E#5 F#5*2 | D6*2 F#5*2 F#5*2 E#5*2 | / C#5 F#5 A5 F#5 G#5 F#5 G#5 F#5
 | E#5 G#5 B5 G#5 A5 G#5 A5 G#5 | / F#5 A5 F#5 E#5 F#5 B5 F#5 E#5 | F#5 C#6 F#5 E#5 F#5 D6 F#5 E#5 | F#5 D6 C#6 B5 C#6 A5 G#5 F#5 | A5*2 G#5*2 F#5*4
 | / C5 B4 C5 B4 A#4*2 F#4*2 | G4*2 F#4*2 B4*2 A#4 C#5 | / E5*2 D5 C#5 D5*2 C#5 D5 | F#5*2 D5 F#5 B5*2 F#5*2 | E5 D5 C#5 D5 C#5*2 B4""",
     ch="Bm|Bm|Bm|F#7 Bm|Bm|Bm|Bm|G A|F#m|Bm C#7|F#m C#7|C#7 F#m|F#m C#7|F#m|Bm F#m|C#7 F#m|F#7|Em F#7|Em Bm|Bm|F#7 Bm")

tune("sonatina", "Sonatina in C", "Muzio Clementi", "C", 8, .208, tail=10, mel="""
 C5*2 E5 C5 G4*2 G4*2 | C5*2 E5 C5 G4*2 G5*2 | / F5 E5 D5 C5 B4 C5 B4 C5 | D5 C5 B4 A4 G4*2 (B4) (D5) | / C5*2 E5 C5 G4*2 G4*2 | E5*2 C5 E5 G5*2 C6*2
 | / G5*2 F5*2 E5*2 D5*2 | C4 D4 E4 F4 G4 A4 B4 C5 | / D4*2 D5*2 D5*2 D5*2 | E4 F4 G4 A4 B4 C5 D5 E5 | / F4*2 F5*2 F5*2 F5*2 | G4 C5 E5 G5 F5 E5 D5 C5
 | / A5 G5 F5 E5 D5 C5 B4 A4 | G4 A4 F4 G4 E4 F4 D4 E4 | C4""",
     ch="C|C|G7|G|C|C|C G7|C|G7|C|F|C|F|C G7|C")

tune("boccherini", "Minuet", "Luigi Boccherini", "C", 12, .138, up=4, tail=14, mel="""
 C6 B5 C6 D6 | / C6*2 C5*4 E5*4 G5*2 | G5*2 F5*2 F5*4 F5 E5 F5 G5 | / F5*2 G4*4 D5*4 F5*2 | F5*2 E5*2 E5*4 C6*3 A5 | / G5*2 F#5*2 F#5*2 F#5*2 C6*3 A5
 | G5*2 F#5*2 F#5*2 F#5*2 C6*3 A5 | / B5*2 G5*2 E5*2 C6*2 A5*4 | G5*4 r*4 C6 B5 C6 D6 | / C6*2 C5*4 E5*4 G5*2 | G5*2 F5*2 F5*4 F5 E5 F5 G5
 | / F5*2 G4*4 D5*4 F5*2 | F5*2 E5*2 E5*4 F5*3 D5 | / C5*2 B4*2 B4*2 B4*2 F5*3 D5 | C5*2 B4*2 B4*2 B4*2 F5*3 D5 | / E5*2 C5*2 A4*2 F5*2 D5*4 | C5""",
     ch="G7|C|G7|G7|C|D7|D7|G C D7|G|C|G7|G7|C|G7|G7|C F G7|C")

tune("trout", "The Trout", "Franz Schubert", "C", 8, .163, up=2, tail=12, mel="""
 G4*2 | / C5*2 C5*2 E5*2 E5*2 | C5*4 G4*2 G4*2 | G4*3 G4 D5 C5 B4 A4 | G4*4 r*2 G4*2 | / C5*2 C5*2 E5*2 E5*2 | C5*4 G4*2 C5*2 | B4*2 A4 B4 C5*2 F#4*2
 | G4*4 r*2 G4*2 | / B4*3 B4 C5 B4 A4 B4 | C5*4 G4*2 C5*2 | B4*3 B4 B4 F5 D5 B4 | C5*4 r*4 | / A4*2 A4*2 A4*2 C5*2 | C5*4 G4*2 G4*2
 | G4*3 G4 D5*2 B4*2 | C5*4 r*2 C5*2 | / B4 A4 A4*2 A4 C5 B4 D5 | C5*4 G4*2 G4*2 | G4*3 G4 D5*2 B4*2 | C5""",
     ch="C|C|C|G7|G7|C|C|G D7|G|G7|C|G7|C|F|C|G7|C|F|C|G7|C")

tune("hornpipe", "Sailor's Hornpipe", "an old sailors' dance", "G", 8, .19, up=2, tail=10, mel="""
 G4 F#4 | / G4*2 G3*2 G3*2 D4 C4 | B3 D4 G4*2 G4 B4 A4 G4 | / A4*2 A3*2 A3*2 A3 G3 | F#3 A3 D4*2 D4*2 E4 F#4 | / G4 F#4 E4 D4 E4 D4 C4 B3 | C4 B3 A3 G3 G3 F#3 E3 D3
 | / E3 G3 F#3 A3 G3 B3 A3 C4 | B3*2 G3*2 G3*2 G5 F#5 | / G5*2 G4*2 G4*2 D5 C5 | B4 D5 G5*2 G5 B5 A5 G5 | / A5*2 A4*2 A4*2 A4 G4 | F#4 A4 D5*2 D5*2 E5 F#5
 | / G5 F#5 E5 D5 E5 D5 C5 B4 | C5 B4 A4 G4 G4 F#4 E4 D4 | / E4 G4 F#4 A4 G4 B4 A4 C5 | B4*2 G4""",
     ch="G|G|G|D7|D7|C G|C G|C D7|G|G|G|D7|D7|C G|C G|C D7|G", tr=3)

tune("k545", "Sonata in C", "Wolfgang Amadeus Mozart", "C", 16, .1235, tail=16, grid=2, mel="""
 C5*8 E5*4 G5*4 | B4*6 C5 D5 C5*4 r*4 | / A5*8 G5*4 C6*4 | G5*4 F5*2 E5 F5 E5*4 r*4 | / A4*2 B4 C5 D5 E5 F5 G5 A5 G5 F5 E5 D5 C5 B4 A4
 | G4*2 A4 B4 C5 D5 E5 F5 G5 F5 E5 D5 C5 B4 A4 G4 | / F4*2 G4 A4 B4 C5 D5 E5 F5 E5 D5 C5 B4 A4 G4 F4 | E4*2 F4 G4 A4 B4 C5 D5 E5 D5 C5 B4 A4 G4 F4 E4
 | / C5*8 E5*4 G5*4 | B4*6 C5 D5 C5*4 r*4 | / A5*8 G5*4 C6*4 | D5*4 G5*4 B5*4 D6*4 | C6""",
     ch="C|G7 C|F C|G7 C|F|C|Dm|C|C|G7 C|F C|G7|C")

# ------------------------------------------------------------------ two voices
tune("frere", "Frere Jacques", "an old French round", "C", 4, .57, tail=4.5, grid=1, mel="""
 C4 D4 E4 C4 | C4 D4 E4 C4 | / E4 F4 G4*2 | E4 F4 G4*2 | / G4*.5 A4*.5 G4*.5 F4*.5 E4 C4 | G4*.5 A4*.5 G4*.5 F4*.5 E4 C4 | / C4 G3 C4*2 | C4 G3 C4*2
 | / C4 G3 C4*2 | C4 G3 C4""",
     ch="C|C|C|C|C|C|C|C|C|G7 C",
     low=""" r*4 | r*4 | C5 D5 E5 C5 | C5 D5 E5 C5 | E5 F5 G5*2 | E5 F5 G5*2 | G5*.5 A5*.5 G5*.5 F5*.5 E5 C5 | G5*.5 A5*.5 G5*.5 F5*.5 E5 C5
 | C5 G4 C5*2 | C5 G4 C5""", tr=5)

tune("habanera", "Habanera", "Georges Bizet", "D", 4, .4, up=2, tail=6, grid=.5, minor=True, mel="""
 D5 C#5 | / C5*.667 C5*.667 C5*.666 B4 Bb4 | A4 A4*.5 A4*.5 G#4 G4 | F4*.333' G4*.333' F4*.334 E4*.5 F4*.5 G4 F4 | E4*2 D5 C#5
 | / C5*.667 C5*.667 C5*.666 B4 Bb4 | A4 A4*.5 A4*.5 G4 F4 | E4*.333' F4*.333' E4*.334 D4*.5 E4*.5 F4 E4 | D4*2 D5 C#5
 | / C5*.667 C5*.667 C5*.666 B4 Bb4 | A4 A4*.5 A4*.5 G#4 G4 | F4*.333' G4*.333' F4*.334 E4*.5 F4*.5 G4 F4 | E4*2 D5 C#5
 | / C5*.667 C5*.667 C5*.666 B4 Bb4 | A4 A4*.5 A4*.5 G4 F4 | E4*.333' F4*.333' E4*.334 D4*.5 E4*.5 F4 E4 | D4""",
     ch="Dm|Dm|Dm|Dm|A7|Dm|Dm|A7|Dm|Dm|Dm|Dm|A7|Dm|Dm|A7|Dm",
     low=""" F3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 G3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 F3 A3
 | D3*1.5 A3*.5 G3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 G3 A3
 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 F3 A3 | D3*1.5 A3*.5 G3 A3 | D3""")

tune("invention", "Invention No. 13", "Johann Sebastian Bach", "A", 16, .164, tail=14, minor=True, mel="""
 (A4) E4 A4 C5 B4 E4 B4 D5 C5*2 E5*2 G#4*2 E5*2 | A4 E4 A4 C5 B4 E4 B4 D5 C5*2 A4*6 | / (C5) E5 C5 E5 A4 C5 E4 G4 F4*2 A4*2 D5*2 F5*2
 | ~ D5 B4 D5 G4 B4 D4 F4 E4*2 G4*2 C5*2 E5*2 | / ~ C5 A4 C5 F4*2 D5*2 ~ B4 G4 B4 E4*2 C5*2 | ~ A4 F4 A4 D4*2 B4*2 C5*8
 | / G#3*2 B4*2 G#4*2 E4*2 r E4 A4 C5 B4 E4 B4 D5 | C5 A4 C5 E5 D5 B4 D5 F5 E5 C5 E5 G5 F5 E5 D5 C5
 | / B4 C5 D5 E5 F5 D5 G#5 D5 B5 D5 C5 A5 F5 D5 B4 D5 | G#4 B4 C5 A4 E4 A4 B4 G#4 A4""",
     ch="Am E Am E|Am E Am E|Am Am Dm Dm|G G C C|Am Dm G C|F G C C|E E Am E|Am Bm C Dm|E E Am E|E Am Am Am",
     low=""" A2*2 A3*4 G#3*2 A3 E3 A3 C4 B3 E3 B3 D4 | C4*2 A3*2 G#3*2 E3*2 A3 E3 A3 C4 B3 E3 B3 D4 | C4*2 A3*2 C4*2 A3*2 D4 A3 F3 A3 D3 F3 A2 C3
 | B2*2 D3*2 G3*2 B3*2 ~ G3 E3 G3 C3 E3 G2 B2 | A2*2 C3*2 D3 F3 B2 D3 G2*2 B2*2 C3 E3 A2 C3 | F2*2 D2*2 G2 G3 F3 G3 C3 G3 C4 E4 D4 G3 D4 F4
 | r B3 G#3 E3 D3 B3 G#3 D3 C3*2 E3*2 G#2*2 E3*2 | A2*2 F#3*2 B2*2 G#3*2 C3*2 A3*2 D3*2 Bb3*2 | G#3*2 F3*2 D3*2 B2*2 G#2*2 A2*2 D2*2 E2*2
 | F2*2 D#2*2 E2*2 E3*2 A2""", tr=0)


# ------------------------------------------------------------------ parsing
def _voice(key, text, bar, up, n_bars):
    """-> list of [onset, midi, dur, soft, ornament], phrase starts (units), end (units)"""
    out, marks = [], []
    bars = text.split("|")
    if len(bars) != n_bars:
        raise ValueError(f"{key}: {len(bars)} bars of notes, {n_bars} bars of chords")
    pos = 0.0
    for bi, b in enumerate(bars):
        start = pos
        for tok in b.split():
            if tok == "/":
                marks.append(round(pos, 4)); continue
            m = re.fullmatch(r"(\(?)([A-G][#b]?-?\d|r|~)(?:\*(\d*\.?\d+))?(\)?)(')?", tok)
            if not m:
                raise ValueError(f"{key}: bad token {tok}")
            d = float(m[3] or 1)
            if m[2] == "~":
                out[-1][2] += d
            elif m[2] != "r":
                out.append([round(pos, 4), midi(m[2]), d, bool(m[1]), bool(m[5])])
            pos = round(pos + d, 4)
        want = up if (bi == 0 and up) else bar
        if bi < n_bars - 1 and abs(pos - start - want) > 0.004:
            raise ValueError(f"{key}: bar {bi} has {pos - start} units, wants {want}")
        if bi < n_bars - 1:
            pos = start + want
    return out, marks, pos


class Score:
    """the tune in seconds: notes[i] = dict(t, m, d, soft, orn, v) in time order; C = length of the loop"""

    def __init__(self, key, u=None, h0=0.2, fps=30, octave=0, voices=1, maxgap=None, semis=0, quick=None):
        s = T[key]
        self.key, self.title, self.by = key, s["title"], s["by"]
        u = u or s["u"]
        nb = len(s["ch"].split("|"))
        mel, marks, _ = _voice(key, s["mel"], s["bar"], s["up"], nb)
        last = [n for n in mel if not n[4]][-1]
        self.units = last[0] + (s["tail"] or s["bar"])
        tr = s["tr"] + 12 * octave + semis
        self.tonic = (pc(s["tonic"]) + tr) % 12
        self.minor = s["minor"]
        # chords as (unit, root pc, kind)
        ch, p = [], 0.0
        for bi, b in enumerate(s["ch"].split("|")):
            size = s["up"] if (bi == 0 and s["up"]) else s["bar"]
            c = b.split()
            for i, x in enumerate(c):
                r, k = chord(x)
                ch.append((p + size * i / len(c), (r + tr) % 12, k))
            p += size
        self._ch = ch
        notes = [[o, m + tr, d, soft, orn, 0] for o, m, d, soft, orn in mel]
        if voices == 2:
            low, _, _ = _voice(key + " (low)", s["low"], s["bar"], s["up"], nb)
            notes += [[o, m + tr, d, soft, orn, 1] for o, m, d, soft, orn in low]
        if maxgap:
            notes = self._fill(notes, maxgap / u, s["grid"], 1 if voices == 1 else 2)
        notes.sort(key=lambda n: (n[0], n[5]))
        # time map: constant tempo or a steady accelerando
        tm = s["tempo"]
        if tm:
            (a0, r0), (a1, r1) = tm
            import math

            def sec(x):
                x = min(x, a1)          # units run faster and faster: rate r(x) grows linearly
                k = (r1 - r0) / (a1 - a0)
                return u * math.log((r0 + k * (x - a0)) / r0) / k + (0 if x < a1 else 0)
            full = sec(last[0]) + (self.units - last[0]) * u / r1 * 1.35
        else:
            def sec(x):
                return u * x
            full = u * self.units
        self.C = round(full * fps) / fps
        k = self.C / full
        self.h0 = h0
        self.at = lambda x: h0 + sec(x) * k
        self.u = u * k
        self.notes = [dict(t=self.at(o), m=m, d=max(self.at(o + d) - self.at(o), 0.05), soft=soft, orn=orn, v=v, o=o)
                      for o, m, d, soft, orn, v in notes]
        if quick:
            self._quick(quick, marks, s["bar"], s["up"])
        self.marks = [self.at(x) for x in marks if x > 0]
        self.bars = [self.at(s["up"] + i * s["bar"]) for i in range(nb)]
        self.chords = [(self.at(o), r, kd) for o, r, kd in ch]
        self.T = self.at(last[0])
        self.end_m = last[1] + tr

    def _quick(self, quick, marks, bar, up):
        """two notes too close for one ball: the shorter (or weaker) one is still heard, but gets no bounce of its own"""
        def weight(n):
            x = (n["o"] - up) % bar
            return next((w for w, q in enumerate((bar, bar / 2, bar / 4, 2, 1)) if abs(x / q - round(x / q)) < 1e-6), 5)
        for v in {n["v"] for n in self.notes}:
            while True:
                seq = [n for n in self.notes if n["v"] == v and not n["orn"]]
                pair = next(((a, b) for a, b in zip(seq, seq[1:]) if b["t"] - a["t"] < quick - 1e-6), None)
                if not pair:
                    break
                a, b = pair
                keep_b = b is seq[-1] or b["o"] in marks or (a["d"] < b["d"] - 1e-6) or (abs(a["d"] - b["d"]) < 1e-6 and weight(a) > weight(b))
                (a if keep_b else b)["orn"] = True

    def _chord_u(self, o):
        c = self._ch[0]
        for x in self._ch:
            if x[0] <= o + 1e-6:
                c = x
        return c

    def _fill(self, notes, maxgap, grid, voices):
        """long notes get quiet notes of the chord, so that the ball never waits too long"""
        out = list(notes)
        for v in range(voices):
            seq = [n for n in notes if n[5] == v and not n[4]]
            for a, b in zip(seq, seq[1:]):
                gap = b[0] - a[0]
                if gap <= maxgap + 1e-6:
                    continue
                m = 2
                while gap / m > maxgap + 1e-6:
                    m += 1
                last = a[0]
                for i in range(1, m):
                    o = round((a[0] + gap * i / m) / grid) * grid
                    if o - last < 0.45 * grid or b[0] - o < 0.45 * grid:
                        continue
                    _, r, kd = self._chord_u(o)
                    pcs = [(r + x) % 12 for x in kd[:3]]
                    cand = sorted((q for q in range(a[1] - 14, a[1] - 2) if q % 12 in pcs), reverse=True)
                    out.append([o, cand[(i * 2 - 1) % len(cand)], b[0] - o, True, False, v])
                    last = o
        return out

    def chord_at(self, t):
        c = self.chords[0]
        for x in self.chords:
            if x[0] <= t + 1e-4:
                c = x
        return c[1], c[2]


if __name__ == "__main__":
    print(f"{'tune':13s} {'C':>6s} {'T':>6s} {'tail':>5s} {'notes':>5s} {'min':>5s} {'med':>5s} {'max':>5s}  range  end")
    for k in T:
        s = Score(k, voices=2 if T[k]["low"] else 1)
        for v in range(2 if T[k]["low"] else 1):
            h = [n for n in s.notes if n["v"] == v and not n["orn"]]
            g = sorted(b["t"] - a["t"] for a, b in zip(h, h[1:]))
            ms = [n["m"] for n in h if not n["soft"]]
            ok = h[-1]["m"] % 12 == s.tonic
            print(f"{k + ('/2' if v else ''):13s} {s.C:6.2f} {s.T:6.2f} {s.C - s.T:5.2f} {len(h):5d} {g[0]:5.2f} {g[len(g) // 2]:5.2f} {g[-1]:5.2f}"
                  f"  {min(ms)}-{max(ms)}  {'tonic' if ok else 'NOT TONIC ' + str(h[-1]['m'])}"
                  f"{'' if abs(h[-1]['t'] - s.T) < 1e-6 else '  voices do not end together'}")
