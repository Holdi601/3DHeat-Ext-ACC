"""
What Assetto Corsa Competizione's cars and tracks are called.

The car keys are the names the game's shared memory gives a car (`carModel` on
the static page) and its broadcasting interface numbers it by; the track keys
the names of the game's track folders (the shared memory writes some of them
capitalised: "Spa", "Paul_Ricard"). Names, classes, years and official lengths
are public facts about the game's content.

Each car also names the Assetto Corsa (the first game) cars that stand in for
its shape, best first: the same car where Assetto Corsa has it ("same"), else
the nearest counterpart ("near") - same make and body where there is one,
else the same kind of car of about the same size.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CarInfo:
    number: int  # the broadcasting interface's car model number
    key: str  # the shared memory's carModel
    make: str
    model: str
    year: int
    cls: str  # GT3, GT4, GT2, CUP, ST, CHL, TCX
    #: Assetto Corsa car folders that stand in for its shape, best first.
    stand_ins: tuple[str, ...]
    #: "same": the first stand-in is this very car; "near": a counterpart.
    match: str = "near"

    @property
    def name(self) -> str:
        return f"{self.make} {self.model}"


_GT3_FRONT = ("ks_mercedes_amg_gt3", "mercedes_sls_gt3", "ks_nissan_gtr_gt3")
_GT3_MID = ("ks_audi_r8_lms_2016", "ks_audi_r8_lms", "ks_lamborghini_huracan_gt3")


def _c(number, key, make, model, year, cls, stand_ins, match="near"):
    return CarInfo(number, key, make, model, year, cls, tuple(stand_ins), match)


CARS: list[CarInfo] = [
    _c(0, "porsche_991_gt3_r", "Porsche", "991 GT3 R", 2018, "GT3", ["ks_porsche_911_gt3_r_2016"], "same"),
    _c(1, "mercedes_amg_gt3", "Mercedes-AMG", "GT3", 2015, "GT3", ["ks_mercedes_amg_gt3"], "same"),
    _c(2, "ferrari_488_gt3", "Ferrari", "488 GT3", 2018, "GT3", ["ks_ferrari_488_gt3"], "same"),
    _c(3, "audi_r8_lms", "Audi", "R8 LMS", 2015, "GT3", ["ks_audi_r8_lms", "ks_audi_r8_lms_2016"], "same"),
    _c(4, "lamborghini_huracan_gt3", "Lamborghini", "Huracan GT3", 2015, "GT3", ["ks_lamborghini_huracan_gt3"], "same"),
    _c(5, "mclaren_650s_gt3", "McLaren", "650S GT3", 2015, "GT3", ["ks_mclaren_650_gt3", "mclaren_mp412c_gt3"], "same"),
    _c(6, "nissan_gt_r_gt3_2018", "Nissan", "GT-R Nismo GT3", 2018, "GT3", ["ks_nissan_gtr_gt3"]),
    _c(7, "bmw_m6_gt3", "BMW", "M6 GT3", 2017, "GT3", ["ks_nissan_gtr_gt3", *_GT3_FRONT]),
    _c(8, "bentley_continental_gt3_2018", "Bentley", "Continental GT3", 2018, "GT3", ["ks_nissan_gtr_gt3", *_GT3_FRONT]),
    _c(9, "porsche_991ii_gt3_cup", "Porsche", "991 II GT3 Cup", 2017, "CUP", ["ks_porsche_911_gt3_cup_2017"], "same"),
    _c(10, "nissan_gt_r_gt3_2017", "Nissan", "GT-R Nismo GT3", 2015, "GT3", ["ks_nissan_gtr_gt3"], "same"),
    _c(11, "bentley_continental_gt3_2016", "Bentley", "Continental GT3", 2015, "GT3", ["ks_nissan_gtr_gt3", *_GT3_FRONT]),
    _c(12, "amr_v12_vantage_gt3", "Aston Martin", "V12 Vantage GT3", 2013, "GT3", _GT3_FRONT),
    _c(13, "lamborghini_gallardo_rex", "Lamborghini", "Gallardo G3 Reiter", 2017, "GT3",
       ["ks_lamborghini_gallardo_sl", *_GT3_MID]),
    _c(14, "jaguar_g3", "Emil Frey Jaguar", "G3", 2012, "GT3", _GT3_FRONT),
    _c(15, "lexus_rc_f_gt3", "Lexus", "RC F GT3", 2016, "GT3", _GT3_FRONT),
    _c(16, "lamborghini_huracan_gt3_evo", "Lamborghini", "Huracan GT3 Evo", 2019, "GT3", ["ks_lamborghini_huracan_gt3"]),
    _c(17, "honda_nsx_gt3", "Honda", "NSX GT3", 2017, "GT3", _GT3_MID),
    _c(18, "lamborghini_huracan_st", "Lamborghini", "Huracan Super Trofeo", 2015, "ST", ["ks_lamborghini_huracan_st"], "same"),
    _c(19, "audi_r8_lms_evo", "Audi", "R8 LMS Evo", 2019, "GT3", ["ks_audi_r8_lms_2016", "ks_audi_r8_lms"]),
    _c(20, "amr_v8_vantage_gt3", "Aston Martin", "V8 Vantage GT3", 2019, "GT3", _GT3_FRONT),
    _c(21, "honda_nsx_gt3_evo", "Honda", "NSX GT3 Evo", 2019, "GT3", _GT3_MID),
    _c(22, "mclaren_720s_gt3", "McLaren", "720S GT3", 2019, "GT3", ["ks_mclaren_650_gt3", "mclaren_mp412c_gt3"]),
    _c(23, "porsche_991ii_gt3_r", "Porsche", "991 II GT3 R", 2019, "GT3", ["ks_porsche_911_gt3_r_2016"]),
    _c(24, "ferrari_488_gt3_evo", "Ferrari", "488 GT3 Evo", 2020, "GT3", ["ks_ferrari_488_gt3_2020", "ks_ferrari_488_gt3"], "same"),
    _c(25, "mercedes_amg_gt3_evo", "Mercedes-AMG", "GT3 Evo", 2020, "GT3", ["ks_mercedes_amg_gt3"]),
    _c(26, "ferrari_488_challenge_evo", "Ferrari", "488 Challenge Evo", 2020, "CHL", ["ks_ferrari_488_challenge_evo", "ks_ferrari_488_gtb", "ks_ferrari_488_gt3"], "same"),
    _c(27, "bmw_m2_cs_racing", "BMW", "M2 CS Racing", 2020, "TCX", ["ks_bmw_m235i_racing", "ks_bmw_m4"]),
    _c(28, "porsche_992_gt3_cup", "Porsche", "992 GT3 Cup", 2021, "CUP", ["ks_porsche_911_gt3_cup_2017"]),
    _c(29, "lamborghini_huracan_st_evo2", "Lamborghini", "Huracan Super Trofeo Evo2", 2021, "ST", ["ks_lamborghini_huracan_st"]),
    _c(30, "bmw_m4_gt3", "BMW", "M4 GT3", 2021, "GT3", ["ks_bmw_m4", "bmw_z4_gt3", *_GT3_FRONT]),
    _c(31, "audi_r8_lms_evo_ii", "Audi", "R8 LMS GT3 Evo II", 2022, "GT3", ["ks_audi_r8_lms_2016", "ks_audi_r8_lms"]),
    _c(32, "ferrari_296_gt3", "Ferrari", "296 GT3", 2023, "GT3", ["ks_ferrari_488_gt3_2020", "ks_ferrari_488_gt3"]),
    _c(33, "lamborghini_huracan_gt3_evo2", "Lamborghini", "Huracan GT3 Evo2", 2023, "GT3", ["ks_lamborghini_huracan_gt3"]),
    _c(34, "porsche_992_gt3_r", "Porsche", "992 GT3 R", 2023, "GT3", ["ks_porsche_911_gt3_r_2016"]),
    _c(35, "mclaren_720s_gt3_evo", "McLaren", "720S GT3 Evo", 2023, "GT3", ["ks_mclaren_650_gt3", "mclaren_mp412c_gt3"]),
    _c(36, "ford_mustang_gt3", "Ford", "Mustang GT3", 2024, "GT3", ["ks_ford_mustang_2015", *_GT3_FRONT]),
    _c(50, "alpine_a110_gt4", "Alpine", "A110 GT4", 2018, "GT4", ["ks_alfa_romeo_4c", "ks_porsche_cayman_gt4_clubsport"]),
    _c(51, "amr_v8_vantage_gt4", "Aston Martin", "Vantage AMR GT4", 2018, "GT4", ["ks_maserati_gt_mc_gt4", *_GT3_FRONT]),
    _c(52, "audi_r8_gt4", "Audi", "R8 LMS GT4", 2018, "GT4", ["ks_audi_r8_plus", "ks_audi_r8_lms_2016"]),
    _c(53, "bmw_m4_gt4", "BMW", "M4 GT4", 2018, "GT4", ["ks_bmw_m4", "ks_bmw_m4_akrapovic"]),
    _c(55, "chevrolet_camaro_gt4r", "Chevrolet", "Camaro GT4.R", 2017, "GT4", ["ks_ford_mustang_2015", "ks_corvette_c7_stingray"]),
    _c(56, "ginetta_g55_gt4", "Ginetta", "G55 GT4", 2012, "GT4", ["ks_toyota_gt86", "lotus_2_eleven_gt4"]),
    _c(57, "ktm_xbow_gt4", "KTM", "X-Bow GT4", 2016, "GT4", ["ktm_xbow_r"]),
    _c(58, "maserati_mc_gt4", "Maserati", "GranTurismo MC GT4", 2016, "GT4", ["ks_maserati_gt_mc_gt4"], "same"),
    _c(59, "mclaren_570s_gt4", "McLaren", "570S GT4", 2016, "GT4", ["ks_mclaren_570s"]),
    _c(60, "mercedes_amg_gt4", "Mercedes-AMG", "GT4", 2016, "GT4", ["ks_mercedes_amg_gt3"]),
    _c(61, "porsche_718_cayman_gt4_mr", "Porsche", "718 Cayman GT4 Clubsport", 2019, "GT4",
       ["ks_porsche_cayman_gt4_clubsport", "ks_porsche_718_cayman_s"]),
    _c(80, "audi_r8_lms_gt2", "Audi", "R8 LMS GT2", 2021, "GT2", ["ks_audi_r8_lms_2016", "ks_audi_r8_plus"]),
    _c(82, "ktm_xbow_gt2", "KTM", "X-Bow GT2", 2021, "GT2", ["ktm_xbow_r"]),
    _c(83, "maserati_mc20_gt2", "Maserati", "MC20 GT2", 2023, "GT2", ["ks_mclaren_570s", *_GT3_MID]),
    _c(84, "mercedes_amg_gt2", "Mercedes-AMG", "GT2", 2023, "GT2", ["ks_mercedes_amg_gt3"]),
    _c(85, "porsche_991_gt2_rs_mr", "Porsche", "991 II GT2 RS CS Evo", 2023, "GT2", ["ks_porsche_911_gt3_rs", "ks_porsche_991_turbo_s"]),
    _c(86, "porsche_935", "Porsche", "935", 2019, "GT2", ["ks_porsche_935_78_moby_dick", "ks_porsche_911_gt3_rs"]),
]

CAR_BY_KEY = {c.key: c for c in CARS}
CAR_BY_NUMBER = {c.number: c for c in CARS}


@dataclass(frozen=True)
class TrackInfo:
    key: str  # the track's folder name
    name: str
    year: int  # the year it came to the game
    length: float  # official length, metres
    country: str


TRACKS: list[TrackInfo] = [
    TrackInfo("barcelona", "Circuit de Barcelona-Catalunya", 2018, 4655.0, "Spain"),
    TrackInfo("brands_hatch", "Brands Hatch", 2018, 3908.0, "United Kingdom"),
    TrackInfo("hungaroring", "Hungaroring", 2018, 4381.0, "Hungary"),
    TrackInfo("misano", "Misano World Circuit", 2018, 4226.0, "Italy"),
    TrackInfo("monza", "Monza", 2018, 5793.0, "Italy"),
    TrackInfo("nurburgring", "Nürburgring GP", 2018, 5137.0, "Germany"),
    TrackInfo("paul_ricard", "Circuit Paul Ricard", 2018, 5770.0, "France"),
    TrackInfo("silverstone", "Silverstone", 2018, 5891.0, "United Kingdom"),
    TrackInfo("spa", "Circuit de Spa-Francorchamps", 2018, 7004.0, "Belgium"),
    TrackInfo("zandvoort", "Circuit Zandvoort", 2018, 4252.0, "Netherlands"),
    TrackInfo("zolder", "Circuit Zolder", 2018, 4011.0, "Belgium"),
    TrackInfo("kyalami", "Kyalami", 2019, 4522.0, "South Africa"),
    TrackInfo("suzuka", "Suzuka Circuit", 2019, 5807.0, "Japan"),
    TrackInfo("laguna_seca", "Laguna Seca", 2019, 3602.0, "United States"),
    TrackInfo("mount_panorama", "Mount Panorama", 2019, 6213.0, "Australia"),
    TrackInfo("imola", "Imola", 2020, 4959.0, "Italy"),
    TrackInfo("donington", "Donington Park", 2021, 4020.0, "United Kingdom"),
    TrackInfo("oulton_park", "Oulton Park", 2021, 4307.0, "United Kingdom"),
    TrackInfo("snetterton", "Snetterton", 2021, 4779.0, "United Kingdom"),
    TrackInfo("cota", "Circuit of the Americas", 2022, 5513.0, "United States"),
    TrackInfo("indianapolis", "Indianapolis Motor Speedway", 2022, 4167.0, "United States"),
    TrackInfo("watkins_glen", "Watkins Glen", 2022, 5552.0, "United States"),
    TrackInfo("valencia", "Circuit Ricardo Tormo", 2023, 4005.0, "Spain"),
    TrackInfo("red_bull_ring", "Red Bull Ring", 2024, 4318.0, "Austria"),
    TrackInfo("nurburgring_24h", "Nürburgring 24h", 2024, 25300.0, "Germany"),
]

TRACK_BY_KEY = {t.key: t for t in TRACKS}


def track_key(name: str | None) -> str:
    """A track as the game names it anywhere ("Spa", "Paul_Ricard", "spa") -> its folder key."""
    return (name or "").strip().lower().replace(" ", "_")
