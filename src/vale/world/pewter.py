"""Rota 2's northern pass and the stone terraces of Pewter."""

PASS = [
    (-1370, -6070),
    (-1160, -6080),
    (-1000, -6170),
    (-965, -6380),
    (-1110, -6560),
    (-1390, -6700),
    (-1550, -6920),
    (-1550, -7150),
    (-1310, -7350),
    (-1230, -7540),
    (-1370, -7760),
    (-1370, -8010),
]
DOORS = {
    "pw_care": (-1880, -8140, "Centro Pokémon de Pewter", 0, 384),
    "pw_shop": (-860, -8140, "Poké Mart de Pewter", 2, 384),
    "pw_museum": (-1370, -8720, "Museu de Ciências de Pewter", 1, 514),
    "pw_mason": (-1970, -8720, "Oficina de mineração", 3, 390),
}
STREETS = [
    [(-1880, -8010), (-1370, -8010), (-860, -8010)],
    [(-1370, -8010), (-1370, -8590), (-1970, -8590)],
    *[[(x, y + 36), (x, y + 130)] for x, y, *_ in DOORS.values()],
]
HUNTS = [(-1700, -7050, 187, 149), (-1090, -7460, 168, 119)]
ROOMS = {
    "vr_care": "vr_care",
    "pw_care": "vr_care",
    "pw_shop": "vr_shop",
    "pw_museum": "pw_museum",
    "pw_mason": "pw_mason",
    "r3_care": "vr_care",
}

LAMPS = [
    (-1490, -7800),
    (-1250, -7800),
    (-1540, -8470),
    (-1200, -8470),
    (-1750, -7880),
    (-985, -7880),
]
