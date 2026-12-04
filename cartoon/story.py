"""
Сценарий: «Что если пердеть жене в лицо каждую ночь».

Ролик идёт по «битам». Бит — либо реплика (say: длительность = длина озвучки),
либо действие (act: фиксированная длительность). Ключевые слова бита меняют состояние
сцены (позы, выражения лиц, камеру, шкалу любви); всё числовое плавно перетекает.
fx — события, которые стартуют в начале бита (+ at секунд).

Роли: N — рассказчик, W — жена, H — муж.
Теги в квадратных скобках — подсказки интонации для ElevenLabs v3, в субтитры не попадают.

Состояние сцены:
  w      — выражение жены (sleep, sleep_smell, shock, scream, angry, smug, cough, sniff,
           curious, wait, idea, fakesleep, secret_sniff, taste, bliss, feed, beg, ecstasy, love)
  h      — выражение мужа (sleep, awake, sneak, innocent, dizzy, strain, shocked, scared,
           stuffed, exhausted)
  h_aim  — 0: муж лежит, 1: развернулся пятой точкой к лицу жены
  belly  — живот мужа (-0.6 сдулся … 1 объелся фасоли)
  cx, cy, zoom — камера;  meter — шкала «ненависть → любовь» (0..1)
  pin, wall, beans, lamp — прищепка, стена из подушек, миска фасоли, ночник
  clock  — время на будильнике
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Beat:
    role: str | None = None
    text: str = ""
    dur: float = 0.0
    set: dict = field(default_factory=dict)
    fx: list = field(default_factory=list)
    pause: float = 0.35
    cut: bool = False
    at: float = 0.0


def F(name: str, at: float = 0.0, **kw) -> dict:
    return dict(name=name, at=at, **kw)


def cam(c):
    return dict(cx=c[0], cy=c[1], zoom=c[2])


def say(role, text, pause=0.35, fx=(), **st):
    return Beat(role=role, text=text, set=st, fx=list(fx), pause=pause)


def act(dur, fx=(), cut=False, at=0.0, **st):
    return Beat(dur=dur, set=st, fx=list(fx), cut=cut, at=at)


# Планы камеры: (центр x, центр y, зум)
TOP = (360, 600, 1.12)     # общий план кровати
TWO = (370, 440, 1.55)     # оба лица
WFACE = (250, 385, 2.15)   # крупно жена
AIM = (330, 370, 1.85)     # лицо жены и «орудие»
CLOCK = (190, 360, 1.85)   # жена и будильник

NIGHT = dict(h_aim=0, pin=0, wall=0, beans=0, lamp=0, belly=0)


def night(n: str, meter: float, clock: str, c=TOP, **st):
    base = dict(NIGHT)
    base.update(st)
    return act(2.1, cut=True, fx=[F("card", text=f"НОЧЬ {n}")], meter=meter, clock=clock, **cam(c), **base)


def aim(sfx=True, **st):
    return act(1.0, fx=[F("sfx", sound="whoosh")] if sfx else [], h_aim=1, **st)


BEATS = [
    # ------------------------------------------------------------------ интро
    act(0.9, cut=True, fx=[F("title", dur=4.6)], h="sleep", w="sleep", meter=0.0, clock="23:47",
        **cam(TOP), **NIGHT),
    say("N", "Что, если каждую ночь пердеть жене прямо в лицо?", **cam(TWO)),
    act(0.6),

    # ------------------------------------------------------------------ ночь 1
    night("1", 0.03, "02:14", h="sleep", w="sleep"),
    say("N", "Ночь первая. Жена сладко спит."),
    say("N", "А муж... не спит.", h="awake", **cam(TWO)),
    act(1.3, h="sneak", fx=[F("sfx", sound="sneak")]),
    say("H", "[whispers mischievously] Тихо-тихо...", h="sneak"),
    aim(**cam(AIM)),
    act(0.7, fx=[F("sfx", sound="tick")]),
    act(1.8, fx=[F("fart", kind="classic", text="ПРРРТ!")]),
    act(1.5, w="sleep_smell", fx=[F("sfx", sound="sniff", at=0.3)]),
    act(0.6, w="shock", fx=[F("sfx", sound="pop"), F("shake", amount=6, dur=0.4)]),
    say("W", "[screaming] А-а-а-а! Ты что творишь, ненормальный?!", w="scream", h_aim=0, h="innocent",
        fx=[F("shake", amount=9, dur=1.6)], **cam(TWO)),
    say("H", "[innocently] Это не я. Это кровать скрипнула."),
    say("W", "[furiously] Кровать?! Кровать так не воняет!", w="angry"),
    act(0.8),

    # ------------------------------------------------------------------ ночь 2
    night("2", 0.07, "01:32", c=TWO, h="sleep", w="smug", pin=1),
    say("N", "Ночь вторая. Жена подготовилась.", **cam(WFACE)),
    say("W", "[smugly, sleepy] Хе-хе. Сегодня у тебя ничего не выйдет."),
    act(1.0, h="sneak", **cam(TWO)),
    aim(**cam(AIM)),
    act(2.0, fx=[F("fart", kind="big", text="БУ-БУХ!"), F("pin_fly", at=0.4), F("sfx", sound="boing", at=0.4),
                 F("shake", amount=10, dur=1.2)]),
    act(0.7, w="shock"),
    say("W", "[shouting angrily] Да чтоб тебя! Прищепку сорвало!", w="angry", h_aim=0, h="innocent", **cam(TWO)),
    act(0.45, fx=[F("pillow_hit")]),
    act(1.6, h="dizzy", meter=0.1),

    # ------------------------------------------------------------------ ночь 3
    night("3", 0.13, "03:05", h="sleep", w="sleep", wall=1),
    say("N", "Ночь третья. Между ними — стена из подушек."),
    say("N", "Но газ стен не признаёт.", h="strain", **cam(TWO)),
    act(3.4, fx=[F("fart", kind="slow", text="пффффф...", origin="hip")]),
    act(0.9, w="sleep_smell"),
    say("W", "[coughing] Кхе-кхе! Фу-у... Погоди-ка.", w="cough", h="sleep", **cam(WFACE)),
    act(1.4, w="sniff", fx=[F("sfx", sound="sniff"), F("inhale", dur=1.2)]),
    say("W", "[curious, thoughtful] Гречка... с котлетой?", w="curious", meter=0.24),
    say("H", "[shocked] А ты как узнала?!", h="shocked", **cam(TWO)),
    say("N", "Впервые она не закричала.", fx=[F("sfx", sound="sting", at=0.2)]),

    # ------------------------------------------------------------------ ночь 5
    night("5", 0.3, "00:58", h="sleep", w="wait"),
    say("N", "Ночь пятая. Муж так устал, что просто уснул."),
    act(2.0, fx=[F("clock_run", frm="00:58", to="02:43", dur=1.9), F("sfx", sound="ticks")], **cam(CLOCK)),
    say("W", "[whispering impatiently] Ну... и где?", w="wait", **cam(WFACE)),
    act(1.0, w="idea", fx=[F("bulb"), F("sfx", sound="ding")]),
    say("W", "[loud fake snoring] Хр-р-р... Я сплю... Очень крепко сплю...", w="fakesleep", **cam(TWO)),
    act(1.3, h="awake"),
    act(0.9, h="sneak"),
    aim(**cam(AIM)),
    act(1.4, fx=[F("fart", kind="squeak", text="пук")]),
    act(2.5, w="secret_sniff", meter=0.45, fx=[F("inhale", dur=2.1), F("sfx", sound="inhale_long")]),
    say("N", "Она притворяется. Специально. Чтобы нюхать.", **cam(WFACE)),

    # ------------------------------------------------------------------ ночь 7
    night("7", 0.5, "02:22", h="sleep", w="sleep"),
    say("N", "Ночь седьмая. Она больше не кричит."),
    act(0.8, h="sneak", **cam(TWO)),
    aim(**cam(AIM)),
    act(2.6, fx=[F("fart", kind="long", text="ТРРР-У-У-У!")]),
    act(2.4, w="taste", fx=[F("inhale", dur=2.2), F("sfx", sound="inhale_long")], **cam(WFACE)),
    say("N", "Она дегустирует."),
    say("W", "[dreamy, like a wine connoisseur] М-м-м... Капуста. Горошек. И лёгкое послевкусие пива."),
    say("W", "[delighted] Браво!", w="bliss", meter=0.68, fx=[F("hearts", n=6), F("sfx", sound="sparkle")]),
    say("H", "[nervously] Дорогая... ты меня пугаешь.", h_aim=0, h="scared", **cam(TWO)),

    # ------------------------------------------------------------------ ночь 14
    night("14", 0.72, "23:30", c=TWO, h="stuffed", w="feed", belly=1, beans=1, lamp=1),
    say("N", "Ночь четырнадцатая."),
    say("W", "[sweetly] Кушай фасолечку, любимый. Ночь длинная."),
    say("H", "[mumbling, stuffed] Это уже третья тарелка...", fx=[F("sfx", sound="gulp", at=0.1)]),
    say("W", "[sweetly but firmly] Открывай ротик. Летит самолётик!", meter=0.84),

    # ------------------------------------------------------------------ ночь 30
    night("30", 0.86, "04:00", c=TWO, h="exhausted", w="beg", belly=-0.6),
    say("N", "Ночь тридцатая."),
    say("W", "[pleading desperately] Ну пожалуйста! Ну ещё разочек! Ради нашей любви!"),
    say("H", "[exhausted sigh] Ладно... Последний раз."),
    aim(**cam(AIM)),
    act(3.4, fx=[F("fart", kind="epic", text="БА-БА-БАХ!", heart=True), F("shake", amount=14, dur=2.2)],
        **cam(TWO)),
    act(2.6, w="ecstasy", meter=1.0, fx=[F("hearts", n=26), F("sfx", sound="love")], **cam(WFACE)),
    say("W", "[blissfully, in love] Я тебя... обожаю.", w="ecstasy"),
    say("N", "Вот так, потихоньку, ненависть превращается в любовь.", w="love", h_aim=0, h="exhausted",
        **cam(TOP)),
    say("N", "А вы бы так смогли? Пишите в комментариях.", fx=[F("end")]),
    act(1.6),
]
