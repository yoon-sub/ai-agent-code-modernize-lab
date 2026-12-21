"""회원가 규칙(docs/rules-2.md P1 · P2)을 한 곳에 둔다.

할인율은 운영 설정 MEMBER_DISCOUNT_RATES에서만 읽는다(제약 1). 목록 · 상세 · 장바구니 · 주문 · 헤더 배너는
모두 이 모듈을 거쳐 금액과 할인율을 얻으므로, 설정 한 줄만 바꾸면 모든 화면이 함께 따라간다.
"""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다: 정가 × (100 − 할인율) ÷ 100, 10원 미만 버림.

    할인이 없는 등급(할인율 0)은 정가를 그대로 쓴다(P1) — 끝자리를 버리지 않는다.
    """
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
