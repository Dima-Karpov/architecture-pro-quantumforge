# SOP: HelixReserve и самовывоз

Канал: HelixReserve с выдачей на точке (точка HelixNode).

Статусы заказа (учебные, по смыслу как order-api):
- created — создан;
- accepted — аптека приняла;
- assembled — собран, SealCode проверены;
- ready — готов к выдаче;
- purchased — выдан и оплачен;
- cancelled / rejected / expired — отмены.

Срок хранения брони: 48 часов с момента ready (учебное правило).
Рецептурные позиции: клиент предъявляет рецепт при выдаче.
