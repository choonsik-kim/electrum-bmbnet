# Electrum-BMBnet (Electrum 4.8.4 기반)

`electrum-bmbnet`은 비트모빅(BTCmobick, BMB) 프라이빗 체인을 위한 Electrum 지갑입니다. 업스트림 Electrum 4.8.4를 기반으로 하며, 이 문서는 브랜치 `upgrade-4.8`, HEAD `73eeecac5`(`73eeecac53e058799640fda650fecf4be4f50b13`) 기준입니다.

SPV 검증, 콜드 스토리지, 멀티시그 같은 Electrum의 기본 기능은 유지하고, `--bmbnet`으로 비트모빅 체인에 연결합니다. 기본 서버는 `wallet.mobick.info` 하나이며, 높이 52500 초과 구간에서는 그 서버가 알려 준 `bits`를 받아들이고 PoW만 검사하는, 자체 서버를 신뢰하는 설계입니다.

- 포크 원격: https://github.com/choonsik-kim/electrum-bmbnet
- 업스트림: https://github.com/spesmilo/electrum

관련 링크:

- BTCmobick: https://btcmobick.org/ko
- Learn Me A BTCMobick: https://learnmeabtcmobick.com/story

---

## 네트워크 파라미터

`electrum/constants.py`의 `BMBnet`(`BitcoinMainnet` 상속)과 `electrum/chains/bmbnet/servers.json`에서 확인한 값입니다.

| 항목 | 값 |
| --- | --- |
| 네트워크 이름 / 플래그 | `bmbnet` / `--bmbnet` |
| 제네시스 해시 | `000000002f614682b2b4014d4948eeccf606221496572b2e7e6864404c36a163` |
| 기본 서버 | `wallet.mobick.info` |
| 포트 | TCP `40008`, SSL `40009` |
| 데이터 폴더 (posix) | `~/.electrum/bmbnet` |
| 지갑 폴더 (posix) | `~/.electrum/bmbnet/wallets` |
| 체크포인트 | 없음 (`checkpoints.json`은 `[]`) |

`servers.json`의 `t`/`s` 포트는 `DEFAULT_PORTS`와 같습니다.

BMBnet은 주소 형식과 BIP44 coin type을 재정의하지 않으므로 비트코인 메인넷과 같습니다. (`WIF_PREFIX = 0x80`, `ADDRTYPE_P2PKH = 0`, `ADDRTYPE_P2SH = 5`, `SEGWIT_HRP = "bc"`, `BIP44_COIN_TYPE = 0`)

실행:

- 비트코인 메인넷: `./run_electrum`
- 비트모빅(BMBnet): `./run_electrum --bmbnet`

---

## 52500 하드포크 헤더 검증

`electrum/blockchain.py`의 `Blockchain.verify_header`와 `tests/test_bmbnet.py`의 `TestBMBnetHeaderRule` 기준입니다. 경계는 코드와 같습니다.

- **높이 52500 이하**(및 `bmbnet`이 아닌 네트워크): 로컬이 계산한 target의 compact bits와 헤더 `bits`가 같아야 합니다. 다르면 `bits mismatch`로 거부합니다. PoW도 검사합니다.
- **높이 52500 초과**(52501부터, `bmbnet`만): 로컬 target 대신 서버가 준 헤더 `bits`로 target을 다시 잡고, 그 target으로 PoW(`insufficient proof of work`)는 계속 검사합니다. 헤더 검증 전체를 건너뛰지 않습니다.

클라이언트는 ASERT를 자체 계산하지 않습니다. 서버 `bits`를 수용하고 PoW만 검사하는 방식으로 난이도 변경에 대응합니다. 비트코인 메인넷의 검증 규칙은 이 분기의 영향을 받지 않습니다.

---

## 버전과 지갑 형식

- 이 트리: `ELECTRUM_VERSION = '4.8.4'`, 지갑 형식 `FINAL_SEED_VERSION = 74` (`electrum/version.py`, `electrum/wallet_db.py`)
- 원본 포크 `9a6358d`(Electrum 4.7.2 기반): `FINAL_SEED_VERSION = 71`

지갑 파일의 `seed_version`이 클라이언트가 지원하는 최댓값보다 크면 열 수 없습니다. 4.8.4로 열어 형식이 74로 올라간 지갑은 4.7.2(71)로 되돌리거나 열 수 없으므로, 업그레이드 전에 `~/.electrum/bmbnet/wallets`를 백업하는 것을 권고합니다.

```bash
cp -a ~/.electrum/bmbnet/wallets ~/.electrum/bmbnet/wallets.bak
```

