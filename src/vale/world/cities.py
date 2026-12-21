"""Every playable town must expose both services to the compass."""

from dataclasses import dataclass
from vale.gameplay import clinic
from vale.world import viridian, pewter


@dataclass(frozen=True)
class City:
    name: str
    center: tuple
    market: tuple

    def __post_init__(self):
        if len(self.center) != 2 or len(self.market) != 2 or self.center == self.market:
            raise ValueError(
                f"{self.name} precisa de um Centro Pokémon e um Poké Mart distintos"
            )


PALLET = City("Pallet", tuple(clinic.DOOR), (-435, 122))
VIRIDIAN = City(
    "Viridian", viridian.DOORS["vr_care"][:2], viridian.DOORS["vr_shop"][:2]
)
PEWTER = City("Pewter", pewter.DOORS["pw_care"][:2], pewter.DOORS["pw_shop"][:2])
CITIES = (PALLET, VIRIDIAN, PEWTER)


def nearest(pos):
    return min(CITIES, key=lambda city: pos.distance_squared_to(city.center))
