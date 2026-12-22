# 착한 한 끼

행정안전부 착한가격업소 공공데이터로 찾는 우리 동네 가성비 식당. 웹사이트이면서, 휴대폰 홈 화면에 앱으로 설치할 수 있습니다.

## 폴더
- `site/` 실제 사이트(앱) 파일. 이 폴더가 그대로 인터넷에 올라갑니다.
- `data/` 공공데이터포털에서 받은 착한가격업소 CSV. 가장 최근 날짜 파일을 씁니다.
- `tools/build_data.py` CSV에서 외식업만 골라 `site/data.js`를 만들고, 카카오 키가 있으면 주소를 좌표로 바꿉니다.
- `.github/workflows/deploy.yml` main에 올릴 때마다 위 변환을 돌리고 사이트를 배포합니다.

## 처음 한 번만 (대표님)
1. 저장소를 공개로 바꾸기: Settings → General → 맨 아래 Danger Zone → Change visibility → Public
2. 사이트 켜기: Settings → Pages → Source를 **GitHub Actions**로
3. 카카오 키 넣기: Settings → Secrets and variables → Actions → New repository secret
   - Name: `KAKAO_REST_KEY`
   - Secret: 카카오 디벨로퍼스 → 내 애플리케이션 → 앱 키의 **REST API 키**
4. Actions 탭 → '사이트 만들기와 배포' → Run workflow

사이트 주소: https://heemal729.github.io/good-price-meal/

## 분기마다 데이터 업데이트
새 CSV를 `data/`에 올리면 자동으로 다시 만들어 배포합니다. 이미 찾은 좌표는 재사용하고 새 주소만 카카오에 조회합니다.

## 앱으로 설치
휴대폰에서 사이트를 열고 브라우저 메뉴의 '홈 화면에 추가'(아이폰은 공유 → 홈 화면에 추가).