---

## 소스에서 실행하기 (macOS)

레포 루트에서:

```bash
python3 -m venv .venv
.venv/bin/pip install -r contrib/requirements/requirements.txt 'dnspython[DNSSEC]' cryptography PyQt6 'certifi>=2026.10.19'
.venv/bin/python ./run_electrum --bmbnet
```

- 패키지 이름은 이 트리의 `contrib/requirements/requirements.txt`(`certifi>=2026.10.19`, `dnspython`, 주석의 `dnspython[DNSSEC]` extra)와 `contrib/requirements/requirements-binaries.txt`(`PyQt6`, `cryptography>=2.6`)와 맞습니다.
- 업스트림 README에 따르면, pip 설치 때 `electrum-ecc`가 의존성으로 들어가며 기본적으로 libsecp256k1을 함께 준비합니다. 로컬 컴파일을 끄려면 `ELECTRUM_ECC_DONT_COMPILE=1`을 씁니다.
- 2026-12-07 macOS(Apple Silicon, Python 3.14)에서 이 절차로 설치하고 `--bmbnet` GUI 실행까지 확인했습니다. libsecp256k1은 `electrum-ecc` 휠에 포함된 것을 썼습니다.
- **미확인:** Linux, Windows, Android, 그리고 이 포크의 공식 바이너리 빌드·설치.

업스트림 일반 안내(공식 다운로드, OS별 빌드 문서)는 아래 «업스트림 Electrum 안내»를 보세요.

---

## 업스트림 4.8.4 대비 변경 파일

`git diff --name-only 4.8.4...HEAD` 기준 7개 파일(+168 / −4)입니다.

- `README.md` — BMBnet 소개(기존 서술)
- `electrum/constants.py` — `BMBnet` 네트워크 상수, 데이터 폴더 `bmbnet`
- `electrum/chains/bmbnet/servers.json` — `wallet.mobick.info`(TCP 40008 / SSL 40009)
- `electrum/chains/bmbnet/checkpoints.json` — 빈 배열
- `electrum/interface.py` — 수수료 추정 오류 무시: `METHOD_NOT_FOUND`와 legacy code `2`도 추정 실패(`-1`)로 처리하고 연결을 끊지 않음
- `electrum/blockchain.py` — 52500 하드포크 헤더 규칙
- `tests/test_bmbnet.py` — 상수, 서버·체크포인트, 지갑 형식 74, 52500 규칙(메인넷 미영향 포함)

---

## 알려진 제한과 미확인

알려진 제한:

- 주소 형식과 coin type이 BTC와 같습니다(`bc1…` 등, `BIP44_COIN_TYPE = 0`).
- 라이트닝은 미지원입니다. `LN_DNS_SEEDS`가 비어 있고, `electrum/chains/bmbnet/fallback_lnnodes.json`이 없습니다. GUI에서 라이트닝 항목을 숨기는지는 **미확인**입니다.
- 높이 52500 초과에서 서버 `bits` 상한이 없습니다. `bits_to_target`이 매우 큰 target을 만들면, 악의적 서버에 대해 PoW 검사가 사실상 무의미해질 수 있습니다.
- 그 구간의 chainwork는 서버 `bits`가 아니라 비트코인 방식 `get_target`으로 계산되므로, 리오그 때 최선 체인 선택이 어긋날 수 있습니다.
- 체크포인트가 비어 있습니다.

미확인:

- Linux / Windows / Android 설치와 이 포크의 공식 바이너리 배포
- 라이트닝 UI 비활성화 여부

---

## 업스트림 Electrum 안내 (축약)

이 프로젝트는 업스트림 Electrum을 기반으로 합니다. 아래는 업스트림 안내이며, 이 포크에서의 검증 여부는 미확인입니다.

```
Licence: MIT Licence
Author: Thomas Voegtlin
Language: Python (>= 3.10)
Homepage: https://electrum.org/
```

공식 바이너리(업스트림): https://electrum.org/#download

개발용 git 클론·의존성·테스트, OS별 바이너리 빌드는 업스트림 문서와 다음 경로를 참고하세요.

- [Windows](contrib/build-wine/README_windows.md)
- [macOS](contrib/osx/README_macos.md) / [macOS 바이너리](contrib/osx/README.md)
- [Linux (tarball)](contrib/build-linux/sdist/README.md)
- [Linux (AppImage)](contrib/build-linux/appimage/README.md)
- [Windows 바이너리](contrib/build-wine/README.md)
- [Android](contrib/android/Readme.md)

단위 테스트(업스트림 안내):

```bash
pytest tests -v
```
