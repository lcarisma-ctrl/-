# 똑똑쌤 UI 규칙 검사기 (`tests/ui_rules.py`)

화면을 **사람이 하나하나 보지 않아도** 공통 UI 규칙 위반을 DOM 좌표로 판정하는 검사기입니다. 코드는 고치지 않고(읽기 전용), 화면을 실제로 띄워 재기만 합니다. 배포 게이트에 넣어 버전마다 위반 수가 줄어드는 것을 숫자로 확인하는 용도입니다.

## 실행

```
cd /workspace/work/ttokttok-v80

# 기본: 라이브 v100 · 390/1280 · 세 역할
python3 tests/ui_rules.py --widths 390,1280 --roles customer,teacher,admin

# 특정 화면만 / 로컬 파일 / 캡처 저장
python3 tests/ui_rules.py --widths 390 --roles customer --only C14,C15
python3 tests/ui_rules.py --base local --widths 390,1280
python3 tests/ui_rules.py --widths 390,1280 --shots /tmp/ui-shots

# 실패 기준 바꾸기(기본 any: 하 1건이라도 있으면 exit 1)
python3 tests/ui_rules.py --fail-on high     # 상만 실패
python3 tests/ui_rules.py --fail-on mid      # 상·중 실패
python3 tests/ui_rules.py --fail-on none     # 항상 0(보고용)
```

| 옵션 | 기본 | 설명 |
| --- | --- | --- |
| `--widths` | `390,1280` | 쉼표 구분. 500 미만은 모바일 컨텍스트(is_mobile) |
| `--roles` | `customer,teacher,admin` | `teacher`는 내부적으로 `therapist` 모드 |
| `--base` | `live` | `live`(깃허브 페이지 v100) · `local`(work/ttokttok-v80/index.html) · `url`(`--url`) |
| `--only` | 전체 | 화면 key 일부 (`C01,C14,T05`) |
| `--json` | `tests/ui_rules_report.json` | 기계용 결과 |
| `--shots` | 없음 | 상태별 PNG(전체·중간·하단) |
| `--fail-on` | `any` | `high`/`mid`/`any`/`none` |
| `--max-height` | `1200` | R6 문서 높이 기준(px). 버전 목표에 맞춰 낮추거나 높임 |

**exit code**: `0` = 기준 이하 위반 없음, `1` = 위반 있음(또는 화면 이동 실패). 화면 이동 실패는 `rule: "NAV"`, `sev: "high"`로 JSON에 남습니다.

## 8가지 규칙

| id | 규칙 | 판정 방법(실측) | 심각도 |
| --- | --- | --- | --- |
| R1 | 탭/세그먼트 칸 채우기 | 한 줄짜리 `.segmented`·`.role-switch`·`.stepper`·`[role=tablist]`의 자식 폭 합 + gap과 컨테이너 내용 폭 비교. 좌/우 빈칸 > 6px 또는 칸 폭 편차 > 2px | 중 |
| R2 | 가로 스크롤 레일 | `overflow-x`가 auto/scroll이고 `scrollWidth > clientWidth+4`인 요소. 점 인디케이터(다음 형제의 dot/indicator) 개수, peek(첫 카드 오른쪽 < 컨테이너 오른쪽−8), 카드 겹침, **2~24px 초과는 '마지막 칸 잘림'** | 중/상 |
| R3 | 겹침·가림 | `nav.tabbar` `#kakaoFab94` `.b101-cta` `.p94-cta` `.book-total` 중 fixed/sticky 요소와 본문 말단 텍스트·입력·버튼의 교차 면적(px²). 화면 위쪽 측정은 '중', 스크롤 끝 측정은 '상' | 중/상 |
| R4 | 토큰 일관성 | 카드류의 `border-radius` vs `--r-card`, `margin-top` vs `--gap-card`, 화면 제목/카드 제목/보조 글자 폰트 크기 vs `--fs-page/--fs-20/--fs-16h/--fs-12/--fs-13` | 중/하 |
| R5 | 중복 진입 | 하단 탭(`data-tab`)과 화면 내부 `data-tab` 조작이 같은 목적지를 2곳 이상에서 가리키는지. 구역 탭(role=tablist)은 제외 | 하 |
| R6 | 스크롤 길이 | 390px 문서 높이(내부 스크롤러 포함) > 1,200px, 관리자 화면에 하단 탭 없음 | 하/중 |
| R7 | 구형 UI·옛 문구 | 보이는 `<select>`, 본문 텍스트의 금지어(`수케어`, `베타`, `시연용`, `오픈 전`), `text-decoration:underline` 링크 | 중/하 |
| R8 | 레이어 깨짐 | 카드 자식이 카드 경계를 1px 넘는지, `overflow:hidden`+nowrap/ellipsis에서 `scrollWidth > clientWidth+2`(잘린 글자), 스크롤 끝에서 하단 바에 걸친 글자 | 상/중 |

