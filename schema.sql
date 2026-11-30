-- Neon(PostgreSQL)의 부서원 정보 테이블. 새 DB를 준비할 때 한 번 실행한다.
-- 라인, 근무조, 사번 규칙을 바꾸면 members.py도 함께 고친다.
-- 이미 있는 테이블은 이 파일을 다시 실행해도 바뀌지 않는다.

CREATE TABLE IF NOT EXISTS public.members (
    id            bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    emp_no        text        NOT NULL,
    name          text        NOT NULL,
    password_hash text        NOT NULL,
    line          text        NOT NULL,
    team          text        NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now(),

    CONSTRAINT members_emp_no_key     UNIQUE (emp_no),
    CONSTRAINT members_emp_no_format  CHECK (emp_no ~ '^[0-9]{8}$'),
    CONSTRAINT members_name_not_blank CHECK (name <> '' AND name = btrim(name)),
    CONSTRAINT members_line_valid     CHECK (line IN ('1라인', '2라인', '3라인', '4라인', '5라인')),
    CONSTRAINT members_team_valid     CHECK (team IN ('A조', 'B조', 'C조', 'D조'))
);
