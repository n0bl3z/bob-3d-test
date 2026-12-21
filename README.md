# Bob 3D Benchmark: Opus 5.6 vs Sonnet 5.6 vs Gemini 4 Neon

Слепой тест 3D-моделирования в **[Bob v1.0.3](https://github.com/Bndrwe/bob)**: все три модели получили абсолютно одинаковое задание смоделировать и отрендерить стимпанк-револьвер по [4-ракурсному референсу](ref/steampunk_revolver_ref.jpg) в изолированных окружениях (без упоминания теста и других моделей).

👉 **[Открыть интерактивный сайт сравнения (шторка До/После, зум, API-перерасчёт, чеклист)](https://n0bl3z.github.io/bob-3d-test/)**

---

## Итоги

| Место | Модель | Точность (из 14) | Время | Перерасчёт по API | Цена за балл | Геометрия Bob |
|---|---|---:|---:|---:|---:|---|
| 🥇 **1** | **Claude Opus 5.6 (high)** | **14.0 / 14 (100%)** | 26м 13с | `$3.42` | `$0.244` | 81/81 watertight · 127.9k граней + процедурные `.hdr` |
| 🥈 **2** | **Claude Sonnet 5.6 (high)** | **12.5 / 14 (89%)** | 22м 55с | **`$1.45`** | **`$0.116`** | 221/221 watertight · 4 рендера `spp=160` |
| 🥉 **3** | **Gemini 4 Neon (high)** | **9.5 / 14 (68%)** | **13м 04с** | `$2.56` | `$0.269` | 34/34 watertight · 3 рендера `spp=96` |

## Рендеры 3/4

| Референс | Opus 5.6 (high) | Sonnet 5.6 (high) | Gemini 4 Neon (high) |
|---|---|---|---|
| ![Референс](ref/steampunk_revolver_ref.jpg) | ![Opus 5.6](opus-5-6-high/render_34.png) | ![Sonnet 5.6](sonnet-5-6-high/render_34.png) | ![Gemini 4 Neon](gemini-4-neon-high/render_34.png) |

## Профиль

| Opus 5.6 (high) | Sonnet 5.6 (high) | Gemini 4 Neon (high) |
|---|---|---|
| ![Opus side](opus-5-6-high/render_side.png) | ![Sonnet side](sonnet-5-6-high/render_side.png) | ![Gemini side](gemini-4-neon-high/render_side.png) |

## Структура репозитория

- `opus-5-6-high/` — `.pipe`, `.glb`, 4 рендера `1280×720` и генератор процедурных `.hdr`-текстур от **Claude Opus 5.6 (high)**
- `sonnet-5-6-high/` — `.pipe`, `.glb`, 4 рендера `1280×720` (`spp=160`) и скрипты проверки от **Claude Sonnet 5.6 (high)**
- `gemini-4-neon-high/` — `.pipe`, `.glb` и 3 рендера `1280×720` от **Gemini 4 Neon (high)**
- `docs/` (`compare/`) — статический сайт сравнения для GitHub Pages
- `ref/` — исходный 4-ракурсный референс
