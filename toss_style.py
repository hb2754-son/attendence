# 근무 집계 화면의 토스 스타일(밝은 회색 바탕, 둥근 흰 카드, 파란 강조색).
# 이 화면에서만 불러오므로 다른 화면의 모양은 바뀌지 않는다.

BLUE = "#3182F6"
LIGHT_BLUE = "#C9E2FF"
TEXT = "#191F28"
GRAY = "#8B95A1"
BACKGROUND = "#F2F4F6"

CSS = f"""
<style>
.stApp, .stApp header {{ background: {BACKGROUND}; }}
.stApp h1, .stApp h3 {{ color: {TEXT}; letter-spacing: -0.02em; }}

[class*="st-key-card_"] {{
  background: #FFFFFF;
  border-radius: 20px;
  padding: 1.5rem;
  box-shadow: 0 2px 12px rgba(0, 23, 51, 0.05);
}}

.st-key-home_button button, .st-key-logout_button button,
[class*="st-key-prev_"] button, [class*="st-key-next_"] button {{
  background: {BACKGROUND};
  color: #4E5968;
  border: none;
  border-radius: 12px;
  font-weight: 600;
}}
.st-key-home_button button, .st-key-logout_button button {{ background: #FFFFFF; }}
.stApp button:disabled {{ opacity: 0.4; }}
#month-label, #line-label {{
  background: {BACKGROUND};
  border: none !important;
  border-radius: 12px !important;
  color: {TEXT};
  font-weight: 700;
}}

.st-key-chart_kind button {{
  background: {BACKGROUND};
  color: #4E5968;
  border: none;
  border-radius: 999px !important;
  margin-right: 0.4rem;
  padding: 0.3rem 1.1rem;
  font-weight: 600;
}}
.st-key-chart_kind button[aria-checked="true"],
.st-key-chart_kind button[aria-pressed="true"],
.st-key-chart_kind button[kind$="Active"] {{
  /* Streamlit의 기본 선택 색보다 앞서도록 !important를 쓴다. */
  background: {BLUE} !important;
  color: #FFFFFF;
}}
.st-key-chart_kind button[aria-checked="true"] *,
.st-key-chart_kind button[aria-pressed="true"] *,
.st-key-chart_kind button[kind$="Active"] * {{ color: #FFFFFF; }}

.summary {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 0.75rem;
}}
.summary div {{
  background: #FFFFFF;
  border-radius: 20px;
  padding: 1.1rem 1.25rem;
  box-shadow: 0 2px 12px rgba(0, 23, 51, 0.05);
}}
.summary span {{ display: block; color: {GRAY}; font-size: 0.875rem; font-weight: 600; }}
.summary strong {{ color: {TEXT}; font-size: 1.75rem; letter-spacing: -0.02em; }}
.summary strong small {{ font-size: 1rem; margin-left: 0.15rem; }}
.summary .main {{ background: {BLUE}; }}
.summary .main span, .summary .main strong {{ color: #FFFFFF; }}
</style>
"""


def summary_cards(items):
    """(제목, 숫자, 단위) 목록을 카드로 만든다. 첫 카드는 파란색으로 강조한다."""
    cards = "".join(
        f'<div class="{"main" if index == 0 else ""}"><span>{title}</span>'
        f"<strong>{value}<small>{unit}</small></strong></div>"
        for index, (title, value, unit) in enumerate(items)
    )
    return f'<div class="summary">{cards}</div>'
