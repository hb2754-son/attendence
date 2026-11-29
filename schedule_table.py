# 엑셀처럼 칸을 눌러 고치는 근무표.
# Streamlit 기본 편집 표(st.data_editor)는 편집 칸에 색을 입힐 수 없어 직접 만든다.

import streamlit as st

HTML = '<div class="wrap"></div>'

CSS = """
.wrap {
  overflow-x: auto;
  font-family: var(--st-font);
  font-size: 0.875rem;
  color: var(--st-text-color);
}
/* 칸 폭을 31일 기준으로 고정해, 달이 바뀌어도 표의 길이와 칸 위치가 같게 한다. */
table {
  border-collapse: collapse;
  table-layout: fixed;
  width: 100%;
  min-width: 76rem;
}
col.team { width: 4.5rem; }
col.name { width: 7rem; }
td {
  border: 1px solid var(--st-border-color, #d9d9d9);
  padding: 0.3rem 0.2rem;
  height: 1.3rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  text-align: center;
}
/* 색은 근무표 엑셀과 맞춘다. */
td.head { background: #E7E6E6; color: #000000; font-weight: bold; }
td.sun { color: #C00000; }
td.sat { color: #1F4EC0; }
td.name { text-align: left; padding-left: 0.45rem; }
td.blank { background: var(--st-secondary-background-color, #f5f5f5); }
td.head.blank { background: #E7E6E6; }
td.shift.off { background: #FFF2B3; color: #C00000; }
td.shift[contenteditable] { cursor: text; }
td.shift:focus {
  outline: 2px solid var(--st-primary-color);
  outline-offset: -2px;
  /* 긴 값을 고칠 때는 잘라내지 않고 다 보여준다. */
  overflow: visible;
  text-overflow: clip;
}
"""

JS = """
const MAX_LENGTH = 10
const DAY_COLUMNS = 31

function makeCell(row, text, className) {
  const cell = row.insertCell()
  cell.textContent = text
  cell.className = className
  // 칸보다 긴 글자는 마우스를 올리면 볼 수 있다.
  cell.title = text
  return cell
}

function build(wrap, data) {
  const table = document.createElement("table")
  const columns = document.createElement("colgroup")
  const kinds = ["team", "name", ...Array(DAY_COLUMNS).fill("day")]
  kinds.forEach((kind) => {
    const column = document.createElement("col")
    column.className = kind
    columns.append(column)
  })
  table.append(columns)
  // 31일보다 짧은 달은 남는 칸을 빈칸으로 채운다.
  const blanks = Array(DAY_COLUMNS - data.days.length).fill("")
  const dayRow = table.insertRow()
  const dateRow = table.insertRow()
  makeCell(dayRow, "DAY", "head")
  makeCell(dayRow, "", "head")
  makeCell(dateRow, "DATE", "head")
  makeCell(dateRow, "이름", "head name")
  data.days.forEach((day, i) => {
    const weekday = data.weekdays[i]
    const color = weekday === "일" ? " sun" : weekday === "토" ? " sat" : ""
    makeCell(dayRow, day, "head" + color)
    makeCell(dateRow, weekday, "head" + color)
  })
  blanks.forEach(() => {
    makeCell(dayRow, "", "head blank")
    makeCell(dateRow, "", "head blank")
  })
  data.rows.forEach((item, r) => {
    const row = table.insertRow()
    makeCell(row, item.team, "head")
    makeCell(row, item.name, "name")
    item.cells.forEach((_, c) => {
      const cell = makeCell(row, "", "shift")
      cell.dataset.position = r + "-" + c
    })
    blanks.forEach(() => makeCell(row, "", "blank"))
  })
  wrap.replaceChildren(table)
}

function show(cell, value) {
  cell.textContent = value
  cell.title = value
  cell.classList.toggle("off", value === "휴")
}

function caretToEnd(cell) {
  const range = document.createRange()
  range.selectNodeContents(cell)
  range.collapse(false)
  const selection = window.getSelection()
  selection.removeAllRanges()
  selection.addRange(range)
}

export default function ({ data, parentElement, setTriggerValue }) {
  const wrap = parentElement.querySelector(".wrap")
  const shape = JSON.stringify([
    data.month,
    data.days,
    data.rows.map((row) => [row.team, row.name, row.emp_no]),
  ])
  // 줄과 날짜가 같으면 표를 새로 만들지 않아, 다음 칸에 둔 커서가 유지된다.
  if (wrap.dataset.shape !== shape) {
    build(wrap, data)
    wrap.dataset.shape = shape
  }

  data.rows.forEach((row, r) => {
    row.cells.forEach((value, c) => {
      const cell = wrap.querySelector(`[data-position="${r}-${c}"]`)
      const editing = cell.getRootNode().activeElement === cell
      if (!editing) {
        show(cell, value)
        cell.dataset.saved = value
      }
      if (!row.emp_no) return

      cell.setAttribute("contenteditable", "plaintext-only")
      cell.spellcheck = false
      cell.onmousedown = (event) => {
        if (cell.getRootNode().activeElement === cell) return
        event.preventDefault()
        cell.focus()
        caretToEnd(cell)
      }
      cell.onkeydown = (event) => {
        // 한글을 조합하는 중의 Enter는 글자를 확정하는 키라서 그대로 둔다.
        if (event.isComposing) return
        if (event.key === "Enter") {
          event.preventDefault()
          cell.blur()
        } else if (event.key === "Escape") {
          event.preventDefault()
          show(cell, cell.dataset.saved)
          cell.blur()
        }
      }
      cell.onblur = () => {
        const typed = cell.textContent.replace(/\\s+/g, " ").trim()
        // 비우면 엑셀의 근무로 되돌린다.
        const next = typed.slice(0, MAX_LENGTH).trim() || row.base[c]
        show(cell, next)
        if (next === cell.dataset.saved) return
        cell.dataset.saved = next
        setTriggerValue("edit", {
          emp_no: row.emp_no,
          date: data.dates[c],
          shift: next,
        })
      }
    })
  })
}
"""

_TABLE = st.components.v2.component("schedule_table", html=HTML, css=CSS, js=JS)


def schedule_table(data, *, key, on_edit):
    """근무표를 그린다. 칸을 고치면 on_edit이 불리고 값은 session_state[key].edit에 있다."""
    return _TABLE(data=data, key=key, on_edit_change=on_edit)