### 측정 시점

각 화면은 **두 번** 측정합니다.
1. 스크롤 맨 위: R1·R2·R4·R5·R6·R7·R8(카드/글자)
2. 스크롤 맨 아래: R3(겹침) + 하단 바에 물린 글자

데스크톱(≥1,020px)은 `window`가 아니라 `#appRoot`가 스크롤 컨테이너이므로 검사기가 자동으로 찾아 그쪽을 끝까지 내립니다.

## 화면 추가 방법

`SCREENS` 목록에 한 줄 추가하면 됩니다(파일 아래 `for _k, _l, _r, _n in [...]`).

```
("C23", "보호자 · 새 화면", "customer", nav_c_new),
```

그리고 이동 함수를 위쪽 helper로 작성합니다.

```python
def nav_c_new(pg):
    go_tab(pg, "customer", "home")      # 탭 이동
    click(pg, "#someEntry")             # 버튼·시트 열기(숨은 요소도 JS 클릭)
    wait(pg, 450)
```

- `go_role(pg, "therapist"|"admin"|"customer")` : 역할 전환(#rolePill → #roleSheet)
- `go_tab(pg, "customer"|"therapist", tab)` : 하단 탭 이동
- `click(pg, sel)` / `click_nth(pg, sel, n)` : JS 클릭(데모 로그인은 `appRoot`가 inert라 네이티브 클릭 불가)
- `set_select` / `set_input` : 값 주입 + change/input 이벤트
- `reset(pg)` : 시트 닫기 + 스크롤 맨 위

**주의**
- `?auth=demo`는 진입 게이트(`#entryGate`)가 화면을 덮은 채 시작합니다. 검사기는 실행 직후 게이트의 '가입 없이 둘러보기'를 눌러 닫습니다. 새 base를 쓸 때 게이트가 다르면 이 부분을 조정하세요.
- 시트·모달은 화면 루트가 아니라 별도 `.sheet-backdrop`입니다. 시트 자체는 `document` 기준으로 측정됩니다(현재 규칙은 활성 화면 + 보이는 요소).
- 상태를 바꾸는 클릭(요청 거절·예약 제출)은 데모 저장소만 바꾸고, 실행마다 새 브라우저 컨텍스트라 초기화됩니다.

## JSON 스키마

```json
{
  "tool": "ui_rules", "version": 1,
  "base": "https://...v=100...",
  "widths": [390, 1280], "roles": ["customer"],
  "screens": [
    {"key": "C14", "label": "보호자 · 내 정보", "role": "customer", "width": 390,
     "metrics": {"top": {"docH": 844, "segments": [...], "rails": [...], "overlays": [...],
                          "tokens": {...}, "selects": [...], "duplicates": [...],
                          "pageOverflowX": 0, "clipped": [...], "scroller": null},
                  "bottom": {"overlays": [...], "bottomClipped": [...]}},
     "violations": [{...}]}
  ],
  "violations": [
    {"rule": "R1", "sev": "mid", "screen": "C14", "label": "...", "width": 390,
     "sel": "#mypageSeg88", "text": "내 정보 고객센터 · 문의",
     "msg": "칸이 폭을 채우지 않아 빈칸이 남음(좌 0px · 우 175.7px · 칸 102.9/63.5px)",
     "nums": {"n": 2, "w": 350, "rightInset": 175.7, "variance": 39.4, "scrollable": false}}
  ],
  "summary": {"total": 265, "byRule": {"R1": 66, ...}, "byScreen": {...}, "bySeverity": {...}}
}
```

`metrics`에는 판정에 쓴 원자료(칸 폭·여백, 레일 scrollWidth, 겹침 면적, 폰트/라운드 값, select 목록, 중복 목적지)가 남습니다. 화면을 고칠 때 "무엇이 얼마였는지"를 그대로 비교할 수 있습니다.

## 오탐 방지 규칙(중요)

실제로 오탐이 났던 사례와 현재 처리입니다. 규칙을 고칠 때 이 목록을 유지하세요.

| 사례 | 처리 |
| --- | --- |
| `?auth=demo` 랜딩 게이트가 앱을 덮음 | 실행 직후 `#entryGate [data-login="demo"]` 클릭 |
| 데스크톱에서 `#appRoot` 내부 스크롤 | 스크롤 컨테이너 자동 탐지, `docH`도 그 기준 |
| `.tabback100`(배경 레이어) | 겹침 대상 제외 |
| `#appHeader`·`.p94-bar`(sticky 헤더) | 겹침 대상 제외 — 불투명 배경 전제, 본문이 지나가는 것이 정상 |
| 하단 탭바가 화면 위쪽에서 본문을 덮음 | '중'으로만 보고(스크롤로 벗어남), 스크롤 끝에서 덮으면 '상' |
| `#hs97Dots`(점 인디케이터)를 탭줄로 오인 | id/class에 dot·indicator 포함 또는 자식 높이 < 14px이면 제외 |
| 2줄 wrap 칩 그룹(`#adminResvFilters`)을 빈칸으로 오인 | 자식 top이 한 줄일 때만 R1 |
| 인라인 정렬 토글(`#teacherSort`, 115px) | 폭 280px 미만 제외 |
| 라벨만 같은 구역 탭('내 정보')을 중복 진입으로 오인 | `data-tab` 속성이 있는 조작만 R5 |
| 7px 초과를 정상 레일로 통과 | 2~24px은 '마지막 칸 잘림' 위반 |

### 아직 남은 판단 지점

- **데스크톱 인라인 세그먼트**: 1,024px 이상에서 5칸 세그먼트를 1,140px로 늘리는 것이 어색할 수 있습니다. 의도라면 화면 루트에 `data-seg-fill="inline"`을 두고 R1에서 예외 처리하는 옵션을 추가하는 것이 좋습니다(현재는 '중'으로 셈).
- **보조 글자 중복 집계**: `.fine` 11px이 화면마다 반복되어 55건으로 부풀려집니다. `(규칙, 선택자 패턴, 값)`으로 묶어 1건만 세는 모드를 다음에 추가하세요.
- **sticky CTA 임계**: 상품 페이지 `p94-cta`는 의도된 요소지만 211px는 과합니다. 면적 8,000px² 초과일 때만 '상'으로 올리는 임계값을 권합니다.
- **시트 내부 스크롤·iframe·가상 스크롤**: 현재 측정 범위 밖입니다. 시트 안쪽 끝까지 내려야 하는 규칙은 별도 처리가 필요합니다.

## 배포 게이트 예시

```yaml
# .github/workflows/ui-rules.yml (예시)
- name: UI rules
  run: python3 tests/ui_rules.py --widths 390,1280 --roles customer,teacher,admin --json ui_rules_report.json
- uses: actions/upload-artifact@v4
  with: {name: ui-rules, path: ui_rules_report.json}
```

버전별 목표 예: v102 종료 시 `summary.byRule.R1 == 0 && R2 == 0`, v104 종료 시 `R3 == 0`. 전체 목표는 `AUDIT-2026-12-12.md` §6 우선순위와 `PLAN.md` §1 표를 따릅니다.
