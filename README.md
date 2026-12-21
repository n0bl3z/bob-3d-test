# Bob 3D Benchmark: Opus 5.6 vs GPT-6.3 Astra vs Sonnet 5.6 vs Gemini 4 Neon

Слепой тест 3D-моделирования в **[Bob v1.0.3](https://github.com/Bndrwe/bob)**: все 4 модели получили абсолютно одинаковое задание смоделировать и отрендерить стимпанк-револьвер по [4-ракурсному референсу](ref/steampunk_revolver_ref.jpg) в чистых изолированных окружениях (без упоминания теста и других моделей).

👉 **[Открыть интерактивный сайт сравнения (шторка До/После, зум, API-перерасчёт, расход лимитов, чеклист)](https://n0bl3z.github.io/bob-3d-test/)**

*(Время выполнения намеренно исключено из рейтинга, так как первые 3 модели делили CPU при параллельном рендеринге, а GPT-6.3 Astra запускалась отдельно.)*

---

## Итоги

| Место | Модель | Точность (из 14) | Перерасчёт по API | Цена за балл | Лимит подписки (5ч / нед.) | Геометрия Bob |
|---|---|---:|---:|---:|---:|---|
| 🥇 **1** | **Claude Opus 5.6 (high)** | **14.0 / 14 (100%)** | `$3.42` | `$0.244` | **~5.6%** / ~0.7% *(Pro)* | 81/81 watertight · 127.9k граней + процедурные `.hdr` |
| 🥈 **2** | **GPT-6.3 Astra (high)** | **13.5 / 14 (96%)** | `$2.99` | `$0.222` | **+17.0%** / +2.0% *(Plus)* | 143/143 watertight · 2 `.hdr` · лучшая микродетализация |
| 🥉 **3** | **Claude Sonnet 5.6 (high)** | **12.5 / 14 (89%)** | **`$1.45`** | **`$0.116`** | **~2.4%** / ~0.3% *(Pro)* | 221/221 watertight · 4 рендера `spp=160` |
| **4** | **Gemini 4 Neon (high)** | **9.5 / 14 (68%)** | `$2.56` | `$0.269` | **~22–24%** / ~5% *(AGY)* | 34/34 watertight · 3 рендера `spp=96` |

## Рендеры 3/4

| Opus 5.6 (14/14) | GPT-6.3 Astra (13.5/14) | Sonnet 5.6 (12.5/14) | Gemini 4 Neon (9.5/14) |
|---|---|---|---|
| ![Opus 5.6](opus-5-6-high/render_34.png) | ![GPT-6.3 Astra](gpt-6-3-astra-high/render_34.png) | ![Sonnet 5.6](sonnet-5-6-high/render_34.png) | ![Gemini 4 Neon](gemini-4-neon-high/render_34.png) |

## Профиль

| Opus 5.6 | GPT-6.3 Astra | Sonnet 5.6 | Gemini 4 Neon |
|---|---|---|---|
| ![Opus side](opus-5-6-high/render_side.png) | ![Astra side](gpt-6-3-astra-high/render_side.png) | ![Sonnet side](sonnet-5-6-high/render_side.png) | ![Gemini side](gemini-4-neon-high/render_side.png) |

## Референс и крупный план Astra

| Референс (4 ракурса) | GPT-6.3 Astra — крупный план |
|---|---|
| ![Референс](ref/steampunk_revolver_ref.jpg) | ![Astra detail](gpt-6-3-astra-high/render_detail.png) |

## Структура репозитория

- `opus-5-6-high/` — `.pipe`, `.glb`, 4 рендера `1280×720` и генератор процедурных `.hdr`-текстур от **Claude Opus 5.6 (high)**
- `gpt-6-3-astra-high/` — `.pipe`, `.glb`, 3 рендера `1280×720` и `.hdr`-текстуры от **GPT-6.3 Astra (high)**
- `sonnet-5-6-high/` — `.pipe`, `.glb`, 4 рендера `1280×720` (`spp=160`) и скрипты проверки от **Claude Sonnet 5.6 (high)**
- `gemini-4-neon-high/` — `.pipe`, `.glb` и 3 рендера `1280×720` от **Gemini 4 Neon (high)**
- `docs/` (`compare/`) — статический сайт сравнения для GitHub Pages
- `ref/` — исходный 4-ракурсный референс
