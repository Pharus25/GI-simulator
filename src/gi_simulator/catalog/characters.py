"""Character identity/data catalog, independent of combat implementations."""
from dataclasses import dataclass
from types import MappingProxyType
import json
import re

from gi_simulator.data.paths import genshindb_directory


@dataclass(frozen=True)
class CharacterIdentity:
    key: str
    character_id: int

    def __post_init__(self):
        if not isinstance(self.key, str) or not re.fullmatch(r'[a-z][a-z0-9_]*', self.key):
            raise ValueError('Character keys must be canonical lower-case English keys')
        if type(self.character_id) is not int or self.character_id <= 0:
            raise ValueError('Character IDs must be positive integers')


# Bootstrap identities keep handwritten modules importable before assets are downloaded.
# Each built-in identity is declared here once; this does not register any mechanics.
ESCOFFIER = CharacterIdentity('escoffier', 10000112)
SKIRK = CharacterIdentity('skirk', 10000114)
FURINA = CharacterIdentity('furina', 10000089)
VODYANITSA = CharacterIdentity('vodyanitsa', 10000140)
SHENHE = CharacterIdentity('shenhe', 10000063)
CITLALI = CharacterIdentity('citlali', 10000107)
YELAN = CharacterIdentity('yelan', 10000060)
XINGQIU = CharacterIdentity('xingqiu', 10000025)
KAEDEHARAKAZUHA = CharacterIdentity('kaedeharakazuha', 10000047)
ODETTE = CharacterIdentity('odette', 10000150)
SANDRONE = CharacterIdentity('sandrone', 10000133)
VESNA = CharacterIdentity('vesna', 10000143)
VARKA = CharacterIdentity('varka', 10000128)
SUCROSE = CharacterIdentity('sucrose', 10000043)
KAMISATOAYAKA = CharacterIdentity('kamisatoayaka', 10000002)
SANGONOMIYAKOKOMI = CharacterIdentity('sangonomiyakokomi', 10000054)
XIANGLING = CharacterIdentity('xiangling', 10000023)
BENNETT = CharacterIdentity('bennett', 10000032)
INEFFA = CharacterIdentity('ineffa', 10000116)
FLINS = CharacterIdentity('flins', 10000120)
AINO = CharacterIdentity('aino', 10000121)
LAUMA = CharacterIdentity('lauma', 10000119)
COLUMBINA = CharacterIdentity('columbina', 10000125)
RAIDENSHOGUN = CharacterIdentity('raidenshogun', 10000052)
NAHIDA = CharacterIdentity('nahida', 10000073)
NILOU = CharacterIdentity('nilou', 10000070)
BAIZHU = CharacterIdentity('baizhu', 10000082)
KUKISHINOBU = CharacterIdentity('kukishinobu', 10000065)
GANYU = CharacterIdentity('ganyu', 10000037)
ZHONGLI = CharacterIdentity('zhongli', 10000030)
HUTAO = CharacterIdentity('hutao', 10000046)
XILONEN = CharacterIdentity('xilonen', 10000103)
NEUVILLETTE = CharacterIdentity('neuvillette', 10000087)
MAVUIKA = CharacterIdentity('mavuika', 10000106)
MUALANI = CharacterIdentity('mualani', 10000102)
CHEVREUSE = CharacterIdentity('chevreuse', 10000090)
FISCHL = CharacterIdentity('fischl', 10000031)
ALHAITHAM = CharacterIdentity('alhaitham', 10000078)
ARLECCHINO = CharacterIdentity('arlecchino', 10000096)
TARTAGLIA = CharacterIdentity('tartaglia', 10000033)
WRIOTHESLEY = CharacterIdentity('wriothesley', 10000086)
CLORINDE = CharacterIdentity('clorinde', 10000098)
YAEMIKO = CharacterIdentity('yaemiko', 10000058)
CHASCA = CharacterIdentity('chasca', 10000104)
ORORON = CharacterIdentity('ororon', 10000105)
NAVIA = CharacterIdentity('navia', 10000091)
KINICH = CharacterIdentity('kinich', 10000101)
EMILIE = CharacterIdentity('emilie', 10000099)
NICOLE = CharacterIdentity('nicole', 10000131)
DAHLIA = CharacterIdentity('dahlia', 10000115)
LANYAN = CharacterIdentity('lanyan', 10000108)
ZIBAI = CharacterIdentity('zibai', 10000126)
ILLUGA = CharacterIdentity('illuga', 10000127)
JAHODA = CharacterIdentity('jahoda', 10000124)
ALYOSHA = CharacterIdentity('alyosha', 10000148)
PRUNE = CharacterIdentity('prune', 10000132)
JEAN = CharacterIdentity('jean', 10000003)
DILUC = CharacterIdentity('diluc', 10000016)
KEQING = CharacterIdentity('keqing', 10000042)
KLEE = CharacterIdentity('klee', 10000029)
MONA = CharacterIdentity('mona', 10000041)
QIQI = CharacterIdentity('qiqi', 10000035)
VENTI = CharacterIdentity('venti', 10000022)
ALBEDO = CharacterIdentity('albedo', 10000038)
XIAO = CharacterIdentity('xiao', 10000026)
EULA = CharacterIdentity('eula', 10000051)
YOIMIYA = CharacterIdentity('yoimiya', 10000049)
ALOY = CharacterIdentity('aloy', 10000062)
ARATAKIITTO = CharacterIdentity('aratakiitto', 10000057)
KAMISATOAYATO = CharacterIdentity('kamisatoayato', 10000066)
YUMEMIZUKIMIZUKI = CharacterIdentity('yumemizukimizuki', 10000109)
TIGHNARI = CharacterIdentity('tighnari', 10000069)
CYNO = CharacterIdentity('cyno', 10000071)
WANDERER = CharacterIdentity('wanderer', 10000075)
DEHYA = CharacterIdentity('dehya', 10000079)
LYNEY = CharacterIdentity('lyney', 10000084)
XIANYUN = CharacterIdentity('xianyun', 10000093)
CHIORI = CharacterIdentity('chiori', 10000094)
VARESA = CharacterIdentity('varesa', 10000111)
SIGEWINNE = CharacterIdentity('sigewinne', 10000095)
DURIN = CharacterIdentity('durin', 10000123)
BARBARA = CharacterIdentity('barbara', 10000014)
AMBER = CharacterIdentity('amber', 10000021)
KAEYA = CharacterIdentity('kaeya', 10000015)
LISA = CharacterIdentity('lisa', 10000006)
NOELLE = CharacterIdentity('noelle', 10000034)
RAZOR = CharacterIdentity('razor', 10000020)
MIKA = CharacterIdentity('mika', 10000080)
ROSARIA = CharacterIdentity('rosaria', 10000045)
DIONA = CharacterIdentity('diona', 10000039)
BEIDOU = CharacterIdentity('beidou', 10000024)
CHONGYUN = CharacterIdentity('chongyun', 10000036)
LINNEA = CharacterIdentity('linnea', 10000130)
KACHINA = CharacterIdentity('kachina', 10000100)
VALERIY = CharacterIdentity('valeriy', 10000137)
MITYA = CharacterIdentity('mitya', 10000136)
LOHEN = CharacterIdentity('lohen', 10000129)
NEFER = CharacterIdentity('nefer', 10000122)
YUNJIN = CharacterIdentity('yunjin', 10000064)
XINYAN = CharacterIdentity('xinyan', 10000044)
GAMING = CharacterIdentity('gaming', 10000092)
YANFEI = CharacterIdentity('yanfei', 10000048)
NINGGUANG = CharacterIdentity('ningguang', 10000027)
YAOYAO = CharacterIdentity('yaoyao', 10000077)
THOMA = CharacterIdentity('thoma', 10000050)
KUJOUSARA = CharacterIdentity('kujousara', 10000056)
SAYU = CharacterIdentity('sayu', 10000053)
GOROU = CharacterIdentity('gorou', 10000055)
KIRARA = CharacterIdentity('kirara', 10000061)
SHIKANOINHEIZOU = CharacterIdentity('shikanoinheizou', 10000059)
IFA = CharacterIdentity('ifa', 10000113)
IANSAN = CharacterIdentity('iansan', 10000110)
FREMINET = CharacterIdentity('freminet', 10000085)
LYNETTE = CharacterIdentity('lynette', 10000083)
CHARLOTTE = CharacterIdentity('charlotte', 10000088)
COLLEI = CharacterIdentity('collei', 10000067)
DORI = CharacterIdentity('dori', 10000068)
CANDACE = CharacterIdentity('candace', 10000072)
KAVEH = CharacterIdentity('kaveh', 10000081)
SETHOS = CharacterIdentity('sethos', 10000097)
LAYLA = CharacterIdentity('layla', 10000074)
FARUZAN = CharacterIdentity('faruzan', 10000076)
# 旅行者每种元素形态一个身份，ID 取上游天赋 / 命座记录的 ID（见 catalog/travelers.py）。
TRAVELERPYRO = CharacterIdentity('travelerpyro', 702)
TRAVELERHYDRO = CharacterIdentity('travelerhydro', 703)
TRAVELERANEMO = CharacterIdentity('traveleranemo', 704)
TRAVELERCRYO = CharacterIdentity('travelercryo', 705)
TRAVELERGEO = CharacterIdentity('travelergeo', 706)
TRAVELERELECTRO = CharacterIdentity('travelerelectro', 707)
TRAVELERDENDRO = CharacterIdentity('travelerdendro', 708)
BUILTIN_CHARACTERS = MappingProxyType({c.key: c for c in (ESCOFFIER, SKIRK, FURINA, VODYANITSA, SHENHE, CITLALI, YELAN, XINGQIU, KAEDEHARAKAZUHA, ODETTE, SANDRONE, VESNA, VARKA, SUCROSE, KAMISATOAYAKA, SANGONOMIYAKOKOMI, XIANGLING, BENNETT, INEFFA, FLINS, AINO, LAUMA, COLUMBINA, RAIDENSHOGUN, NAHIDA, NILOU, BAIZHU, KUKISHINOBU, GANYU, ZHONGLI, HUTAO, XILONEN, NEUVILLETTE, MAVUIKA, MUALANI, CHEVREUSE, FISCHL, ALHAITHAM, ARLECCHINO, TARTAGLIA, WRIOTHESLEY, CLORINDE, YAEMIKO, CHASCA, ORORON, NAVIA, KINICH, EMILIE, NICOLE, DAHLIA, LANYAN, ZIBAI, ILLUGA, JAHODA, ALYOSHA, PRUNE, JEAN, DILUC, KEQING, KLEE, MONA, QIQI, VENTI, ALBEDO, XIAO, EULA, YOIMIYA, ALOY, ARATAKIITTO, KAMISATOAYATO, YUMEMIZUKIMIZUKI, TIGHNARI, CYNO, WANDERER, DEHYA, LYNEY, XIANYUN, CHIORI, VARESA, SIGEWINNE, DURIN, BARBARA, AMBER, KAEYA, LISA, NOELLE, RAZOR, MIKA, ROSARIA, DIONA, BEIDOU, CHONGYUN, LINNEA, KACHINA, VALERIY, MITYA, LOHEN, NEFER, YUNJIN, XINYAN, GAMING, YANFEI, NINGGUANG, YAOYAO, THOMA, KUJOUSARA, SAYU, GOROU, KIRARA, SHIKANOINHEIZOU, IFA, IANSAN, FREMINET, LYNETTE, CHARLOTTE, COLLEI, DORI, CANDACE, KAVEH, SETHOS, LAYLA, FARUZAN, TRAVELERPYRO, TRAVELERHYDRO, TRAVELERANEMO, TRAVELERCRYO, TRAVELERGEO, TRAVELERELECTRO, TRAVELERDENDRO)})


def get_character_identity(key: str) -> CharacterIdentity:
    """Read an English-key identity without requiring a mechanism registration."""
    if not isinstance(key, str):
        raise ValueError('Expected an English character key')
    key = key.strip().casefold()
    if key in BUILTIN_CHARACTERS:
        return BUILTIN_CHARACTERS[key]
    if not re.fullmatch(r'[a-z][a-z0-9_]*', key):
        raise ValueError(f'Unknown character key: {key}')
    root = genshindb_directory()
    path = root / 'ChineseSimplified' / 'characters' / f'{key}.json'
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        if not root.is_dir():
            raise FileNotFoundError(
                f'Missing character assets {root}; run python scripts/update_game_data.py --skip-enka'
            ) from exc
        raise ValueError(f'Unknown character key: {key}') from exc
    identity = record.get('id') if isinstance(record, dict) else None
    if type(identity) is not int or identity <= 0:
        raise ValueError(f'Invalid character ID in {path}')
    return CharacterIdentity(key, identity)
