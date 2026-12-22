"""착한가격업소 CSV -> 사이트용 data.js 변환기

사용법 (명령 프롬프트에서):
  1) 좌표 없이 만들기:      python build_data.py 착한가격업소.csv
  2) 카카오로 좌표까지 넣기: set KAKAO_REST_KEY=본인_REST_API_키
                             python build_data.py 착한가격업소.csv

- 외식업만 골라 ../site/data.js 로 저장합니다.
- 카카오 주소 검색 결과는 geocache.json에 쌓여서, 다음 분기 파일을 돌릴 때는 새 주소만 조회합니다.
- 키는 이 파일이나 결과물에 저장되지 않습니다.
"""
import csv, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("GP_OUT") or os.path.join(HERE, "..", "site", "data.js")
CACHE = os.environ.get("GP_CACHE") or os.path.join(HERE, "geocache.json")


def read_rows(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp949"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    rows = list(csv.reader(text.splitlines()))
    head = [h.strip() for h in rows[0]]
    ix = {h: i for i, h in enumerate(head)}
    out = []
    for r in rows[1:]:
        if len(r) < len(head):
            continue
        if "외식" not in r[ix["구분"]]:
            continue
        menus = []
        for k in range(1, 5):
            name = r[ix[f"착한가격메뉴 품목{k}"]].strip()
            price = re.sub(r"[^0-9]", "", r[ix[f"착한가격메뉴 가격{k}"]])
            if name and price and int(price) > 0:
                menus.append([name, int(price)])
        addr = r[ix["주소"]].strip()
        m = re.search(r"\(([^)]*?[동읍면리가])(?:,|\))", addr)
        dong = m.group(1).split(",")[0].strip() if m else ""
        out.append({
            "sido": r[ix["광역"]].strip(), "sgg": r[ix["기초"]].strip(), "dong": dong,
            "cat": r[ix["업종2(세분류)"]].strip() or "기타",
            "name": r[ix["업소명"]].strip(), "addr": addr, "menus": menus,
        })
    return out


def query_of(addr):
    a = re.sub(r"\(.*?\)", "", addr)
    a = a.split(",")[0]
    # 층·호 같은 상세주소 떼기: 도로명+건물번호까지만
    m = re.match(r"(.*?\d+(?:-\d+)?)(\s|$)", a.strip())
    return (m.group(1) if m else a).strip()


def kakao(query, key):
    url = "https://dapi.kakao.com/v2/local/search/address.json?query=" + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers={"Authorization": "KakaoAK " + key})
    with urllib.request.urlopen(req, timeout=20) as res:
        docs = json.load(res).get("documents", [])
    if docs:
        return [round(float(docs[0]["y"]), 6), round(float(docs[0]["x"]), 6)]
    return None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    rows = read_rows(sys.argv[1])
    print(f"외식업 {len(rows)}곳")
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    key = os.environ.get("KAKAO_REST_KEY", "").strip()
    if key:
        todo = [r for r in rows if query_of(r["addr"]) not in cache]
        print(f"카카오로 새로 찾을 주소 {len(todo)}곳")
        fails = 0
        for n, r in enumerate(todo, 1):
            q = query_of(r["addr"])
            got = False
            for attempt in range(3):
                try:
                    cache[q] = kakao(q, key)
                    got = True
                    break
                except urllib.error.HTTPError as e:  # 권한 없음, 한도 초과 등은 바로 멈춤
                    body = e.read().decode("utf-8", "replace")[:300]
                    if e.code in (401, 403, 429):
                        print("중단:", e.code, body)
                        fails = 999
                        break
                    time.sleep(2)
                except Exception as e:  # 시간 초과 등은 다시 시도
                    print(f"  재시도({attempt + 1}):", e)
                    time.sleep(3)
            if fails >= 999:
                break
            fails = 0 if got else fails + 1
            if fails >= 30:
                print("중단: 30곳 연속 실패")
                break
            if n <= 3:
                print(f"  확인 {n}: {'찾음' if cache.get(q) else '못 찾음'}")
            if n % 200 == 0:
                json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
                print(f"  {n}/{len(todo)}")
            time.sleep(0.05)
        json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    found = 0
    data = []
    for r in rows:
        g = cache.get(query_of(r["addr"]))
        if g:
            found += 1
        data.append([r["sido"], r["sgg"], r["dong"], r["cat"], r["name"], r["addr"],
                     "|".join(f"{a}:{b}" for a, b in r["menus"]),
                     g[0] if g else 0, g[1] if g else 0])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// 행정안전부 착한가격업소 등록현황 중 외식업. build_data.py로 만든 파일입니다.\n")
        d = re.search(r"(20\d{2})(\d{2})(\d{2})", os.path.basename(sys.argv[1]))
        updated = f"{d.group(1)}-{d.group(2)}-{d.group(3)}" if d else ""
        f.write("window.GP_DATA=" + json.dumps({"updated": updated, "rows": data},
                                             ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"저장: data.js ({len(data)}곳, 좌표 있는 곳 {found}곳)")


if __name__ == "__main__":
    main()
