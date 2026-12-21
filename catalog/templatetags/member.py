"""회원가 · 할인율을 화면에 보여 주는 템플릿 필터. 계산은 catalog/pricing.py 한 곳에서 한다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}   상품 목록의 회원가 칸
    {{ member_tier|discount_rate }}                     머리글 배너의 할인율(%)
"""

from django import template

from catalog import pricing

register = template.Library()


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 목록에 보일 회원가(원)."""
    return pricing.member_price(price, tier)


@register.filter
def discount_rate(tier):
    """회원 등급의 할인율(%) — 배너 문구에 쓴다."""
    return pricing.discount_rate(tier)
