"""
Сценарий: «Что если пердеть жене в лицо каждую ночь» (вид сбоку, две отдельные кровати).

Ролик идёт по «битам». Бит — либо реплика (say: длительность = длина озвучки),
либо действие (act: фиксированная длительность). Ключи бита меняют состояние сцены.
fx — события, которые стартуют в начале бита (+ at секунд).

Роли: N — рассказчик, W — жена, H — муж. У каждой реплики есть id: озвучка лежит
в voice/cartoon/<id>.mp3 (сгенерирована ElevenLabs). Теги в [скобках] — интонация, в субтитры не идут.

Дискретные ключи (меняются сразу, позы перетекают плавно):
  set  — декорация: bed | kitchen
  hp   — поза мужа (rig.husband_pose), wp — поза жены (rig.wife_pose)
  h, w — выражения лиц (rig.HUSB, rig.WIFE)
  cam  — план камеры (art.CAMS); «имя~1.2» — плавный наезд за 1.2 с, иначе склейка
  clock — время на будильнике
Числовые (плавные): belly, meter (шкала «ненависть → любовь»), pin (прищепка), drool (слюна),
wet (мокрое пятно на подушке), lamp.
snap=True — позы в этом бите меняются без перехода (монтажная склейка).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from rig import WALK_DUR


@dataclass
class Beat:
    role: str | None = None
    text: str = ""
    id: str = ""
    dur: float = 0.0
    set: dict = field(default_factory=dict)
    fx: list = field(default_factory=list)
    pause: float = 0.15
    cut: bool = False
    snap: bool = False
    at: float = 0.0


def F(name: str, at: float = 0.0, **kw) -> dict:
    return dict(name=name, at=at, **kw)


def say(lid, role, text, pause=0.15, fx=(), snap=False, **st):
    return Beat(role=role, text=text, id=lid, set=st, fx=list(fx), pause=pause, snap=snap)


def act(dur, fx=(), cut=False, snap=False, at=0.0, **st):
    return Beat(dur=dur, set=st, fx=list(fx), cut=cut, snap=snap, at=at)


def night(n: str, meter: float, clock: str, dur=1.5, **st):
    base = dict(set="bed", pin=0, drool=0, wet=0, belly=0, lamp=0)
    base.update(st)
    return act(dur, cut=True, snap=True, fx=[F("card", text=f"НОЧЬ {n}")], meter=meter, clock=clock, **base)


def fart(kind, text, **kw):
    return F("fart", kind=kind, text=text, **kw)


SNEAK = F("sfx", sound="sneak", gain=0.5)

BEATS = [
    # ------------------------------------------------------------------ интро
    act(0.7, cut=True, snap=True, fx=[F("title", dur=4.3)], set="bed", cam="wide", hp="bed_sleep", wp="lie",
        h="sleep", w="sleep", meter=0.0, clock="23:47", pin=0, drool=0, wet=0, belly=0),
    say("n01", "N", "[mischievously] Что, если каждую ночь пердеть жене прямо в лицо?", cam="wide~3"),

    # ------------------------------------------------------------------ ночь 1
    night("1", 0.03, "02:14", cam="wbed", hp="bed_sleep", wp="lie", h="sleep", w="sleep"),
    say("n02", "N", "Ночь первая. Жена сладко спит."),
    act(0.7, cam="hface", hp="bed_awake", h="awake"),
    act(0.6, h="sneak", fx=[F("sfx", sound="tick")]),
    act(0.75, cam="hbed", hp="bed_sit", fx=[F("sfx", sound="creak", at=0.1)]),
    act(0.9, cam="feet", hp="sneak_walk", fx=[SNEAK]),
    say("h01", "H", "[whispers] [mischievously] Тихо-тихо... на цыпочках...", cam="follow", pause=0.1),
    act(max(0.2, WALK_DUR - 3.8), cam="follow"),
    act(0.7, cam="two", hp="sneak_stand"),
    act(0.5, hp="turn", fx=[F("sfx", sound="whoosh", gain=0.4)]),
    act(0.75, cam="aim", hp="fours", h="strain", fx=[F("sfx", sound="creak", at=0.35)]),
    act(0.35, hp="fours_aim", fx=[F("sfx", sound="tick")]),
    act(1.4, fx=[fart("classic", "ПРРРТ!")]),
    act(1.1, cam="wface", w="sleep_smell", fx=[F("sfx", sound="sniff", at=0.3)]),
    act(0.5, w="shock", wp="sit", fx=[F("sfx", sound="pop"), F("shake", amount=7, dur=0.4)]),
    say("w01", "W", "[shouting] [angry] А-а-а-а! Ты что творишь, ненормальный?!", cam="two", w="scream",
        wp="scream_sit", hp="sneak_stand", h="innocent", fx=[F("shake", amount=9, dur=1.6)]),
    say("h02", "H", "[nervous] Это не я! Это... кровать скрипнула.", cam="hface"),
    act(0.6, cam="wface", w="angry", wp="angry_sit"),

    # ------------------------------------------------------------------ ночь 2
    night("2", 0.07, "01:32", cam="wface", hp="bed_sleep", wp="lie", h="sleep", w="smug", pin=1),
    say("w02", "W", "[sleepy] [smug] Хе-хе. Сегодня у тебя ничего не выйдет."),
    act(1.0, cam="feet", hp="sneak_walk", h="sneak", snap=True, fx=[SNEAK]),
    act(0.5, cam="aim", hp="fours_aim", h="strain", snap=True, fx=[F("sfx", sound="creak")]),
    act(1.65, fx=[fart("big", "БУ-БУХ!"), F("pin_fly", at=0.35), F("sfx", sound="boing", at=0.35),
                 F("shake", amount=10, dur=1.2)]),
    act(0.4, cam="two", w="shock", wp="sit", h="scared"),
    say("w03", "W", "[furious] [shouting] Да чтоб тебя!", w="angry", wp="angry_sit"),
    act(0.6, wp="throw", fx=[F("pillow")]),
    act(1.3, hp="floor", h="dizzy", meter=0.1, fx=[F("sfx", sound="thud", at=0.3)]),

    # ------------------------------------------------------------------ ночь 3
    night("3", 0.13, "03:05", cam="wbed", hp="bed_sleep", wp="lie", h="sleep", w="sleep"),
    act(0.9, cam="feet", hp="sneak_walk", h="sneak", snap=True, fx=[SNEAK]),
    act(0.45, cam="aim", hp="fours_aim", h="strain", snap=True, fx=[F("sfx", sound="creak")]),
    act(2.9, fx=[fart("slow", "пффффф...")]),
    act(0.6, cam="wface", w="sleep_smell"),
    say("w04", "W", "[coughs] Кхе-кхе! Фу-у-у... [pause] [curious] Погоди-ка...", w="cough", wp="prop"),
    act(1.1, w="sniff", wp="sniff", fx=[F("sfx", sound="sniff"), F("inhale", dur=1.2)]),
    say("w05", "W", "[curious] [slowly] Гречка... с котлетой?", w="curious", meter=0.24),
    act(2.1, w="smack", wp="prop", drool=1, wet=0.5,
        fx=[F("smack", dur=2.0), F("sfx", sound="plip", at=1.4, gain=0.5)]),
    say("h03", "H", "[surprised] А ты как узнала?!", cam="hface", h="shocked", pause=0.05),
    act(1.6, cam="two", fx=[F("sfx", sound="sting", at=0.1)]),

    # ------------------------------------------------------------------ ночь 5
    night("5", 0.3, "00:58", cam="hbed", hp="bed_sleep", wp="lie", h="sleep", w="wait"),
    act(1.2),
    act(1.4, cam="clock", fx=[F("clock_run", frm="00:58", to="02:43", dur=1.3), F("sfx", sound="ticks")]),
    say("w06", "W", "[whispers] [impatient] Ну... и где?", cam="wface"),
    act(0.8, w="idea", fx=[F("bulb"), F("sfx", sound="ding")]),
    say("w07", "W", "[snorts] Хр-р-р... [sleepily] Я сплю... очень крепко сплю...", cam="wide", w="fakesleep"),
    act(0.6, cam="hface", hp="bed_awake", h="awake"),
    act(0.7, cam="hbed", hp="bed_sit", h="sneak", fx=[F("sfx", sound="creak")]),
    act(1.0, cam="feet", hp="sneak_walk", fx=[SNEAK]),
    act(0.45, cam="aim", hp="fours_aim", h="strain", snap=True, fx=[F("sfx", sound="creak")]),
    act(1.0, fx=[fart("squeak", "пук")]),
    act(1.8, cam="wface", w="secret_sniff", fx=[F("inhale", dur=1.7), F("sfx", sound="inhale_long")]),
    act(2.3, w="secret_smack", drool=1, wet=0.8, meter=0.45,
        fx=[F("smack", dur=2.1), F("sfx", sound="plip", at=1.1, gain=0.5), F("sfx", sound="plip", at=1.9, gain=0.4)]),
    say("n05", "N", "[dramatically] Она притворяется. Специально. Чтобы нюхать.", cam="two~4"),

    # ------------------------------------------------------------------ ночь 7
    night("7", 0.5, "02:22", cam="aim", hp="fours_aim", wp="lie", h="sneak", w="sleep"),
    act(2.5, h="strain", fx=[fart("long", "ТРРР-У-У-У!")]),
    act(1.6, cam="wface", w="taste", wp="prop", fx=[F("inhale", dur=1.5), F("sfx", sound="inhale_long")]),
    say("n06", "N", "Ночь седьмая. Она больше не кричит. Она... дегустирует.", cam="wface~3"),
    say("w08", "W", "[dreamy] [softly] М-м-м... Капуста. Горошек. И лёгкое послевкусие пива. [excited] Браво!",
        w="taste"),
    act(1.0, w="bliss", meter=0.68, fx=[F("hearts", n=7), F("sfx", sound="sparkle")]),
    say("h04", "H", "[nervous] Дорогая... ты меня пугаешь.", cam="hface", h="scared"),

    # ------------------------------------------------------------------ ночь 14
    night("14", 0.72, "23:30", set="kitchen", cam="kwide", hp="chair", wp="k_stand", h="stuffed", w="feed",
          belly=1, lamp=1),
    say("w09", "W", "[warmly] Кушай фасолечку, любимый. Ночь длинная."),
    say("h05", "H", "[tired] Это уже третья тарелка...", cam="khface", fx=[F("sfx", sound="gulp", at=0.1)]),
    say("w10", "W", "[playful] Открывай ротик! Летит самолётик!", cam="kwide", wp="k_plane", meter=0.84),
    act(0.5, wp="k_stand", fx=[F("sfx", sound="gulp")]),

    # ------------------------------------------------------------------ ночь 30
    night("30", 0.86, "04:00", cam="two", hp="stand_tired", wp="beg", h="exhausted", w="beg", belly=-0.6),
    say("w11", "W", "[pleading] Ну пожалуйста! Ну ещё разочек! Ради нашей любви!", cam="wface"),
    say("h06", "H", "[exhausted] [sighs] Ладно... Последний раз.", cam="hface"),
    act(0.5, cam="two", hp="turn"),
    act(0.7, cam="aim", hp="fours_aim", h="strain", wp="lie", w="secret_sniff",
        fx=[F("sfx", sound="creak", at=0.3)]),
    act(3.1, cam="wide", fx=[fart("epic", "БА-БА-БАХ!", heart=True), F("shake", amount=14, dur=2.2)]),
    act(2.0, cam="wface", w="ecstasy", wp="ecstasy", meter=1.0, drool=0.6,
        fx=[F("hearts", n=24), F("sfx", sound="love")]),
    say("w12", "W", "[breathless] [warmly] Я тебя... обожаю."),
    say("n07", "N", "[warmly] Вот так, потихоньку, ненависть превращается в любовь.", cam="two~5", w="love",
        wp="love", hp="floor", h="exhausted", drool=0),
    act(2.4, fx=[F("end")]),
]
