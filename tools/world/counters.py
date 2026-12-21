"""Hand-pixelled front views for the stationary shop counter illustrations."""

import pygame as pg

# Each row runs from the left contour to the centre of the face.
OAK = """
....##...##..###
....#h###hh##hHH
...##HHHHHHHHHHH
...#hHHHhHHHHHhh
..##hhHHHhhhHHHh
..#hHHHHHHHHhHHH
...#hhhhhhHHHHhh
..##hhhmmhhhhmmm
..#mmhmmmsmmmsss
...#mmmsstsssfff
...#mmsstfffflll
...#mmsfllffffff
...#mmsfddddffff
...#msfttdddddff
..##ssftfffddsff
..#tsftfWWWttttf
..#ftftfWW##Wfff
..#stftfWW##Wffl
...#stftttttfffl
....##ftfffffft f
.....#fttfffffst
.....#ftftfffffl
......#ftftdfffd
.......#stffdddf
........#stfffff
.........##stttt
"""
CAP = """
..........######
........##cccccc
......##ccaaaaaa
.....#ccaapppppa
....#ccapppppppp
...#ccappppaappa
...#caaaaccccccc
...#cccccddddddd
...#dddaaaaaaapp
...#ddccaaaaaaaa
....#dssddcccccc
....#mstttssssss
....#msfffflllll
...##mstddddffff
..#tsstfttdddtff
..#ftstfWWWWtfff
..#ftstfWW##Wffl
..#sttffWW##Wffl
...#stfftWWttffl
....##stfffffft f
.....#smtfttffst
.....#smmtffssss
......#smmmsmmms
......#ssmmssttt
.......#ssmmssmm
........##ssmmhh
.........#dssmmm
"""
HAIR = """
..........######
........##mmmmmh
......##mhhhhhHH
.....#mhhhHHHhhh
....#mhhHHhhhhhH
...#mhHHhhhhhHHH
...#mhhhhhmmhhhm
...#hhhmmhhmmhmm
..#mhhmmhhmmhmmf
..#mhhmhhmmhmstf
..#hhmmhmmsmtffl
..#hmmmmsmtfffff
..#hmmmsmtdddtff
..#hmmmsfttttdtf
..#hmmmsfWWWWtff
..#hmmstfW##Wfff
..#hmmstfW#HWfff
..#mmmsffW##Wffl
..#mmmsfttWWtffl
..#mm#sfrrtffftf
..#hm##tffffffff
..#hm#s#tffffftd
.#mhm#sm#tffffft
.#mmmsmmm#stffff
.#mmmsmmms##sttt
"""
COAT = """
.......##sW#ttts
.....##WWHWmsddd
....#WWWWWWh#ccc
...#hWWWWhhhW#ca
...#hWWWhhWWh#cp
..#mhWWhs#WWhh#c
..#hWWWhs#hWWh#c
..#hWWms#h#hWh#c
.#mhWWms#hh#hWh#
.#hWWhms#hWh#hh#
.#hWhhm#hhWWWhh#
#mhWhmm#hhWWWhh#
#mmhhm#mhWWWWWh#
#smmm#dhhWWhhWh#
#s###sshWWWhhWh#
"""
APRON = """
........#a#sttts
......##caW#ddds
.....#ppaaWWh#cc
....#paac#hWW#dc
...#paacc#mhhmmm
...#papac#aWWhhh
..#paapac#aWWhWW
..#paacc#haWWhhh
.#paaccd#haWWWWW
.#ppaccd#hhWWWWW
.#paaccd#hhWWWWW
#paaccd#mhhWWWWW
#paccdd#mhWWWWWW
#accdd#smhhWWWWW
#cddd#dmmhhWWWWW
"""
HANDS = """
.######.........
.#WWhh#.........
.#sssss#........
#tffftft#.......
#flfftsf#.......
#ftftfts#.......
.sststs#........
..#####.........
"""
SKIN = dict(
    zip("#stflrdW", "201b2d 88412e d77c4e ffb976 ffe4a2 f79168 512739 fff8df".split())
)
CLOTH = {
    "lab": "722343 b6384f f46760",
    "mill": "593547 a5612b f3bb5d",
    "baker": "94444b e98979 ffd494",
    "net": "104964 227f9a 63c6c1",
    "guild": "782f36 b8443f f29b49",
    "archive": "372547 77568d b496ce",
    "inn": "783124 bd5734 f1c458",
    "tailor": "283968 5970b4 9fbae4",
    "wharf": "393449 646683 b0bdbf",
    "school": "195451 349b7a 99d469",
    "beacon": "453e31 7d6736 f3cd67",
}


def person(key):
    professor = key == "lab"
    long = key in ("inn", "school", "tailor", "baker", "archive")
    palette = SKIN.copy()
    palette.update(zip("cap", CLOTH[key].split()))
    palette.update(
        zip(
            "mhH",
            (
                "78849a bbc4ce fffbe8"
                if professor
                else (
                    "663129 b0502e f59848"
                    if key in ("inn", "net", "tailor")
                    else "453142 855538 d09345"
                )
            ).split(),
        )
    )
    im = pg.Surface((32, 46), pg.SRCALPHA)

    def rows(block, y):
        for j, row in enumerate(block.strip().splitlines()):
            row = row.replace(" ", "")
            assert len(row) == 16, row
            for x, k in enumerate(row):
                if k != ".":
                    for i in (x, 31 - x):
                        im.set_at((i, j + y), "#" + palette[k])

    rows(COAT if professor else APRON, 23)
    rows(OAK if professor else HAIR if long else CAP, 0)
    rows(HANDS, 36)
    for x in (10, 19):
        pg.draw.rect(im, "#271c2d", (x, 16, 3, 3))
        im.set_at((x, 16), "#fffced")
        im.set_at((x + 1, 18), "#7e4430")
    if professor:
        for x in (10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21):
            im.set_at((x, 22), "#ffb976")
        pg.draw.line(im, "#88412e", (13, 22), (18, 22))
        for x in (12, 19):
            im.set_at((x, 21), "#88412e")
    if professor:
        for x in (9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22):
            im.set_at((x, 23), "#ffb976")
        for x, y in [
            (4, 3),
            (5, 4),
            (21, 5),
            (19, 4),
            (26, 3),
            (10, 6),
            (11, 7),
            (12, 7),
            (9, 8),
        ]:
            im.set_at((x, y), "#fffbe8")
        pg.draw.line(im, "#772634", (15, 28), (15, 37), 2)
        pg.draw.line(im, "#eb5457", (15, 29), (15, 33))
    elif key in ("archive", "school"):
        for x in (7, 17):
            pg.draw.rect(im, "#452f40", (x, 14, 8, 6), 1, 2)
            pg.draw.line(im, "#a6e8ee", (x + 1, 15), (x + 2, 15))
        pg.draw.line(im, "#452f40", (14, 16), (17, 16))
    elif key in ("tailor", "baker", "inn"):
        pg.draw.circle(im, "#a53140", (24, 8), 4)
        pg.draw.circle(im, "#f6844e", (24, 8), 3)
        pg.draw.circle(im, "#fff1a3", (24, 8), 1)
    return im


def host(stage, key):
    face = person(key)
    size = (48, 69) if key == "lab" else (40, 58)
    face = pg.transform.scale(face, size)
    stage.im.blit(face, face.get_rect(midbottom=(275, 137 if key == "lab" else 109)))
