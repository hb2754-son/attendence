# 집계 화면의 막대그래프

import altair as alt
import pandas as pd

from toss_style import BLUE, GRAY, LIGHT_BLUE, TEXT


def ranking_chart(rows, kind):
    """모든 사람을 가로축에 놓고, kind(잔업, 연차 등) 개수를 많은 순서의 세로 막대로 그린다."""
    ranked = sorted(rows, key=lambda row: (-row[kind], row["조"], row["이름"]))
    seen = {}
    records = []
    for row in ranked:
        # 가로축에는 이름과 조를 두 줄로 쓴다("|"에서 줄을 바꾼다).
        label = f"{row['이름']}|{row['조']}"
        # 이름과 조가 같은 사람은 막대가 겹치지 않게 번호를 붙인다.
        seen[label] = seen.get(label, 0) + 1
        if seen[label] > 1:
            label = f"{label} {seen[label]}"
        records.append({"대상": label, "이름": row["이름"], "조": row["조"], "개수": row[kind]})

    highest = max(records[0]["개수"], 1)
    base = alt.Chart(pd.DataFrame(records)).encode(
        x=alt.X(
            "대상:N",
            sort=None,
            title=None,
            axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, '|')", labelOverlap=False),
        ),
        y=alt.Y(
            "개수:Q",
            # 막대 위의 숫자가 잘리지 않게 위에 여유를 둔다.
            scale=alt.Scale(domain=[0, highest * 1.15 + 0.5], nice=False),
            # 값은 막대 위에 쓰므로 세로축은 그리지 않는다.
            axis=None,
        ),
        tooltip=["이름", "조", "개수"],
    )
    # 가장 많은 사람은 진한 파랑, 나머지는 연한 파랑으로 그린다.
    top = alt.datum["개수"] == highest
    bars = base.mark_bar(cornerRadiusEnd=8, size=22).encode(
        color=alt.condition(top, alt.value(BLUE), alt.value(LIGHT_BLUE))
    )
    values = base.mark_text(
        baseline="bottom", dy=-6, fontSize=14, fontWeight="bold", color=TEXT
    ).encode(text="개수:Q")
    return (
        (bars + values)
        .properties(height=320, width="container", background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=GRAY, labelFontSize=12, labelPadding=8, domain=False, ticks=False, grid=False
        )
    )
