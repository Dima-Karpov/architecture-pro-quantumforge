# Task3 — примеры retrieval

Прогон: `python scripts/build_index.py --smoke`  
Индекс: `index/faiss/` · модель: `all-MiniLM-L6-v2` · score = L2 distance (меньше — ближе)

## Q1: Что такое Аэромил и как его отпускать?

| # | score | source | chunk_id | title |
|---|-------|--------|----------|-------|
| 1 | 0.8793 | `knowledge_base/faq_recommendations.md` | `faq_recommendations_0000` | FAQ: рекомендации «с этим берут» |
| 2 | 1.0094 | `knowledge_base/drug_aeromil.md` | `drug_aeromil_0000` | Аэромил |
| 3 | 1.0289 | `knowledge_base/sop_inventarizaciya.md` | `sop_inventarizaciya_0000` | SOP: инвентаризация |

Сниппет #2: отпуск без рецепта, форма 500 мг; сопутствующие SKU в FAQ #1.

## Q2: Что обычно покупают вместе с Аэромил?

| # | score | source | chunk_id | title |
|---|-------|--------|----------|-------|
| 1 | 0.8314 | `knowledge_base/faq_recommendations.md` | `faq_recommendations_0000` | FAQ: рекомендации «с этим берут» |
| 2 | 1.0225 | `knowledge_base/drug_aeromil.md` | `drug_aeromil_0000` | Аэромил |
| 3 | 1.1019 | `knowledge_base/drug_respiron.md` | `drug_respiron_0000` | Респирон |
| 5 | 1.1260 | `knowledge_base/sop_cross_sell.md` | `sop_cross_sell_0000` | SOP: кросс-селл |

Сниппет #1: чаще Люменикс, Респирон, Иммунова; не стакать с Кальдекс без консультации.

### Замечание: слабый запрос «возврат Rx»

Запрос *«Как оформить возврат рецептурного препарата?»* в топ-5 тянул Rx-контекст (`product_offer`, `drug_sinoflex`, `sop_otpusk_rx`), а `sop_vozvrat.md` не всегда попадал в голову списка. **Почему:** MiniLM EN-biased; «возврат» в корпусе редкое, «рецепт» частое — embeddings уводят к соседней теме. Индекс при этом корректен (48 векторов, метаданные на месте). **В Task4:** порог score / «не знаю», rephrase, больший `TOP_K`, при просадке RU — multilingual checkpoint без смены FAISS-пайплайна. Для smoke выбрали более показательный cross-sell-запрос выше.

## Q3: Какие правила доставки и часы работы сети?

| # | score | source | chunk_id | title |
|---|-------|--------|----------|-------|
| 1 | 0.9925 | `knowledge_base/faq_hours.md` | `faq_hours_0000` | FAQ: часы работы и когда забрать заказ |

Сниппет #1: часы точек HelixNode (Аврора, НайтОул и др.), когда забрать заказ.
