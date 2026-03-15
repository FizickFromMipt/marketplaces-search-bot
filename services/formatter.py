from __future__ import annotations

from models.product import Product


def format_product_list(
    products: list[Product],
    errors: list[str] | None = None,
    title: str = "Результаты поиска",
    limit: int = 15,
) -> str:
    if not products:
        text = f"<b>{title}</b>\n\nТовары не найдены."
        if errors:
            text += "\n\n" + _format_errors(errors)
        return text

    lines = [f"<b>{title}</b>\n"]

    for i, p in enumerate(products[:limit], 1):
        discount = f" <s>{p.original_price:,.0f}₽</s> (-{p.discount_pct}%)" if p.discount_pct else ""
        rating = f"⭐ {p.rating:.1f}" if p.rating else "нет оценки"
        reviews = f"({p.review_count} отз.)" if p.review_count else ""

        lines.append(
            f"{i}. <b>{_truncate(p.title, 55)}</b>\n"
            f"   💰 <b>{p.price:,.0f} ₽</b>{discount}\n"
            f"   {rating} {reviews}\n"
            f"   📦 {p.marketplace.value} — <a href=\"{p.url}\">Купить</a>"
        )

    text = "\n\n".join(lines)

    if errors:
        text += "\n\n" + _format_errors(errors)

    return text


def _format_errors(errors: list[str]) -> str:
    lines = ["⚠️ <i>Не удалось получить данные:</i>"]
    for e in errors:
        lines.append(f"  • {e}")
    return "\n".join(lines)


def _truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"
