# 해온 아이돌 챗봇

Day 16과 Day 17에 작업한 해온 챗봇을 한곳에 모았다.

| 폴더 | 내용 |
|---|---|
| `day16-streamlit` | FastAPI와 Streamlit으로 만든 팬·매니저 화면, 해온 프로필, API 명세와 화면 캡처 |
| `day17-nextjs-sse` | Next.js 화면으로 옮긴 최신 버전. 기존 JSON API와 로컬 SSE 대화, 진행 안내와 사진 표시 포함 |

## 최신 버전 실행

첫 번째 터미널에서 이 폴더를 열고 API를 실행한다.

```powershell
Set-Location day17-nextjs-sse
uv run --locked uvicorn app.main:app --port 8000
```

두 번째 터미널에서 이 폴더를 열고 Next.js를 실행한다.

```powershell
Set-Location day17-nextjs-sse/front
npm.cmd ci
npm.cmd run dev
```

브라우저에서 http://localhost:3000 에 접속한다. 로컬 개발 모드는 SSE를 사용한다. Python은 상위 실습 저장소의 `pyproject.toml`과 `uv.lock`을 사용한다. 실제 대화 모델은 상위 저장소의 기존 Upstage 설정을 사용한다.

Day 16 화면을 실행하려면 해당 폴더에서 API와 `uv run --locked streamlit run front/app.py`를 별도 터미널에서 실행한다. 두 버전의 API를 동시에 켜려면 서로 다른 포트를 사용해야 한다.

## 복사 범위

코드, 프로필·일정 초기 데이터, 문서와 커밋된 캡처를 포함한다. 요청 예제는 커밋된 버전을 복사했다. 개인 DB와 생성 사진, 비밀번호 파일, 데스크톱 설정은 복사하지 않았다. 각 버전을 처음 켜면 새 DB가 만들어진다. Day 18 테스트·CI 준비는 별도 `idol-chatbot` 저장소에 있다.
