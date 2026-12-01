# style/

Разбор стиля референсных роликов «How X Actually Works».

| Файл | Что это |
|---|---|
| `STYLE_GUIDE.md` | основной документ: структура, свет, контраст, тени, камера, склейки, эффекты, шрифты, звук, чек-лист |
| `style_profile.json` | те же параметры в машинном виде, для генератора |
| `analysis/frame_notes_en.md` | покадровые заметки по всем 5 роликам (номера кадров при 30 fps) |
| `analysis/stats.json` | цифры по каждому ролику: яркость, контраст, тени, клип, цвет, виньетка, длины планов |
| `analysis/camera.json` | движение камеры (окна по 0.5 с) |
| `analysis/cuts_*.json` | номера кадров склеек (30 fps) |
| `tools/` | скрипты, которыми всё посчитано |

## Как прогнать новые референсы

Сами ролики в git не кладутся. Нужны ffmpeg, Python 3, numpy и Pillow.

```bash
mkdir -p work/src && cp новый_ролик.mp4 work/src/name.mp4 && cd work
mkdir -p name && python3 ../style/tools/analyze.py src/name.mp4 name   # все кадры @30fps
python3 ../style/tools/cuts.py name                                   # склейки
python3 ../style/tools/stats.py name                                  # свет/контраст/тени/планы
python3 ../style/tools/cam.py name                                    # камера + профиль вспышек
ffmpeg -v error -i src/name.mp4 -map 0:a -ac 1 -ar 8000 -f s16le name/a.raw && python3 ../style/tools/aud.py name
# контакт-листы 60 кадров на лист:
ffmpeg -i src/name.mp4 -vf "fps=30,scale=100:178,drawtext=text='%{n}':fontsize=13:fontcolor=yellow,tile=12x5" name/s%03d.jpg
```
